from __future__ import annotations

import copy
import json
import pickle
from typing import TYPE_CHECKING, Any
from unittest.mock import Mock

import pydantic
import pytest
from pydantic_core import PydanticCustomError
from werkzeug import Response

from apify_client import ApifyClient, ApifyClientAsync
from apify_client._models import UserPublicInfo
from apify_client._utils.http import validate_response
from apify_client.errors import (
    ApifyApiError,
    ApifyClientError,
    ConflictError,
    ForbiddenError,
    InvalidRequestError,
    InvalidResponseBodyError,
    NotFoundError,
    RateLimitError,
    ResponseValidationError,
    ServerError,
    UnauthorizedError,
)
from apify_client.http_clients import HttpClient

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from pytest_httpserver import HTTPServer
    from werkzeug import Request

    from apify_client.http_clients import HttpClientAsync

pytestmark = pytest.mark.usefixtures('http_client_classes')

_TEST_PATH = '/errors'
_EXPECTED_MESSAGE = 'some_message'
_EXPECTED_TYPE = 'some_type'
_EXPECTED_DATA = {
    'invalidItems': {'0': ["should have required property 'name'"], '1': ["should have required property 'name'"]}
}

RAW_ERROR = (
    b'{\n'
    b'  "error": {\n'
    b'    "type": "insufficient-permissions",\n'
    b'    "message": "Insufficient permissions for the Actor run. Make sure you\''
    b're passing a correct API token and that it has the required permissions."\n'
    b'  }\n'
    b'}'
)

_DATASET_FIXTURE = {
    'id': 'ds-1',
    'userId': 'u-1',
    'createdAt': '2026-01-01T00:00:00.000Z',
    'modifiedAt': '2026-01-01T00:00:00.000Z',
    'accessedAt': '2026-01-01T00:00:00.000Z',
    'itemCount': 0,
    'cleanItemCount': 0,
    'consoleUrl': 'https://console.apify.com/storage/datasets/ds-1',
}

# Singleton sub-path endpoints — fetch a fixed path under an ID-identified parent (e.g. /schedules/{id}/log). A 404
# always means the parent is missing, so `NotFoundError` propagates instead of collapsing to `None`.
_SINGLETON_SUBPATH_404_CASES = [
    pytest.param('/v2/schedules/missing/log', 'GET', lambda c: c.schedule('missing').get_log(), id='schedule_get_log'),
    pytest.param('/v2/actor-tasks/missing/input', 'GET', lambda c: c.task('missing').get_input(), id='task_get_input'),
    pytest.param(
        '/v2/datasets/missing/statistics',
        'GET',
        lambda c: c.dataset('missing').get_statistics(),
        id='dataset_get_statistics',
    ),
    pytest.param('/v2/webhooks/missing/test', 'POST', lambda c: c.webhook('missing').test(), id='webhook_test'),
]


def _not_found_body() -> dict:
    return {'error': {'type': 'record-not-found', 'message': 'not found'}}


def streaming_handler(_request: Request) -> Response:
    """Handler for streaming log requests."""
    return Response(
        response=(RAW_ERROR[i : i + 1] for i in range(len(RAW_ERROR))),
        status=403,
        mimetype='application/octet-stream',
        headers={'Content-Length': str(len(RAW_ERROR))},
    )


@pytest.fixture
def test_endpoint(httpserver: HTTPServer) -> str:
    httpserver.expect_request(_TEST_PATH).respond_with_json(
        {'error': {'message': _EXPECTED_MESSAGE, 'type': _EXPECTED_TYPE, 'data': _EXPECTED_DATA}}, status=400
    )
    return str(httpserver.url_for(_TEST_PATH))


def test_client_apify_api_error_with_data(test_endpoint: str, http_client_class: type[HttpClient]) -> None:
    """Test that client correctly throws ApifyApiError with error data from response."""
    client = http_client_class()

    with pytest.raises(ApifyApiError) as exc:
        client.call(method='GET', url=test_endpoint)

    assert exc.value.message == _EXPECTED_MESSAGE
    assert exc.value.type == _EXPECTED_TYPE
    assert exc.value.data == _EXPECTED_DATA


async def test_async_client_apify_api_error_with_data(
    test_endpoint: str, http_client_async_class: type[HttpClientAsync]
) -> None:
    """Test that async client correctly throws ApifyApiError with error data from response."""
    client = http_client_async_class()

    with pytest.raises(ApifyApiError) as exc:
        await client.call(method='GET', url=test_endpoint)

    assert exc.value.message == _EXPECTED_MESSAGE
    assert exc.value.type == _EXPECTED_TYPE
    assert exc.value.data == _EXPECTED_DATA


def test_api_error_identifies_request_without_exposing_query_token(
    httpserver: HTTPServer, http_client_class: type[HttpClient]
) -> None:
    """A failed request reports its method and path but not a token in the query string."""
    httpserver.expect_request('/errors', query_string='token=private-value&limit=1').respond_with_json(
        {'error': {'message': 'not found', 'type': 'record-not-found'}}, status=404
    )
    client = http_client_class()
    with pytest.raises(NotFoundError) as exc:
        client.call(
            method='POST', url=str(httpserver.url_for('/errors')), params={'token': 'private-value', 'limit': 1}
        )

    assert exc.value.path == '/errors'
    assert str(exc.value) == 'POST /errors: not found'
    assert 'private-value' not in str(exc.value)


async def test_async_api_error_identifies_request_without_exposing_query_token(
    httpserver: HTTPServer, http_client_async_class: type[HttpClientAsync]
) -> None:
    """The async request path is available without leaking query credentials."""
    httpserver.expect_request('/errors', query_string='token=private-value').respond_with_json(
        {'error': {'message': 'not found', 'type': 'record-not-found'}}, status=404
    )
    client = http_client_async_class()
    with pytest.raises(NotFoundError) as exc:
        await client.call(method='GET', url=str(httpserver.url_for('/errors')), params={'token': 'private-value'})

    assert exc.value.path == '/errors'
    assert str(exc.value) == 'GET /errors: not found'
    assert 'private-value' not in str(exc.value)


def test_api_error_with_empty_body_names_http_status(
    httpserver: HTTPServer, http_client_class: type[HttpClient]
) -> None:
    """An error response with an empty body names the HTTP status and the failed request."""
    httpserver.expect_request('/empty-error').respond_with_data(b'', status=502)
    client = http_client_class(max_retries=0)
    with pytest.raises(ServerError) as exc:
        client.call(method='GET', url=str(httpserver.url_for('/empty-error')))

    assert exc.value.message == 'Unexpected error (HTTP 502)'
    assert str(exc.value) == 'GET /empty-error: Unexpected error (HTTP 502)'


def test_client_apify_api_error_streamed(httpserver: HTTPServer, http_client_class: type[HttpClient]) -> None:
    """Test that client correctly throws ApifyApiError when the response has stream."""

    error = json.loads(RAW_ERROR.decode())

    client = http_client_class()

    httpserver.expect_request('/stream_error').respond_with_handler(streaming_handler)

    with pytest.raises(ApifyApiError) as exc:
        client.call(method='GET', url=httpserver.url_for('/stream_error'), stream=True)

    assert exc.value.message == error['error']['message']
    assert exc.value.type == error['error']['type']


async def test_async_client_apify_api_error_streamed(
    httpserver: HTTPServer, http_client_async_class: type[HttpClientAsync]
) -> None:
    """Test that async client correctly throws ApifyApiError when the response has stream."""

    error = json.loads(RAW_ERROR.decode())

    client = http_client_async_class()

    httpserver.expect_request('/stream_error').respond_with_handler(streaming_handler)

    with pytest.raises(ApifyApiError) as exc:
        await client.call(method='GET', url=httpserver.url_for('/stream_error'), stream=True)

    assert exc.value.message == error['error']['message']
    assert exc.value.type == error['error']['type']


def test_apify_api_error_dispatches_to_subclass_for_known_status(
    httpserver: HTTPServer, http_client_class: type[HttpClient]
) -> None:
    """Mapped HTTP status codes dispatch to their matching subclass."""
    httpserver.expect_request('/dispatch').respond_with_json(
        {'error': {'type': 'record-not-found', 'message': 'nope'}}, status=404
    )
    client = http_client_class()

    with pytest.raises(NotFoundError) as exc:
        client.call(method='GET', url=str(httpserver.url_for('/dispatch')))

    # Still an ApifyApiError, so legacy `except` handlers keep working.
    assert isinstance(exc.value, ApifyApiError)
    assert exc.value.status_code == 404
    assert exc.value.type == 'record-not-found'


def test_apify_api_error_dispatches_streamed_response(
    httpserver: HTTPServer, http_client_class: type[HttpClient]
) -> None:
    """Dispatch works even when the response body comes in as a stream (403 → ForbiddenError)."""
    httpserver.expect_request('/stream_dispatch').respond_with_handler(streaming_handler)
    client = http_client_class()

    with pytest.raises(ForbiddenError) as exc:
        client.call(method='GET', url=httpserver.url_for('/stream_dispatch'), stream=True)

    assert isinstance(exc.value, ApifyApiError)
    assert exc.value.status_code == 403
    assert exc.value.type == 'insufficient-permissions'


def test_apify_api_error_dispatches_5xx_to_server_error(
    httpserver: HTTPServer, http_client_class: type[HttpClient]
) -> None:
    """Any 5xx status falls under the ServerError subclass."""
    httpserver.expect_request('/server_error').respond_with_json(
        {'error': {'type': 'internal-error', 'message': 'boom'}}, status=503
    )
    client = http_client_class(max_retries=0)

    with pytest.raises(ServerError) as exc:
        client.call(method='GET', url=str(httpserver.url_for('/server_error')))

    assert isinstance(exc.value, ApifyApiError)
    assert exc.value.status_code == 503


def test_max_retries_zero_makes_single_attempt(httpserver: HTTPServer) -> None:
    """With `max_retries=0`, a retryable server error is requested once and raised as `ServerError`."""
    httpserver.expect_request('/v2/datasets/ds-1').respond_with_json(
        {'error': {'type': 'internal-error', 'message': 'boom'}}, status=500
    )
    client = ApifyClient(token='test', api_url=httpserver.url_for('/').removesuffix('/'), max_retries=0)

    with pytest.raises(ServerError):
        client.dataset('ds-1').get()

    assert len(httpserver.log) == 1


async def test_max_retries_zero_makes_single_attempt_async(httpserver: HTTPServer) -> None:
    """With `max_retries=0`, a retryable server error is requested once and raised as `ServerError`."""
    httpserver.expect_request('/v2/datasets/ds-1').respond_with_json(
        {'error': {'type': 'internal-error', 'message': 'boom'}}, status=500
    )
    client = ApifyClientAsync(token='test', api_url=httpserver.url_for('/').removesuffix('/'), max_retries=0)

    with pytest.raises(ServerError):
        await client.dataset('ds-1').get()

    assert len(httpserver.log) == 1


def test_apify_api_error_falls_back_for_unmapped_status(
    httpserver: HTTPServer, http_client_class: type[HttpClient]
) -> None:
    """Statuses without a dedicated subclass fall back to the base ApifyApiError."""
    httpserver.expect_request('/unmapped').respond_with_json(
        {'error': {'type': 'whatever', 'message': 'nope'}}, status=418
    )
    client = http_client_class()

    with pytest.raises(ApifyApiError) as exc:
        client.call(method='GET', url=str(httpserver.url_for('/unmapped')))

    assert type(exc.value) is ApifyApiError
    assert exc.value.status_code == 418
    assert exc.value.type == 'whatever'


@pytest.mark.parametrize(
    ('status_code', 'expected_cls'),
    [
        pytest.param(400, InvalidRequestError, id='400 → InvalidRequestError'),
        pytest.param(401, UnauthorizedError, id='401 → UnauthorizedError'),
        pytest.param(403, ForbiddenError, id='403 → ForbiddenError'),
        pytest.param(404, NotFoundError, id='404 → NotFoundError'),
        pytest.param(409, ConflictError, id='409 → ConflictError'),
        pytest.param(429, RateLimitError, id='429 → RateLimitError'),
    ],
)
def test_apify_api_error_dispatches_all_mapped_statuses(
    httpserver: HTTPServer,
    http_client_class: type[HttpClient],
    status_code: int,
    expected_cls: type[ApifyApiError],
) -> None:
    """Every status in `_STATUS_TO_CLASS` dispatches to its matching subclass."""
    httpserver.expect_request('/dispatch_all').respond_with_json(
        {'error': {'type': 'some-type', 'message': 'msg'}}, status=status_code
    )
    # `max_retries=0` keeps retryable statuses (429) from being retried.
    client = http_client_class(max_retries=0)

    with pytest.raises(expected_cls) as exc:
        client.call(method='GET', url=str(httpserver.url_for('/dispatch_all')))

    assert type(exc.value) is expected_cls
    assert isinstance(exc.value, ApifyApiError)
    assert exc.value.status_code == status_code


def test_apify_api_error_subclass_constructed_directly_keeps_its_class() -> None:
    """Only `ApifyApiError` itself dispatches - a subclass constructed directly is never re-dispatched by status."""
    response = Mock()
    response.status_code = 404
    response.json.return_value = {'error': {'type': 'record-not-found', 'message': 'nope'}}

    # 404 maps to `NotFoundError`, but the explicit class must win over the status.
    error = ServerError(response, 1)

    assert type(error) is ServerError
    assert error.status_code == 404
    assert error.type == 'record-not-found'


def test_apify_api_error_without_url_keeps_plain_message() -> None:
    """An error constructed without a URL has no `path` and its text is just the message."""
    response = Mock()
    response.status_code = 404
    response.json.return_value = {'error': {'type': 'record-not-found', 'message': 'nope'}}

    error = ApifyApiError(response, 1, method='GET')

    assert error.path is None
    assert str(error) == 'nope'


def test_apify_api_error_with_empty_message_falls_back_to_status() -> None:
    """An error payload with an empty `message` falls back to the HTTP status message."""
    response = Mock()
    response.status_code = 400
    response.text = '{"error": {"type": "invalid-input", "message": ""}}'
    response.json.return_value = {'error': {'type': 'invalid-input', 'message': ''}}

    error = ApifyApiError(response, 1, method='GET')

    assert error.message == f'Unexpected error (HTTP 400): {response.text}'


def test_apify_api_error_falls_back_for_unparsable_body(
    httpserver: HTTPServer, http_client_class: type[HttpClient]
) -> None:
    """When the body can't be parsed, status-based dispatch still applies and `.type` is None."""
    httpserver.expect_request('/unparsable').respond_with_data('<not json>', status=418, content_type='text/html')
    client = http_client_class(max_retries=0)

    with pytest.raises(ApifyApiError) as exc:
        client.call(method='GET', url=str(httpserver.url_for('/unparsable')))

    assert type(exc.value) is ApifyApiError
    assert exc.value.type is None
    assert exc.value.message == 'Unexpected error (HTTP 418): <not json>'


def test_get_raises_invalid_response_body_error_on_malformed_json(
    httpserver: HTTPServer, sync_client: ApifyClient
) -> None:
    """A successful response whose body is not valid JSON raises `InvalidResponseBodyError`."""
    httpserver.expect_request('/v2/datasets/ds-1').respond_with_data(b'{"data": ', content_type='application/json')
    with pytest.raises(InvalidResponseBodyError):
        sync_client.dataset('ds-1').get()


async def test_get_raises_invalid_response_body_error_on_malformed_json_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """A successful response whose body is not valid JSON raises `InvalidResponseBodyError`."""
    httpserver.expect_request('/v2/datasets/ds-1').respond_with_data(b'{"data": ', content_type='application/json')
    with pytest.raises(InvalidResponseBodyError):
        await async_client.dataset('ds-1').get()


def test_get_raises_response_validation_error_on_mismatched_body(
    httpserver: HTTPServer, sync_client: ApifyClient
) -> None:
    """A response body that does not match the model raises `ResponseValidationError` naming the request."""
    httpserver.expect_request('/v2/datasets/ds-1').respond_with_json({'data': {'id': 'ds-1'}})
    with pytest.raises(ResponseValidationError) as exc_info:
        sync_client.dataset('ds-1').get()

    error = exc_info.value
    assert isinstance(error, ApifyClientError)
    assert isinstance(error, pydantic.ValidationError)
    assert isinstance(error.__cause__, pydantic.ValidationError)
    assert error.errors() == error.__cause__.errors()
    assert error.http_method == 'GET'
    assert error.path == '/v2/datasets/ds-1'
    assert str(error).startswith('GET /v2/datasets/ds-1: ')


async def test_get_raises_response_validation_error_on_mismatched_body_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """A response body that does not match the model raises `ResponseValidationError` naming the request."""
    httpserver.expect_request('/v2/datasets/ds-1').respond_with_json({'data': {'id': 'ds-1'}})
    with pytest.raises(ResponseValidationError) as exc_info:
        await async_client.dataset('ds-1').get()

    assert exc_info.value.http_method == 'GET'
    assert exc_info.value.path == '/v2/datasets/ds-1'


def test_request_input_validation_raises_plain_validation_error(sync_client: ApifyClient) -> None:
    """Invalid request input raises a plain `pydantic.ValidationError` before any request is sent."""
    with pytest.raises(pydantic.ValidationError) as exc_info:
        sync_client.request_queue('rq-1').add_request({'url': 'https://example.com'})  # ty: ignore[invalid-argument-type]

    assert not isinstance(exc_info.value, ResponseValidationError)


class EmailModel(pydantic.BaseModel):
    email: pydantic.EmailStr


class CustomErrorModel(pydantic.BaseModel):
    value: int

    @pydantic.field_validator('value')
    @classmethod
    def reject_all(cls, value: int) -> int:
        raise PydanticCustomError('custom_error', 'Value {value} is rejected', {'value': value})


@pytest.mark.parametrize(
    ('model', 'data'),
    [
        pytest.param(EmailModel, {'email': 'not-an-email'}, id='value error without exception in context'),
        pytest.param(CustomErrorModel, {'value': 1}, id='custom error type'),
    ],
)
def test_response_validation_error_keeps_errors_pydantic_cannot_rebuild(
    model: type[pydantic.BaseModel], data: dict
) -> None:
    """Field errors that `from_exception_data` rejects keep their type, location, and message."""
    with pytest.raises(pydantic.ValidationError) as original:
        model.model_validate(data)
    with pytest.raises(ResponseValidationError) as exc_info:
        validate_response(model, data)

    expected = [(error['type'], error['loc'], error['msg']) for error in original.value.errors()]
    assert [(error['type'], error['loc'], error['msg']) for error in exc_info.value.errors()] == expected


@pytest.mark.parametrize(
    'duplicate',
    [
        pytest.param(lambda error: pickle.loads(pickle.dumps(error)), id='pickle'),
        pytest.param(copy.copy, id='copy'),
    ],
)
def test_response_validation_error_keeps_request_when_duplicated(
    duplicate: Callable[[ResponseValidationError], ResponseValidationError],
) -> None:
    """A pickled or copied `ResponseValidationError` keeps its request and its field errors."""
    with pytest.raises(pydantic.ValidationError) as original:
        EmailModel.model_validate({})
    error = ResponseValidationError.from_validation_error(
        original.value, method='GET', url='https://api.apify.com/v2/x'
    )

    duplicated = duplicate(error)

    assert type(duplicated) is ResponseValidationError
    assert (duplicated.http_method, duplicated.path) == ('GET', '/v2/x')
    assert duplicated.errors() == error.errors()
    assert str(duplicated) == str(error)


def test_user_get_falls_back_to_public_info(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """A user response that fails only on a private field is returned as the public info."""
    httpserver.expect_request('/v2/users/me').respond_with_json({'data': {'username': 'u', 'email': 'not-an-email'}})

    user = sync_client.user().get()

    assert isinstance(user, UserPublicInfo)
    assert user.username == 'u'


def test_user_get_reports_private_model_errors(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """A user response that matches neither model reports the mismatches against the private model."""
    httpserver.expect_request('/v2/users/me').respond_with_json({'data': {'email': 'not-an-email'}})

    with pytest.raises(ResponseValidationError) as exc_info:
        sync_client.user().get()

    assert exc_info.value.title == 'UserPrivateInfoResponse'
    assert {error['loc'] for error in exc_info.value.errors()} == {('data', 'username'), ('data', 'email')}


async def test_async_batch_add_requests_keeps_validation_error_cause(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """The error re-raised from an async batch worker keeps the original pydantic error as its cause."""
    httpserver.expect_request('/v2/request-queues/rq-1/requests/batch', method='POST').respond_with_json({'data': {}})

    with pytest.raises(ResponseValidationError) as exc_info:
        await async_client.request_queue('rq-1').batch_add_requests([{'url': 'https://a.com', 'unique_key': 'a'}])

    assert isinstance(exc_info.value.__cause__, pydantic.ValidationError)
    assert not isinstance(exc_info.value.__cause__, ResponseValidationError)


def test_response_validation_error_names_no_request_for_custom_call(
    httpserver: HTTPServer, sync_client: ApifyClient
) -> None:
    """An HTTP client that overrides `call` gives an error without the request an earlier client method sent."""
    httpserver.expect_request('/v2/datasets/ds-1').respond_with_json({'data': _DATASET_FIXTURE})
    sync_client.dataset('ds-1').get()
    http_client = Mock(spec=HttpClient)
    http_client.call.return_value = Mock(json=Mock(return_value={'data': {'id': 'kvs-1'}}))
    custom_client = ApifyClient.with_custom_http_client(token='test', http_client=http_client)

    with pytest.raises(ResponseValidationError) as exc_info:
        custom_client.key_value_store('kvs-1').get()

    assert exc_info.value.http_method is None
    assert exc_info.value.path is None


def test_direct_get_returns_none_on_404(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    httpserver.expect_request('/v2/datasets/missing').respond_with_json(_not_found_body(), status=404)
    assert sync_client.dataset('missing').get() is None


async def test_direct_get_returns_none_on_404_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    httpserver.expect_request('/v2/datasets/missing').respond_with_json(_not_found_body(), status=404)
    assert await async_client.dataset('missing').get() is None


def test_chained_get_raises_on_404(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    httpserver.expect_request('/v2/actor-runs/missing-run/dataset').respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        sync_client.run('missing-run').dataset().get()


async def test_chained_get_raises_on_404_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    httpserver.expect_request('/v2/actor-runs/missing-run/dataset').respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        await async_client.run('missing-run').dataset().get()


def test_actor_last_run_dataset_get_raises_on_404(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """404 covers missing actor, missing last_run, or missing dataset — all three are indistinguishable from the single
    HTTP response (the client only hits the final URL), so `NotFoundError` propagates uniformly.
    """
    httpserver.expect_request('/v2/actors/actor-id/runs/last/dataset').respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        sync_client.actor('actor-id').last_run().dataset().get()


async def test_actor_last_run_dataset_get_raises_on_404_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    httpserver.expect_request('/v2/actors/actor-id/runs/last/dataset').respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        await async_client.actor('actor-id').last_run().dataset().get()


def test_actor_last_run_dataset_get_returns_dataset(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    httpserver.expect_request('/v2/actors/actor-id/runs/last/dataset').respond_with_json({'data': _DATASET_FIXTURE})
    dataset = sync_client.actor('actor-id').last_run().dataset().get()
    assert dataset is not None
    assert dataset.id == 'ds-1'


async def test_actor_last_run_dataset_get_returns_dataset_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    httpserver.expect_request('/v2/actors/actor-id/runs/last/dataset').respond_with_json({'data': _DATASET_FIXTURE})
    dataset = await async_client.actor('actor-id').last_run().dataset().get()
    assert dataset is not None
    assert dataset.id == 'ds-1'


def test_direct_delete_swallows_404(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    httpserver.expect_request('/v2/datasets/missing', method='DELETE').respond_with_json(_not_found_body(), status=404)
    sync_client.dataset('missing').delete()


async def test_direct_delete_swallows_404_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    httpserver.expect_request('/v2/datasets/missing', method='DELETE').respond_with_json(_not_found_body(), status=404)
    await async_client.dataset('missing').delete()


def test_chained_delete_raises_on_404(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    httpserver.expect_request('/v2/actor-runs/missing-run/dataset', method='DELETE').respond_with_json(
        _not_found_body(), status=404
    )
    with pytest.raises(NotFoundError):
        sync_client.run('missing-run').dataset().delete()


async def test_chained_delete_raises_on_404_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    httpserver.expect_request('/v2/actor-runs/missing-run/dataset', method='DELETE').respond_with_json(
        _not_found_body(), status=404
    )
    with pytest.raises(NotFoundError):
        await async_client.run('missing-run').dataset().delete()


def test_direct_log_get_returns_none_on_404(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    httpserver.expect_request('/v2/logs/missing').respond_with_json(_not_found_body(), status=404)
    assert sync_client.log('missing').get() is None


async def test_direct_log_get_returns_none_on_404_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    httpserver.expect_request('/v2/logs/missing').respond_with_json(_not_found_body(), status=404)
    assert await async_client.log('missing').get() is None


def test_chained_log_get_raises_on_404(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    httpserver.expect_request('/v2/actor-runs/missing-run/log').respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        sync_client.run('missing-run').log().get()


async def test_chained_log_get_raises_on_404_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    httpserver.expect_request('/v2/actor-runs/missing-run/log').respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        await async_client.run('missing-run').log().get()


@pytest.mark.parametrize(('path', 'method', 'call'), _SINGLETON_SUBPATH_404_CASES)
def test_singleton_subpath_raises_on_404(
    httpserver: HTTPServer,
    sync_client: ApifyClient,
    path: str,
    method: str,
    call: Callable[[ApifyClient], Any],
) -> None:
    httpserver.expect_request(path, method=method).respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        call(sync_client)


@pytest.mark.parametrize(('path', 'method', 'call'), _SINGLETON_SUBPATH_404_CASES)
async def test_singleton_subpath_raises_on_404_async(
    httpserver: HTTPServer,
    async_client: ApifyClientAsync,
    path: str,
    method: str,
    call: Callable[[ApifyClientAsync], Awaitable[Any]],
) -> None:
    httpserver.expect_request(path, method=method).respond_with_json(_not_found_body(), status=404)
    with pytest.raises(NotFoundError):
        await call(async_client)
