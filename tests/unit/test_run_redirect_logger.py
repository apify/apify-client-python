from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from apify_client import ApifyClient, ApifyClientAsync


def test_sync_get_streamed_log_skips_fetch_when_logger_provided() -> None:
    client = ApifyClient('test-token')
    run_client = client.run('run-123')
    run_client.get = Mock(side_effect=AssertionError('run.get() should not be called'))  # type: ignore[method-assign]
    custom_logger = logging.getLogger('test.custom.streamed.sync')

    streamed_log = run_client.get_streamed_log(to_logger=custom_logger)

    assert streamed_log._to_logger is custom_logger
    run_client.get.assert_not_called()


def test_sync_get_streamed_log_fetches_metadata_when_logger_is_none() -> None:
    client = ApifyClient('test-token')
    run_client = client.run('run-123')
    run_client.get = Mock(return_value=SimpleNamespace(id='run-123', act_id='actor-456'))  # type: ignore[method-assign]
    actor_client = Mock()
    actor_client.get.return_value = SimpleNamespace(name='my-actor')
    run_client._client_registry.actor_client = Mock(return_value=actor_client)  # type: ignore[method-assign]

    streamed_log = run_client.get_streamed_log()

    assert streamed_log._to_logger.name == 'apify.my-actor runId:run-123'
    run_client.get.assert_called_once_with(timeout='long')
    actor_client.get.assert_called_once_with(timeout='long')


def test_sync_get_status_message_watcher_skips_fetch_when_logger_provided() -> None:
    client = ApifyClient('test-token')
    run_client = client.run('run-123')
    run_client.get = Mock(side_effect=AssertionError('run.get() should not be called'))  # type: ignore[method-assign]
    custom_logger = logging.getLogger('test.custom.watcher.sync')

    watcher = run_client.get_status_message_watcher(to_logger=custom_logger)

    assert watcher._to_logger is custom_logger
    run_client.get.assert_not_called()


def test_sync_get_status_message_watcher_fetches_metadata_when_logger_is_none() -> None:
    client = ApifyClient('test-token')
    run_client = client.run('run-123')
    run_client.get = Mock(return_value=SimpleNamespace(id='run-123', act_id='actor-456'))  # type: ignore[method-assign]
    actor_client = Mock()
    actor_client.get.return_value = SimpleNamespace(name='my-actor')
    run_client._client_registry.actor_client = Mock(return_value=actor_client)  # type: ignore[method-assign]

    watcher = run_client.get_status_message_watcher()

    assert watcher._to_logger.name == 'apify.my-actor runId:run-123'
    run_client.get.assert_called_once_with(timeout='long')
    actor_client.get.assert_called_once_with(timeout='long')


async def test_async_get_streamed_log_skips_fetch_when_logger_provided() -> None:
    client = ApifyClientAsync('test-token')
    run_client = client.run('run-123')
    run_client.get = AsyncMock(side_effect=AssertionError('run.get() should not be called'))  # type: ignore[method-assign]
    custom_logger = logging.getLogger('test.custom.streamed.async')

    streamed_log = await run_client.get_streamed_log(to_logger=custom_logger)

    assert streamed_log._to_logger is custom_logger
    run_client.get.assert_not_awaited()


async def test_async_get_streamed_log_fetches_metadata_when_logger_is_none() -> None:
    client = ApifyClientAsync('test-token')
    run_client = client.run('run-123')
    run_client.get = AsyncMock(return_value=SimpleNamespace(id='run-123', act_id='actor-456'))  # type: ignore[method-assign]
    actor_client = Mock()
    actor_client.get = AsyncMock(return_value=SimpleNamespace(name='my-actor'))
    run_client._client_registry.actor_client = Mock(return_value=actor_client)  # type: ignore[method-assign]

    streamed_log = await run_client.get_streamed_log()

    assert streamed_log._to_logger.name == 'apify.my-actor runId:run-123'
    run_client.get.assert_awaited_once_with(timeout='long')
    actor_client.get.assert_awaited_once_with(timeout='long')


async def test_async_get_status_message_watcher_skips_fetch_when_logger_provided() -> None:
    client = ApifyClientAsync('test-token')
    run_client = client.run('run-123')
    run_client.get = AsyncMock(side_effect=AssertionError('run.get() should not be called'))  # type: ignore[method-assign]
    custom_logger = logging.getLogger('test.custom.watcher.async')

    watcher = await run_client.get_status_message_watcher(to_logger=custom_logger)

    assert watcher._to_logger is custom_logger
    run_client.get.assert_not_awaited()


async def test_async_get_status_message_watcher_fetches_metadata_when_logger_is_none() -> None:
    client = ApifyClientAsync('test-token')
    run_client = client.run('run-123')
    run_client.get = AsyncMock(return_value=SimpleNamespace(id='run-123', act_id='actor-456'))  # type: ignore[method-assign]
    actor_client = Mock()
    actor_client.get = AsyncMock(return_value=SimpleNamespace(name='my-actor'))
    run_client._client_registry.actor_client = Mock(return_value=actor_client)  # type: ignore[method-assign]

    watcher = await run_client.get_status_message_watcher()

    assert watcher._to_logger.name == 'apify.my-actor runId:run-123'
    run_client.get.assert_awaited_once_with(timeout='long')
    actor_client.get.assert_awaited_once_with(timeout='long')
