"""Unified tests for store (sync + async)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import TYPE_CHECKING

import pytest

from .._utils import maybe_await
from apify_client._models import ListOfStoreActors, StoreActor
from apify_client._resource_clients.store_collection import StoreSearchResult

if TYPE_CHECKING:
    from apify_client import ApifyClient, ApifyClientAsync


async def test_store_list(client: ApifyClient | ApifyClientAsync) -> None:
    """Test listing public Actors in the store."""
    actors_list = await maybe_await(client.store().list(limit=10))
    assert isinstance(actors_list, ListOfStoreActors)
    assert actors_list.items is not None
    assert len(actors_list.items) > 0  # Store always has actors


async def test_store_search(client: ApifyClient | ApifyClientAsync) -> None:
    """Test that a store search returns the best matches as one page."""
    result = await maybe_await(client.store().search('web scraper', limit=5))
    assert isinstance(result, StoreSearchResult)
    # The public store holds thousands of scrapers, so the page is always full.
    assert len(result.items) == 5
    assert result.limit == 5
    for actor in result.items:
        assert isinstance(actor, StoreActor)


async def test_store_search_returns_at_most_100_actors(client: ApifyClient | ApifyClientAsync) -> None:
    """Test that a store search returns at most 100 Actors, whatever limit it is asked for."""
    default_result = await maybe_await(client.store().search('scraper'))
    large_result = await maybe_await(client.store().search('scraper', limit=1000))
    assert default_result.limit == 100
    assert len(default_result.items) == 100
    assert large_result.limit == 100
    assert len(large_result.items) == 100


async def test_store_search_without_matches(client: ApifyClient | ApifyClientAsync) -> None:
    """Test that a store search returns nothing for a query that matches no Actor."""
    result = await maybe_await(client.store().search('qzxjvkwpqzxjvkwp'))
    assert result.items == []


async def test_store_search_filter_by_username(client: ApifyClient | ApifyClientAsync) -> None:
    """Test a store search filtered by a known username (apify)."""
    result = await maybe_await(client.store().search('scraper', limit=10, username='apify'))
    assert len(result.items) > 0
    for actor in result.items:
        assert actor.username == 'apify'


async def test_store_list_with_deprecated_search(client: ApifyClient | ApifyClientAsync) -> None:
    """Test that the store listing still accepts the deprecated `search` and returns the search page."""
    with pytest.warns(DeprecationWarning, match='`search` argument is deprecated'):
        store_page = await maybe_await(client.store().list(limit=5, search='web scraper'))
    assert isinstance(store_page, ListOfStoreActors)
    assert len(store_page.items) == 5


async def test_store_iterate_with_deprecated_search(client: ApifyClient | ApifyClientAsync, *, is_async: bool) -> None:
    """Test that iterating with the deprecated `search` ends after the single page the API has for a search."""
    with pytest.warns(DeprecationWarning, match='`search` argument is deprecated'):
        iterator = client.store().iterate(search='scraper')
    if is_async:
        assert isinstance(iterator, AsyncIterator)
        collected = [actor async for actor in iterator]
    else:
        assert isinstance(iterator, Iterator)
        collected = list(iterator)

    assert len(collected) == 100
    assert len({actor.id for actor in collected}) == 100


async def test_store_list_pagination(client: ApifyClient | ApifyClientAsync) -> None:
    """Test store listing pagination."""
    page1 = await maybe_await(client.store().list(limit=5, offset=0))
    page2 = await maybe_await(client.store().list(limit=5, offset=5))
    assert isinstance(page1, ListOfStoreActors)
    assert isinstance(page2, ListOfStoreActors)
    # Verify different results (if enough actors exist)
    if len(page1.items) == 5 and len(page2.items) > 0:
        assert page1.items[0].id != page2.items[0].id


@pytest.mark.parametrize('pricing_model', ['FREE', 'FLAT_PRICE_PER_MONTH', 'PRICE_PER_DATASET_ITEM', 'PAY_PER_EVENT'])
async def test_store_list_filter_by_pricing_model(client: ApifyClient | ApifyClientAsync, pricing_model: str) -> None:
    """Test listing store actors filtered by each supported pricing model.

    This exercises both the filter parameter and the Pydantic models that parse the responses for each
    pricing variant.
    """
    page = await maybe_await(client.store().list(limit=10, pricing_model=pricing_model))
    assert isinstance(page, ListOfStoreActors)
    assert isinstance(page.items, list)

    for actor in page.items:
        # current_pricing_info is optional; when present its pricing_model must match the filter
        cp = getattr(actor, 'current_pricing_info', None)
        if cp is not None and hasattr(cp, 'pricing_model'):
            assert cp.pricing_model == pricing_model


async def test_store_list_filter_by_username(client: ApifyClient | ApifyClientAsync) -> None:
    """Test listing store actors filtered by a known username (apify)."""
    page = await maybe_await(client.store().list(limit=10, username='apify'))
    assert isinstance(page, ListOfStoreActors)
    assert len(page.items) > 0
    for actor in page.items:
        assert actor.username == 'apify'


async def test_store_list_accepts_sort_by(client: ApifyClient | ApifyClientAsync) -> None:
    """Test that the store listing accepts the deprecated `sort_by`.

    The API accepts `sortBy` for compatibility but ignores it, so the order is not asserted.
    """
    with pytest.warns(DeprecationWarning, match='`sort_by` argument is deprecated'):
        page = await maybe_await(client.store().list(limit=10, sort_by='popularity'))
    assert isinstance(page, ListOfStoreActors)
    assert len(page.items) > 0


async def test_store_iterate(client: ApifyClient | ApifyClientAsync, *, is_async: bool) -> None:
    """Test paginated iteration over store Actors."""
    iterator = client.store().iterate(limit=20)
    collected: list[StoreActor] = []
    if is_async:
        assert isinstance(iterator, AsyncIterator)
        async for a in iterator:
            assert isinstance(a, StoreActor)
            collected.append(a)
    else:
        assert isinstance(iterator, Iterator)
        for a in iterator:
            assert isinstance(a, StoreActor)
            collected.append(a)

    assert len(collected) > 0
    assert len(collected) <= 20
    seen_ids = set()
    for actor in collected:
        assert actor.id is not None
        # IDs should be unique across pages
        assert actor.id not in seen_ids
        seen_ids.add(actor.id)


async def test_store_iterate_filter_by_username(client: ApifyClient | ApifyClientAsync, *, is_async: bool) -> None:
    """Test paginated iteration with a username filter applied."""
    iterator = client.store().iterate(limit=15, username='apify')
    collected: list[StoreActor] = []
    if is_async:
        assert isinstance(iterator, AsyncIterator)
        async for a in iterator:
            assert isinstance(a, StoreActor)
            collected.append(a)
    else:
        assert isinstance(iterator, Iterator)
        for a in iterator:
            assert isinstance(a, StoreActor)
            collected.append(a)

    assert len(collected) > 0
    for actor in collected:
        assert actor.username == 'apify'


async def test_store_list_parses_full_first_page(client: ApifyClient | ApifyClientAsync) -> None:
    """Test that store.list() parses every item on a 100-actor first page."""
    page = await maybe_await(client.store().list(limit=100))
    assert isinstance(page, ListOfStoreActors)
    # All items have already been validated by Pydantic via `model_validate`. Touch a few
    # fields to make the assertion concrete and to ensure the page wasn't empty.
    assert page.items, f'{type(page).__name__} returned an empty items list - unexpected for the public store'
    for item in page.items:
        assert item.id
        assert item.name
        assert item.username
