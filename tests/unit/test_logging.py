from __future__ import annotations

import asyncio
import itertools
import json
import logging
import math
import threading
import time
from contextlib import asynccontextmanager, nullcontext
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, Mock

import pytest
from werkzeug import Request, Response

from apify_client import ApifyClient, ApifyClientAsync
from apify_client._logging import LoggerOnce, RedirectLogFormatter
from apify_client._models import Run
from apify_client._resource_clients import RunClient, RunClientAsync
from apify_client._resource_clients import run as run_module
from apify_client._status_message_watcher import (
    StatusMessageWatcher,
    StatusMessageWatcherAsync,
    StatusMessageWatcherBase,
)
from apify_client._streamed_log import StreamedLog, StreamedLogAsync, StreamedLogBase

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, AsyncIterator, Callable, Iterator

    from _pytest.logging import LogCaptureFixture
    from pytest_httpserver import HTTPServer

    from apify_client._literals import ActorJobStatus
    from apify_client.http_clients import HttpClient, HttpClientAsync

pytestmark = pytest.mark.usefixtures('http_client_classes')

_MOCKED_RUN_ID = 'mocked_run_id'
_MOCKED_ACTOR_NAME = 'mocked_actor_name'
_MOCKED_ACTOR_ID = 'mocked_actor_id'
_MOCKED_TASK_ID = 'mocked_task_id'
_MOCKED_ACTOR_LOGS = (
    # Several logs merged into one chunk
    (
        b'2025-05-13T07:24:12.588Z ACTOR: Pulling Docker image of build.\n'
        b'2025-05-13T07:24:12.686Z ACTOR: Creating Docker container.\n'
        b'2025-05-13T07:24:12.745Z ACTOR: Starting Docker container.\n'
    ),
    b'2025-05-13T07:26:14.132Z [apify] DEBUG \xc3',  # Chunked log split in the middle of the multibyte character
    b'\xa1\n',  # part 2
    b'2025-05-13T07:24:14.132Z [apify] INFO multiline\n2025-05-13T07:24:14.132Z [apify] INFO log\n',
    b'2025-05-13T07:25:14.132Z [apify] WARNING some warning\n',
    b'2025-05-13T07:26:14.132Z [apify] DEBUG c\n',
    b'2025-05-13T0',  # Chunked log that got split in the marker
    (
        b'7:26:14.132Z [apify] DEBUG d\n'  # part 2
        b'2025-05-13T07:27:14.132Z [apify] DEB'  # Chunked log that got split outside of marker
    ),
    b'UG e\n',  # part 2
    # Already redirected message
    b'2025-05-13T07:28:14.132Z [apify.redirect-logger runId:4U1oAnKau6jpzjUuA] -> 2025-05-13T07:27:14.132Z ACTOR:...\n',
)
_EXISTING_LOGS_BEFORE_REDIRECT_ATTACH = 3
_REDIRECT_ATTACH_TIME = datetime.fromisoformat('2025-05-13T07:24:14.132+00:00')
"""Later than the first `_EXISTING_LOGS_BEFORE_REDIRECT_ATTACH` messages of `_MOCKED_ACTOR_LOGS`."""

# Large enough that a real sleep is clearly detectable against `_FAST_EXIT_THRESHOLD_S`.
_PATCHED_FINAL_SLEEP_S = 5
_FAST_EXIT_THRESHOLD_S = 1.0

_EXPECTED_MESSAGES_AND_LEVELS = (
    ('2025-05-13T07:24:12.588Z ACTOR: Pulling Docker image of build.', logging.INFO),
    ('2025-05-13T07:24:12.686Z ACTOR: Creating Docker container.', logging.INFO),
    ('2025-05-13T07:24:12.745Z ACTOR: Starting Docker container.', logging.INFO),
    ('2025-05-13T07:26:14.132Z [apify] DEBUG á', logging.DEBUG),
    ('2025-05-13T07:24:14.132Z [apify] INFO multiline', logging.INFO),
    ('2025-05-13T07:24:14.132Z [apify] INFO log', logging.INFO),
    ('2025-05-13T07:25:14.132Z [apify] WARNING some warning', logging.WARNING),
    ('2025-05-13T07:26:14.132Z [apify] DEBUG c', logging.DEBUG),
    ('2025-05-13T07:26:14.132Z [apify] DEBUG d', logging.DEBUG),
    ('2025-05-13T07:27:14.132Z [apify] DEBUG e', logging.DEBUG),
    (
        (
            '2025-05-13T07:28:14.132Z [apify.redirect-logger runId:4U1oAnKau6jpzjUuA] -> '
            '2025-05-13T07:27:14.132Z ACTOR:...'
        ),
        logging.INFO,
    ),
)

_EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES = (
    ('Status: RUNNING, Message: Initial message', logging.INFO),
    *_EXPECTED_MESSAGES_AND_LEVELS,
    ('Status: RUNNING, Message: Another message', logging.INFO),
    ('Status: SUCCEEDED, Message: Final message', logging.INFO),
)


class StatusResponseGenerator:
    """Generator for actor run status responses to simulate changing status over time."""

    def __init__(self) -> None:
        self.current_status_index = 0
        self.requests_for_current_status = 0
        self.min_requests_per_status = 5

        self.statuses: list[tuple[str, ActorJobStatus, bool]] = [
            ('Initial message', 'RUNNING', False),
            ('Another message', 'RUNNING', False),
            ('Final message', 'SUCCEEDED', True),
        ]

    def _create_minimal_run_data(self, message: str, status: ActorJobStatus, *, is_terminal: bool) -> dict:
        """Create minimal valid Run data for testing."""
        return {
            'id': _MOCKED_RUN_ID,
            'actId': _MOCKED_ACTOR_ID,
            'userId': 'test_user_id',
            'startedAt': '2019-11-30T07:34:24.202Z',
            'finishedAt': '2019-12-12T09:30:12.202Z',
            'status': status,
            'statusMessage': message,
            'isStatusMessageTerminal': is_terminal,
            'meta': {'origin': 'WEB'},
            'stats': {
                'restartCount': 0,
                'resurrectCount': 0,
                'computeUnits': 0.1,
            },
            'options': {
                'build': 'latest',
                'timeoutSecs': 300,
                'memoryMbytes': 1024,
                'diskMbytes': 2048,
            },
            'buildId': 'test_build_id',
            'generalAccess': 'RESTRICTED',
            'defaultKeyValueStoreId': 'test_kvs_id',
            'defaultDatasetId': 'test_dataset_id',
            'defaultRequestQueueId': 'test_rq_id',
            'buildNumber': '0.0.1',
            'containerUrl': 'https://test.runs.apify.net',
        }

    def get_response(self, _request: Request) -> Response:
        if self.current_status_index < len(self.statuses):
            message, status, is_terminal = self.statuses[self.current_status_index]
        else:
            message, status, is_terminal = self.statuses[-1]

        self.requests_for_current_status += 1

        if (
            self.requests_for_current_status >= self.min_requests_per_status
            and self.current_status_index < len(self.statuses) - 1
            and not is_terminal
        ):
            self.current_status_index += 1
            self.requests_for_current_status = 0

        status_data = {'data': self._create_minimal_run_data(message, status, is_terminal=is_terminal)}

        return Response(response=json.dumps(status_data), status=200, mimetype='application/json')


def _streaming_log_handler(_request: Request) -> Response:
    """Handler for streaming log requests."""

    def generate_logs() -> Iterator[bytes]:
        for chunk in _MOCKED_ACTOR_LOGS:
            yield chunk
            time.sleep(0.01)

    total_size = sum(len(chunk) for chunk in _MOCKED_ACTOR_LOGS)

    return Response(
        response=generate_logs(),
        status=200,
        mimetype='application/octet-stream',
        headers={'Content-Length': str(total_size)},
    )


@pytest.fixture
def mock_api(httpserver: HTTPServer) -> None:
    """Set up HTTP server with mocked API endpoints."""
    status_generator = StatusResponseGenerator()

    # Add actor run status endpoint
    httpserver.expect_request(f'/v2/actor-runs/{_MOCKED_RUN_ID}', method='GET').respond_with_handler(
        status_generator.get_response
    )

    # Add actor info endpoint
    httpserver.expect_request(f'/v2/actors/{_MOCKED_ACTOR_ID}', method='GET').respond_with_json(
        {
            'data': {
                'id': _MOCKED_ACTOR_ID,
                'userId': 'test_user_id',
                'name': _MOCKED_ACTOR_NAME,
                'username': 'test_user',
                'isPublic': False,
                'createdAt': '2019-07-08T11:27:57.401Z',
                'modifiedAt': '2019-07-08T14:01:05.546Z',
                'stats': {
                    'totalBuilds': 0,
                    'totalRuns': 0,
                    'totalUsers': 0,
                    'totalUsers7Days': 0,
                    'totalUsers30Days': 0,
                    'totalUsers90Days': 0,
                    'totalMetamorphs': 0,
                    'lastRunStartedAt': '2019-07-08T14:01:05.546Z',
                },
                'versions': [],
                'defaultRunOptions': {
                    'build': 'latest',
                    'timeoutSecs': 3600,
                    'memoryMbytes': 2048,
                },
                'deploymentKey': 'test_key',
            }
        }
    )

    # Add actor run creation endpoint
    httpserver.expect_request(f'/v2/actors/{_MOCKED_ACTOR_ID}/runs', method='POST').respond_with_json(
        {
            'data': status_generator._create_minimal_run_data('Initial message', 'RUNNING', is_terminal=False),
        }
    )

    # Add task run creation endpoint
    httpserver.expect_request(f'/v2/actor-tasks/{_MOCKED_TASK_ID}/runs', method='POST').respond_with_json(
        {
            'data': status_generator._create_minimal_run_data('Initial message', 'RUNNING', is_terminal=False),
        }
    )

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_streaming_log_handler)
    # A streamed log stopped before its first chunk falls back to reading the whole log.
    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='raw=true'
    ).respond_with_data(b''.join(_MOCKED_ACTOR_LOGS), content_type='application/octet-stream')


@pytest.fixture
def propagate_stream_logs() -> None:
    """Enable propagation of logs to the caplog fixture."""
    StreamedLogBase._force_propagate = True
    StatusMessageWatcherBase._force_propagate = True
    logging.getLogger(f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}').setLevel(logging.DEBUG)


@pytest.fixture
def reduce_final_timeout_for_status_message_redirector() -> None:
    """Reduce timeout used by the status message watcher.

    This timeout makes sense on the platform, but in tests it is better to reduce it to speed up the tests.
    """
    StatusMessageWatcherBase._final_sleep_time_s = 2


@pytest.mark.parametrize(
    ('since', 'expected_log_count'),
    [
        pytest.param(None, len(_EXPECTED_MESSAGES_AND_LEVELS), id='whole-log'),
        pytest.param(
            _REDIRECT_ATTACH_TIME,
            len(_EXPECTED_MESSAGES_AND_LEVELS) - _EXISTING_LOGS_BEFORE_REDIRECT_ATTACH,
            id='since-attach-time',
        ),
    ],
)
@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs')
async def test_redirected_logs_async(
    *,
    caplog: LogCaptureFixture,
    since: datetime | None,
    expected_log_count: int,
    httpserver: HTTPServer,
) -> None:
    """Test that redirected logs are formatted correctly."""

    api_url = httpserver.url_for('/').removesuffix('/')

    run_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)

    streamed_log = await run_client.get_streamed_log(since=since)

    # Set `propagate=True` during the tests, so that caplog can see the logs..
    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        async with streamed_log:
            # Do stuff while the log from the other Actor is being redirected to the logs.
            await asyncio.sleep(2)

    # Ensure logs are propagated
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS[-expected_log_count:]
    )


@pytest.mark.parametrize(
    ('since', 'expected_log_count'),
    [
        pytest.param(None, len(_EXPECTED_MESSAGES_AND_LEVELS), id='whole-log'),
        pytest.param(
            _REDIRECT_ATTACH_TIME,
            len(_EXPECTED_MESSAGES_AND_LEVELS) - _EXISTING_LOGS_BEFORE_REDIRECT_ATTACH,
            id='since-attach-time',
        ),
    ],
)
@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs')
def test_redirected_logs_sync(
    *,
    caplog: LogCaptureFixture,
    since: datetime | None,
    expected_log_count: int,
    httpserver: HTTPServer,
) -> None:
    """Test that redirected logs are formatted correctly."""

    api_url = httpserver.url_for('/').removesuffix('/')

    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)

    streamed_log = run_client.get_streamed_log(since=since)

    # Set `propagate=True` during the tests, so that caplog can see the logs..
    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'

    with caplog.at_level(logging.DEBUG, logger=logger_name), streamed_log:
        # Do stuff while the log from the other Actor is being redirected to the logs.
        time.sleep(2)

    # Ensure logs are propagated
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS[-expected_log_count:]
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
async def test_actor_call_redirect_logs_to_default_logger_async(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test that logs are redirected correctly to the default logger.

    Caplog contains logs before formatting, so formatting is not included in the test expectations."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'
    logger = logging.getLogger(logger_name)
    actor_client = ApifyClientAsync(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        await actor_client.call()

    # Ensure expected handler and formatter
    assert isinstance(logger.handlers[0].formatter, RedirectLogFormatter)
    assert isinstance(logger.handlers[0], logging.StreamHandler)

    # Ensure logs are propagated
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
def test_actor_call_redirect_logs_to_default_logger_sync(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test that logs are redirected correctly to the default logger.

    Caplog contains logs before formatting, so formatting is not included in the test expectations."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'
    logger = logging.getLogger(logger_name)
    actor_client = ApifyClient(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        actor_client.call()

    # Ensure expected handler and formatter
    assert isinstance(logger.handlers[0].formatter, RedirectLogFormatter)
    assert isinstance(logger.handlers[0], logging.StreamHandler)

    # Ensure logs are propagated
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
def test_actor_call_sync_does_not_reconfigure_logger_used_by_running_watcher(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No status message is lost when `call` builds the streamed log while the status watcher already runs."""
    # The events pin the damaging interleaving instead of relying on thread scheduling: the watcher holds its first
    # message until the logger has been rebuilt, and a rebuild that finds the watcher already running returns only
    # after that message has been logged - i.e. before `StreamedLog.__init__` re-enables propagation.
    watcher_started = threading.Event()
    logger_rebuilt = threading.Event()
    watcher_logged = threading.Event()

    original_start = StatusMessageWatcher.start

    def recording_start(self: StatusMessageWatcher) -> threading.Thread:
        thread = original_start(self)
        watcher_started.set()
        return thread

    original_create_redirect_logger = run_module.create_redirect_logger
    create_calls = itertools.count(1)

    def instrumented_create_redirect_logger(name: str) -> logging.Logger:
        to_logger = original_create_redirect_logger(name)
        if next(create_calls) >= 2:
            logger_rebuilt.set()
            if watcher_started.is_set():
                assert watcher_logged.wait(timeout=5)
        return to_logger

    original_log_run_data = StatusMessageWatcherBase._log_run_data

    def gated_log_run_data(self: StatusMessageWatcherBase, run_data: Run | None) -> bool:
        logger_rebuilt.wait(timeout=5)
        more_data_expected = original_log_run_data(self, run_data)
        watcher_logged.set()
        return more_data_expected

    monkeypatch.setattr(StatusMessageWatcher, 'start', recording_start)
    monkeypatch.setattr(run_module, 'create_redirect_logger', instrumented_create_redirect_logger)
    monkeypatch.setattr(StatusMessageWatcherBase, '_log_run_data', gated_log_run_data)

    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'
    actor_client = ApifyClient(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        actor_client.call()

    assert ('Status: RUNNING, Message: Initial message', logging.INFO) in {
        (record.message, record.levelno) for record in caplog.records
    }


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs')
async def test_actor_call_no_redirect_logs_async(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'
    actor_client = ApifyClientAsync(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        await actor_client.call(logger=None)

    assert len(caplog.records) == 0


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs')
def test_actor_call_no_redirect_logs_sync(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'
    actor_client = ApifyClient(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        actor_client.call(logger=None)

    assert len(caplog.records) == 0


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
async def test_actor_call_redirect_logs_to_custom_logger_async(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test that logs are redirected correctly to the custom logger."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = 'custom_logger'
    logger = logging.getLogger(logger_name)
    actor_client = ApifyClientAsync(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        await actor_client.call(logger=logger)

    # Ensure logs are propagated
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
def test_actor_call_redirect_logs_to_custom_logger_sync(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test that logs are redirected correctly to the custom logger."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = 'custom_logger'
    logger = logging.getLogger(logger_name)
    actor_client = ApifyClient(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        actor_client.call(logger=logger)

    # Ensure logs are propagated
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
async def test_task_call_redirect_logs_to_custom_logger_async(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test that task call logs are redirected correctly to the custom logger."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = 'custom_logger'
    logger = logging.getLogger(logger_name)
    task_client = ApifyClientAsync(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        await task_client.call(logger=logger)

    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
def test_task_call_redirect_logs_to_custom_logger_sync(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test that task call logs are redirected correctly to the custom logger."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = 'custom_logger'
    logger = logging.getLogger(logger_name)
    task_client = ApifyClient(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        task_client.call(logger=logger)

    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
async def test_task_call_redirect_logs_to_default_logger_async(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Task call logs go to the default redirect logger, named after the Actor of the task run."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'
    logger = logging.getLogger(logger_name)
    task_client = ApifyClientAsync(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        await task_client.call()

    assert isinstance(logger.handlers[0].formatter, RedirectLogFormatter)
    assert isinstance(logger.handlers[0], logging.StreamHandler)
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
def test_task_call_redirect_logs_to_default_logger_sync(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Task call logs go to the default redirect logger, named after the Actor of the task run."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'
    logger = logging.getLogger(logger_name)
    task_client = ApifyClient(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        task_client.call()

    assert isinstance(logger.handlers[0].formatter, RedirectLogFormatter)
    assert isinstance(logger.handlers[0], logging.StreamHandler)
    assert {(record.message, record.levelno) for record in caplog.records} == set(
        _EXPECTED_MESSAGES_AND_LEVELS_WITH_STATUS_MESSAGES
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs')
async def test_task_call_no_redirect_logs_async(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Task call with `logger=None` redirects nothing."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'
    task_client = ApifyClientAsync(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        await task_client.call(logger=None)

    assert len(caplog.records) == 0


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs')
def test_task_call_no_redirect_logs_sync(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Task call with `logger=None` redirects nothing."""
    api_url = httpserver.url_for('/').removesuffix('/')

    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'
    task_client = ApifyClient(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        task_client.call(logger=None)

    assert len(caplog.records) == 0


@pytest.mark.parametrize(
    'failing_helper',
    [
        pytest.param('get_status_message_watcher', id='status-message-watcher'),
        pytest.param('get_streamed_log', id='streamed-log'),
    ],
)
@pytest.mark.usefixtures('mock_api')
async def test_task_call_returns_run_when_log_redirection_setup_fails_async(
    *,
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
    failing_helper: str,
) -> None:
    """A failure to set up log redirection is logged as a warning, and the call still waits for and returns the run."""
    monkeypatch.setattr(RunClientAsync, failing_helper, AsyncMock(side_effect=RuntimeError('Simulated setup failure')))
    api_url = httpserver.url_for('/').removesuffix('/')
    task_client = ApifyClientAsync(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.WARNING, logger='apify_client'):
        run = await task_client.call()

    assert isinstance(run, Run)
    assert run.id == _MOCKED_RUN_ID
    assert any(
        record.levelno == logging.WARNING and 'without log redirection' in record.message for record in caplog.records
    )


@pytest.mark.parametrize(
    'failing_helper',
    [
        pytest.param('get_status_message_watcher', id='status-message-watcher'),
        pytest.param('get_streamed_log', id='streamed-log'),
    ],
)
@pytest.mark.usefixtures('mock_api')
def test_task_call_returns_run_when_log_redirection_setup_fails_sync(
    *,
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
    failing_helper: str,
) -> None:
    """A failure to set up log redirection is logged as a warning, and the call still waits for and returns the run."""
    monkeypatch.setattr(RunClient, failing_helper, Mock(side_effect=RuntimeError('Simulated setup failure')))
    api_url = httpserver.url_for('/').removesuffix('/')
    task_client = ApifyClient(token='mocked_token', api_url=api_url).task(task_id=_MOCKED_TASK_ID)

    with caplog.at_level(logging.WARNING, logger='apify_client'):
        run = task_client.call()

    assert isinstance(run, Run)
    assert run.id == _MOCKED_RUN_ID
    assert any(
        record.levelno == logging.WARNING and 'without log redirection' in record.message for record in caplog.records
    )


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
async def test_redirect_status_message_async(
    *,
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test redirected status and status messages."""
    api_url = httpserver.url_for('/').removesuffix('/')

    run_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)

    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'

    status_message_redirector = await run_client.get_status_message_watcher(check_period=timedelta(seconds=0))
    with caplog.at_level(logging.DEBUG, logger=logger_name):
        async with status_message_redirector:
            # Do stuff while the status from the other Actor is being redirected to the logs.
            await asyncio.sleep(1)

    assert caplog.records[0].message == 'Status: RUNNING, Message: Initial message'
    assert caplog.records[1].message == 'Status: RUNNING, Message: Another message'
    assert caplog.records[2].message == 'Status: SUCCEEDED, Message: Final message'


@pytest.mark.usefixtures('mock_api', 'propagate_stream_logs', 'reduce_final_timeout_for_status_message_redirector')
def test_redirect_status_message_sync(
    *,
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Test redirected status and status messages."""

    api_url = httpserver.url_for('/').removesuffix('/')

    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)

    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'

    status_message_redirector = run_client.get_status_message_watcher(check_period=timedelta(seconds=0))
    with caplog.at_level(logging.DEBUG, logger=logger_name), status_message_redirector:
        # Do stuff while the status from the other Actor is being redirected to the logs.
        time.sleep(1)

    assert caplog.records[0].message == 'Status: RUNNING, Message: Initial message'
    assert caplog.records[1].message == 'Status: RUNNING, Message: Another message'
    assert caplog.records[2].message == 'Status: SUCCEEDED, Message: Final message'


LAST_RUN_PARENTS = (
    pytest.param('actor', 'actors', id='actor-last-run'),
    pytest.param('task', 'actor-tasks', id='task-last-run'),
)

LOGGING_HELPERS = (
    pytest.param('get_streamed_log', id='streamed-log'),
    pytest.param('get_status_message_watcher', id='status-message-watcher'),
)


def mock_last_run(httpserver: HTTPServer, parent_path: str) -> None:
    """Serve the mocked run at `runs/last` of the parent with ID `parent_id`."""
    run_data = StatusResponseGenerator()._create_minimal_run_data('Initial message', 'RUNNING', is_terminal=False)
    httpserver.expect_request(f'/v2/{parent_path}/parent_id/runs/last', method='GET').respond_with_json(
        {'data': run_data}
    )


@pytest.mark.parametrize(('parent_method', 'parent_path'), LAST_RUN_PARENTS)
@pytest.mark.parametrize('helper_method', LOGGING_HELPERS)
@pytest.mark.usefixtures('mock_api')
def test_last_run_logger_name_includes_actor_name_sync(
    *,
    httpserver: HTTPServer,
    parent_method: str,
    parent_path: str,
    helper_method: str,
) -> None:
    """A `last_run()` client fetches the Actor from the API root and puts its name in the logger name."""
    mock_last_run(httpserver, parent_path)
    api_url = httpserver.url_for('/').removesuffix('/')
    client = ApifyClient(token='mocked_token', api_url=api_url)
    run_client = getattr(client, parent_method)('parent_id').last_run()

    redirector = getattr(run_client, helper_method)()

    assert redirector._to_logger.name == f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'


@pytest.mark.parametrize(('parent_method', 'parent_path'), LAST_RUN_PARENTS)
@pytest.mark.parametrize('helper_method', LOGGING_HELPERS)
@pytest.mark.usefixtures('mock_api')
async def test_last_run_logger_name_includes_actor_name_async(
    *,
    httpserver: HTTPServer,
    parent_method: str,
    parent_path: str,
    helper_method: str,
) -> None:
    """A `last_run()` client fetches the Actor from the API root and puts its name in the logger name."""
    mock_last_run(httpserver, parent_path)
    api_url = httpserver.url_for('/').removesuffix('/')
    client = ApifyClientAsync(token='mocked_token', api_url=api_url)
    run_client = getattr(client, parent_method)('parent_id').last_run()

    redirector = await getattr(run_client, helper_method)()

    assert redirector._to_logger.name == f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'


async def test_streamed_log_async_restart_after_normal_completion(httpserver: HTTPServer) -> None:
    """Test that StreamedLogAsync cannot be restarted after task completes normally."""
    # Set up a quick-completing stream endpoint
    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_data(b'Quick log\n', content_type='application/octet-stream')

    # Set up actor info endpoint (needed for get_streamed_log)
    httpserver.expect_request(f'/v2/actor-runs/{_MOCKED_RUN_ID}', method='GET').respond_with_json(
        {
            'data': {
                'id': _MOCKED_RUN_ID,
                'actId': _MOCKED_ACTOR_ID,
                'userId': 'test_user_id',
                'startedAt': '2019-11-30T07:34:24.202Z',
                'finishedAt': '2019-12-12T09:30:12.202Z',
                'status': 'SUCCEEDED',
                'statusMessage': 'Done',
                'isStatusMessageTerminal': True,
                'meta': {'origin': 'WEB'},
                'stats': {'restartCount': 0, 'resurrectCount': 0, 'computeUnits': 0.1},
                'options': {'build': 'latest', 'timeoutSecs': 300, 'memoryMbytes': 1024, 'diskMbytes': 2048},
                'buildId': 'test_build_id',
                'generalAccess': 'RESTRICTED',
                'defaultKeyValueStoreId': 'test_kvs_id',
                'defaultDatasetId': 'test_dataset_id',
                'defaultRequestQueueId': 'test_rq_id',
                'buildNumber': '0.0.1',
                'containerUrl': 'https://test.runs.apify.net',
            }
        }
    )

    # Set up actor info endpoint
    httpserver.expect_request(f'/v2/actors/{_MOCKED_ACTOR_ID}', method='GET').respond_with_json(
        {
            'data': {
                'id': _MOCKED_ACTOR_ID,
                'userId': 'test_user_id',
                'name': _MOCKED_ACTOR_NAME,
                'username': 'test_user',
                'isPublic': False,
                'createdAt': '2019-07-08T11:27:57.401Z',
                'modifiedAt': '2019-07-08T14:01:05.546Z',
                'stats': {
                    'totalBuilds': 0,
                    'totalRuns': 0,
                    'totalUsers': 0,
                    'totalUsers7Days': 0,
                    'totalUsers30Days': 0,
                    'totalUsers90Days': 0,
                    'totalMetamorphs': 0,
                    'lastRunStartedAt': '2019-07-08T14:01:05.546Z',
                },
                'versions': [],
                'defaultRunOptions': {'build': 'latest', 'timeoutSecs': 3600, 'memoryMbytes': 2048},
                'deploymentKey': 'test_key',
            }
        }
    )

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)

    streamed_log = await run_client.get_streamed_log()

    # Start the streaming task
    task = streamed_log.start()

    # Wait for the task to complete normally (stream ends)
    await task

    # Verify the task completed (not cancelled)
    assert task.done()
    assert not task.cancelled()

    # After normal completion, restart should work (task reference allows restart when done)
    # Set up endpoint again for the restart
    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=1&raw=1'
    ).respond_with_data(b'Restarted log\n', content_type='application/octet-stream')

    task2 = streamed_log.start()
    assert task2 is not None
    assert task2 is not task  # New task created
    await task2  # Let it complete
    assert task2.done()


async def test_status_message_watcher_async_restart_after_normal_completion(httpserver: HTTPServer) -> None:
    """Test that StatusMessageWatcherAsync can be restarted after task completes normally.

    This test documents the current behavior: after the logging task completes normally
    (when terminal status is reached), attempting to restart raises RuntimeError.
    """
    # Set up run endpoint that returns terminal status immediately
    httpserver.expect_request(f'/v2/actor-runs/{_MOCKED_RUN_ID}', method='GET').respond_with_json(
        {
            'data': {
                'id': _MOCKED_RUN_ID,
                'actId': _MOCKED_ACTOR_ID,
                'userId': 'test_user_id',
                'startedAt': '2019-11-30T07:34:24.202Z',
                'finishedAt': '2019-12-12T09:30:12.202Z',
                'status': 'SUCCEEDED',
                'statusMessage': 'Done',
                'isStatusMessageTerminal': True,
                'meta': {'origin': 'WEB'},
                'stats': {'restartCount': 0, 'resurrectCount': 0, 'computeUnits': 0.1},
                'options': {'build': 'latest', 'timeoutSecs': 300, 'memoryMbytes': 1024, 'diskMbytes': 2048},
                'buildId': 'test_build_id',
                'generalAccess': 'RESTRICTED',
                'defaultKeyValueStoreId': 'test_kvs_id',
                'defaultDatasetId': 'test_dataset_id',
                'defaultRequestQueueId': 'test_rq_id',
                'buildNumber': '0.0.1',
                'containerUrl': 'https://test.runs.apify.net',
            }
        }
    )

    # Set up actor info endpoint (needed for get_status_message_watcher)
    httpserver.expect_request(f'/v2/actors/{_MOCKED_ACTOR_ID}', method='GET').respond_with_json(
        {
            'data': {
                'id': _MOCKED_ACTOR_ID,
                'userId': 'test_user_id',
                'name': _MOCKED_ACTOR_NAME,
                'username': 'test_user',
                'isPublic': False,
                'createdAt': '2019-07-08T11:27:57.401Z',
                'modifiedAt': '2019-07-08T14:01:05.546Z',
                'stats': {
                    'totalBuilds': 0,
                    'totalRuns': 0,
                    'totalUsers': 0,
                    'totalUsers7Days': 0,
                    'totalUsers30Days': 0,
                    'totalUsers90Days': 0,
                    'totalMetamorphs': 0,
                    'lastRunStartedAt': '2019-07-08T14:01:05.546Z',
                },
                'versions': [],
                'defaultRunOptions': {'build': 'latest', 'timeoutSecs': 3600, 'memoryMbytes': 2048},
                'deploymentKey': 'test_key',
            }
        }
    )

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)

    status_watcher = await run_client.get_status_message_watcher(check_period=timedelta(seconds=0))

    # Start the logging task
    task = status_watcher.start()

    # Wait for the task to complete normally (terminal status reached)
    await task

    # Verify the task completed (not cancelled)
    assert task.done()
    assert not task.cancelled()

    # After normal completion, restart should work (task reference allows restart when done)
    task2 = status_watcher.start()
    assert task2 is not None
    assert task2 is not task  # New task created
    await task2  # Let it complete (will hit terminal status again)
    assert task2.done()


@pytest.mark.usefixtures('mock_api')
def test_sync_watcher_manual_stop_skips_final_sleep(
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Manual `stop()` on the sync watcher must not pay the final sleep — only `__exit__` should."""
    monkeypatch.setattr(StatusMessageWatcherBase, '_final_sleep_time_s', _PATCHED_FINAL_SLEEP_S)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    watcher = run_client.get_status_message_watcher(check_period=timedelta(seconds=0))

    watcher.start()
    start = time.monotonic()
    watcher.stop()
    elapsed = time.monotonic() - start

    assert elapsed < _FAST_EXIT_THRESHOLD_S, f'stop() should not sleep, took {elapsed:.2f}s'


@pytest.mark.usefixtures('mock_api')
def test_sync_watcher_exit_skips_final_sleep_on_exception(
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exceptional `with`-exit must not pay the final sleep so exceptions propagate immediately."""
    monkeypatch.setattr(StatusMessageWatcherBase, '_final_sleep_time_s', _PATCHED_FINAL_SLEEP_S)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    watcher = run_client.get_status_message_watcher(check_period=timedelta(seconds=0))

    start = time.monotonic()
    with pytest.raises(RuntimeError, match='boom'), watcher:
        raise RuntimeError('boom')
    elapsed = time.monotonic() - start

    assert elapsed < _FAST_EXIT_THRESHOLD_S, f'__exit__ should skip final sleep on exception, took {elapsed:.2f}s'


@pytest.mark.usefixtures('mock_api')
async def test_async_watcher_aexit_skips_final_sleep_on_exception(
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exceptional `async with`-exit must not pay the final sleep so exceptions propagate immediately."""
    monkeypatch.setattr(StatusMessageWatcherBase, '_final_sleep_time_s', _PATCHED_FINAL_SLEEP_S)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    watcher = await run_client.get_status_message_watcher(check_period=timedelta(seconds=0))

    start = time.monotonic()
    with pytest.raises(RuntimeError, match='boom'):
        async with watcher:
            raise RuntimeError('boom')
    elapsed = time.monotonic() - start

    assert elapsed < _FAST_EXIT_THRESHOLD_S, f'__aexit__ should skip final sleep on exception, took {elapsed:.2f}s'


def _gated_async_watcher() -> tuple[StatusMessageWatcherAsync, asyncio.Event]:
    """Return an async watcher whose poll blocks, plus an event set once the poll is entered."""
    entered = asyncio.Event()
    release = asyncio.Event()

    async def _get() -> None:
        entered.set()
        await release.wait()

    run_client = Mock()
    run_client.get = _get
    watcher = StatusMessageWatcherAsync(
        run_client=run_client,
        to_logger=logging.getLogger('apify_client.tests.async_watcher_cancellation'),
        check_period=timedelta(seconds=0),
    )
    return watcher, entered


async def test_async_watcher_stop_propagates_enclosing_timeout() -> None:
    """`stop` propagates an enclosing `asyncio.timeout` as `TimeoutError`."""
    watcher, entered = _gated_async_watcher()
    watcher.start()
    await entered.wait()

    with pytest.raises(TimeoutError):
        async with asyncio.timeout(0):
            await watcher.stop()

    assert watcher._logging_task is None


async def test_async_watcher_stop_propagates_caller_cancellation() -> None:
    """Cancelling the task awaiting `stop` leaves that task cancelled."""
    watcher, entered = _gated_async_watcher()
    watcher.start()
    await entered.wait()

    stopping_task = asyncio.create_task(watcher.stop())
    asyncio.get_running_loop().call_soon(stopping_task.cancel)
    with pytest.raises(asyncio.CancelledError):
        await stopping_task

    assert stopping_task.cancelled()
    assert watcher._logging_task is None


_TAIL_FIRST_MESSAGE = '2025-05-13T07:24:12.588Z tail_test first complete line'
_TAIL_SECOND_MESSAGE = '2025-05-13T07:24:13.132Z tail_test trailing partial line'


def _register_run_and_actor_endpoints(httpserver: HTTPServer) -> None:
    """Register the minimal run and actor endpoints required by `get_streamed_log`."""
    httpserver.expect_request(f'/v2/actor-runs/{_MOCKED_RUN_ID}', method='GET').respond_with_json(
        {
            'data': {
                'id': _MOCKED_RUN_ID,
                'actId': _MOCKED_ACTOR_ID,
                'userId': 'test_user_id',
                'startedAt': '2019-11-30T07:34:24.202Z',
                'finishedAt': '2019-12-12T09:30:12.202Z',
                'status': 'RUNNING',
                'statusMessage': 'Running',
                'isStatusMessageTerminal': False,
                'meta': {'origin': 'WEB'},
                'stats': {'restartCount': 0, 'resurrectCount': 0, 'computeUnits': 0.1},
                'options': {'build': 'latest', 'timeoutSecs': 300, 'memoryMbytes': 1024, 'diskMbytes': 2048},
                'buildId': 'test_build_id',
                'generalAccess': 'RESTRICTED',
                'defaultKeyValueStoreId': 'test_kvs_id',
                'defaultDatasetId': 'test_dataset_id',
                'defaultRequestQueueId': 'test_rq_id',
                'buildNumber': '0.0.1',
                'containerUrl': 'https://test.runs.apify.net',
            }
        }
    )
    httpserver.expect_request(f'/v2/actors/{_MOCKED_ACTOR_ID}', method='GET').respond_with_json(
        {
            'data': {
                'id': _MOCKED_ACTOR_ID,
                'userId': 'test_user_id',
                'name': _MOCKED_ACTOR_NAME,
                'username': 'test_user',
                'isPublic': False,
                'createdAt': '2019-07-08T11:27:57.401Z',
                'modifiedAt': '2019-07-08T14:01:05.546Z',
                'stats': {
                    'totalBuilds': 0,
                    'totalRuns': 0,
                    'totalUsers': 0,
                    'totalUsers7Days': 0,
                    'totalUsers30Days': 0,
                    'totalUsers90Days': 0,
                    'totalMetamorphs': 0,
                    'lastRunStartedAt': '2019-07-08T14:01:05.546Z',
                },
                'versions': [],
                'defaultRunOptions': {'build': 'latest', 'timeoutSecs': 3600, 'memoryMbytes': 2048},
                'deploymentKey': 'test_key',
            }
        }
    )


def _wait_for_blocking_read(streamed_log: StreamedLogBase, *, timeout: float = 5) -> None:
    """Wait until a chunk has been received, which proves the reader reached the blocking read.

    A fixed sleep could end before the reader gets there. Async callers reach this through `asyncio.to_thread`, so
    the streaming task keeps the event loop while the wait runs.
    """
    deadline = time.monotonic() + timeout
    while not streamed_log._received_data and time.monotonic() < deadline:
        time.sleep(0.01)
    assert streamed_log._received_data, 'the log stream never reached its blocking read'


@pytest.mark.usefixtures('propagate_stream_logs')
async def test_streamed_log_async_stop_flushes_buffered_tail(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """Verify the buffered tail is flushed to the logger when the async task is cancelled by `stop`."""
    stop_emitting = threading.Event()

    def _tail_handler(_request: Request) -> Response:
        def generate_logs() -> Iterator[bytes]:
            yield f'{_TAIL_FIRST_MESSAGE}\n'.encode()
            # Second marker has no trailing newline/next-marker, so it stays in the buffer.
            yield _TAIL_SECOND_MESSAGE.encode()
            # Block until the test tears the server down (or stop releases us).
            stop_emitting.wait(timeout=30)

        return Response(response=generate_logs(), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_tail_handler)
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    streamed_log = await run_client.get_streamed_log()

    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'

    try:
        with caplog.at_level(logging.DEBUG, logger=logger_name):
            async with streamed_log:
                # Wait long enough for both chunks to arrive and be processed.
                await asyncio.sleep(1)
            # Context exit calls stop(), which cancels the task mid-stream.
    finally:
        stop_emitting.set()

    messages = [record.message for record in caplog.records]
    assert any(_TAIL_FIRST_MESSAGE in m for m in messages), f'First message missing. Got: {messages}'
    assert any(_TAIL_SECOND_MESSAGE in m for m in messages), f'Buffered tail dropped on async stop(). Got: {messages}'


def test_streamed_log_sync_stop_unblocks_on_finite_stream_timeout(
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A finite `_stream_timeout` bounds how long `stop()` waits on a silent stream, since the blocking read cannot
    otherwise be interrupted (the production default is `no_timeout`, so the test configures a short finite one)."""
    monkeypatch.setattr(StreamedLog, '_stream_timeout', timedelta(seconds=1))
    # Well above the stream timeout, so `stop`'s own join bound cannot end the wait first and mask a regression.
    monkeypatch.setattr(StreamedLog, '_stop_timeout_s', 30)

    release_server = threading.Event()

    def _silent_handler(_request: Request) -> Response:
        def generate_logs() -> Iterator[bytes]:
            # One complete line, then silence, like a running Actor that stops logging.
            yield b'2025-05-13T07:24:12.588Z ACTOR: going quiet\n'
            release_server.wait(timeout=30)

        return Response(response=generate_logs(), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_silent_handler)
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    streamed_log = run_client.get_streamed_log()

    streamed_log.start()
    try:
        _wait_for_blocking_read(streamed_log)

        # Call stop() from a helper thread so the test cannot hang indefinitely if the fix regresses.
        stop_thread = threading.Thread(target=streamed_log.stop)
        stop_thread.start()
        stop_thread.join(timeout=5)
        assert not stop_thread.is_alive(), 'stop() did not unblock within the finite stream timeout'
    finally:
        release_server.set()


def _register_timing_out_log_stream(httpserver: HTTPServer, release_server: threading.Event) -> None:
    """Serve a log stream that stalls past the client-side stream timeout."""

    def handler(_request: Request) -> Response:
        def generate_logs() -> Iterator[bytes]:
            # Emit one complete line, then keep the connection open (as a running Actor would) past the
            # client-side stream timeout without sending anything more.
            yield b'2025-05-13T07:24:12.588Z ACTOR: still running\n'
            release_server.wait(timeout=30)

        return Response(response=generate_logs(), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(handler)


def _redirected_log_lines(caplog: LogCaptureFixture) -> list[str]:
    """Return the redirected log lines `caplog` captured, without their timestamps."""
    return [record.message.split(' ', 1)[1] for record in caplog.records if record.message.startswith('2025-')]


@pytest.mark.usefixtures('propagate_stream_logs')
def test_streamed_log_sync_does_not_leak_exception_on_stream_timeout(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    http_client_class: type[HttpClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A stream timeout neither leaks nor logs an error, and ends the redirection without reopening the stream."""
    monkeypatch.setattr(StreamedLog, '_stream_timeout', timedelta(seconds=1))

    release_server = threading.Event()
    _register_timing_out_log_stream(httpserver, release_server)
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    http_client = http_client_class()
    run_client = ApifyClient.with_custom_http_client(
        token='mocked_token', api_url=api_url, http_client=http_client
    ).run(run_id=_MOCKED_RUN_ID)
    streamed_log = run_client.get_streamed_log()
    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'

    thread_exceptions: list[threading.ExceptHookArgs] = []
    monkeypatch.setattr(threading, 'excepthook', thread_exceptions.append)

    try:
        with caplog.at_level(logging.DEBUG, logger=logger_name):
            thread = streamed_log.start()
            # Wait past the 1s stream timeout so the streaming request fails inside the thread.
            thread.join(timeout=5)
            assert not thread.is_alive(), 'streaming thread did not end after the stream timed out'
    finally:
        release_server.set()
        streamed_log.stop()
        http_client.close()

    leaked = [args.exc_type.__name__ for args in thread_exceptions]
    assert not leaked, f'streaming thread leaked an uncaught exception: {leaked}'
    # The timeout is expected, so it must be swallowed quietly, not funnelled through the generic error handler.
    error_records = [r for r in caplog.records if r.levelno >= logging.ERROR and 'Log redirection stopped' in r.message]
    assert not error_records, f'sync thread logged an error on stream timeout: {[r.message for r in error_records]}'
    # The line received before the timeout is redirected once, so the timed-out stream was not reopened.
    assert _redirected_log_lines(caplog) == ['ACTOR: still running']


@pytest.mark.usefixtures('propagate_stream_logs')
def test_streamed_log_sync_requests_stream_with_no_timeout(
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The log stream is requested with `no_timeout`, so a long run is not truncated mid-stream (#1040)."""
    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_data(b'2025-05-13T07:24:12.588Z ACTOR: done\n', content_type='application/octet-stream')
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)

    # Capture the timeout the log stream is requested with. impit applies it to the whole request (body included),
    # so anything but `no_timeout` would cut a long run off mid-stream, which is the root cause of #1040.
    log_stream_timeouts: list[object] = []
    original_call = run_client._http_client.call

    def _recording_call(**kwargs: object) -> object:
        if str(kwargs.get('url', '')).endswith('/log'):
            log_stream_timeouts.append(kwargs.get('timeout'))
        return original_call(**kwargs)

    monkeypatch.setattr(run_client._http_client, 'call', _recording_call)

    streamed_log = run_client.get_streamed_log()
    thread = streamed_log.start()
    thread.join(timeout=5)
    streamed_log.stop()

    assert log_stream_timeouts == ['no_timeout'], (
        f'log stream requested with timeout={log_stream_timeouts}, expected no_timeout so long runs are not truncated'
    )


@pytest.mark.usefixtures('propagate_stream_logs')
async def test_streamed_log_async_does_not_error_on_stream_timeout(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    http_client_async_class: type[HttpClientAsync],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A stream timeout neither raises nor logs an error, and ends the redirection without reopening the stream."""
    monkeypatch.setattr(StreamedLogAsync, '_stream_timeout', timedelta(seconds=1))

    release_server = threading.Event()
    _register_timing_out_log_stream(httpserver, release_server)
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    http_client = http_client_async_class()
    run_client = ApifyClientAsync.with_custom_http_client(
        token='mocked_token', api_url=api_url, http_client=http_client
    ).run(run_id=_MOCKED_RUN_ID)
    streamed_log = await run_client.get_streamed_log()
    logger_name = f'apify.{_MOCKED_ACTOR_NAME}-{_MOCKED_RUN_ID}'

    try:
        with caplog.at_level(logging.DEBUG, logger=logger_name):
            task = streamed_log.start()
            # The 1s stream timeout fails the request inside the task; it must end on its own without our help.
            done, _pending = await asyncio.wait({task}, timeout=5)
            assert task in done, 'async streaming task did not end after the stream timed out'
    finally:
        release_server.set()
        await streamed_log.stop()
        await http_client.aclose()

    assert not task.cancelled()
    assert task.exception() is None, f'async streaming task raised on stream timeout: {task.exception()!r}'
    error_records = [r for r in caplog.records if r.levelno >= logging.ERROR and 'Log redirection stopped' in r.message]
    assert not error_records, f'async task logged an error on stream timeout: {[r.message for r in error_records]}'
    # The line received before the timeout is redirected once, so the timed-out stream was not reopened.
    assert _redirected_log_lines(caplog) == ['ACTOR: still running']


_POLL_FAILURE_FINAL_SLEEP_S = 2
"""Long enough for the watcher to complete the poll that the endpoint rejects."""

_POLL_FAILURE_SETUP_STATUS_REQUESTS = 2
"""How many plain status requests `call` makes before it starts the watcher: one per redirector it builds."""


@pytest.fixture
def mock_api_failing_status_poll(httpserver: HTTPServer) -> None:
    """Set up the endpoints `call` needs, with the status poll rejected once the watcher is its only caller."""
    status_generator = StatusResponseGenerator()
    running_run = status_generator._create_minimal_run_data('Initial message', 'RUNNING', is_terminal=False)
    finished_run = status_generator._create_minimal_run_data('Final message', 'SUCCEEDED', is_terminal=True)
    # `call` completes both of the plain status requests that build its redirectors before it starts either of them,
    # and `wait_for_finish` only ever sends `waitForFinish`, so every later plain status request is a watcher poll.
    plain_status_requests = 0
    request_lock = threading.Lock()

    def _status_handler(request: Request) -> Response:
        nonlocal plain_status_requests

        if 'waitForFinish' in request.args:
            # `wait_for_finish` keeps succeeding, so the run reads as a success.
            return Response(response=json.dumps({'data': finished_run}), status=200, mimetype='application/json')

        with request_lock:
            plain_status_requests += 1
            is_watcher_poll = plain_status_requests > _POLL_FAILURE_SETUP_STATUS_REQUESTS

        if is_watcher_poll:
            return Response(
                response=json.dumps({'error': {'type': 'insufficient-permissions', 'message': 'Poll rejected'}}),
                status=403,
                mimetype='application/json',
            )
        return Response(response=json.dumps({'data': running_run}), status=200, mimetype='application/json')

    # Registered before `_register_run_and_actor_endpoints`, which also covers the run endpoint - first match wins.
    httpserver.expect_request(f'/v2/actor-runs/{_MOCKED_RUN_ID}', method='GET').respond_with_handler(_status_handler)
    _register_run_and_actor_endpoints(httpserver)
    httpserver.expect_request(f'/v2/actors/{_MOCKED_ACTOR_ID}/runs', method='POST').respond_with_json(
        {'data': running_run}
    )
    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_streaming_log_handler)
    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='raw=true'
    ).respond_with_data(b''.join(_MOCKED_ACTOR_LOGS), content_type='application/octet-stream')


@pytest.mark.usefixtures('mock_api_failing_status_poll', 'propagate_stream_logs')
async def test_actor_call_returns_run_when_status_poll_fails_async(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failing status poll is logged by the watcher instead of surfacing as a failure of the finished run."""
    monkeypatch.setattr(StatusMessageWatcherBase, '_final_sleep_time_s', _POLL_FAILURE_FINAL_SLEEP_S)

    api_url = httpserver.url_for('/').removesuffix('/')
    actor_client = ApifyClientAsync(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)
    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        run = await actor_client.call()

    assert run is not None
    assert run.status == 'SUCCEEDED'
    assert any(
        record.levelno == logging.ERROR
        and record.message == 'Status message redirection stopped due to unexpected error:'
        for record in caplog.records
    )


@pytest.mark.usefixtures('mock_api_failing_status_poll', 'propagate_stream_logs')
def test_actor_call_returns_run_when_status_poll_fails_sync(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failing status poll is logged by the watcher thread instead of leaking out of it."""
    monkeypatch.setattr(StatusMessageWatcherBase, '_final_sleep_time_s', _POLL_FAILURE_FINAL_SLEEP_S)

    thread_exceptions: list[threading.ExceptHookArgs] = []
    monkeypatch.setattr(threading, 'excepthook', thread_exceptions.append)

    api_url = httpserver.url_for('/').removesuffix('/')
    actor_client = ApifyClient(token='mocked_token', api_url=api_url).actor(actor_id=_MOCKED_ACTOR_ID)
    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        run = actor_client.call()

    assert run is not None
    assert run.status == 'SUCCEEDED'
    leaked = [args.exc_type.__name__ for args in thread_exceptions]
    assert not leaked, f'polling thread leaked an uncaught exception: {leaked}'
    assert any(
        record.levelno == logging.ERROR
        and record.message == 'Status message redirection stopped due to unexpected error:'
        for record in caplog.records
    )


@pytest.mark.usefixtures('mock_api')
def test_sync_watcher_thread_is_daemon(httpserver: HTTPServer) -> None:
    """The polling thread is a daemon, so a watcher still polling cannot hold up interpreter shutdown."""
    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    watcher = run_client.get_status_message_watcher(check_period=timedelta(seconds=0))

    thread = watcher.start()
    try:
        assert thread.daemon
    finally:
        watcher.stop()


def test_sync_watcher_start_recovers_from_a_failed_poll() -> None:
    """`start` runs again after a failed poll ended the polling thread, with no `stop` in between."""
    logger = logging.getLogger('apify_client.tests.watcher_restart')
    run_client = Mock()
    run_client.get.side_effect = RuntimeError('Simulated status poll failure')
    run_client._http_client.is_timeout_error.return_value = False

    watcher = StatusMessageWatcher(run_client=run_client, to_logger=logger, check_period=timedelta(seconds=0))
    first_thread = watcher.start()
    first_thread.join(timeout=5)
    assert not first_thread.is_alive()

    second_thread = watcher.start()
    try:
        assert second_thread is not first_thread
    finally:
        watcher.stop()


def test_streamed_log_sync_stop_returns_on_silent_stream(
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`stop` returns within its bound on a silent stream, and the log can be started again once the thread ends."""
    monkeypatch.setattr(StreamedLog, '_stop_timeout_s', 1)

    release_server = threading.Event()

    def _silent_handler(_request: Request) -> Response:
        def generate_logs() -> Iterator[bytes]:
            # One complete line, then silence, like a running Actor that stops logging.
            yield b'2025-05-13T07:24:12.588Z ACTOR: going quiet\n'
            release_server.wait(timeout=30)

        return Response(response=generate_logs(), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_silent_handler)
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    streamed_log = run_client.get_streamed_log()

    streaming_thread = streamed_log.start()
    try:
        _wait_for_blocking_read(streamed_log)

        # Call stop() from a helper thread so the test cannot hang if the bound regresses.
        stop_thread = threading.Thread(target=streamed_log.stop)
        stop_thread.start()
        stop_thread.join(timeout=5)
        assert not stop_thread.is_alive(), 'stop() did not return within its bound on a silent stream'
    finally:
        release_server.set()
        # `stop` leaves the thread running, so reap it instead of leaking it into the rest of the session.
        streaming_thread.join(timeout=5)

    assert not streaming_thread.is_alive()
    restarted_thread = streamed_log.start()
    assert restarted_thread is not streaming_thread
    # The released server ends the stream after its line, so the thread finishes on its own. A `stop` before that
    # line arrived would read the whole log, which this test does not serve.
    restarted_thread.join(timeout=5)
    assert not restarted_thread.is_alive()
    streamed_log.stop()


def test_streamed_log_sync_redirects_line_before_next_message(httpserver: HTTPServer) -> None:
    """A complete line is redirected while the stream stays open and silent, without waiting for the next message."""
    release_server = threading.Event()
    line = '2025-05-13T07:24:12.588Z ACTOR: going quiet'

    def _silent_handler(_request: Request) -> Response:
        def generate_logs() -> Iterator[bytes]:
            yield f'{line}\n'.encode()
            release_server.wait(timeout=30)

        return Response(response=generate_logs(), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_silent_handler)

    api_url = httpserver.url_for('/').removesuffix('/')
    log_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID).log()
    to_logger = Mock(spec=logging.Logger)
    streamed_log = StreamedLog(log_client, to_logger=to_logger)

    streaming_thread = streamed_log.start()
    try:
        deadline = time.monotonic() + 5
        while not to_logger.log.called and time.monotonic() < deadline:
            time.sleep(0.01)
        to_logger.log.assert_called_once_with(level=logging.INFO, msg=line)
    finally:
        release_server.set()
        streaming_thread.join(timeout=5)
        streamed_log.stop()


@pytest.mark.usefixtures('propagate_stream_logs')
def test_streamed_log_sync_stop_reports_failing_tail_flush(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A tail the stream cut mid-character keeps its traceback even though the flush runs during a `stop`."""
    monkeypatch.setattr(StreamedLog, '_stop_timeout_s', 0.5)

    release_server = threading.Event()

    def _truncated_handler(_request: Request) -> Response:
        def generate_logs() -> Iterator[bytes]:
            # A complete marker whose message ends halfway through a multi-byte character, as a dropped connection
            # mid-chunk leaves it.
            yield b'2025-05-13T07:24:12.588Z ACTOR: \xe2\x82'
            release_server.wait(timeout=30)

        return Response(response=generate_logs(), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_truncated_handler)
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    streamed_log = run_client.get_streamed_log()
    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'

    streaming_thread = streamed_log.start()
    with caplog.at_level(logging.DEBUG, logger=logger_name):
        try:
            _wait_for_blocking_read(streamed_log)
            streamed_log.stop()
        finally:
            # The flush only runs once the server lets the blocked read end, which is after `stop` returned.
            release_server.set()
            streaming_thread.join(timeout=5)

    assert any(
        record.levelno == logging.ERROR
        and record.exc_info is not None
        and record.message == 'Log redirection stopped due to unexpected error:'
        for record in caplog.records
    ), f'The truncated tail was not reported. Got: {[record.message for record in caplog.records]}'


@pytest.mark.usefixtures('propagate_stream_logs')
async def test_streamed_log_async_stop_reports_failing_tail_flush(
    caplog: LogCaptureFixture,
    httpserver: HTTPServer,
) -> None:
    """A tail the stream cut mid-character keeps its traceback, and the cancellation `stop` raised still lands."""
    release_server = threading.Event()

    def _truncated_handler(_request: Request) -> Response:
        def generate_logs() -> Iterator[bytes]:
            # A complete marker whose message ends halfway through a multi-byte character, as a dropped connection
            # mid-chunk leaves it.
            yield b'2025-05-13T07:24:12.588Z ACTOR: \xe2\x82'
            release_server.wait(timeout=30)

        return Response(response=generate_logs(), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(
        f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET', query_string='stream=true&raw=true'
    ).respond_with_handler(_truncated_handler)
    _register_run_and_actor_endpoints(httpserver)

    api_url = httpserver.url_for('/').removesuffix('/')
    run_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID)
    streamed_log = await run_client.get_streamed_log()
    logger_name = f'apify.{_MOCKED_ACTOR_NAME} runId:{_MOCKED_RUN_ID}'

    streaming_task = streamed_log.start()
    try:
        with caplog.at_level(logging.DEBUG, logger=logger_name):
            await asyncio.to_thread(_wait_for_blocking_read, streamed_log)
            await streamed_log.stop()
    finally:
        release_server.set()

    assert streaming_task.cancelled(), 'the flush failure swallowed the cancellation `stop` raised'
    assert any(
        record.levelno == logging.ERROR
        and record.exc_info is not None
        and record.message == 'Log redirection stopped due to unexpected error:'
        for record in caplog.records
    ), f'The truncated tail was not reported. Got: {[record.message for record in caplog.records]}'


def test_streamed_log_sync_stop_reports_failing_stream_close(
    caplog: LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A custom transport whose `close` raises is reported by `stop` instead of failing the caller."""
    monkeypatch.setattr(StreamedLog, '_stop_timeout_s', 0.1)
    release_thread = threading.Event()
    # Stand in for the streaming thread, so `stop` closes the test's response rather than racing for a real one.
    monkeypatch.setattr(StreamedLog, '_stream_log', lambda _self: release_thread.wait(timeout=30))

    logger = logging.getLogger('apify_client.tests.failing_stream_close')
    streamed_log = StreamedLog(log_client=Mock(), to_logger=logger)
    failing_stream = Mock()
    failing_stream.close.side_effect = RuntimeError('close failed')

    streaming_thread = streamed_log.start()
    try:
        streamed_log._log_stream = failing_stream

        with caplog.at_level(logging.DEBUG, logger=logger.name):
            streamed_log.stop()

        failing_stream.close.assert_called_once()
        assert any('Closing the log stream failed' in record.message for record in caplog.records)
    finally:
        release_thread.set()
        streaming_thread.join(timeout=5)


def serve_log_after_empty_streams(httpserver: HTTPServer, *, empty_streams: float) -> list[Request]:
    """Serve the mocked log, but answer the first `empty_streams` stream requests with an empty body.

    That is how the API answers a log stream request before the run has logged anything. Return the list the stream
    requests are recorded in.
    """
    stream_requests: list[Request] = []

    def handler(request: Request) -> Response:
        if 'stream' in request.args:
            stream_requests.append(request)
            if len(stream_requests) <= empty_streams:
                return Response(b'', status=200, mimetype='application/octet-stream')
        return Response(b''.join(_MOCKED_ACTOR_LOGS), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET').respond_with_handler(handler)
    return stream_requests


def wait_until(condition: Callable[[], bool], *, timeout: float = 5) -> None:
    """Poll `condition` until it holds. Async tests call it through `asyncio.to_thread` to keep the event loop free."""
    deadline = time.monotonic() + timeout
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert condition(), 'condition not met in time'


def redirected_messages(caplog: LogCaptureFixture, logger: logging.Logger) -> list[tuple[str, int]]:
    """Return the messages and levels `caplog` captured from `logger`, ignoring records other loggers emitted."""
    return [(record.message, record.levelno) for record in caplog.records if record.name == logger.name]


def test_streamed_log_sync_reopens_empty_stream(caplog: LogCaptureFixture, httpserver: HTTPServer) -> None:
    """A log stream that ends empty is reopened, and the reopened stream delivers the log."""
    serve_log_after_empty_streams(httpserver, empty_streams=1)
    logger = logging.getLogger('apify_client.tests.reopen_empty_stream_sync')
    api_url = httpserver.url_for('/').removesuffix('/')
    log_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID).log()
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log.start()
        # Only the reopened stream can deliver the log before `stop` would read it in one request.
        wait_until(lambda: len(redirected_messages(caplog, logger)) == len(_EXPECTED_MESSAGES_AND_LEVELS))
        streamed_log.stop()

    assert redirected_messages(caplog, logger) == list(_EXPECTED_MESSAGES_AND_LEVELS)


async def test_streamed_log_async_reopens_empty_stream(caplog: LogCaptureFixture, httpserver: HTTPServer) -> None:
    """A log stream that ends empty is reopened, and the reopened stream delivers the log."""
    serve_log_after_empty_streams(httpserver, empty_streams=1)
    logger = logging.getLogger('apify_client.tests.reopen_empty_stream_async')
    api_url = httpserver.url_for('/').removesuffix('/')
    log_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID).log()
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log.start()
        # Only the reopened stream can deliver the log before `stop` would read it in one request.
        await asyncio.to_thread(
            wait_until, lambda: len(redirected_messages(caplog, logger)) == len(_EXPECTED_MESSAGES_AND_LEVELS)
        )
        await streamed_log.stop()

    assert redirected_messages(caplog, logger) == list(_EXPECTED_MESSAGES_AND_LEVELS)


def test_streamed_log_sync_stop_reads_log_when_streams_stay_empty(
    caplog: LogCaptureFixture, httpserver: HTTPServer
) -> None:
    """When every log stream is empty until `stop`, the whole log is read in one request."""
    stream_requests = serve_log_after_empty_streams(httpserver, empty_streams=math.inf)
    logger = logging.getLogger('apify_client.tests.empty_streams_sync')
    api_url = httpserver.url_for('/').removesuffix('/')
    log_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID).log()
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log.start()
        wait_until(lambda: len(stream_requests) >= 2)
        streamed_log.stop()

    assert redirected_messages(caplog, logger) == list(_EXPECTED_MESSAGES_AND_LEVELS)


def test_streamed_log_sync_stop_reads_log_when_it_lands_while_stream_reopens(
    caplog: LogCaptureFixture, httpserver: HTTPServer
) -> None:
    """A `stop` that lands while an empty stream is being reopened still redirects the whole log."""
    stream_requests: list[Request] = []
    reopened_stream_gate = threading.Event()

    def handler(request: Request) -> Response:
        if 'stream' in request.args:
            stream_requests.append(request)
            if len(stream_requests) == 1:
                return Response(b'', status=200, mimetype='application/octet-stream')
            reopened_stream_gate.wait(timeout=5)
        return Response(b''.join(_MOCKED_ACTOR_LOGS), status=200, mimetype='application/octet-stream')

    httpserver.expect_request(f'/v2/actor-runs/{_MOCKED_RUN_ID}/log', method='GET').respond_with_handler(handler)
    logger = logging.getLogger('apify_client.tests.stop_while_stream_reopens_sync')
    api_url = httpserver.url_for('/').removesuffix('/')
    log_client = ApifyClient(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID).log()
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log.start()
        wait_until(lambda: len(stream_requests) == 2)
        stop_thread = threading.Thread(target=streamed_log.stop)
        stop_thread.start()
        wait_until(streamed_log._stop_event.is_set)
        reopened_stream_gate.set()
        stop_thread.join(timeout=10)

    assert not stop_thread.is_alive()
    assert redirected_messages(caplog, logger) == list(_EXPECTED_MESSAGES_AND_LEVELS)


async def test_streamed_log_async_stop_reads_log_when_streams_stay_empty(
    caplog: LogCaptureFixture, httpserver: HTTPServer
) -> None:
    """When every log stream is empty until `stop`, the whole log is read in one request."""
    stream_requests = serve_log_after_empty_streams(httpserver, empty_streams=math.inf)
    logger = logging.getLogger('apify_client.tests.empty_streams_async')
    api_url = httpserver.url_for('/').removesuffix('/')
    log_client = ApifyClientAsync(token='mocked_token', api_url=api_url).run(run_id=_MOCKED_RUN_ID).log()
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log.start()
        await asyncio.to_thread(wait_until, lambda: len(stream_requests) >= 2)
        await streamed_log.stop()

    assert redirected_messages(caplog, logger) == list(_EXPECTED_MESSAGES_AND_LEVELS)


async def chunks(*data: bytes) -> AsyncIterator[bytes]:
    for item in data:
        yield item


async def test_streamed_log_async_stop_reads_log_when_it_lands_while_stream_reopens(
    caplog: LogCaptureFixture,
) -> None:
    """A `stop` that lands while an empty stream is being reopened still redirects the whole log."""
    empty_stream = Mock()
    empty_stream.aiter_bytes.side_effect = chunks
    reopening = asyncio.Event()

    @asynccontextmanager
    async def never_opening_stream() -> AsyncGenerator[None]:
        reopening.set()
        await asyncio.Event().wait()
        yield

    log_client = Mock()
    log_client.stream.side_effect = [nullcontext(empty_stream), never_opening_stream()]
    log_client.get_as_bytes = AsyncMock(return_value=b''.join(_MOCKED_ACTOR_LOGS))
    logger = logging.getLogger('apify_client.tests.stop_while_stream_reopens_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log.start()
        await asyncio.wait_for(reopening.wait(), timeout=5)
        await streamed_log.stop()

    log_client.get_as_bytes.assert_awaited_once()
    assert redirected_messages(caplog, logger) == list(_EXPECTED_MESSAGES_AND_LEVELS)


def test_streamed_log_sync_stop_reports_failing_log_read(caplog: LogCaptureFixture) -> None:
    """A failing one-shot log read on `stop` is logged, and `stop` still returns."""
    empty_stream = Mock()
    empty_stream.iter_bytes.return_value = []
    log_client = Mock()
    log_client.stream.side_effect = lambda **_: nullcontext(empty_stream)
    log_client.get_as_bytes.side_effect = RuntimeError('Simulated log read failure')
    logger = logging.getLogger('apify_client.tests.failing_log_read_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streaming_thread = streamed_log.start()
        wait_until(lambda: log_client.stream.called)
        streamed_log.stop()

    assert not streaming_thread.is_alive()
    log_client.get_as_bytes.assert_called_once()
    assert any(
        record.levelno == logging.ERROR and record.message == 'Log redirection stopped due to unexpected error:'
        for record in caplog.records
    )


async def test_streamed_log_async_stop_reports_failing_log_read(caplog: LogCaptureFixture) -> None:
    """A failing one-shot log read on `stop` is logged, and `stop` still returns."""
    empty_stream = Mock()
    empty_stream.aiter_bytes.side_effect = chunks
    log_client = Mock()
    log_client.stream.side_effect = lambda **_: nullcontext(empty_stream)
    log_client.get_as_bytes = AsyncMock(side_effect=RuntimeError('Simulated log read failure'))
    logger = logging.getLogger('apify_client.tests.failing_log_read_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log.start()
        await asyncio.to_thread(wait_until, lambda: log_client.stream.called)
        await streamed_log.stop()

    log_client.get_as_bytes.assert_awaited_once()
    assert any(
        record.levelno == logging.ERROR and record.message == 'Log redirection stopped due to unexpected error:'
        for record in caplog.records
    )


def test_streamed_log_sync_backs_off_between_empty_streams() -> None:
    """The pause before reopening an empty log stream doubles up to its cap."""
    empty_stream = Mock()
    empty_stream.iter_bytes.return_value = []
    log_stream = Mock()
    log_stream.iter_bytes.return_value = list(_MOCKED_ACTOR_LOGS)
    log_client = Mock()
    log_client.stream.side_effect = [nullcontext(empty_stream)] * 6 + [nullcontext(log_stream)]
    streamed_log = StreamedLog(log_client=log_client, to_logger=logging.getLogger('apify_client.tests.backoff_sync'))
    wait = Mock(return_value=False)
    streamed_log._stop_event.wait = wait

    streamed_log._stream_log()

    assert [call.args[0] for call in wait.call_args_list] == [0.5, 1, 2, 4, 5, 5]


async def test_streamed_log_async_backs_off_between_empty_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    """The pause before reopening an empty log stream doubles up to its cap."""
    empty_stream = Mock()
    empty_stream.aiter_bytes.side_effect = chunks
    log_stream = Mock()
    log_stream.aiter_bytes.side_effect = lambda: chunks(*_MOCKED_ACTOR_LOGS)
    log_client = Mock()
    log_client.stream.side_effect = [nullcontext(empty_stream)] * 6 + [nullcontext(log_stream)]
    streamed_log = StreamedLogAsync(
        log_client=log_client, to_logger=logging.getLogger('apify_client.tests.backoff_async')
    )
    sleep = AsyncMock()
    monkeypatch.setattr(asyncio, 'sleep', sleep)

    await streamed_log._stream_log()

    assert [call.args[0] for call in sleep.await_args_list] == [0.5, 1, 2, 4, 5, 5]


def test_streamed_log_sync_restart_reads_log_when_streams_stay_empty() -> None:
    """After a session that received data, a restarted session whose streams stay empty reads the log on `stop`."""
    log_stream = Mock()
    log_stream.iter_bytes.return_value = list(_MOCKED_ACTOR_LOGS)
    empty_stream = Mock()
    empty_stream.iter_bytes.return_value = []
    log_client = Mock()
    log_client.stream.side_effect = itertools.chain(
        [nullcontext(log_stream)], itertools.repeat(nullcontext(empty_stream))
    )
    log_client.get_as_bytes.return_value = b''.join(_MOCKED_ACTOR_LOGS)
    streamed_log = StreamedLog(log_client=log_client, to_logger=logging.getLogger('apify_client.tests.restart_sync'))

    streamed_log.start().join(timeout=5)
    streamed_log.stop()
    streamed_log.start()
    wait_until(lambda: log_client.stream.call_count >= 2)
    streamed_log.stop()

    log_client.get_as_bytes.assert_called_once()


async def test_streamed_log_async_restart_reads_log_when_streams_stay_empty() -> None:
    """After a session that received data, a restarted session whose streams stay empty reads the log on `stop`."""
    log_stream = Mock()
    log_stream.aiter_bytes.side_effect = lambda: chunks(*_MOCKED_ACTOR_LOGS)
    empty_stream = Mock()
    empty_stream.aiter_bytes.side_effect = chunks
    log_client = Mock()
    log_client.stream.side_effect = itertools.chain(
        [nullcontext(log_stream)], itertools.repeat(nullcontext(empty_stream))
    )
    log_client.get_as_bytes = AsyncMock(return_value=b''.join(_MOCKED_ACTOR_LOGS))
    streamed_log = StreamedLogAsync(
        log_client=log_client, to_logger=logging.getLogger('apify_client.tests.restart_async')
    )

    await streamed_log.start()
    await streamed_log.stop()
    streamed_log.start()
    await asyncio.to_thread(wait_until, lambda: log_client.stream.call_count >= 2)
    await streamed_log.stop()

    log_client.get_as_bytes.assert_awaited_once()


def test_streamed_log_sync_missing_log_is_neither_reopened_nor_read() -> None:
    """A log that does not exist ends the streaming thread without a reopen or a one-shot read on `stop`."""
    log_client = Mock()
    log_client.stream.return_value = nullcontext(None)
    streamed_log = StreamedLog(log_client=log_client, to_logger=logging.getLogger('apify_client.tests.missing_sync'))

    streamed_log.start().join(timeout=5)
    streamed_log.stop()

    log_client.stream.assert_called_once()
    log_client.get_as_bytes.assert_not_called()


async def test_streamed_log_async_missing_log_is_neither_reopened_nor_read() -> None:
    """A log that does not exist ends the streaming task without a reopen or a one-shot read on `stop`."""
    log_client = Mock()
    log_client.stream.return_value = nullcontext(None)
    streamed_log = StreamedLogAsync(
        log_client=log_client, to_logger=logging.getLogger('apify_client.tests.missing_async')
    )

    await asyncio.wait_for(streamed_log.start(), timeout=5)
    await streamed_log.stop()

    log_client.stream.assert_called_once()
    log_client.get_as_bytes.assert_not_called()


@pytest.mark.parametrize(
    ('from_start', 'expected_since'),
    [
        pytest.param(True, None, id='from-start'),
        pytest.param(False, _REDIRECT_ATTACH_TIME, id='from-now'),
    ],
)
def test_streamed_log_from_start_is_deprecated_alias_of_since(
    *, from_start: bool, expected_since: datetime | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`from_start` warns that it is deprecated, and maps to the whole log or to the log from now on."""
    mocked_datetime = Mock(wraps=datetime)
    mocked_datetime.now.return_value = _REDIRECT_ATTACH_TIME
    monkeypatch.setattr('apify_client._streamed_log.datetime', mocked_datetime)

    with pytest.warns(DeprecationWarning, match='`from_start` argument is deprecated') as warning_records:
        streamed_log = StreamedLog(log_client=Mock(), to_logger=logging.getLogger('test'), from_start=from_start)

    assert streamed_log._since == expected_since
    # The warning points at the code that passed the argument, so the default warning filters do not hide it.
    assert warning_records[0].filename == __file__


def test_streamed_log_rejects_both_since_and_from_start() -> None:
    """Passing both `since` and the deprecated `from_start` is an error."""
    with (
        pytest.warns(DeprecationWarning, match='`from_start` argument is deprecated'),
        pytest.raises(ValueError, match='Pass only one of'),
    ):
        StreamedLog(
            log_client=Mock(), to_logger=logging.getLogger('test'), since=_REDIRECT_ATTACH_TIME, from_start=False
        )


def test_streamed_log_treats_naive_since_as_utc() -> None:
    """A naive `since` is read as UTC, like the log timestamps."""
    naive_since = _REDIRECT_ATTACH_TIME.replace(tzinfo=None)

    streamed_log = StreamedLog(log_client=Mock(), to_logger=logging.getLogger('test'), since=naive_since)

    assert streamed_log._since == _REDIRECT_ATTACH_TIME


_LOG_BEFORE_DROP = (
    b'2025-05-13T07:24:12.588Z ACTOR: line 1\n'
    b'2025-05-13T07:24:12.588Z ACTOR: line 2\n'
    b'2025-05-13T07:24:13.000Z ACTOR: cut o'
)
"""What a log stream delivers before the platform cuts it off: two messages with the same timestamp, then a cut-off
message."""

_LOG_AFTER_DROP = (
    b'2025-05-13T07:24:12.588Z ACTOR: line 1\n'
    b'2025-05-13T07:24:12.588Z ACTOR: line 2\n'
    b'2025-05-13T07:24:13.000Z ACTOR: cut off before\n'
    b'2025-05-13T07:34:13.000Z ACTOR: logged after a long silence\n'
)
"""What the reopened stream delivers: the whole log from its start, with the messages logged meanwhile."""

_LINES_AFTER_RESUME = [
    'ACTOR: line 1',
    'ACTOR: line 2',
    'ACTOR: cut off before',
    'ACTOR: logged after a long silence',
]

_LAST_LINE_TIME = datetime.fromisoformat('2025-05-13T07:34:13.000+00:00')


def _sync_streams(*chunk_lists: list[bytes] | Exception) -> list[nullcontext]:
    """Return the log streams a mocked `LogClient.stream` opens, one per argument.

    An exception argument makes that stream deliver `_LOG_BEFORE_DROP` and then raise it.
    """
    streams = []
    for chunk_list in chunk_lists:
        log_stream = Mock()
        if isinstance(chunk_list, Exception):
            error = chunk_list

            def failing_iter(error: Exception = error) -> Iterator[bytes]:
                yield _LOG_BEFORE_DROP
                raise error

            log_stream.iter_bytes.side_effect = failing_iter
        else:
            log_stream.iter_bytes.return_value = chunk_list
        streams.append(nullcontext(log_stream))
    return streams


def _async_streams(*chunk_lists: list[bytes] | Exception) -> list[nullcontext]:
    """Return the log streams a mocked `LogClientAsync.stream` opens, one per argument.

    An exception argument makes that stream deliver `_LOG_BEFORE_DROP` and then raise it.
    """
    streams = []
    for chunk_list in chunk_lists:
        log_stream = Mock()
        if isinstance(chunk_list, Exception):
            error = chunk_list

            async def failing_aiter(error: Exception = error) -> AsyncIterator[bytes]:
                yield _LOG_BEFORE_DROP
                raise error

            log_stream.aiter_bytes.side_effect = failing_aiter
        else:
            log_stream.aiter_bytes.side_effect = lambda chunk_list=chunk_list: chunks(*chunk_list)
        streams.append(nullcontext(log_stream))
    return streams


def test_streamed_log_sync_reopens_stream_that_broke_off(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stream that broke off is reopened, and only the messages not redirected yet are logged."""
    monkeypatch.setattr(StreamedLog, '_reopen_pause_s', 0)
    log_client = Mock()
    log_client.stream.side_effect = _sync_streams(ConnectionResetError('Simulated drop'), [_LOG_AFTER_DROP])
    log_client._http_client.is_timeout_error.return_value = False
    log_client._http_client.is_retryable_transport_error.return_value = True
    logger = logging.getLogger('apify_client.tests.broke_off_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == _LINES_AFTER_RESUME
    assert streamed_log.last_redirected_at == _LAST_LINE_TIME
    assert log_client.stream.call_count == 2


async def test_streamed_log_async_reopens_stream_that_broke_off(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stream that broke off is reopened, and only the messages not redirected yet are logged."""
    monkeypatch.setattr(StreamedLogAsync, '_reopen_pause_s', 0)
    log_client = Mock()
    log_client.stream.side_effect = _async_streams(ConnectionResetError('Simulated drop'), [_LOG_AFTER_DROP])
    log_client._http_client.is_timeout_error.return_value = False
    log_client._http_client.is_retryable_transport_error.return_value = True
    logger = logging.getLogger('apify_client.tests.broke_off_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        await streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == _LINES_AFTER_RESUME
    assert streamed_log.last_redirected_at == _LAST_LINE_TIME
    assert log_client.stream.call_count == 2


def test_streamed_log_sync_does_not_reopen_stream_after_non_transient_read_error(caplog: LogCaptureFixture) -> None:
    """A read error the transport does not classify as transient ends the redirection with a logged error."""
    log_client = Mock()
    log_client.stream.side_effect = _sync_streams(ValueError('Simulated permanent failure'))
    log_client._http_client.is_timeout_error.return_value = False
    log_client._http_client.is_retryable_transport_error.return_value = False
    logger = logging.getLogger('apify_client.tests.non_transient_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1', 'ACTOR: line 2', 'ACTOR: cut o']
    assert 'Log redirection stopped due to unexpected error:' in caplog.text
    log_client.stream.assert_called_once()


async def test_streamed_log_async_does_not_reopen_stream_after_non_transient_read_error(
    caplog: LogCaptureFixture,
) -> None:
    """A read error the transport does not classify as transient ends the redirection with a logged error."""
    log_client = Mock()
    log_client.stream.side_effect = _async_streams(ValueError('Simulated permanent failure'))
    log_client._http_client.is_timeout_error.return_value = False
    log_client._http_client.is_retryable_transport_error.return_value = False
    logger = logging.getLogger('apify_client.tests.non_transient_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        await streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1', 'ACTOR: line 2', 'ACTOR: cut o']
    assert 'Log redirection stopped due to unexpected error:' in caplog.text
    log_client.stream.assert_called_once()


_LOG_WITH_INVALID_UTF8 = b'2025-05-13T07:24:12.588Z ACTOR: line 1\n2025-05-13T07:24:13.000Z ACTOR: bad \xff byte\n'


def test_streamed_log_sync_does_not_reopen_stream_with_unprocessable_line(caplog: LogCaptureFixture) -> None:
    """A line that fails to be processed ends the redirection with a logged error, and the stream is not reopened."""
    log_client = Mock()
    log_client.stream.side_effect = _sync_streams([_LOG_WITH_INVALID_UTF8])
    log_client._http_client.is_timeout_error.return_value = False
    logger = logging.getLogger('apify_client.tests.unprocessable_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1']
    assert 'Log redirection stopped due to unexpected error:' in caplog.text
    log_client.stream.assert_called_once()


async def test_streamed_log_async_does_not_reopen_stream_with_unprocessable_line(caplog: LogCaptureFixture) -> None:
    """A line that fails to be processed ends the redirection with a logged error, and the stream is not reopened."""
    log_client = Mock()
    log_client.stream.side_effect = _async_streams([_LOG_WITH_INVALID_UTF8])
    log_client._http_client.is_timeout_error.return_value = False
    logger = logging.getLogger('apify_client.tests.unprocessable_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        await streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1']
    assert 'Log redirection stopped due to unexpected error:' in caplog.text
    log_client.stream.assert_called_once()


def test_streamed_log_sync_does_not_reopen_stream_that_ended(caplog: LogCaptureFixture) -> None:
    """A stream that ends without an error is not reopened, and its unterminated last line is redirected."""
    log_client = Mock()
    log_client.stream.side_effect = _sync_streams([_LOG_BEFORE_DROP])
    logger = logging.getLogger('apify_client.tests.finished_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1', 'ACTOR: line 2', 'ACTOR: cut o']
    log_client.stream.assert_called_once()


async def test_streamed_log_async_does_not_reopen_stream_that_ended(caplog: LogCaptureFixture) -> None:
    """A stream that ends without an error is not reopened, and its unterminated last line is redirected."""
    log_client = Mock()
    log_client.stream.side_effect = _async_streams([_LOG_BEFORE_DROP])
    logger = logging.getLogger('apify_client.tests.finished_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        await streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1', 'ACTOR: line 2', 'ACTOR: cut o']
    log_client.stream.assert_called_once()


def _breaking_sync_stream(data: bytes) -> nullcontext:
    """Return a mocked sync log stream that delivers `data` and then breaks off with a transport error."""

    def iter_bytes() -> Iterator[bytes]:
        yield data
        raise ConnectionResetError('Simulated drop')

    log_stream = Mock()
    log_stream.iter_bytes.side_effect = iter_bytes
    return nullcontext(log_stream)


def _breaking_async_stream(data: bytes) -> nullcontext:
    """Return a mocked async log stream that delivers `data` and then breaks off with a transport error."""

    async def aiter_bytes() -> AsyncIterator[bytes]:
        yield data
        raise ConnectionResetError('Simulated drop')

    log_stream = Mock()
    log_stream.aiter_bytes.side_effect = aiter_bytes
    return nullcontext(log_stream)


def _mock_log_client_with_transient_errors() -> Mock:
    log_client = Mock()
    log_client._http_client.is_timeout_error.return_value = False
    log_client._http_client.is_retryable_transport_error.return_value = True
    return log_client


_TRACEBACK_BEFORE_DROP = (
    b'2025-05-13T07:24:12.588Z Traceback (most recent call last):\n'
    b'2025-05-13T07:24:12.588Z   File "main.py", line 1, in <module>\n'
    b'2025-05-13T07:24:12.588Z ValueEr'
)
"""A traceback whose lines share one millisecond, cut off in its last line."""

_TRACEBACK_REPLAY = (
    b'2025-05-13T07:24:12.588Z Traceback (most recent call last):\n'
    b'2025-05-13T07:24:12.588Z   File "main.py", line 1, in <module>\n'
    b'2025-05-13T07:24:12.588Z ValueError: boom\n'
    b'2025-05-13T07:24:13.000Z ACTOR: Exiting\n'
)

_TRACEBACK_LINES = [
    'Traceback (most recent call last):',
    '  File "main.py", line 1, in <module>',
    'ValueError: boom',
    'ACTOR: Exiting',
]


def test_streamed_log_sync_reopen_keeps_lines_sharing_the_last_timestamp(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stream that breaks off inside a group of lines with the same timestamp loses none of them on reopen."""
    monkeypatch.setattr(StreamedLog, '_reopen_pause_s', 0)
    log_client = _mock_log_client_with_transient_errors()
    log_client.stream.side_effect = [_breaking_sync_stream(_TRACEBACK_BEFORE_DROP), *_sync_streams([_TRACEBACK_REPLAY])]
    logger = logging.getLogger('apify_client.tests.same_timestamp_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == _TRACEBACK_LINES


async def test_streamed_log_async_reopen_keeps_lines_sharing_the_last_timestamp(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stream that breaks off inside a group of lines with the same timestamp loses none of them on reopen."""
    monkeypatch.setattr(StreamedLogAsync, '_reopen_pause_s', 0)
    log_client = _mock_log_client_with_transient_errors()
    log_client.stream.side_effect = [
        _breaking_async_stream(_TRACEBACK_BEFORE_DROP),
        *_async_streams([_TRACEBACK_REPLAY]),
    ]
    logger = logging.getLogger('apify_client.tests.same_timestamp_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        await streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == _TRACEBACK_LINES


_REPLAY_CUT_SHORT = b'2025-05-13T07:24:12.588Z ACTOR: line 1\n'
"""A replay of `_LOG_BEFORE_DROP` that breaks off before it reaches the last redirected line."""


def test_streamed_log_sync_stops_when_reopened_stream_breaks_before_catching_up(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A reopened stream that breaks off before it replays the last redirected line ends the redirection with a
    warning instead of reopening again."""
    monkeypatch.setattr(StreamedLog, '_reopen_pause_s', 0)
    log_client = _mock_log_client_with_transient_errors()
    log_client.stream.side_effect = [
        _breaking_sync_stream(_LOG_BEFORE_DROP),
        _breaking_sync_stream(_REPLAY_CUT_SHORT),
        *_sync_streams([_LOG_AFTER_DROP]),
    ]
    logger = logging.getLogger('apify_client.tests.no_progress_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1', 'ACTOR: line 2']
    assert log_client.stream.call_count == 2
    assert any(
        record.levelno == logging.WARNING and 'before it reached the last redirected line' in record.message
        for record in caplog.records
    )


async def test_streamed_log_async_stops_when_reopened_stream_breaks_before_catching_up(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A reopened stream that breaks off before it replays the last redirected line ends the redirection with a
    warning instead of reopening again."""
    monkeypatch.setattr(StreamedLogAsync, '_reopen_pause_s', 0)
    log_client = _mock_log_client_with_transient_errors()
    log_client.stream.side_effect = [
        _breaking_async_stream(_LOG_BEFORE_DROP),
        _breaking_async_stream(_REPLAY_CUT_SHORT),
        *_async_streams([_LOG_AFTER_DROP]),
    ]
    logger = logging.getLogger('apify_client.tests.no_progress_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        await streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: line 1', 'ACTOR: line 2']
    assert log_client.stream.call_count == 2
    assert any(
        record.levelno == logging.WARNING and 'before it reached the last redirected line' in record.message
        for record in caplog.records
    )


_SILENT_REPLAY = b'2025-05-13T07:24:12.588Z ACTOR: line 1\n2025-05-13T07:24:12.588Z ACTOR: line 2\n'
"""A replay of `_LOG_BEFORE_DROP` that reaches the last redirected line, after which the run logs nothing."""


def test_streamed_log_sync_keeps_reopening_stream_of_silent_run(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A silent run whose stream breaks off repeatedly keeps its redirection, because every replay catches up."""
    monkeypatch.setattr(StreamedLog, '_reopen_pause_s', 0)
    log_client = _mock_log_client_with_transient_errors()
    log_client.stream.side_effect = [
        _breaking_sync_stream(_LOG_BEFORE_DROP),
        _breaking_sync_stream(_SILENT_REPLAY),
        _breaking_sync_stream(_SILENT_REPLAY),
        *_sync_streams([_LOG_AFTER_DROP]),
    ]
    logger = logging.getLogger('apify_client.tests.silent_run_sync')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == _LINES_AFTER_RESUME
    assert log_client.stream.call_count == 4
    assert not any(record.levelno >= logging.WARNING for record in caplog.records)


async def test_streamed_log_async_keeps_reopening_stream_of_silent_run(
    caplog: LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A silent run whose stream breaks off repeatedly keeps its redirection, because every replay catches up."""
    monkeypatch.setattr(StreamedLogAsync, '_reopen_pause_s', 0)
    log_client = _mock_log_client_with_transient_errors()
    log_client.stream.side_effect = [
        _breaking_async_stream(_LOG_BEFORE_DROP),
        _breaking_async_stream(_SILENT_REPLAY),
        _breaking_async_stream(_SILENT_REPLAY),
        *_async_streams([_LOG_AFTER_DROP]),
    ]
    logger = logging.getLogger('apify_client.tests.silent_run_async')
    streamed_log = StreamedLogAsync(log_client=log_client, to_logger=logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        await streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == _LINES_AFTER_RESUME
    assert log_client.stream.call_count == 4
    assert not any(record.levelno >= logging.WARNING for record in caplog.records)


def test_streamed_log_last_redirected_at_is_none_before_any_message() -> None:
    """`last_redirected_at` is `None` until a message is redirected."""
    streamed_log = StreamedLog(log_client=Mock(), to_logger=logging.getLogger('test'))

    assert streamed_log.last_redirected_at is None


def test_streamed_log_last_redirected_at_ignores_skipped_messages() -> None:
    """Messages skipped for being older than `since` do not move `last_redirected_at`."""
    log_stream = Mock()
    log_stream.iter_bytes.return_value = [_LOG_AFTER_DROP]
    log_client = Mock()
    log_client.stream.return_value = nullcontext(log_stream)
    streamed_log = StreamedLog(
        log_client=log_client, to_logger=logging.getLogger('test'), since=_LAST_LINE_TIME + timedelta(seconds=1)
    )

    streamed_log._stream_log()

    assert streamed_log.last_redirected_at is None


def test_streamed_log_resumes_from_saved_last_redirected_at(caplog: LogCaptureFixture) -> None:
    """A new streamed log started from a saved `last_redirected_at` plus one millisecond redirects only newer lines."""
    log_stream = Mock()
    log_stream.iter_bytes.return_value = [_LOG_AFTER_DROP]
    log_client = Mock()
    log_client.stream.return_value = nullcontext(log_stream)
    saved = datetime.fromisoformat('2025-05-13T07:24:12.588+00:00')
    logger = logging.getLogger('apify_client.tests.resume_saved')
    streamed_log = StreamedLog(log_client=log_client, to_logger=logger, since=saved + timedelta(milliseconds=1))

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        streamed_log._stream_log()

    assert _redirected_log_lines(caplog) == ['ACTOR: cut off before', 'ACTOR: logged after a long silence']


def test_logger_once_logs_the_first_call(caplog: LogCaptureFixture) -> None:
    """Test the first call with a given key is logged."""
    logger = logging.getLogger('apify_client.tests.log_once_first')
    logger_once = LoggerOnce(logger)

    with caplog.at_level(logging.INFO, logger=logger.name):
        logger_once.log('first', key='k1')

    assert [record.getMessage() for record in caplog.records] == ['first']


def test_logger_once_suppresses_a_repeated_key(caplog: LogCaptureFixture) -> None:
    """Test a second call with an already seen key is a no-op."""
    logger = logging.getLogger('apify_client.tests.log_once_repeated')
    logger_once = LoggerOnce(logger)

    with caplog.at_level(logging.INFO, logger=logger.name):
        logger_once.log('first', key='k1')
        logger_once.log('second', key='k1')

    assert [record.getMessage() for record in caplog.records] == ['first']


def test_logger_once_logs_distinct_keys(caplog: LogCaptureFixture) -> None:
    """Test each distinct key is logged once on its own."""
    logger = logging.getLogger('apify_client.tests.log_once_distinct')
    logger_once = LoggerOnce(logger)

    with caplog.at_level(logging.INFO, logger=logger.name):
        logger_once.log('msg-a', key='k1')
        logger_once.log('msg-b', key='k2')

    assert [record.getMessage() for record in caplog.records] == ['msg-a', 'msg-b']


def test_logger_once_instances_keep_independent_state(caplog: LogCaptureFixture) -> None:
    """Test dedup state is per instance, so two instances sharing a logger both emit the same key."""
    logger = logging.getLogger('apify_client.tests.log_once_independent')
    logger_once_a = LoggerOnce(logger)
    logger_once_b = LoggerOnce(logger)

    with caplog.at_level(logging.INFO, logger=logger.name):
        logger_once_a.log('from-a', key='k1')
        logger_once_b.log('from-b', key='k1')

    assert [record.getMessage() for record in caplog.records] == ['from-a', 'from-b']


def test_logger_once_logs_at_the_requested_level(caplog: LogCaptureFixture) -> None:
    """Test the level defaults to info and is honored when passed explicitly."""
    logger = logging.getLogger('apify_client.tests.log_once_levels')
    logger_once = LoggerOnce(logger)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        logger_once.log('default-msg', key='k_default')
        logger_once.log('warn-msg', key='k_warn', level=logging.WARNING)

    levels = {record.getMessage(): record.levelno for record in caplog.records}
    assert levels['default-msg'] == logging.INFO
    assert levels['warn-msg'] == logging.WARNING
