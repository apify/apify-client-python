from __future__ import annotations

import gzip
import inspect
import json
import re
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from unittest.mock import create_autospec
from urllib.parse import urlparse

import pytest
from werkzeug import Request, Response

from .request_contract import actors, others, runs, storages
from .request_contract.case import NO_BODY, UNCHECKED, ExpectedRequest, RequestCase, StubResponse
from apify_client import _resource_clients
from apify_client.http_clients import HttpClient, HttpClientAsync

if TYPE_CHECKING:
    from pytest_httpserver import HTTPServer

    from apify_client import ApifyClient, ApifyClientAsync

CASE_MODULES = [actors, others, runs, storages]

CASES: list[RequestCase] = [case for module in CASE_MODULES for case in module.CASES]

EXCLUDED_METHODS: dict[str, str] = {
    key: reason for module in CASE_MODULES for key, reason in module.EXCLUDED_METHODS.items()
}

EXCLUDED_PARAMS: dict[str, str] = {
    key: reason for module in CASE_MODULES for key, reason in module.EXCLUDED_PARAMS.items()
}

ASYNC_DEFAULTS: dict[str, Any] = {
    # The sync client sends the batches one at a time and rejects any other value.
    'RequestQueueClient.batch_add_requests.max_parallel': 5,
}
"""Parameters whose default differs in the async client, as `Class.method.param`, with the async default."""

DEFAULT_RESPONSE = StubResponse(json={'data': {}})


@dataclass
class SentRequest:
    """A request the local API server received, with the timeout the resource client passed to the HTTP client."""

    method: str
    path: str
    query: dict[str, str]
    body: bytes
    headers: dict[str, str]
    timeout: Any


class ApiRecorder:
    """Serve the stub responses of a case and record the requests it sends."""

    def __init__(self, httpserver: HTTPServer, monkeypatch: pytest.MonkeyPatch, case: RequestCase) -> None:
        self.case = case
        self.requests: list[Request] = []
        httpserver.expect_request(re.compile(r'.*')).respond_with_handler(self.handle)

        self.sync_call = create_autospec(HttpClient.call, side_effect=HttpClient.call)
        self.async_call = create_autospec(HttpClientAsync.call, side_effect=HttpClientAsync.call)
        monkeypatch.setattr(HttpClient, 'call', self.sync_call)
        monkeypatch.setattr(HttpClientAsync, 'call', self.async_call)

    def handle(self, request: Request) -> Response:
        responses = self.case.responses or (DEFAULT_RESPONSE,)
        stub = responses[min(len(self.requests), len(responses) - 1)]
        self.requests.append(request)
        if stub.body is not None:
            return Response(stub.body, status=stub.status, headers=stub.headers)
        return Response(json.dumps(stub.json), status=stub.status, headers=stub.headers, mimetype='application/json')

    def take(self) -> list[SentRequest]:
        """Return the requests recorded since the last call, each paired with its timeout."""
        calls = [*self.sync_call.call_args_list, *self.async_call.call_args_list]
        timeouts = [call.kwargs.get('timeout', 'medium') for call in calls]
        assert len(self.requests) == len(timeouts)
        sent = [
            SentRequest(
                method=request.method,
                path=request.path,
                query=dict(request.args),
                body=read_body(request),
                headers=dict(request.headers),
                timeout=timeout,
            )
            for request, timeout in zip(self.requests, timeouts, strict=True)
        ]
        self.requests.clear()
        self.sync_call.reset_mock()
        self.async_call.reset_mock()
        return sent


def read_body(request: Request) -> bytes:
    body = request.get_data()
    if request.headers.get('Content-Encoding') == 'gzip':
        return gzip.decompress(body)
    return body


def assert_request(sent: SentRequest, expected: ExpectedRequest) -> None:
    assert (sent.method, sent.path) == (expected.method, expected.path)
    assert sent.query == expected.query
    if expected.body is not None:
        assert sent.body == expected.body
    elif expected.json is NO_BODY:
        assert sent.body == b''
    else:
        assert json.loads(sent.body) == expected.json
    sent_headers = {name.lower(): value for name, value in sent.headers.items()}
    for name, value in expected.headers.items():
        assert sent_headers.get(name.lower()) == value, f'header {name}'


def assert_child_client(case: RequestCase, child: Any, *, is_async: bool) -> None:
    assert type(child).__name__.endswith('Async') == is_async
    assert urlparse(child._resource_url).path == case.child_path
    assert child._default_params == case.child_params


def call_sync(case: RequestCase, client: ApifyClient) -> Any:
    result = getattr(case.client(client), case.method)(**case.kwargs)
    if case.consume == 'iterate':
        return list(result)
    if case.consume == 'context':
        with result as value:
            return value
    return result


async def call_async(case: RequestCase, client: ApifyClientAsync) -> Any:
    result = getattr(case.client(client), case.method)(**case.kwargs)
    if case.consume == 'iterate':
        return [item async for item in result]
    if case.consume == 'context':
        async with result as value:
            return value
    if inspect.isawaitable(result):
        return await result
    return result


def check_call(case: RequestCase, result: Any, sent: list[SentRequest], *, is_async: bool) -> None:
    if case.consume == 'client':
        assert_child_client(case, result, is_async=is_async)
    if case.result is not UNCHECKED:
        assert result == case.result
    assert len(sent) == len(case.requests), [(request.method, request.path) for request in sent]
    for sent_request, expected in zip(sent, case.requests, strict=True):
        assert_request(sent_request, expected)


def case_param(case: RequestCase) -> Any:
    marks = [pytest.mark.xfail(reason=case.known_bug, strict=True)] if case.known_bug else []
    return pytest.param(case, id=case.id, marks=marks)


def expect_deprecation(case: RequestCase) -> AbstractContextManager[Any]:
    return pytest.warns(DeprecationWarning, match='is deprecated') if case.deprecated else nullcontext()


@pytest.mark.parametrize('case', [case_param(case) for case in CASES])
async def test_method_sends_expected_requests(
    case: RequestCase,
    httpserver: HTTPServer,
    monkeypatch: pytest.MonkeyPatch,
    sync_client: ApifyClient,
    async_client: ApifyClientAsync,
) -> None:
    """The sync and async method send the expected requests, with the same timeouts."""
    recorder = ApiRecorder(httpserver, monkeypatch, case)

    with expect_deprecation(case):
        sync_result = call_sync(case, sync_client)
    sync_sent = recorder.take()
    check_call(case, sync_result, sync_sent, is_async=False)

    with expect_deprecation(case):
        async_result = await call_async(case, async_client)
    async_sent = recorder.take()
    check_call(case, async_result, async_sent, is_async=True)

    assert [request.timeout for request in async_sent] == [request.timeout for request in sync_sent]


def resource_client_pairs() -> list[tuple[type, type]]:
    names = [name for name in _resource_clients.__all__ if not name.endswith('Async')]
    return [(getattr(_resource_clients, name), getattr(_resource_clients, f'{name}Async')) for name in names]


def public_methods(cls: type) -> dict[str, Any]:
    return {
        name: member
        for name, member in inspect.getmembers(cls, inspect.isfunction)
        if not name.startswith('_') and member.__qualname__.split('.')[0] == cls.__name__
    }


def all_public_methods() -> dict[str, Any]:
    return {
        f'{sync_class.__name__}.{name}': method
        for sync_class, _ in resource_client_pairs()
        for name, method in public_methods(sync_class).items()
    }


def method_key(case: RequestCase, sync_client: ApifyClient) -> str:
    return f'{type(case.client(sync_client)).__name__}.{case.method}'


def test_every_public_method_has_a_case(sync_client: ApifyClient) -> None:
    """Every public method of every sync resource client has a request case or a listed reason why not."""
    methods = all_public_methods()
    covered = {method_key(case, sync_client) for case in CASES}

    assert sorted(set(methods) - covered - set(EXCLUDED_METHODS)) == []
    assert sorted(set(EXCLUDED_METHODS) & covered) == []
    assert sorted(set(EXCLUDED_METHODS) - set(methods)) == []


def test_every_parameter_has_a_case(sync_client: ApifyClient) -> None:
    """Every parameter of every method with a request case is passed by a case or listed in `EXCLUDED_PARAMS`."""
    methods = all_public_methods()
    passed: dict[str, set[str]] = {}
    for case in CASES:
        passed.setdefault(method_key(case, sync_client), set()).update(case.kwargs)

    missing = [
        f'{key}.{param}'
        for key, params in passed.items()
        for param in inspect.signature(methods[key]).parameters
        if param not in {'self', 'timeout'} and param not in params and f'{key}.{param}' not in EXCLUDED_PARAMS
    ]
    assert missing == []

    all_params = {f'{key}.{param}' for key, method in methods.items() for param in inspect.signature(method).parameters}
    passed_params = {f'{key}.{param}' for key, params in passed.items() for param in params}
    assert sorted(set(EXCLUDED_PARAMS) - all_params) == []
    assert sorted(set(EXCLUDED_PARAMS) & passed_params) == []


@pytest.mark.parametrize(
    ('sync_class', 'async_class'),
    [
        pytest.param(sync_class, async_class, id=sync_class.__name__)
        for sync_class, async_class in resource_client_pairs()
    ],
)
def test_async_client_matches_sync_client(sync_class: type, async_class: type) -> None:
    """The async resource client has the same public methods as the sync one, with the same parameters."""
    sync_methods = public_methods(sync_class)
    async_methods = public_methods(async_class)
    assert sorted(async_methods) == sorted(sync_methods)

    for name, sync_method in sync_methods.items():
        sync_params = inspect.signature(sync_method).parameters
        async_params = inspect.signature(async_methods[name]).parameters
        assert list(async_params) == list(sync_params), name
        for param_name, sync_param in sync_params.items():
            async_param = async_params[param_name]
            key = f'{sync_class.__name__}.{name}.{param_name}'
            expected_default = ASYNC_DEFAULTS.get(key, sync_param.default)
            assert (async_param.kind, async_param.default) == (sync_param.kind, expected_default), key
