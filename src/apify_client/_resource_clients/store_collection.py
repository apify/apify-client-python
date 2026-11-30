from __future__ import annotations

from typing import TYPE_CHECKING, Any

from apify_client._docs import docs_group
from apify_client._models import ListOfStoreActors, ListOfStoreActorsResponse
from apify_client._pagination import get_items_iterator, get_items_iterator_async
from apify_client._resource_clients._resource_client import ResourceClient, ResourceClientAsync
from apify_client._utils.http import validate_response

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

    from apify_client._models import StoreActor
    from apify_client.types import Timeout


@docs_group('Resource clients')
class StoreCollectionClient(ResourceClient):
    """Sub-client for the Apify store collection.

    Provides methods to browse the Apify store, e.g. list available Actors. Obtain an instance via an appropriate
    method on the `ApifyClient` class.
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
        """List Actors in Apify store.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: String to search by. The search runs on the following fields: title, name, description, username,
                readme.
            sort_by: Deprecated. The API ignores this argument. Results are ordered by relevance when `search` is used,
                and by Store position otherwise.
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
        """Iterate over Actors in Apify store.

        Simple `list` does only one API call, possibly not listing all items matching the criteria. This method
        returns an iterator that is capable of making multiple API calls to retrieve all items matching the criteria.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: String to search by. The search runs on the following fields: title, name, description, username,
                readme.
            sort_by: Deprecated. The API ignores this argument. Results are ordered by relevance when `search` is used,
                and by Store position otherwise.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            chunk_size: Maximum number of Actors requested per API call when iterating across pages.
            timeout: Timeout for the API HTTP request.

        Yields:
            The Actors in the store matching the specified filters.
        """

        def _callback(*, limit: int | None = None, offset: int | None = None) -> ListOfStoreActors:
            return self.list(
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

        return get_items_iterator(_callback, limit=limit, offset=offset, chunk_size=chunk_size)


@docs_group('Resource clients')
class StoreCollectionClientAsync(ResourceClientAsync):
    """Sub-client for the Apify store collection.

    Provides methods to browse the Apify store, e.g. list available Actors. Obtain an instance via an appropriate
    method on the `ApifyClientAsync` class.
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
        """List Actors in Apify store.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: String to search by. The search runs on the following fields: title, name, description, username,
                readme.
            sort_by: Deprecated. The API ignores this argument. Results are ordered by relevance when `search` is used,
                and by Store position otherwise.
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
        """Iterate over Actors in Apify store.

        Simple `list` does only one API call, possibly not listing all items matching the criteria. This method
        returns an iterator that is capable of making multiple API calls to retrieve all items matching the criteria.

        https://docs.apify.com/api/v2/#/reference/store/store-actors-collection/get-list-of-actors-in-store

        Args:
            limit: How many Actors to list.
            offset: What Actor to include as first when retrieving the list.
            search: String to search by. The search runs on the following fields: title, name, description, username,
                readme.
            sort_by: Deprecated. The API ignores this argument. Results are ordered by relevance when `search` is used,
                and by Store position otherwise.
            category: Filter by this category.
            username: Filter by this username.
            pricing_model: Filter by this pricing model.
            include_unrunnable_actors: Whether to include Actors that are not safe to run automatically, such as
                Actors whose developers have not passed KYC, or full-permission Actors without a large user base.
                By default, they are excluded.
            chunk_size: Maximum number of Actors requested per API call when iterating across pages.
            timeout: Timeout for the API HTTP request.

        Yields:
            The Actors in the store matching the specified filters.
        """

        async def _callback(*, limit: int | None = None, offset: int | None = None) -> ListOfStoreActors:
            return await self.list(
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

        return get_items_iterator_async(_callback, limit=limit, offset=offset, chunk_size=chunk_size)
