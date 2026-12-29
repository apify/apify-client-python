from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

import pytest
from werkzeug import Request, Response

if TYPE_CHECKING:
    from collections.abc import Callable

    from pytest_httpserver import HTTPServer

    from apify_client import ApifyClient, ApifyClientAsync

pytestmark = pytest.mark.usefixtures('http_client_classes')

_MOCKED_TASK_ID = 'test_task_id'
_TASK_PATH = f'/v2/actor-tasks/{_MOCKED_TASK_ID}'
_TASKS_PATH = '/v2/actor-tasks'

_TASK_RESPONSE = {
    'data': {
        'id': _MOCKED_TASK_ID,
        'userId': 'test_user_id',
        'actId': 'test_actor_id',
        'name': 'test-task',
        'createdAt': '2026-08-01T10:00:00.000Z',
        'modifiedAt': '2026-08-01T10:00:00.000Z',
    }
}

_FIELDS: dict[str, Any] = {
    'description': 'Scrapes the front page.',
    'max_total_charge_usd': Decimal('2.5'),
}

_EXPECTED_BODY = {
    'description': 'Scrapes the front page.',
    'options': {'maxTotalChargeUsd': 2.5},
}


def capture(captured: list[Request]) -> Callable[[Request], Response]:
    def handler(request: Request) -> Response:
        captured.append(request)
        return Response(json.dumps(_TASK_RESPONSE), status=200, mimetype='application/json')

    return handler


def body_subset(request: Request) -> dict[str, Any]:
    body = json.loads(request.get_data())
    return {key: body[key] for key in _EXPECTED_BODY}


def test_update_sends_description_and_max_total_charge(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`update` sends `description` and nests `max_total_charge_usd` into `options`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    sync_client.task(_MOCKED_TASK_ID).update(**_FIELDS)

    assert len(captured) == 1
    assert body_subset(captured[0]) == _EXPECTED_BODY


async def test_update_sends_description_and_max_total_charge_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Async `update` sends `description` and nests `max_total_charge_usd` into `options`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    await async_client.task(_MOCKED_TASK_ID).update(**_FIELDS)

    assert len(captured) == 1
    assert body_subset(captured[0]) == _EXPECTED_BODY


def test_create_sends_description_and_max_total_charge(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`create` sends `description` and nests `max_total_charge_usd` into `options`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    sync_client.tasks().create(actor_id='test_actor_id', name='test-task', **_FIELDS)

    assert len(captured) == 1
    assert body_subset(captured[0]) == _EXPECTED_BODY


async def test_create_sends_description_and_max_total_charge_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Async `create` sends `description` and nests `max_total_charge_usd` into `options`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    await async_client.tasks().create(actor_id='test_actor_id', name='test-task', **_FIELDS)

    assert len(captured) == 1
    assert body_subset(captured[0]) == _EXPECTED_BODY


_SERVER_EXPECTED_BODY = {'actorStandby': {'build': 'beta', 'idleTimeoutSecs': 90}}


def server_body(request: Request) -> dict[str, Any]:
    body = json.loads(request.get_data())
    return {'actorStandby': body['actorStandby']}


def test_update_sends_server_fields(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`update` nests the `server_*` arguments into `actorStandby`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    sync_client.task(_MOCKED_TASK_ID).update(server_build='beta', server_idle_timeout=timedelta(seconds=90))

    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


async def test_update_sends_server_fields_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    """Async `update` nests the `server_*` arguments into `actorStandby`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    await async_client.task(_MOCKED_TASK_ID).update(server_build='beta', server_idle_timeout=timedelta(seconds=90))

    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


def test_update_deprecated_standby_args_are_aliases(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """The deprecated `actor_standby_*` arguments of `update` warn at the caller and are sent as `server_*`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    with pytest.warns(DeprecationWarning, match='argument is deprecated') as record:
        sync_client.task(_MOCKED_TASK_ID).update(
            actor_standby_build='beta', actor_standby_idle_timeout=timedelta(seconds=90)
        )

    assert [warning.filename for warning in record] == [__file__, __file__]
    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


async def test_update_deprecated_standby_args_are_aliases_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """The deprecated `actor_standby_*` arguments of async `update` warn at the caller and are sent as `server_*`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    with pytest.warns(DeprecationWarning, match='argument is deprecated') as record:
        await async_client.task(_MOCKED_TASK_ID).update(
            actor_standby_build='beta', actor_standby_idle_timeout=timedelta(seconds=90)
        )

    assert [warning.filename for warning in record] == [__file__, __file__]
    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


def test_create_sends_server_fields(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`create` nests the `server_*` arguments into `actorStandby`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    sync_client.tasks().create(
        actor_id='test_actor_id', name='test-task', server_build='beta', server_idle_timeout=timedelta(seconds=90)
    )

    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


async def test_create_sends_server_fields_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    """Async `create` nests the `server_*` arguments into `actorStandby`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    await async_client.tasks().create(
        actor_id='test_actor_id', name='test-task', server_build='beta', server_idle_timeout=timedelta(seconds=90)
    )

    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


def test_create_deprecated_standby_args_are_aliases(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """The deprecated `actor_standby_*` arguments of `create` warn at the caller and are sent as `server_*`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    with pytest.warns(DeprecationWarning, match='argument is deprecated') as record:
        sync_client.tasks().create(
            actor_id='test_actor_id',
            name='test-task',
            actor_standby_build='beta',
            actor_standby_idle_timeout=timedelta(seconds=90),
        )

    assert [warning.filename for warning in record] == [__file__, __file__]
    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


async def test_create_deprecated_standby_args_are_aliases_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """The deprecated `actor_standby_*` arguments of async `create` warn at the caller and are sent as `server_*`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    with pytest.warns(DeprecationWarning, match='argument is deprecated') as record:
        await async_client.tasks().create(
            actor_id='test_actor_id',
            name='test-task',
            actor_standby_build='beta',
            actor_standby_idle_timeout=timedelta(seconds=90),
        )

    assert [warning.filename for warning in record] == [__file__, __file__]
    assert len(captured) == 1
    assert server_body(captured[0]) == _SERVER_EXPECTED_BODY


_TASK_INPUTS = pytest.mark.parametrize(
    'task_input',
    [
        pytest.param({'startUrls': [{'url': 'https://example.com'}], 'maxCrawlDepth': None}, id='with-null'),
        pytest.param({}, id='empty'),
    ],
)


@_TASK_INPUTS
def test_update_sends_task_input_as_given(
    httpserver: HTTPServer, sync_client: ApifyClient, task_input: dict[str, Any]
) -> None:
    """`update` sends `task_input` as given, keeping its `None` values, like `update_input`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    sync_client.task(_MOCKED_TASK_ID).update(task_input=task_input)

    assert len(captured) == 1
    assert json.loads(captured[0].get_data()) == {'input': task_input}


@_TASK_INPUTS
async def test_update_sends_task_input_as_given_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync, task_input: dict[str, Any]
) -> None:
    """Async `update` sends `task_input` as given, keeping its `None` values, like `update_input`."""
    captured: list[Request] = []
    httpserver.expect_request(_TASK_PATH, method='PUT').respond_with_handler(capture(captured))

    await async_client.task(_MOCKED_TASK_ID).update(task_input=task_input)

    assert len(captured) == 1
    assert json.loads(captured[0].get_data()) == {'input': task_input}


@_TASK_INPUTS
def test_create_sends_task_input_as_given(
    httpserver: HTTPServer, sync_client: ApifyClient, task_input: dict[str, Any]
) -> None:
    """`create` sends `task_input` as given, keeping its `None` values."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    sync_client.tasks().create(actor_id='test_actor_id', name='test-task', task_input=task_input)

    assert len(captured) == 1
    assert json.loads(captured[0].get_data()) == {
        'actId': 'test_actor_id',
        'name': 'test-task',
        'input': task_input,
    }


@_TASK_INPUTS
async def test_create_sends_task_input_as_given_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync, task_input: dict[str, Any]
) -> None:
    """Async `create` sends `task_input` as given, keeping its `None` values."""
    captured: list[Request] = []
    httpserver.expect_request(_TASKS_PATH, method='POST').respond_with_handler(capture(captured))

    await async_client.tasks().create(actor_id='test_actor_id', name='test-task', task_input=task_input)

    assert len(captured) == 1
    assert json.loads(captured[0].get_data()) == {
        'actId': 'test_actor_id',
        'name': 'test-task',
        'input': task_input,
    }
