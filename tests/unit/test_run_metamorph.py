from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from werkzeug import Request, Response

if TYPE_CHECKING:
    from collections.abc import Callable

    from pytest_httpserver import HTTPServer

    from apify_client import ApifyClient, ApifyClientAsync

pytestmark = pytest.mark.usefixtures('http_client_classes')

_RUN_ID = 'test_run_id'
_METAMORPH_PATH = f'/v2/actor-runs/{_RUN_ID}/metamorph'

_RUN_RESPONSE = {
    'data': {
        'id': _RUN_ID,
        'actId': 'target_actor_id',
        'userId': 'test_user_id',
        'startedAt': '2026-01-01T00:00:00.000Z',
        'status': 'RUNNING',
        'meta': {'origin': 'API'},
        'stats': {},
        'options': {'build': 'latest', 'timeoutSecs': 300, 'memoryMbytes': 1024, 'diskMbytes': 2048},
        'buildId': 'test_build_id',
        'defaultKeyValueStoreId': 'test_kvs_id',
        'defaultDatasetId': 'test_dataset_id',
        'defaultRequestQueueId': 'test_rq_id',
    }
}


def capture(captured: list[Request]) -> Callable[[Request], Response]:
    def handler(request: Request) -> Response:
        captured.append(request)
        return Response(json.dumps(_RUN_RESPONSE), status=200, mimetype='application/json')

    return handler


def test_metamorph_without_input_sends_no_body(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """Without `run_input`, the metamorph request has no body and no content type."""
    captured: list[Request] = []
    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture(captured))

    sync_client.run(_RUN_ID).metamorph(target_actor_id='target_actor_id')

    assert len(captured) == 1
    assert captured[0].args.to_dict() == {'targetActorId': 'target_actor_id'}
    assert 'content-type' not in captured[0].headers
    assert captured[0].get_data() == b''


async def test_metamorph_without_input_sends_no_body_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Without `run_input`, the async metamorph request has no body and no content type."""
    captured: list[Request] = []
    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture(captured))

    await async_client.run(_RUN_ID).metamorph(target_actor_id='target_actor_id')

    assert len(captured) == 1
    assert captured[0].args.to_dict() == {'targetActorId': 'target_actor_id'}
    assert 'content-type' not in captured[0].headers
    assert captured[0].get_data() == b''


def test_metamorph_sends_input_as_json(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """A `run_input` dict is sent as the JSON body of the metamorph request."""
    captured: list[Request] = []
    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture(captured))

    sync_client.run(_RUN_ID).metamorph(target_actor_id='target_actor_id', run_input={'foo': 'bar'})

    assert len(captured) == 1
    assert captured[0].headers['content-type'] == 'application/json; charset=utf-8'
    assert json.loads(captured[0].get_data()) == {'foo': 'bar'}


async def test_metamorph_sends_input_as_json_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    """A `run_input` dict is sent as the JSON body of the async metamorph request."""
    captured: list[Request] = []
    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture(captured))

    await async_client.run(_RUN_ID).metamorph(target_actor_id='target_actor_id', run_input={'foo': 'bar'})

    assert len(captured) == 1
    assert captured[0].headers['content-type'] == 'application/json; charset=utf-8'
    assert json.loads(captured[0].get_data()) == {'foo': 'bar'}
