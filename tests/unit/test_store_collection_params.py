from __future__ import annotations

import json
import logging
import warnings
from typing import TYPE_CHECKING, Any

import pytest
from werkzeug import Request, Response

from apify_client._logging import logger_name
from apify_client._resource_clients.store_collection import StoreSearchResult

if TYPE_CHECKING:
    from collections.abc import Callable

    from pytest_httpserver import HTTPServer

    from apify_client import ApifyClient, ApifyClientAsync

pytestmark = pytest.mark.usefixtures('http_client_classes')

_STORE_PATH = '/v2/store'

_STORE_RESPONSE = {
    'data': {
        'total': 0,
        'offset': 0,
        'limit': 1000,
        'desc': False,
        'count': 0,
        'items': [],
    }
}

_STORE_ACTORS = [
    {
        'id': f'actor-id-{index}',
        'title': f'Actor {index}',
        'name': f'actor-{index}',
        'username': 'jane',
        'stats': {'totalUsers': 1, 'actorReviewRating': 0, 'actorReviewCount': 0},
    }
    for index in range(2)
]

# A full page of two Actors, served for every request. The API answers a search this way: with the same page
# whatever `offset` it is sent, and with the number of Actors returned as `total`.
_FULL_PAGE_RESPONSE = {
    'data': {
        'total': 2,
        'offset': 0,
        'limit': 2,
        'desc': False,
        'count': 2,
        'items': _STORE_ACTORS,
    }
}


def capture(captured: list[Request], response: dict[str, Any] = _STORE_RESPONSE) -> Callable[[Request], Response]:
    def handler(request: Request) -> Response:
        captured.append(request)
        return Response(json.dumps(response), status=200, mimetype='application/json')

    return handler


def test_list_sends_include_unrunnable_actors(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`list` sends `include_unrunnable_actors` as the `includeUnrunnableActors` query parameter."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    sync_client.store().list(include_unrunnable_actors=True)

    assert len(captured) == 1
    assert captured[0].args.get('includeUnrunnableActors') == 'true'


async def test_list_sends_include_unrunnable_actors_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Async `list` sends `include_unrunnable_actors` as the `includeUnrunnableActors` query parameter."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    await async_client.store().list(include_unrunnable_actors=True)

    assert len(captured) == 1
    assert captured[0].args.get('includeUnrunnableActors') == 'true'


def test_iterate_sends_include_unrunnable_actors(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`iterate` forwards `include_unrunnable_actors` to every page request."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    list(sync_client.store().iterate(include_unrunnable_actors=True))

    assert len(captured) == 1
    assert captured[0].args.get('includeUnrunnableActors') == 'true'


async def test_iterate_sends_include_unrunnable_actors_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Async `iterate` forwards `include_unrunnable_actors` to every page request."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    actors = [actor async for actor in async_client.store().iterate(include_unrunnable_actors=True)]

    assert actors == []
    assert len(captured) == 1
    assert captured[0].args.get('includeUnrunnableActors') == 'true'


def test_search_sends_query_and_filters(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`search` sends one request with the query, the limit and the filters, and no offset."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured, _FULL_PAGE_RESPONSE))

    sync_client.store().search(
        'web scraper',
        limit=2,
        category='AI',
        username='jane',
        pricing_model='FREE',
        include_unrunnable_actors=True,
    )

    assert len(captured) == 1
    assert captured[0].args.to_dict() == {
        'search': 'web scraper',
        'limit': '2',
        'category': 'AI',
        'username': 'jane',
        'pricingModel': 'FREE',
        'includeUnrunnableActors': 'true',
    }


async def test_search_sends_query_and_filters_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    """Async `search` sends one request with the query, the limit and the filters, and no offset."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured, _FULL_PAGE_RESPONSE))

    await async_client.store().search(
        'web scraper',
        limit=2,
        category='AI',
        username='jane',
        pricing_model='FREE',
        include_unrunnable_actors=True,
    )

    assert len(captured) == 1
    assert captured[0].args.to_dict() == {
        'search': 'web scraper',
        'limit': '2',
        'category': 'AI',
        'username': 'jane',
        'pricingModel': 'FREE',
        'includeUnrunnableActors': 'true',
    }


def test_search_returns_items_and_applied_limit(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`search` returns the Actors and the limit the API applied."""
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_json(_FULL_PAGE_RESPONSE)

    result = sync_client.store().search(search='web scraper')

    assert isinstance(result, StoreSearchResult)
    assert [actor.id for actor in result.items] == ['actor-id-0', 'actor-id-1']
    assert result.limit == 2


async def test_search_returns_items_and_applied_limit_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Async `search` returns the Actors and the limit the API applied."""
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_json(_FULL_PAGE_RESPONSE)

    result = await async_client.store().search(search='web scraper')

    assert isinstance(result, StoreSearchResult)
    assert [actor.id for actor in result.items] == ['actor-id-0', 'actor-id-1']
    assert result.limit == 2


def test_search_rejects_empty_query(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`search` raises for an empty query without sending a request."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    with pytest.raises(ValueError, match='must not be empty'):
        sync_client.store().search('')

    assert captured == []


async def test_search_rejects_empty_query_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    """Async `search` raises for an empty query without sending a request."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    with pytest.raises(ValueError, match='must not be empty'):
        await async_client.store().search('')

    assert captured == []


@pytest.mark.parametrize(
    ('search', 'sort_by', 'message'),
    [
        pytest.param('web scraper', None, '`search` argument is deprecated', id='search'),
        pytest.param(None, 'popularity', '`sort_by` argument is deprecated', id='sort-by'),
    ],
)
def test_list_warns_about_deprecated_argument(
    httpserver: HTTPServer, sync_client: ApifyClient, search: str | None, sort_by: str | None, message: str
) -> None:
    """`list` warns about a deprecated argument at the caller's line and still sends it."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    with pytest.warns(DeprecationWarning, match=message) as record:
        sync_client.store().list(search=search, sort_by=sort_by)

    assert [warning.filename for warning in record] == [__file__]
    assert len(captured) == 1
    assert captured[0].args.get('search') == search
    assert captured[0].args.get('sortBy') == sort_by


@pytest.mark.parametrize(
    ('search', 'sort_by', 'message'),
    [
        pytest.param('web scraper', None, '`search` argument is deprecated', id='search'),
        pytest.param(None, 'popularity', '`sort_by` argument is deprecated', id='sort-by'),
    ],
)
async def test_list_warns_about_deprecated_argument_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync, search: str | None, sort_by: str | None, message: str
) -> None:
    """Async `list` warns about a deprecated argument at the caller's line and still sends it."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured))

    with pytest.warns(DeprecationWarning, match=message) as record:
        await async_client.store().list(search=search, sort_by=sort_by)

    assert [warning.filename for warning in record] == [__file__]
    assert len(captured) == 1
    assert captured[0].args.get('search') == search
    assert captured[0].args.get('sortBy') == sort_by


def test_iterate_with_search_requests_a_single_page(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`iterate` with the deprecated `search` warns once and yields the single page the API has for a search."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured, _FULL_PAGE_RESPONSE))

    # The limit leaves room for a second page, so an iterator that pages a search sends two requests.
    with pytest.warns(DeprecationWarning, match='`search` argument is deprecated') as record:
        actors = list(sync_client.store().iterate(search='web scraper', limit=4))

    assert [warning.filename for warning in record] == [__file__]
    assert [actor.id for actor in actors] == ['actor-id-0', 'actor-id-1']
    assert len(captured) == 1


async def test_iterate_with_search_requests_a_single_page_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Async `iterate` with the deprecated `search` warns once and yields the single page the API has for a search."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured, _FULL_PAGE_RESPONSE))

    # The limit leaves room for a second page, so an iterator that pages a search sends two requests.
    with pytest.warns(DeprecationWarning, match='`search` argument is deprecated') as record:
        actors = [actor async for actor in async_client.store().iterate(search='web scraper', limit=4)]

    assert [warning.filename for warning in record] == [__file__]
    assert [actor.id for actor in actors] == ['actor-id-0', 'actor-id-1']
    assert len(captured) == 1


def test_iterate_with_sort_by_warns_and_still_pages(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`iterate` warns about the deprecated `sort_by` at the caller's line and pages as it does without it."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured, _FULL_PAGE_RESPONSE))

    with pytest.warns(DeprecationWarning, match='`sort_by` argument is deprecated') as record:
        actors = list(sync_client.store().iterate(sort_by='popularity', limit=4))

    assert [warning.filename for warning in record] == [__file__]
    assert len(actors) == 4
    assert [request.args.get('offset') for request in captured] == ['0', '2']


async def test_iterate_with_sort_by_warns_and_still_pages_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync
) -> None:
    """Async `iterate` warns about the deprecated `sort_by` at the caller's line and pages as it does without it."""
    captured: list[Request] = []
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_handler(capture(captured, _FULL_PAGE_RESPONSE))

    with pytest.warns(DeprecationWarning, match='`sort_by` argument is deprecated') as record:
        actors = [actor async for actor in async_client.store().iterate(sort_by='popularity', limit=4)]

    assert [warning.filename for warning in record] == [__file__]
    assert len(actors) == 4
    assert [request.args.get('offset') for request in captured] == ['0', '2']


def test_empty_search_is_not_deprecated(httpserver: HTTPServer, sync_client: ApifyClient) -> None:
    """`list` and `iterate` don't warn about an empty `search`, which the API answers with the listing."""
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_json(_STORE_RESPONSE)

    with warnings.catch_warnings():
        warnings.simplefilter('error', DeprecationWarning)
        sync_client.store().list(search='')
        actors = list(sync_client.store().iterate(search=''))

    assert actors == []


async def test_empty_search_is_not_deprecated_async(httpserver: HTTPServer, async_client: ApifyClientAsync) -> None:
    """Async `list` and `iterate` don't warn about an empty `search`, which the API answers with the listing."""
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_json(_STORE_RESPONSE)

    with warnings.catch_warnings():
        warnings.simplefilter('error', DeprecationWarning)
        await async_client.store().list(search='')
        actors = [actor async for actor in async_client.store().iterate(search='')]

    assert actors == []


def test_iterate_page_requests_keep_their_log_context(
    httpserver: HTTPServer, sync_client: ApifyClient, caplog: pytest.LogCaptureFixture
) -> None:
    """`iterate` logs every page request as a Store listing, also after another client call between two pages."""
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_json(_FULL_PAGE_RESPONSE)
    iterator = sync_client.store().iterate(limit=4)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        next(iterator)
        sync_client.store().search('web scraper')
        list(iterator)

    requests = [record for record in caplog.records if record.getMessage() == 'Request successful']
    client_methods = [record.__dict__['client_method'] for record in requests]
    assert client_methods == [
        'StoreCollectionClient.list',
        'StoreCollectionClient.search',
        'StoreCollectionClient.list',
    ]


async def test_iterate_page_requests_keep_their_log_context_async(
    httpserver: HTTPServer, async_client: ApifyClientAsync, caplog: pytest.LogCaptureFixture
) -> None:
    """Async `iterate` logs every page request as a Store listing, also after another client call between two pages."""
    httpserver.expect_request(_STORE_PATH, method='GET').respond_with_json(_FULL_PAGE_RESPONSE)
    iterator = async_client.store().iterate(limit=4)

    with caplog.at_level(logging.DEBUG, logger=logger_name):
        await anext(iterator)
        await async_client.store().search('web scraper')
        _ = [actor async for actor in iterator]

    requests = [record for record in caplog.records if record.getMessage() == 'Request successful']
    client_methods = [record.__dict__['client_method'] for record in requests]
    assert client_methods == [
        'StoreCollectionClientAsync.list',
        'StoreCollectionClientAsync.search',
        'StoreCollectionClientAsync.list',
    ]
