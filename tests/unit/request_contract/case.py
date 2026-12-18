from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from collections.abc import Callable

NO_BODY: Any = object()
"""Marks an expected request that sends no body."""

UNCHECKED: Any = object()
"""Marks a case whose method result is not compared."""

TIMESTAMP = '2026-01-01T00:00:00.000Z'


@dataclass(frozen=True)
class ExpectedRequest:
    """One HTTP request a resource client method is expected to send."""

    method: str
    path: str
    query: dict[str, str] = field(default_factory=dict)
    """The whole query string, each value as sent on the wire."""

    json: Any = NO_BODY
    """The whole JSON body, or `NO_BODY` when the request has neither a JSON nor a raw body."""

    body: bytes | None = None
    """The raw body, for a request that sends something other than JSON."""

    headers: dict[str, str] = field(default_factory=dict)
    """Headers that must be present, compared case-insensitively by name. Other headers are not checked."""


@dataclass(frozen=True)
class StubResponse:
    """A response the local API server returns."""

    json: Any = None
    body: bytes | None = None
    status: int = 200
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RequestCase:
    """A call of one public resource client method and the requests it must send.

    The case runs with both `ApifyClient` and `ApifyClientAsync`: `client` gets the root client and returns the
    resource client whose `method` is called with `kwargs`.
    """

    id: str
    client: Callable[[Any], Any]
    method: str
    kwargs: dict[str, Any] = field(default_factory=dict)

    requests: tuple[ExpectedRequest, ...] = ()
    """Requests the call sends, in order."""

    responses: tuple[StubResponse, ...] = ()
    """Responses served in order. The last one repeats. With none, every request gets `{"data": {}}`."""

    consume: Literal['return', 'iterate', 'context', 'client'] = 'return'
    """How the result is used: returned as is, iterated to the end, entered as a context manager, or a child client
    that sends no request."""

    result: Any = UNCHECKED
    """The value the call must return, compared with `==`."""

    child_path: str | None = None
    """For `consume='client'`: the URL path of the returned child client's resource."""

    child_params: dict[str, Any] = field(default_factory=dict)
    """For `consume='client'`: the default query parameters of the returned child client."""

    deprecated: bool = False
    """Whether the call uses a deprecated method or argument and must emit a `DeprecationWarning`."""

    known_bug: str | None = None
    """A known bug that makes the case fail, which marks it as a strict `xfail`. Remove it with the fix."""


def ok(data: Any) -> StubResponse:
    """Return a 200 response with `data` wrapped in the API envelope."""
    return StubResponse(json={'data': data})


NOT_FOUND = StubResponse(
    json={'error': {'type': 'record-not-found', 'message': 'Record not found'}},
    status=404,
)

EMPTY_LIST_PAGE = {'total': 0, 'offset': 0, 'limit': 1, 'desc': False, 'count': 0, 'items': []}

ACTOR = {
    'id': 'actor-id',
    'userId': 'user-id',
    'name': 'actor-name',
    'username': 'username',
    'isPublic': False,
    'createdAt': TIMESTAMP,
    'modifiedAt': TIMESTAMP,
    'stats': {},
    'versions': [],
    'defaultRunOptions': {},
}

RUN = {
    'id': 'run-id',
    'actId': 'actor-id',
    'userId': 'user-id',
    'startedAt': TIMESTAMP,
    'status': 'SUCCEEDED',
    'meta': {'origin': 'API'},
    'stats': {},
    'options': {'build': 'latest', 'timeoutSecs': 0, 'memoryMbytes': 128, 'diskMbytes': 0},
    'buildId': 'build-id',
    'defaultKeyValueStoreId': 'kvs-id',
    'defaultDatasetId': 'dataset-id',
    'defaultRequestQueueId': 'rq-id',
}

BUILD = {
    'id': 'build-id',
    'actId': 'actor-id',
    'userId': 'user-id',
    'startedAt': TIMESTAMP,
    'status': 'SUCCEEDED',
    'meta': {'origin': 'API'},
    'buildNumber': '0.0.1',
}

TASK = {
    'id': 'task-id',
    'userId': 'user-id',
    'actId': 'actor-id',
    'name': 'task-name',
    'createdAt': TIMESTAMP,
    'modifiedAt': TIMESTAMP,
}

VERSION = {'versionNumber': '0.1', 'sourceType': 'SOURCE_FILES'}

ENV_VAR = {'name': 'ENV_VAR_NAME'}

DATASET = {
    'id': 'dataset-id',
    'userId': 'user-id',
    'createdAt': TIMESTAMP,
    'modifiedAt': TIMESTAMP,
    'accessedAt': TIMESTAMP,
    'itemCount': 0,
    'cleanItemCount': 0,
    'consoleUrl': 'https://console.apify.com/storage/datasets/dataset-id',
}

KEY_VALUE_STORE = {
    'id': 'kvs-id',
    'createdAt': TIMESTAMP,
    'modifiedAt': TIMESTAMP,
    'accessedAt': TIMESTAMP,
}

REQUEST_QUEUE = {
    'id': 'rq-id',
    'userId': 'user-id',
    'createdAt': TIMESTAMP,
    'modifiedAt': TIMESTAMP,
    'accessedAt': TIMESTAMP,
    'totalRequestCount': 0,
    'handledRequestCount': 0,
    'pendingRequestCount': 0,
    'hadMultipleClients': False,
    'consoleUrl': 'https://console.apify.com/storage/request-queues/rq-id',
}

SCHEDULE = {
    'id': 'schedule-id',
    'userId': 'user-id',
    'name': 'schedule-name',
    'cronExpression': '* * * * *',
    'timezone': 'UTC',
    'isEnabled': False,
    'isExclusive': False,
    'createdAt': TIMESTAMP,
    'modifiedAt': TIMESTAMP,
    'actions': [],
}

WEBHOOK = {
    'id': 'webhook-id',
    'createdAt': TIMESTAMP,
    'modifiedAt': TIMESTAMP,
    'userId': 'user-id',
    'eventTypes': [],
    'condition': {},
    'ignoreSslErrors': False,
}

WEBHOOK_DISPATCH = {
    'id': 'dispatch-id',
    'userId': 'user-id',
    'webhookId': 'webhook-id',
    'createdAt': TIMESTAMP,
    'status': 'SUCCEEDED',
    'eventType': 'ACTOR.RUN.SUCCEEDED',
}

USER = {'username': 'username'}
