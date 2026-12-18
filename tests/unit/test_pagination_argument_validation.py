from __future__ import annotations

import inspect
from datetime import timedelta
from typing import TYPE_CHECKING, Any

import pytest

from apify_client import ApifyClient, ApifyClientAsync

if TYPE_CHECKING:
    from collections.abc import Callable

    from pytest_httpserver import HTTPServer

# Each entry is (case name, sub-client getter, method name, required extra arguments, pagination arguments it takes).
_METHODS: list[tuple[str, Callable[[Any], Any], str, dict[str, Any], tuple[str, ...]]] = [
    ('actors.list', lambda client: client.actors(), 'list', {}, ('limit', 'offset')),
    ('actors.iterate', lambda client: client.actors(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('builds.list', lambda client: client.builds(), 'list', {}, ('limit', 'offset')),
    ('builds.iterate', lambda client: client.builds(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('datasets.list', lambda client: client.datasets(), 'list', {}, ('limit', 'offset')),
    ('datasets.iterate', lambda client: client.datasets(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('key_value_stores.list', lambda client: client.key_value_stores(), 'list', {}, ('limit', 'offset')),
    (
        'key_value_stores.iterate',
        lambda client: client.key_value_stores(),
        'iterate',
        {},
        ('limit', 'offset', 'chunk_size'),
    ),
    ('request_queues.list', lambda client: client.request_queues(), 'list', {}, ('limit', 'offset')),
    (
        'request_queues.iterate',
        lambda client: client.request_queues(),
        'iterate',
        {},
        ('limit', 'offset', 'chunk_size'),
    ),
    ('runs.list', lambda client: client.runs(), 'list', {}, ('limit', 'offset')),
    ('runs.iterate', lambda client: client.runs(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('schedules.list', lambda client: client.schedules(), 'list', {}, ('limit', 'offset')),
    ('schedules.iterate', lambda client: client.schedules(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('tasks.list', lambda client: client.tasks(), 'list', {}, ('limit', 'offset')),
    ('tasks.iterate', lambda client: client.tasks(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('webhooks.list', lambda client: client.webhooks(), 'list', {}, ('limit', 'offset')),
    ('webhooks.iterate', lambda client: client.webhooks(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('webhook_dispatches.list', lambda client: client.webhook_dispatches(), 'list', {}, ('limit', 'offset')),
    (
        'webhook_dispatches.iterate',
        lambda client: client.webhook_dispatches(),
        'iterate',
        {},
        ('limit', 'offset', 'chunk_size'),
    ),
    ('store.list', lambda client: client.store(), 'list', {}, ('limit', 'offset')),
    ('store.iterate', lambda client: client.store(), 'iterate', {}, ('limit', 'offset', 'chunk_size')),
    ('store.search', lambda client: client.store(), 'search', {'search': 'web scraper'}, ('limit',)),
    ('dataset.list_items', lambda client: client.dataset('test_dataset_id'), 'list_items', {}, ('limit', 'offset')),
    (
        'dataset.iterate_items',
        lambda client: client.dataset('test_dataset_id'),
        'iterate_items',
        {},
        ('limit', 'offset', 'chunk_size'),
    ),
    (
        'dataset.get_items_as_bytes',
        lambda client: client.dataset('test_dataset_id'),
        'get_items_as_bytes',
        {},
        ('limit', 'offset'),
    ),
    (
        'dataset.stream_items',
        lambda client: client.dataset('test_dataset_id'),
        'stream_items',
        {},
        ('limit', 'offset'),
    ),
    (
        'dataset.create_items_public_url',
        lambda client: client.dataset('test_dataset_id'),
        'create_items_public_url',
        {},
        ('limit', 'offset'),
    ),
    ('key_value_store.list_keys', lambda client: client.key_value_store('test_kvs_id'), 'list_keys', {}, ('limit',)),
    (
        'key_value_store.iterate_keys',
        lambda client: client.key_value_store('test_kvs_id'),
        'iterate_keys',
        {},
        ('limit', 'chunk_size'),
    ),
    (
        'key_value_store.create_keys_public_url',
        lambda client: client.key_value_store('test_kvs_id'),
        'create_keys_public_url',
        {},
        ('limit',),
    ),
    ('request_queue.list_head', lambda client: client.request_queue('test_rq_id'), 'list_head', {}, ('limit',)),
    (
        'request_queue.list_and_lock_head',
        lambda client: client.request_queue('test_rq_id'),
        'list_and_lock_head',
        {'lock_duration': timedelta(seconds=60)},
        ('limit',),
    ),
    (
        'request_queue.list_requests',
        lambda client: client.request_queue('test_rq_id'),
        'list_requests',
        {},
        ('limit',),
    ),
    (
        'request_queue.iterate_requests',
        lambda client: client.request_queue('test_rq_id'),
        'iterate_requests',
        {},
        ('limit', 'chunk_size'),
    ),
    (
        'run.iterate_dataset_items',
        lambda client: client.run('test_run_id'),
        'iterate_dataset_items',
        {},
        ('limit', 'offset', 'chunk_size'),
    ),
]

_CASES = [
    pytest.param(get_sub_client, method_name, extra_kwargs, argument, id=f'{case_name}-{argument}')
    for case_name, get_sub_client, method_name, extra_kwargs, arguments in _METHODS
    for argument in arguments
]


@pytest.fixture
def api_url(httpserver: HTTPServer) -> str:
    """The URL of a mock server that answers any request with an error, so a missed check fails fast."""
    return httpserver.url_for('/').rstrip('/')


def _run_sync(result: Any) -> None:
    """Drive a method result far enough to run its body: enter a context manager or take an iterator's first item."""
    if hasattr(result, '__enter__'):
        with result:
            pass
    elif hasattr(result, '__next__'):
        next(result, None)


async def _run_async(result: Any) -> None:
    """Async counterpart of `_run_sync`, which also awaits coroutines."""
    if inspect.isawaitable(result):
        await result
    elif hasattr(result, '__aenter__'):
        async with result:
            pass
    elif hasattr(result, '__anext__'):
        await anext(result, None)


@pytest.mark.parametrize(('get_sub_client', 'method_name', 'extra_kwargs', 'argument'), _CASES)
def test_negative_pagination_argument_is_rejected_sync(
    *,
    api_url: str,
    get_sub_client: Callable[[Any], Any],
    method_name: str,
    extra_kwargs: dict[str, Any],
    argument: str,
) -> None:
    """A negative `limit`, `offset` or `chunk_size` raises `ValueError` naming the argument, before any request."""
    client = ApifyClient(token='test_token', api_url=api_url, max_retries=0)
    method = getattr(get_sub_client(client), method_name)

    with pytest.raises(ValueError, match=f'{argument} must not be negative, got -1'):
        _run_sync(method(**extra_kwargs, **{argument: -1}))


@pytest.mark.parametrize(('get_sub_client', 'method_name', 'extra_kwargs', 'argument'), _CASES)
async def test_negative_pagination_argument_is_rejected_async(
    *,
    api_url: str,
    get_sub_client: Callable[[Any], Any],
    method_name: str,
    extra_kwargs: dict[str, Any],
    argument: str,
) -> None:
    """A negative `limit`, `offset` or `chunk_size` raises `ValueError` naming the argument, before any request."""
    client = ApifyClientAsync(token='test_token', api_url=api_url, max_retries=0)
    method = getattr(get_sub_client(client), method_name)

    with pytest.raises(ValueError, match=f'{argument} must not be negative, got -1'):
        await _run_async(method(**extra_kwargs, **{argument: -1}))
