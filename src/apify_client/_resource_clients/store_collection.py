from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from apify_client._docs import docs_group
from apify_client._logging import _set_client_details
from apify_client._models import ListOfStoreActors, ListOfStoreActorsResponse, StoreActor
from apify_client._pagination import get_items_iterator, get_items_iterator_async
from apify_client._resource_clients._resource_client import ResourceClient, ResourceClientAsync
from apify_client._utils.http import validate_response
from apify_client._utils.validation import check_not_negative

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable, Iterator

    from apify_client.types import Timeout


@docs_group('Other')
@dataclass
class StoreSearchResult:
    """The single page of Actors returned by the `search` method.

    The API answers an Apify Store search with one page of the best matches. It reports the number of Actors returned
    as the total and zero as the offset, whatever the query matches, so this class has no `total`, `offset` or `count`.
    """

    items: list[StoreActor]
    """The Actors matching the query, best match first."""

    limit: int
    """The maximum number of Actors the API allowed in this result.

    It is the requested `limit`, or the API's maximum when no limit or a larger one was requested. With as many
    `items` as this, more Actors may match the query than were returned.
    """


def _warn_about_deprecated_arguments(*, search: str | None, sort_by: str | None) -> None:
    """Emit a `DeprecationWarning` for each deprecated argument that is set, pointing at the caller of the method.

    An empty `search` is not a search, so it gets no warning: the API answers it with the Store listing, and the
    `search` method rejects it.
    """
    # The frames up to the caller are this helper, the public method and its `WithLogDetailsClient` wrapper.
    stacklevel = 4
    if search:
        warnings.warn(
            'The `search` argument is deprecated and will be removed in v4. Use the `search` method instead.',
            DeprecationWarning,
            stacklevel=stacklevel,
        )
    if sort_by is not None:
        warnings.warn(
            'The `sort_by` argument is deprecated and will be removed in v4. The API ignores it.',
            DeprecationWarning,
            stacklevel=stacklevel,
        )


def _validate_search_query(search: str) -> None:
    """Reject an empty query, which the API answers with the Store listing.

    Raises:
        ValueError: If `search` is empty.
    """
    if not search:
        raise ValueError('`search` must not be empty. To go through the Store without a query, use `list`.')


def _iterate_page(get_page: Callable[[], ListOfStoreActors]) -> Iterator[StoreActor]:
    """Yield the Actors of the single page that `get_page` returns."""
    page = get_page()
    yield from page.items


async def _iterate_page_async(get_page: Callable[[], Awaitable[ListOfStoreActors]]) -> AsyncIterator[StoreActor]:
    """Yield the Actors of the single page that `get_page` returns."""
    page = await get_page()
    for item in page.items:
        yield item


@docs_group('Resource clients')
class StoreCollectionClient(ResourceClient):
    """Sub-client for the Apify Store collection.

    Provides methods to browse the Apify Store, e.g. list available Actors or search them. Obtain an instance via an
    appropriate method on the `ApifyClient` class.
    """

    def __init__(
        self,
        *,
        resource_path: str = 'store',
        **kwargs: Any,
    ) -> None:
        super().__init__(
            resource_path=resource_path,
            **kwargs,
        )

    def list(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> ListOfStoreActors:
        """List Actors in Apify Store, ordered by their position in the Store.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: Deprecated. Use the `search` method. With this argument, the API returns the best matches as a
                single page of at most 100 Actors, ignores `offset`, and reports the number of Actors returned as
                `total`.
            sort_by: Deprecated. The API ignores this argument.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            timeout: Timeout for the API HTTP request.

        Returns:
            The list of available Actors matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset)
        _warn_about_deprecated_arguments(search=search, sort_by=sort_by)
        return self._list_actors(
            limit=limit,
            offset=offset,
            search=search,
            sort_by=sort_by,
            category=category,
            username=username,
            pricing_model=pricing_model,
            include_unrunnable_actors=include_unrunnable_actors,
            timeout=timeout,
        )

    def iterate(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        chunk_size: int | None = None,
        timeout: Timeout = 'medium',
    ) -> Iterator[StoreActor]:
        """Iterate over Actors in Apify Store, ordered by their position in the Store.

        Simple `list` does only one API call, possibly not listing all items matching the criteria. This method
        returns an iterator that is capable of making multiple API calls to retrieve all items matching the criteria.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: Deprecated. Use the `search` method. With this argument, the iterator makes a single API call and
                yields the best matches, at most 100 Actors, as the API has no further page of a search. `offset` and
                `chunk_size` have no effect then.
            sort_by: Deprecated. The API ignores this argument.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            chunk_size: Maximum number of Actors requested per API call when iterating across pages.
            timeout: Timeout for the API HTTP request.

        Yields:
            The Actors in the Store matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset, chunk_size=chunk_size)
        _warn_about_deprecated_arguments(search=search, sort_by=sort_by)

        def _callback(*, limit: int | None = None, offset: int | None = None) -> ListOfStoreActors:
            # Another client call between two pages overwrites the log context, so every page request sets it again.
            _set_client_details(StoreCollectionClient.list, self)
            return self._list_actors(
                limit=limit,
                offset=offset,
                search=search,
                sort_by=sort_by,
                category=category,
                username=username,
                pricing_model=pricing_model,
                include_unrunnable_actors=include_unrunnable_actors,
                timeout=timeout,
            )

        if search:
            # The API ignores `offset` for a search, so asking for another page would return the same Actors again.
            return _iterate_page(lambda: _callback(limit=limit, offset=offset))

        return get_items_iterator(_callback, limit=limit, offset=offset, chunk_size=chunk_size)

    def search(
        self,
        search: str,
        *,
        limit: int | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> StoreSearchResult:
        """Search Apify Store and return the Actors that match the query best, ordered by relevance.

        The API answers a search with a single page of at most 100 Actors. There is no next page and no way to skip
        results, and the API does not report how many Actors match the query in total. A result holding as many
        Actors as its `limit` can therefore be cut off: narrow it down with a more specific query or with the
        `category`, `username` and `pricing_model` filters. To go through the whole Store, use `list` or `iterate`.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            search: Text to search for. It can't be empty.
            limit: How many Actors to return. The API returns at most 100 Actors for a search, which is also the
                default, and reduces a larger value to 100.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            timeout: Timeout for the API HTTP request.

        Returns:
            The matching Actors, best match first, and the limit the API applied.

        Raises:
            ValueError: If `search` is empty or `limit` is negative.
        """
        check_not_negative(limit=limit)
        _validate_search_query(search)
        page = self._list_actors(
            limit=limit,
            search=search,
            category=category,
            username=username,
            pricing_model=pricing_model,
            include_unrunnable_actors=include_unrunnable_actors,
            timeout=timeout,
        )
        return StoreSearchResult(items=page.items, limit=page.limit)

    def _list_actors(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        timeout: Timeout,
    ) -> ListOfStoreActors:
        """Request one page of Store Actors, which the API fills by search when `search` is set."""
        result = self._list(
            timeout=timeout,
            limit=limit,
            offset=offset,
            search=search,
            sortBy=sort_by,
            category=category,
            username=username,
            pricingModel=pricing_model,
            includeUnrunnableActors=include_unrunnable_actors,
        )
        return validate_response(ListOfStoreActorsResponse, result).data


@docs_group('Resource clients')
class StoreCollectionClientAsync(ResourceClientAsync):
    """Sub-client for the Apify Store collection.

    Provides methods to browse the Apify Store, e.g. list available Actors or search them. Obtain an instance via an
    appropriate method on the `ApifyClientAsync` class.
    """

    def __init__(
        self,
        *,
        resource_path: str = 'store',
        **kwargs: Any,
    ) -> None:
        super().__init__(
            resource_path=resource_path,
            **kwargs,
        )

    async def list(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> ListOfStoreActors:
        """List Actors in Apify Store, ordered by their position in the Store.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: Deprecated. Use the `search` method. With this argument, the API returns the best matches as a
                single page of at most 100 Actors, ignores `offset`, and reports the number of Actors returned as
                `total`.
            sort_by: Deprecated. The API ignores this argument.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            timeout: Timeout for the API HTTP request.

        Returns:
            The list of available Actors matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset)
        _warn_about_deprecated_arguments(search=search, sort_by=sort_by)
        return await self._list_actors(
            limit=limit,
            offset=offset,
            search=search,
            sort_by=sort_by,
            category=category,
            username=username,
            pricing_model=pricing_model,
            include_unrunnable_actors=include_unrunnable_actors,
            timeout=timeout,
        )

    def iterate(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        chunk_size: int | None = None,
        timeout: Timeout = 'medium',
    ) -> AsyncIterator[StoreActor]:
        """Iterate over Actors in Apify Store, ordered by their position in the Store.

        Simple `list` does only one API call, possibly not listing all items matching the criteria. This method
        returns an iterator that is capable of making multiple API calls to retrieve all items matching the criteria.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: Deprecated. Use the `search` method. With this argument, the iterator makes a single API call and
                yields the best matches, at most 100 Actors, as the API has no further page of a search. `offset` and
                `chunk_size` have no effect then.
            sort_by: Deprecated. The API ignores this argument.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            chunk_size: Maximum number of Actors requested per API call when iterating across pages.
            timeout: Timeout for the API HTTP request.

        Yields:
            The Actors in the Store matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset, chunk_size=chunk_size)
        _warn_about_deprecated_arguments(search=search, sort_by=sort_by)

        async def _callback(*, limit: int | None = None, offset: int | None = None) -> ListOfStoreActors:
            # Another client call between two pages overwrites the log context, so every page request sets it again.
            _set_client_details(StoreCollectionClientAsync.list, self)
            return await self._list_actors(
                limit=limit,
                offset=offset,
                search=search,
                sort_by=sort_by,
                category=category,
                username=username,
                pricing_model=pricing_model,
                include_unrunnable_actors=include_unrunnable_actors,
                timeout=timeout,
            )

        if search:
            # The API ignores `offset` for a search, so asking for another page would return the same Actors again.
            return _iterate_page_async(lambda: _callback(limit=limit, offset=offset))

        return get_items_iterator_async(_callback, limit=limit, offset=offset, chunk_size=chunk_size)

    async def search(
        self,
        search: str,
        *,
        limit: int | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> StoreSearchResult:
        """Search Apify Store and return the Actors that match the query best, ordered by relevance.

        The API answers a search with a single page of at most 100 Actors. There is no next page and no way to skip
        results, and the API does not report how many Actors match the query in total. A result holding as many
        Actors as its `limit` can therefore be cut off: narrow it down with a more specific query or with the
        `category`, `username` and `pricing_model` filters. To go through the whole Store, use `list` or `iterate`.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            search: Text to search for. It can't be empty.
            limit: How many Actors to return. The API returns at most 100 Actors for a search, which is also the
                default, and reduces a larger value to 100.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            timeout: Timeout for the API HTTP request.

        Returns:
            The matching Actors, best match first, and the limit the API applied.

        Raises:
            ValueError: If `search` is empty or `limit` is negative.
        """
        check_not_negative(limit=limit)
        _validate_search_query(search)
        page = await self._list_actors(
            limit=limit,
            search=search,
            category=category,
            username=username,
            pricing_model=pricing_model,
            include_unrunnable_actors=include_unrunnable_actors,
            timeout=timeout,
        )
        return StoreSearchResult(items=page.items, limit=page.limit)

    async def _list_actors(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        search: str | None = None,
        sort_by: str | None = None,
        category: str | None = None,
        username: str | None = None,
        pricing_model: str | None = None,
        include_unrunnable_actors: bool | None = None,
        timeout: Timeout,
    ) -> ListOfStoreActors:
        """Request one page of Store Actors, which the API fills by search when `search` is set."""
        result = await self._list(
            timeout=timeout,
            limit=limit,
            offset=offset,
            search=search,
            sortBy=sort_by,
            category=category,
            username=username,
            pricingModel=pricing_model,
            includeUnrunnableActors=include_unrunnable_actors,
        )
        return validate_response(ListOfStoreActorsResponse, result).data
