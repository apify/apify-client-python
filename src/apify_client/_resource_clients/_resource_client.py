from __future__ import annotations

import asyncio
import time
from datetime import UTC, datetime, timedelta
from functools import cached_property
from typing import TYPE_CHECKING, Any, Literal, get_args
from urllib.parse import urlencode, urlparse, urlunparse

from apify_client._consts import (
    DEFAULT_WAIT_FOR_FINISH,
    DEFAULT_WAIT_WHEN_JOB_NOT_EXIST,
    MAX_WAIT_FOR_FINISH_HOLD,
)
from apify_client._docs import docs_group
from apify_client._logging import WithLogDetailsClient
from apify_client._utils.errors import catch_not_found_for_resource_or_throw, catch_not_found_or_throw
from apify_client._utils.http import response_to_dict, to_path_segment, to_safe_id
from apify_client._utils.time import to_seconds, to_timedelta
from apify_client.errors import ApifyApiError

if TYPE_CHECKING:
    from apify_client._client_registry import ClientRegistry, ClientRegistryAsync
    from apify_client.http_clients import HttpClient, HttpClientAsync
    from apify_client.types import QueryParams, QueryParamValue, Timeout

_TerminalActorJobStatus = Literal['SUCCEEDED', 'FAILED', 'TIMED-OUT', 'ABORTED']
"""Subset of `ActorJobStatus` values that indicate the job has finished and will not change again."""

_TERMINAL_STATUSES: frozenset[_TerminalActorJobStatus] = frozenset(get_args(_TerminalActorJobStatus))


class ResourceClientBase(metaclass=WithLogDetailsClient):
    """Base class with shared implementation for sync and async resource clients.

    Provides URL building, parameter handling, and client creation utilities.
    """

    def __init__(
        self,
        *,
        base_url: str,
        public_base_url: str,
        http_client: Any,
        resource_path: str,
        client_registry: Any,
        resource_id: str | None = None,
        params: QueryParams | None = None,
        api_base_url: str | None = None,
    ) -> None:
        """Initialize the resource client.

        Args:
            base_url: API base URL.
            public_base_url: Public CDN base URL.
            http_client: HTTP client for making requests.
            resource_path: Resource endpoint path (e.g., 'actors', 'datasets').
            client_registry: Bundle of client classes for dependency injection.
            resource_id: Optional resource ID for single-resource clients.
            params: Optional default parameters for all requests.
            api_base_url: Base URL of the API itself, for clients of top-level resources. Defaults to `base_url`.
        """
        if resource_path.endswith('/'):
            raise ValueError('resource_path must not end with "/"')
        resource_id_segment = None
        if resource_id is not None:
            try:
                resource_id_segment = to_path_segment(to_safe_id(resource_id))
            except ValueError:
                raise ValueError(f'Resource ID "{resource_id}" cannot be used as a URL path segment.') from None

        self._base_url = base_url
        self._api_base_url = api_base_url or base_url
        self._public_base_url = public_base_url
        self._http_client = http_client
        self._default_params = dict(params) if params else {}
        self._resource_path = resource_path
        self._resource_id = resource_id
        self._resource_id_segment = resource_id_segment
        self._client_registry = client_registry

    @property
    def resource_id(self) -> str | None:
        """Get the resource ID."""
        return self._resource_id

    @property
    def _resource_url(self) -> str:
        """Build the full resource URL from base URL, path, and optional ID."""
        url = f'{self._base_url}/{self._resource_path}'
        if self._resource_id_segment is not None:
            url = f'{url}/{self._resource_id_segment}'
        return url

    @cached_property
    def _base_client_kwargs(self) -> dict[str, Any]:
        """Base kwargs for creating nested/child clients.

        Returns dict with base_url, api_base_url, public_base_url, http_client, and client_registry. Caller adds
        resource_path, resource_id, and params as needed.
        """
        return {
            'base_url': self._resource_url,
            'api_base_url': self._api_base_url,
            'public_base_url': self._public_base_url,
            'http_client': self._http_client,
            'client_registry': self._client_registry,
        }

    def _build_url(
        self,
        path: str | None = None,
        *,
        public: bool = False,
    ) -> str:
        """Build complete URL for API request.

        Args:
            path: Optional path segment to append (e.g., 'runs', 'items').
            public: Whether to use public CDN URL instead of API URL.

        Returns:
            Complete URL with optional path and query string.
        """
        url = f'{self._resource_url}/{path}' if path is not None else self._resource_url

        if public:
            if not url.startswith(self._base_url):
                raise ValueError(f'URL {url} does not start with base URL {self._base_url}')
            url = url.replace(self._base_url, self._public_base_url, 1)

        return url

    def _build_public_url(
        self,
        path: str,
        params: QueryParams,
        *,
        public_resource_path: str | None = None,
        resolved_resource_id: str | None = None,
    ) -> str:
        """Build a public resource URL with API-normalized query params.

        Normalizes `params` the same way the HTTP request path does (bool -> true/false, list -> comma-joined,
        datetime -> ISO 8601 Zulu) so the shareable URL matches what the client would send over the wire.

        For chained clients without `resource_id` (e.g. `client.run(...).dataset()`), builds the canonical
        top-level public URL from `public_resource_path` and `resolved_resource_id`.

        Args:
            path: Path segment appended to the resource URL (e.g. 'items', 'keys').
            params: Query parameters to normalize and append.
            public_resource_path: Top-level resource path (e.g. 'datasets', 'key-value-stores') used when
                `self._resource_id` is `None`.
            resolved_resource_id: Resource ID fetched from the API, used when `self._resource_id` is `None`.

        Returns:
            The public URL with a normalized query string.
        """
        if self._resource_id_segment is None:
            if resolved_resource_id is None or public_resource_path is None:
                raise ValueError('Cannot generate a public URL without a resource ID.')
            resource_id_segment = to_path_segment(to_safe_id(resolved_resource_id))
            base_public_url = f'{self._public_base_url}/{public_resource_path}/{resource_id_segment}/{path}'
        else:
            base_public_url = self._build_url(path, public=True)

        public_url = urlparse(base_public_url)
        filtered_params = self._http_client._parse_params(params)  # noqa: SLF001
        if filtered_params:
            public_url = public_url._replace(query=urlencode(filtered_params))
        return urlunparse(public_url)

    def _build_params(self, **kwargs: QueryParamValue) -> dict[str, QueryParamValue]:
        """Merge default params with method params, filtering out None values.

        Args:
            **kwargs: Method-specific parameters to merge.

        Returns:
            Merged parameters with None values removed.
        """
        merged = {**self._default_params, **kwargs}
        return {k: v for k, v in merged.items() if v is not None}

    def _timeout_for_wait_for_finish(self, timeout: Timeout, wait_for_finish: timedelta | None) -> Timeout:
        """Extend a timeout tier by the time the API may hold the response for `wait_for_finish`.

        A request that times out while the API still holds it is retried: a retried POST starts a second run or build,
        and a GET can use up its retries before the wait ends. An explicit `timedelta` and `'no_timeout'` are used as
        given.
        """
        if isinstance(timeout, timedelta) or timeout == 'no_timeout':
            return timeout
        if wait_for_finish is None or wait_for_finish <= timedelta(0):
            return timeout
        hold = min(wait_for_finish, MAX_WAIT_FOR_FINISH_HOLD)
        return self._http_client._resolve_timeout(timeout) + hold  # noqa: SLF001

    def _resolve_wait_for_finish(
        self,
        wait_for_finish: timedelta | int | None,
        timeout: Timeout,
    ) -> tuple[int | None, Timeout]:
        """Return the `waitForFinish` query value in whole seconds and the request timeout extended by the wait."""
        duration = to_timedelta(wait_for_finish)
        wait_for_finish_secs = to_seconds(duration, as_int=True)
        request_timeout = self._timeout_for_wait_for_finish(timeout, duration)
        return wait_for_finish_secs, request_timeout

    @staticmethod
    def _clean_json_payload(data: dict) -> dict:
        """Remove unset top-level fields from an API request payload.

        A top-level `None` means the caller did not pass the argument, so the field is left out. A top-level empty dict
        is a sub-model dumped with `exclude_none=True` whose fields are all unset, so it is left out too. Nested values
        the caller passed are sent as given, so for example `tagged_builds={'beta': None}` sends
        `{"taggedBuilds": {"beta": null}}` and removes the tag.
        """
        return {key: val for key, val in data.items() if val is not None and val != {}}


@docs_group('Resource clients')
class ResourceClient(ResourceClientBase):
    """Base class for synchronous resource clients."""

    def __init__(
        self,
        *,
        base_url: str,
        public_base_url: str,
        http_client: HttpClient,
        resource_path: str,
        client_registry: ClientRegistry,
        resource_id: str | None = None,
        params: QueryParams | None = None,
        api_base_url: str | None = None,
    ) -> None:
        """Initialize the resource client.

        Args:
            base_url: API base URL.
            public_base_url: Public CDN base URL.
            http_client: HTTP client for making requests.
            resource_path: Resource endpoint path (e.g., 'actors', 'datasets').
            client_registry: Bundle of client classes for dependency injection.
            resource_id: Optional resource ID for single-resource clients.
            params: Optional default parameters for all requests.
            api_base_url: Base URL of the API itself, for clients of top-level resources. Defaults to `base_url`.
        """
        super().__init__(
            base_url=base_url,
            public_base_url=public_base_url,
            http_client=http_client,
            resource_path=resource_path,
            client_registry=client_registry,
            resource_id=resource_id,
            params=params,
            api_base_url=api_base_url,
        )

    def _get(self, *, timeout: Timeout, **kwargs: QueryParamValue) -> dict | None:
        """Perform a GET request for this resource, returning the parsed response or None if not found.

        404s collapse to `None` only for ID-identified clients. Chained clients without a `resource_id`
        (e.g. `run.dataset()`) propagate `NotFoundError` - see `catch_not_found_for_resource_or_throw`.
        """
        try:
            response = self._http_client.call(
                url=self._build_url(),
                method='GET',
                params=self._build_params(**kwargs),
                timeout=timeout,
            )
            return response_to_dict(response)
        except ApifyApiError as exc:
            catch_not_found_for_resource_or_throw(exc, self._resource_id)
            return None

    def _update(self, *, timeout: Timeout, **kwargs: Any) -> dict:
        """Perform a PUT request to update this resource with the given fields."""
        response = self._http_client.call(
            url=self._build_url(),
            method='PUT',
            params=self._build_params(),
            json=self._clean_json_payload(kwargs),
            timeout=timeout,
        )
        return response_to_dict(response)

    def _delete(self, *, timeout: Timeout) -> None:
        """Perform a DELETE request to delete this resource.

        404s are swallowed (idempotent DELETE) only for ID-identified clients. Chained clients without a
        `resource_id` propagate `NotFoundError` - see `catch_not_found_for_resource_or_throw`.
        """
        try:
            self._http_client.call(
                url=self._build_url(),
                method='DELETE',
                params=self._build_params(),
                timeout=timeout,
            )
        except ApifyApiError as exc:
            catch_not_found_for_resource_or_throw(exc, self._resource_id)

    def _list(self, *, timeout: Timeout, **kwargs: Any) -> dict:
        """Perform a GET request to list resources."""
        response = self._http_client.call(
            url=self._build_url(),
            method='GET',
            params=self._build_params(**kwargs),
            timeout=timeout,
        )
        return response_to_dict(response)

    def _create(self, *, timeout: Timeout, **kwargs: Any) -> dict:
        """Perform a POST request to create a resource."""
        response = self._http_client.call(
            url=self._build_url(),
            method='POST',
            params=self._build_params(),
            json=self._clean_json_payload(kwargs),
            timeout=timeout,
        )
        return response_to_dict(response)

    def _get_or_create(
        self,
        *,
        name: str | None = None,
        resource_fields: dict | None = None,
        timeout: Timeout,
    ) -> dict:
        """Perform a POST request to get or create a named resource."""
        response = self._http_client.call(
            url=self._build_url(),
            method='POST',
            params=self._build_params(name=name),
            json=self._clean_json_payload(resource_fields) if resource_fields is not None else None,
            timeout=timeout,
        )
        return response_to_dict(response)

    def _wait_for_finish(
        self,
        *,
        url: str,
        params: QueryParams,
        timeout: Timeout,
        wait_duration: timedelta | None = None,
    ) -> dict | None:
        """Wait synchronously for an Actor job (run or build) to finish.

        Polls the job status until it reaches a terminal state or timeout.
        Handles 404 errors gracefully (job might not exist yet in replicas).

        Args:
            url: Full URL to the job endpoint.
            params: Base query parameters to include in each request.
            timeout: Timeout for each individual HTTP request.
            wait_duration: Maximum time to wait (None = indefinite).

        Returns:
            Job data dict when finished, or None if job doesn't exist after
            DEFAULT_WAIT_WHEN_JOB_NOT_EXIST seconds.

        Raises:
            ApifyApiError: If API returns errors other than 404.
        """
        deadline = (datetime.now(UTC) + wait_duration) if wait_duration is not None else None
        not_found_deadline: datetime | None = None
        actor_job: dict = {}

        while True:
            if deadline is not None:
                remaining_secs = max(0, int(to_seconds(deadline - datetime.now(UTC))))
                wait_for_finish = remaining_secs
            else:
                wait_for_finish = to_seconds(DEFAULT_WAIT_FOR_FINISH, as_int=True)

            try:
                response = self._http_client.call(
                    url=url,
                    method='GET',
                    params={**params, 'waitForFinish': wait_for_finish},
                    timeout=timeout,
                )
                result = response_to_dict(response)
                actor_job = result.get('data') or {}

                # Reset the not-found streak so a later transient 404 gets its own grace window.
                not_found_deadline = None

                is_terminal = actor_job.get('status') in _TERMINAL_STATUSES
                is_timed_out = deadline is not None and datetime.now(UTC) >= deadline

                if is_terminal or is_timed_out:
                    break

            except ApifyApiError as exc:
                catch_not_found_or_throw(exc)

                now = datetime.now(UTC)
                if deadline is not None and now >= deadline:
                    return None
                if not_found_deadline is None:
                    not_found_deadline = now + DEFAULT_WAIT_WHEN_JOB_NOT_EXIST
                elif now > not_found_deadline:
                    return None

            # It might take some time for database replicas to get up-to-date so sleep a bit before retrying
            time.sleep(0.25)

        return actor_job


@docs_group('Resource clients')
class ResourceClientAsync(ResourceClientBase):
    """Base class for asynchronous resource clients."""

    def __init__(
        self,
        *,
        base_url: str,
        public_base_url: str,
        http_client: HttpClientAsync,
        resource_path: str,
        client_registry: ClientRegistryAsync,
        resource_id: str | None = None,
        params: QueryParams | None = None,
        api_base_url: str | None = None,
    ) -> None:
        """Initialize the resource client.

        Args:
            base_url: API base URL.
            public_base_url: Public CDN base URL.
            http_client: HTTP client for making requests.
            resource_path: Resource endpoint path (e.g., 'actors', 'datasets').
            client_registry: Bundle of client classes for dependency injection.
            resource_id: Optional resource ID for single-resource clients.
            params: Optional default parameters for all requests.
            api_base_url: Base URL of the API itself, for clients of top-level resources. Defaults to `base_url`.
        """
        super().__init__(
            base_url=base_url,
            public_base_url=public_base_url,
            http_client=http_client,
            resource_path=resource_path,
            client_registry=client_registry,
            resource_id=resource_id,
            params=params,
            api_base_url=api_base_url,
        )

    async def _get(self, *, timeout: Timeout, **kwargs: QueryParamValue) -> dict | None:
        """Perform a GET request for this resource, returning the parsed response or None if not found.

        404s collapse to `None` only for ID-identified clients. Chained clients without a `resource_id`
        (e.g. `run.dataset()`) propagate `NotFoundError` - see `catch_not_found_for_resource_or_throw`.
        """
        try:
            response = await self._http_client.call(
                url=self._build_url(),
                method='GET',
                params=self._build_params(**kwargs),
                timeout=timeout,
            )
            return response_to_dict(response)
        except ApifyApiError as exc:
            catch_not_found_for_resource_or_throw(exc, self._resource_id)
            return None

    async def _update(self, *, timeout: Timeout, **kwargs: Any) -> dict:
        """Perform a PUT request to update this resource with the given fields."""
        response = await self._http_client.call(
            url=self._build_url(),
            method='PUT',
            params=self._build_params(),
            json=self._clean_json_payload(kwargs),
            timeout=timeout,
        )
        return response_to_dict(response)

    async def _delete(self, *, timeout: Timeout) -> None:
        """Perform a DELETE request to delete this resource.

        404s are swallowed (idempotent DELETE) only for ID-identified clients. Chained clients without a
        `resource_id` propagate `NotFoundError` - see `catch_not_found_for_resource_or_throw`.
        """
        try:
            await self._http_client.call(
                url=self._build_url(),
                method='DELETE',
                params=self._build_params(),
                timeout=timeout,
            )
        except ApifyApiError as exc:
            catch_not_found_for_resource_or_throw(exc, self._resource_id)

    async def _list(self, *, timeout: Timeout, **kwargs: Any) -> dict:
        """Perform a GET request to list resources."""
        response = await self._http_client.call(
            url=self._build_url(),
            method='GET',
            params=self._build_params(**kwargs),
            timeout=timeout,
        )
        return response_to_dict(response)

    async def _create(self, *, timeout: Timeout, **kwargs: Any) -> dict:
        """Perform a POST request to create a resource."""
        response = await self._http_client.call(
            url=self._build_url(),
            method='POST',
            params=self._build_params(),
            json=self._clean_json_payload(kwargs),
            timeout=timeout,
        )
        return response_to_dict(response)

    async def _get_or_create(
        self,
        *,
        name: str | None = None,
        resource_fields: dict | None = None,
        timeout: Timeout,
    ) -> dict:
        """Perform a POST request to get or create a named resource."""
        response = await self._http_client.call(
            url=self._build_url(),
            method='POST',
            params=self._build_params(name=name),
            json=self._clean_json_payload(resource_fields) if resource_fields is not None else None,
            timeout=timeout,
        )
        return response_to_dict(response)

    async def _wait_for_finish(
        self,
        *,
        url: str,
        params: QueryParams,
        timeout: Timeout,
        wait_duration: timedelta | None = None,
    ) -> dict | None:
        """Wait asynchronously for an Actor job (run or build) to finish.

        Polls the job status until it reaches a terminal state or timeout.
        Handles 404 errors gracefully (job might not exist yet in replicas).

        Args:
            url: Full URL to the job endpoint.
            params: Base query parameters to include in each request.
            timeout: Timeout for each individual HTTP request.
            wait_duration: Maximum time to wait (None = indefinite).

        Returns:
            Job data dict when finished, or None if job doesn't exist after
            DEFAULT_WAIT_WHEN_JOB_NOT_EXIST seconds.

        Raises:
            ApifyApiError: If API returns errors other than 404.
        """
        deadline = (datetime.now(UTC) + wait_duration) if wait_duration is not None else None
        not_found_deadline: datetime | None = None
        actor_job: dict = {}

        while True:
            if deadline is not None:
                remaining_secs = max(0, int(to_seconds(deadline - datetime.now(UTC))))
                wait_for_finish = remaining_secs
            else:
                wait_for_finish = to_seconds(DEFAULT_WAIT_FOR_FINISH, as_int=True)

            try:
                response = await self._http_client.call(
                    url=url,
                    method='GET',
                    params={**params, 'waitForFinish': wait_for_finish},
                    timeout=timeout,
                )
                result = response_to_dict(response)
                actor_job = result.get('data') or {}

                # Reset the not-found streak so a later transient 404 gets its own grace window.
                not_found_deadline = None

                is_terminal = actor_job.get('status') in _TERMINAL_STATUSES
                is_timed_out = deadline is not None and datetime.now(UTC) >= deadline

                if is_terminal or is_timed_out:
                    break

            except ApifyApiError as exc:
                catch_not_found_or_throw(exc)

                now = datetime.now(UTC)
                if deadline is not None and now >= deadline:
                    return None
                if not_found_deadline is None:
                    not_found_deadline = now + DEFAULT_WAIT_WHEN_JOB_NOT_EXIST
                elif now > not_found_deadline:
                    return None

            # It might take some time for database replicas to get up-to-date so sleep a bit before retrying
            await asyncio.sleep(0.25)

        return actor_job
