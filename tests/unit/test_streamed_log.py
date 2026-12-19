from __future__ import annotations

import asyncio
import logging
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, Mock, patch

import pytest
from hypothesis import given
from hypothesis import strategies as st

from apify_client._streamed_log import StreamedLog, StreamedLogAsync, StreamedLogBase

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator


@pytest.mark.parametrize(
    ('chunks', 'expected_calls'),
    [
        pytest.param(
            [b'2025-05-13T07:24:12.588Z first\n2025-05-13T07:24:13', b'.588Z second\n'],
            [(logging.INFO, '2025-05-13T07:24:12.588Z first'), (logging.INFO, '2025-05-13T07:24:13.588Z second')],
            id='marker-split-across-chunks',
        ),
        pytest.param(
            [b'2025-05-13T07:24:12.588Z unterminated'],
            [],
            id='unterminated-line-waits-for-newline',
        ),
        pytest.param(
            [b'preamble without marker\n', b'2025-05-13T07:24:12.588Z first\n'],
            [(logging.INFO, '2025-05-13T07:24:12.588Z first')],
            id='text-before-first-message-is-skipped',
        ),
    ],
)
def test_streamed_log_redirects_each_complete_line(chunks: list[bytes], expected_calls: list[tuple[int, str]]) -> None:
    """Each chunk redirects the messages its newlines complete and keeps only the unterminated rest."""
    to_logger = Mock(spec=logging.Logger)
    streamed_log = StreamedLogBase(to_logger)

    for chunk in chunks:
        streamed_log._process_new_data(chunk)

    calls = [(call.kwargs['level'], call.kwargs['msg']) for call in to_logger.log.call_args_list]
    assert calls == expected_calls


@pytest.mark.parametrize(
    ('content', 'level'),
    [
        pytest.param('INFO  Saved ERROR_PAGE screenshot', logging.INFO, id='info-with-error-text'),
        pytest.param('DEBUG WARNING in payload', logging.DEBUG, id='debug-with-warning-text'),
        pytest.param('ERROR failed\nCRITICAL detail', logging.ERROR, id='multiline'),
        pytest.param('[apify] DEBUG ERROR in payload', logging.DEBUG, id='logger-prefix'),
        pytest.param('WARNING warning', logging.WARNING, id='warning'),
        pytest.param('FATAL failed', logging.FATAL, id='fatal'),
        pytest.param('ERROR_PAGE saved', logging.INFO, id='unknown-token'),
        pytest.param('Saved ERROR screenshot', logging.ERROR, id='first-level-word'),
        pytest.param('Saved screenshot', logging.INFO, id='no-level'),
        pytest.param('\x1b[32mINFO\x1b[0m ready ERROR', logging.INFO, id='ansi-colors'),
        pytest.param('', logging.INFO, id='empty'),
    ],
)
def test_streamed_log_level_uses_token(content: str, level: int) -> None:
    """The first whole-word level name, with ANSI colors removed, determines severity."""
    logger = Mock(spec=logging.Logger)
    stream = StreamedLogBase(logger)
    stream._process_whole_log(f'2026-11-15T13:00:00.000Z {content}'.encode())
    assert logger.log.call_args.kwargs['level'] == level


async def test_async_stop_drains_in_flight_chunk() -> None:
    """Stopping lets the last in-flight chunk reach the logger before the stream ends."""
    delivered = asyncio.Event()
    release = asyncio.Event()

    async def chunks() -> AsyncIterator[bytes]:
        yield b'2026-11-15T13:00:00.000Z INFO first\n'
        delivered.set()
        await release.wait()
        yield b'2026-11-15T13:00:01.000Z INFO last\n'

    response = Mock()
    response.aiter_bytes.side_effect = chunks
    context = AsyncMock()
    context.__aenter__.return_value = response
    client = Mock()
    client.stream.return_value = context
    logger = Mock(spec=logging.Logger)
    stream = StreamedLogAsync(client, to_logger=logger)
    task = stream.start()
    await delivered.wait()
    asyncio.get_running_loop().call_soon(release.set)
    await stream.stop()
    assert not task.cancelled()
    assert len(logger.log.call_args_list) == 2
    assert logger.log.call_args.kwargs['msg'].endswith('INFO last')


async def test_async_stop_cancels_silent_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stream that stays silent is cancelled after the grace period."""
    logger = Mock(spec=logging.Logger)
    stream = StreamedLogAsync(Mock(), to_logger=logger)
    monkeypatch.setattr(StreamedLogAsync, '_stop_timeout_s', 0.01, raising=False)
    stream._received_data = True
    task = asyncio.create_task(asyncio.Event().wait())
    stream._streaming_task = task
    await stream.stop()
    assert task.cancelled()
    assert stream._streaming_task is None


async def test_async_stop_cancels_stream_when_caller_is_cancelled() -> None:
    """Cancelling stop during the grace period must not leave it waiting for the stream."""
    stream = StreamedLogAsync(Mock(), to_logger=Mock(spec=logging.Logger))
    stream._log_client.get_as_bytes = AsyncMock()
    task = asyncio.create_task(asyncio.Event().wait())
    stream._streaming_task = task
    stopper = asyncio.create_task(stream.stop())
    await asyncio.sleep(0)
    stopper.cancel()
    try:
        done, _ = await asyncio.wait({stopper}, timeout=0.1)
        assert stopper in done
        assert stopper.cancelled()
        stream._log_client.get_as_bytes.assert_not_awaited()
        assert task.cancelled()
        assert stream._streaming_task is None
    finally:
        task.cancel()
        await asyncio.gather(task, stopper, return_exceptions=True)


async def test_async_stop_propagates_caller_timeout() -> None:
    """A caller timeout cancels the stream and skips the whole-log fallback."""
    client = Mock()
    client.get_as_bytes = AsyncMock()
    stream = StreamedLogAsync(client, to_logger=Mock(spec=logging.Logger))
    task = asyncio.create_task(asyncio.Event().wait())
    stream._streaming_task = task
    try:
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(0.01):
                await stream.stop()
        assert task.cancelled()
        assert stream._streaming_task is None
        client.get_as_bytes.assert_not_awaited()
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


LogMessages = list[tuple[datetime, str]]
"""Log messages as `(log_time, content)` pairs, in the order the platform logged them."""

StreamPlan = list[tuple[list[bytes], bool]]
"""Log streams in the order they are opened, as `(chunks, breaks_off)` pairs."""

MESSAGE_CONTENTS = st.text(st.characters(codec='utf-8', exclude_characters='\n'), max_size=20)
"""Message contents of a single log line, with multi-byte UTF-8 characters and control characters."""


@st.composite
def platform_logs(draw: st.DrawFn, *, min_size: int = 0) -> LogMessages:
    """Draw log messages with non-decreasing times, where several messages often share a millisecond."""
    log_time = datetime(2000, 1, 1, tzinfo=UTC) + timedelta(seconds=draw(st.integers(0, 3_000_000_000)))
    messages = LogMessages()
    for content in draw(st.lists(MESSAGE_CONTENTS, min_size=min_size, max_size=8)):
        log_time += timedelta(milliseconds=draw(st.sampled_from([0, 1, 999, 60_000])))
        messages.append((log_time, content))
    return messages


def format_log_line(log_time: datetime, content: str) -> str:
    """Format a log line as the platform does, without its newline."""
    return f'{log_time:%Y-%m-%dT%H:%M:%S}.{log_time.microsecond // 1000:03d}Z {content}'


def render_log(messages: LogMessages, *, trailing_newline: bool = True) -> bytes:
    """Render log messages as the bytes of a platform log."""
    log = '\n'.join(format_log_line(log_time, content) for log_time, content in messages)
    if messages and trailing_newline:
        log += '\n'
    return log.encode()


def split_at(data: bytes, cuts: set[int]) -> list[bytes]:
    """Split `data` into chunks at the given byte positions."""
    bounds = [0, *sorted(cuts), len(data)]
    return [data[start:end] for start, end in pairwise(bounds)]


def expected_messages(messages: LogMessages) -> list[str]:
    """Return the messages a logger receives for the given log messages, in order."""
    return [format_log_line(log_time, content).strip() for log_time, content in messages]


def redirected_messages(to_logger: Mock) -> list[str]:
    """Return the messages redirected to a mocked logger, in order."""
    return [call.kwargs['msg'] for call in to_logger.log.call_args_list]


@st.composite
def reopened_streams(draw: st.DrawFn) -> tuple[LogMessages, StreamPlan]:
    """Draw a log and the streams that deliver it: some break off, and the last one ends with the whole log.

    Every stream replays the log from its start, or from a later line when the log was trimmed. Each broken stream gets
    further than the one before it. A trimmed replay keeps every redirected message at the last redirected time, since
    the platform trims only the oldest lines of a long log.
    """
    messages = draw(platform_logs(min_size=1))
    log = render_log(messages)
    line_starts = [0, *(index + 1 for index, byte in enumerate(log) if byte == ord('\n'))]
    streams = StreamPlan()
    progress = 0

    for _ in range(draw(st.integers(min_value=0, max_value=3))):
        if progress == len(log):
            break
        first_line = draw_replay_start(draw, messages, redirected=log[:progress].count(b'\n'))
        progress = draw(st.integers(min_value=progress + 1, max_value=len(log)))
        body = log[line_starts[first_line] : progress]
        streams.append((split_at(body, draw(st.sets(st.integers(0, len(body)), max_size=6))), True))

    first_line = draw_replay_start(draw, messages, redirected=log[:progress].count(b'\n'))
    body = log[line_starts[first_line] :]
    streams.append((split_at(body, draw(st.sets(st.integers(0, len(body)), max_size=6))), False))
    return messages, streams


def draw_replay_start(draw: st.DrawFn, messages: LogMessages, *, redirected: int) -> int:
    """Draw the first line of a replayed log, which keeps every redirected message at the last redirected time."""
    if not redirected:
        return 0
    last_redirected_at = messages[redirected - 1][0]
    first_at_last_time = next(index for index, (log_time, _) in enumerate(messages) if log_time == last_redirected_at)
    return draw(st.integers(min_value=0, max_value=first_at_last_time))


def mock_log_client(streams: StreamPlan, *, is_async: bool) -> Mock:
    """Mock a log client whose consecutive streams deliver the planned chunks and then end or break off."""

    def iter_bytes(chunks: list[bytes], *, breaks_off: bool) -> Iterator[bytes]:
        yield from chunks
        if breaks_off:
            raise ConnectionResetError('Log stream broke off.')

    async def aiter_bytes(chunks: list[bytes], *, breaks_off: bool) -> AsyncIterator[bytes]:
        for chunk in iter_bytes(chunks, breaks_off=breaks_off):
            yield chunk

    responses = list[nullcontext[Mock]]()
    for chunks, breaks_off in streams:
        response = Mock()
        if is_async:
            response.aiter_bytes.return_value = aiter_bytes(chunks, breaks_off=breaks_off)
        else:
            response.iter_bytes.return_value = iter_bytes(chunks, breaks_off=breaks_off)
        responses.append(nullcontext(response))

    log_client = Mock()
    log_client.stream.side_effect = responses
    log_client._http_client.is_retryable_transport_error.return_value = True
    log_client._http_client.is_timeout_error.return_value = False
    return log_client


@given(messages=platform_logs(), trailing_newline=st.booleans(), data=st.data())
def test_streamed_log_redirects_each_message_for_any_chunking(
    *, messages: LogMessages, trailing_newline: bool, data: st.DataObject
) -> None:
    """A log split at any bytes, also inside a character or a timestamp, redirects each message once and in order."""
    log = render_log(messages, trailing_newline=trailing_newline)
    to_logger = Mock(spec=logging.Logger)
    streamed_log = StreamedLogBase(to_logger)

    for chunk in split_at(log, data.draw(st.sets(st.integers(0, len(log))))):
        streamed_log._process_new_data(chunk)
    streamed_log._log_buffer_content(include_last_part=True)

    assert redirected_messages(to_logger) == expected_messages(messages)


@given(plan=reopened_streams())
def test_streamed_log_reopened_after_break_redirects_each_message_once(plan: tuple[LogMessages, StreamPlan]) -> None:
    """A log stream that breaks off and is reopened redirects each message once and in order."""
    messages, streams = plan
    log_client = mock_log_client(streams, is_async=False)
    to_logger = Mock(spec=logging.Logger)

    with patch.object(StreamedLog, '_reopen_pause_s', 0):
        StreamedLog(log_client, to_logger=to_logger)._stream_log()

    assert redirected_messages(to_logger) == expected_messages(messages)
    assert log_client.stream.call_count == len(streams)
    to_logger.warning.assert_not_called()
    to_logger.exception.assert_not_called()


@given(plan=reopened_streams())
async def test_async_streamed_log_reopened_after_break_redirects_each_message_once(
    plan: tuple[LogMessages, StreamPlan],
) -> None:
    """An async log stream that breaks off and is reopened redirects each message once and in order."""
    messages, streams = plan
    log_client = mock_log_client(streams, is_async=True)
    to_logger = Mock(spec=logging.Logger)

    with patch.object(StreamedLogAsync, '_reopen_pause_s', 0):
        await StreamedLogAsync(log_client, to_logger=to_logger)._stream_log()

    assert redirected_messages(to_logger) == expected_messages(messages)
    assert log_client.stream.call_count == len(streams)
    to_logger.warning.assert_not_called()
    to_logger.exception.assert_not_called()
