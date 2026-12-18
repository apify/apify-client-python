from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from werkzeug import Request, Response

from apify_client import ApifyClient, ApifyClientAsync

if TYPE_CHECKING:
    from pytest_httpserver import HTTPServer

pytestmark = pytest.mark.usefixtures('http_client_classes')

_MOCKED_RUN_ID = 'test_run_id'
_TARGET_ACTOR_ID = 'test_target_actor_id'
_METAMORPH_PATH = f'/v2/actor-runs/{_MOCKED_RUN_ID}/metamorph'


def _create_minimal_run_response() -> dict:
    """Create minimal valid Run response for testing."""
    return {
        'data': {
            'id': _MOCKED_RUN_ID,
            'actId': _TARGET_ACTOR_ID,
            'userId': 'test_user_id',
            'startedAt': '2019-11-30T07:34:24.202Z',
            'finishedAt': '2019-12-12T09:30:12.202Z',
            'status': 'RUNNING',
            'statusMessage': 'Running',
            'isStatusMessageTerminal': False,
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
    }


@pytest.mark.parametrize(
    'content_type',
    [
        pytest.param(None, id='no-content-type'),
        pytest.param('text/plain', id='non-json-content-type'),
    ],
)
def test_run_metamorph_sends_no_body_for_missing_input_sync(httpserver: HTTPServer, content_type: str | None) -> None:
    """A missing run input is sent as no body, with a `Content-Type` header only when one is passed."""
    captured_requests: list[Request] = []

    def capture_request(request: Request) -> Response:
        captured_requests.append(request)
        return Response(response=json.dumps(_create_minimal_run_response()), status=200, mimetype='application/json')

    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture_request)
    client = ApifyClient(token='test_token', api_url=httpserver.url_for('/').removesuffix('/'))

    client.run(_MOCKED_RUN_ID).metamorph(target_actor_id=_TARGET_ACTOR_ID, content_type=content_type)

    assert len(captured_requests) == 1
    assert captured_requests[0].headers.get('content-type') == content_type
    assert captured_requests[0].get_data() == b''


@pytest.mark.parametrize(
    'content_type',
    [
        pytest.param(None, id='no-content-type'),
        pytest.param('text/plain', id='non-json-content-type'),
    ],
)
async def test_run_metamorph_sends_no_body_for_missing_input_async(
    httpserver: HTTPServer, content_type: str | None
) -> None:
    """A missing run input is sent as no body, with a `Content-Type` header only when one is passed."""
    captured_requests: list[Request] = []

    def capture_request(request: Request) -> Response:
        captured_requests.append(request)
        return Response(response=json.dumps(_create_minimal_run_response()), status=200, mimetype='application/json')

    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture_request)
    client = ApifyClientAsync(token='test_token', api_url=httpserver.url_for('/').removesuffix('/'))

    await client.run(_MOCKED_RUN_ID).metamorph(target_actor_id=_TARGET_ACTOR_ID, content_type=content_type)

    assert len(captured_requests) == 1
    assert captured_requests[0].headers.get('content-type') == content_type
    assert captured_requests[0].get_data() == b''


def test_run_metamorph_sends_input_as_json_sync(httpserver: HTTPServer) -> None:
    """A `run_input` dict is sent as the JSON body of the metamorph request."""
    captured_requests: list[Request] = []

    def capture_request(request: Request) -> Response:
        captured_requests.append(request)
        return Response(response=json.dumps(_create_minimal_run_response()), status=200, mimetype='application/json')

    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture_request)
    client = ApifyClient(token='test_token', api_url=httpserver.url_for('/').removesuffix('/'))

    client.run(_MOCKED_RUN_ID).metamorph(target_actor_id=_TARGET_ACTOR_ID, run_input={'foo': 'bar'})

    assert len(captured_requests) == 1
    assert captured_requests[0].headers['content-type'] == 'application/json; charset=utf-8'
    assert json.loads(captured_requests[0].get_data()) == {'foo': 'bar'}


async def test_run_metamorph_sends_input_as_json_async(httpserver: HTTPServer) -> None:
    """A `run_input` dict is sent as the JSON body of the metamorph request."""
    captured_requests: list[Request] = []

    def capture_request(request: Request) -> Response:
        captured_requests.append(request)
        return Response(response=json.dumps(_create_minimal_run_response()), status=200, mimetype='application/json')

    httpserver.expect_request(_METAMORPH_PATH, method='POST').respond_with_handler(capture_request)
    client = ApifyClientAsync(token='test_token', api_url=httpserver.url_for('/').removesuffix('/'))

    await client.run(_MOCKED_RUN_ID).metamorph(target_actor_id=_TARGET_ACTOR_ID, run_input={'foo': 'bar'})

    assert len(captured_requests) == 1
    assert captured_requests[0].headers['content-type'] == 'application/json; charset=utf-8'
    assert json.loads(captured_requests[0].get_data()) == {'foo': 'bar'}
