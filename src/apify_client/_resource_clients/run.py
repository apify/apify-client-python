from __future__ import annotations

import json
import random
import string
import time
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal

from apify_client._docs import docs_group
from apify_client._logging import create_redirect_logger
from apify_client._logging import logger as library_logger
from apify_client._models import Run, RunResponse
from apify_client._pagination import DEFAULT_CHUNK_SIZE
from apify_client._resource_clients._resource_client import _TERMINAL_STATUSES, ResourceClient, ResourceClientAsync
from apify_client._status_message_watcher import StatusMessageWatcher, StatusMessageWatcherAsync
from apify_client._streamed_log import StreamedLog, StreamedLogAsync, resolve_since
from apify_client._utils.encoding import encode_key_value_store_record_value
from apify_client._utils.http import response_to_dict, to_safe_id, validate_response
from apify_client._utils.time import to_seconds
from apify_client._utils.validation import check_not_negative

if TYPE_CHECKING:
    import logging
    from collections.abc import AsyncIterator, Iterator
    from decimal import Decimal

    from apify_client._literals import GeneralAccess
    from apify_client._resource_clients import (
        DatasetClient,
        DatasetClientAsync,
        KeyValueStoreClient,
        KeyValueStoreClientAsync,
        LogClient,
        LogClientAsync,
        RequestQueueClient,
        RequestQueueClientAsync,
    )
    from apify_client._resource_clients.dataset import DatasetItemsPage
    from apify_client.types import ActorInput, Timeout


@docs_group('Resource clients')
class RunClient(ResourceClient):
    """Sub-client for managing a specific Actor run.

    Provides methods to manage a specific Actor run, e.g. get it, update it, abort it, or wait for it to finish.
    Obtain an instance via an appropriate method on the `ApifyClient` class.
    """

    def __init__(
        self,
        *,
        resource_id: str,
        resource_path: str = 'actor-runs',
        **kwargs: Any,
    ) -> None:
        super().__init__(
            resource_id=resource_id,
            resource_path=resource_path,
            **kwargs,
        )

    def get(self, *, wait_for_finish: timedelta | int | None = None, timeout: Timeout = 'short') -> Run | None:
        """Return information about the Actor run.

        https://docs.apify.com/api/v2#/reference/actor-runs/run-object/get-run

        Args:
            wait_for_finish: The maximum time the server waits for the run to finish, as a `timedelta` or a number of
                seconds. The API holds the response for at most 60 seconds.
            timeout: Timeout for the API HTTP request. A timeout tier is extended by `wait_for_finish`, so the
                request outlasts the time the API holds the response.

        Returns:
            The retrieved Actor run data.
        """
        wait_for_finish_secs, request_timeout = self._resolve_wait_for_finish(wait_for_finish, timeout)
        result = self._get(timeout=request_timeout, waitForFinish=wait_for_finish_secs)
        if result is None:
            return None
        return validate_response(RunResponse, result).data

    def update(
        self,
        *,
        status_message: str | None = None,
        is_status_message_terminal: bool | None = None,
        general_access: GeneralAccess | None = None,
        timeout: Timeout = 'short',
    ) -> Run:
        """Update the run with the specified fields.

        https://docs.apify.com/api/v2#/reference/actor-runs/run-object/update-run

        Args:
            status_message: The new status message for the run.
            is_status_message_terminal: Set this flag to True if this is the final status message of the Actor run.
            general_access: Determines how others can access the run and its storages.
            timeout: Timeout for the API HTTP request.

        Returns:
            The updated run.
        """
        result = self._update(
            timeout=timeout,
            statusMessage=status_message,
            isStatusMessageTerminal=is_status_message_terminal,
            generalAccess=general_access,
        )
        return validate_response(RunResponse, result).data

    def delete(self, *, timeout: Timeout = 'short') -> None:
        """Delete the run.

        https://docs.apify.com/api/v2#/reference/actor-runs/delete-run/delete-run

        Args:
            timeout: Timeout for the API HTTP request.
        """
        self._delete(timeout=timeout)

    def abort(self, *, gracefully: bool | None = None, timeout: Timeout = 'medium') -> Run:
        """Abort the Actor run which is starting or currently running and return its details.

        https://docs.apify.com/api/v2#/reference/actor-runs/abort-run/abort-run

        Args:
            gracefully: If True, the Actor run will abort gracefully. It will send `aborting` and `persistStates`
                events into the run and force-stop the run after 30 seconds. It is helpful in cases where you plan
                to resurrect the run later.
            timeout: Timeout for the API HTTP request.

        Returns:
            The data of the aborted Actor run.
        """
        response = self._http_client.call(
            url=self._build_url('abort'),
            method='POST',
            params=self._build_params(gracefully=gracefully),
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    def wait_for_finish(
        self,
        *,
        wait_duration: timedelta | None = None,
        timeout: Timeout = 'no_timeout',
    ) -> Run | None:
        """Wait synchronously until the run finishes or the server times out.

        Args:
            wait_duration: How long does the client wait for run to finish. None for indefinite.
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data. If the status on the object is not one of the terminal statuses (SUCCEEDED, FAILED,
                TIMED-OUT, ABORTED), then the run has not yet finished.
        """
        response = self._wait_for_finish(
            url=self._build_url(),
            params=self._build_params(),
            wait_duration=wait_duration,
            timeout=timeout,
        )

        if response is None:
            return None

        return validate_response(Run, response)

    def metamorph(
        self,
        *,
        target_actor_id: str,
        target_actor_build: str | None = None,
        run_input: ActorInput | None = None,
        content_type: str | None = None,
        timeout: Timeout = 'medium',
    ) -> Run:
        """Transform an Actor run into a run of another Actor with a new input.

        https://docs.apify.com/api/v2#/reference/actor-runs/metamorph-run/metamorph-run

        Args:
            target_actor_id: ID of the target Actor that the run should be transformed into.
            target_actor_build: The build of the target Actor. It can be either a build tag or build number.
                By default, the run uses the build specified in the default run configuration for the target Actor
                (typically the latest build).
            run_input: The input to pass to the new run. See `ActorInput` for the accepted values. A stream, such as an
                open file, an iterable of byte chunks, or a streamed `HttpResponse`, is uploaded in chunks without being
                held in memory. Streaming is experimental, and its behavior may change in future versions.
            content_type: The content type of the input.
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data.
        """
        if run_input is not None:
            run_input, content_type = encode_key_value_store_record_value(run_input, content_type=content_type)

        safe_target_actor_id = to_safe_id(target_actor_id)

        request_params = self._build_params(targetActorId=safe_target_actor_id, build=target_actor_build)

        response = self._http_client.call(
            url=self._build_url('metamorph'),
            method='POST',
            headers={'content-type': content_type} if content_type else None,
            data=run_input,
            params=request_params,
            timeout=timeout,
        )

        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    def resurrect(
        self,
        *,
        build: str | None = None,
        memory_mbytes: int | None = None,
        run_timeout: timedelta | None = None,
        max_items: int | None = None,
        max_total_charge_usd: Decimal | None = None,
        restart_on_error: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> Run:
        """Resurrect a finished Actor run.

        Only finished runs, i.e. runs with status SUCCEEDED, FAILED, ABORTED and TIMED-OUT can be resurrected.
        Run status will be updated to RUNNING and its container will be restarted with the same default storages.

        https://docs.apify.com/api/v2#/reference/actor-runs/resurrect-run/resurrect-run

        Args:
            build: Which Actor build the resurrected run should use. It can be either a build tag or build number.
                By default, the resurrected run uses the same build as before.
            memory_mbytes: New memory limit for the resurrected run, in megabytes. By default, the resurrected run
                uses the same memory limit as before.
            run_timeout: New timeout for the resurrected run. By default, the resurrected run uses the
                same timeout as before.
            max_items: Maximum number of items that the resurrected pay-per-result run will return. By default, the
                resurrected run uses the same limit as before. Limit can be only increased.
            max_total_charge_usd: Maximum cost for the resurrected pay-per-event run in USD. By default, the
                resurrected run uses the same limit as before. Limit can be only increased.
            restart_on_error: Determines whether the resurrected run will be restarted if it fails.
                By default, the resurrected run uses the same setting as before.
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data.
        """
        request_params = self._build_params(
            build=build,
            memory=memory_mbytes,
            timeout=to_seconds(run_timeout, as_int=True),
            maxItems=max_items,
            maxTotalChargeUsd=max_total_charge_usd,
            restartOnError=restart_on_error,
        )

        response = self._http_client.call(
            url=self._build_url('resurrect'),
            method='POST',
            params=request_params,
            timeout=timeout,
        )

        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    def reboot(self, *, timeout: Timeout = 'medium') -> Run:
        """Reboot an Actor run. Only runs that are running, i.e. runs with status RUNNING can be rebooted.

        https://docs.apify.com/api/v2#/reference/actor-runs/reboot-run/reboot-run

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data.
        """
        response = self._http_client.call(
            url=self._build_url('reboot'),
            method='POST',
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    def dataset(self) -> DatasetClient:
        """Get the client for the default dataset of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the default dataset of this Actor run.
        """
        return self._client_registry.dataset_client(
            resource_path='dataset',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    def key_value_store(self) -> KeyValueStoreClient:
        """Get the client for the default key-value store of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the default key-value store of this Actor run.
        """
        return self._client_registry.key_value_store_client(
            resource_path='key-value-store',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    def request_queue(self) -> RequestQueueClient:
        """Get the client for the default request queue of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the default request_queue of this Actor run.
        """
        return self._client_registry.request_queue_client(
            resource_path='request-queue',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    def log(self) -> LogClient:
        """Get the client for the log of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the log of this Actor run.
        """
        return self._client_registry.log_client(
            resource_path='log',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    def get_streamed_log(
        self,
        to_logger: logging.Logger | None = None,
        *,
        since: datetime | None = None,
        from_start: bool | None = None,
        timeout: Timeout = 'long',
    ) -> StreamedLog:
        """Get `StreamedLog` instance that can be used to redirect logs.

         `StreamedLog` can be explicitly started and stopped or used as a context manager. When the platform closes
         the log stream while the run is still going, for example after the run has logged nothing for several
         minutes, the stream is reopened and the redirection resumes after the last redirected message.

        Args:
            to_logger: `Logger` used for logging the redirected messages. If not provided, a new logger is created
            since: Redirect only the log messages logged at this time or later. A naive datetime is treated as UTC.
                If `None`, the whole log is redirected. Redirecting only the recent messages can be useful for
                long-running Actors, such as Server Actors.
            from_start: Deprecated, use `since` instead. `True` is the same as `since=None`, and `False` the same as
                `since=datetime.now(tz=UTC)`. Will be removed in v4.
            timeout: Timeout for the API HTTP request.

        Returns:
            `StreamedLog` instance for redirected logs.
        """
        since = resolve_since(since=since, from_start=from_start)
        if not to_logger:
            run_data = self.get(timeout=timeout)
            run_id = f'runId:{run_data.id}' if run_data and run_data.id else ''

            actor_id = run_data.act_id if run_data else ''
            actor_data = None
            if actor_id:
                actor_client = self._client_registry.actor_client(
                    resource_id=actor_id,
                    base_url=self._api_base_url,
                    public_base_url=self._public_base_url,
                    http_client=self._http_client,
                    client_registry=self._client_registry,
                )
                actor_data = actor_client.get(timeout=timeout)
            actor_name = actor_data.name if actor_data else ''

            name = ' '.join(part for part in (actor_name, run_id) if part)
            to_logger = create_redirect_logger(f'apify.{name}')

        return StreamedLog(log_client=self.log(), to_logger=to_logger, since=since)

    def charge(
        self,
        event_name: str,
        *,
        count: int = 1,
        idempotency_key: str | None = None,
        request_id: str | None = None,
        timeout: Timeout = 'short',
    ) -> None:
        """Charge for an event of a Pay-Per-Event Actor run.

        https://docs.apify.com/api/v2#/reference/actor-runs/charge-events-in-run

        Args:
            event_name: The name of the event to charge for.
            count: The number of events to charge.
            idempotency_key: A unique key to ensure idempotent charging. If not provided,
                one will be auto-generated.
            request_id: ID of the request served by a multi-tenant Actor Server run, taken from the `X-Actor-Request-ID`
                header of the incoming request. The charge then goes to the account of the caller who made that request,
                not the account that started the run.
            timeout: Timeout for the API HTTP request.

        Raises:
            ValueError: If event_name is empty or not provided.
        """
        if not event_name:
            raise ValueError('event_name is required for charging an event')

        if idempotency_key is None:
            random_suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
            timestamp_ms = int(time.time() * 1000)
            idempotency_key = f'{self._resource_id}-{event_name}-{timestamp_ms}-{random_suffix}'

        body: dict[str, str | int] = {
            'eventName': event_name,
            'count': count,
        }
        if request_id is not None:
            body['requestId'] = request_id

        self._http_client.call(
            url=self._build_url('charge'),
            method='POST',
            headers={
                'idempotency-key': idempotency_key,
                'content-type': 'application/json',
            },
            data=json.dumps(body),
            timeout=timeout,
        )

    def get_status_message_watcher(
        self,
        *,
        to_logger: logging.Logger | None = None,
        check_period: timedelta = timedelta(seconds=1),
        timeout: Timeout = 'long',
    ) -> StatusMessageWatcher:
        """Get `StatusMessageWatcher` instance that can be used to redirect status and status messages to logs.

        `StatusMessageWatcher` can be explicitly started and stopped or used as a context manager.

        Args:
            to_logger: `Logger` used for logging the status and status messages. If not provided, a new logger is
            created.
            check_period: The period with which the status message will be polled.
            timeout: Timeout for the API HTTP request.

        Returns:
            `StatusMessageWatcher` instance.
        """
        if not to_logger:
            run_data = self.get(timeout=timeout)
            run_id = f'runId:{run_data.id}' if run_data and run_data.id else ''

            actor_id = run_data.act_id if run_data else ''
            actor_data = None
            if actor_id:
                actor_client = self._client_registry.actor_client(
                    resource_id=actor_id,
                    base_url=self._api_base_url,
                    public_base_url=self._public_base_url,
                    http_client=self._http_client,
                    client_registry=self._client_registry,
                )
                actor_data = actor_client.get(timeout=timeout)
            actor_name = actor_data.name if actor_data else ''

            name = ' '.join(part for part in (actor_name, run_id) if part)
            to_logger = create_redirect_logger(f'apify.{name}')

        return StatusMessageWatcher(run_client=self, to_logger=to_logger, check_period=check_period)

    def iterate_dataset_items(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        clean: bool | None = None,
        fields: list[str] | None = None,
        omit: list[str] | None = None,
        unwind: list[str] | None = None,
        skip_empty: bool | None = None,
        skip_hidden: bool | None = None,
        chunk_size: int | None = None,
        poll_interval: timedelta = timedelta(seconds=5),
        timeout: Timeout = 'long',
    ) -> Iterator[dict]:
        """Iterate over the items of the run's default dataset while the run is still producing them.

        While the run has not finished, each poll yields the rows below the dataset's `item_count` and then waits up to
        `poll_interval` for the run to finish, so the last rows are read as soon as it does. Each page is requested with
        a `limit` that ends at `item_count`, so it covers exactly the rows it asks for, whatever the filters or `unwind`
        do to the items. `item_count` lags a few seconds behind the pushed items, so once the run reaches a terminal
        status, the rows past it are read a page at a time until none are left, and the iterator returns. On a
        `last_run()` client, the iterator sticks to the run that its first request resolves to.

        https://docs.apify.com/api/v2#/reference/datasets/item-collection/get-items

        Args:
            offset: Number of items that should be skipped at the start. The default value is 0.
            limit: Maximum number of dataset rows to scan. Fewer items are yielded when filters drop some, more
                when `unwind` splits a row into several. By default there is no limit.
            clean: If True, returns only non-empty items and skips hidden fields (i.e. fields starting with
                the # character). The clean parameter is just a shortcut for skip_hidden=True and skip_empty=True
                parameters.
            fields: A list of fields which should be picked from the items, only these fields will remain in
                the resulting record objects.
            omit: A list of fields which should be omitted from the items.
            unwind: A list of fields which should be unwound, in order which they should be processed. Each field
                should be either an array or an object. If the field is an array then every element of the array
                will become a separate record and merged with parent object. If the unwound field is an object then
                it is merged with the parent object.
            skip_empty: If True, then empty items are skipped from the output.
            skip_hidden: If True, then hidden fields are skipped from the output, i.e. fields starting with
                the # character.
            chunk_size: Maximum number of dataset rows requested per API call.
            poll_interval: How long to wait for the run to finish between polls.
            timeout: Timeout for each API HTTP request.

        Yields:
            An item from the dataset.
        """
        check_not_negative(limit=limit, offset=offset, chunk_size=chunk_size)
        page_size = chunk_size or DEFAULT_CHUNK_SIZE
        position = offset or 0
        end = position + limit if limit else None

        run = self.get(timeout=timeout)
        # A `last_run()` client resolves `runs/last` per request, so a newer run would swap the dataset mid-iteration.
        run_client = (
            self._client_registry.run_client(
                resource_id=run.id,
                base_url=self._api_base_url,
                public_base_url=self._public_base_url,
                http_client=self._http_client,
                client_registry=self._client_registry,
            )
            if run is not None and run.id != self._resource_id
            else self
        )
        dataset_client = run_client.dataset()

        def list_page(page_offset: int, page_limit: int) -> DatasetItemsPage:
            return dataset_client.list_items(
                offset=page_offset,
                limit=page_limit,
                clean=clean,
                fields=fields,
                omit=omit,
                unwind=unwind,
                skip_empty=skip_empty,
                skip_hidden=skip_hidden,
                timeout=timeout,
            )

        while True:
            is_finished = run is None or run.status in _TERMINAL_STATUSES
            dataset = dataset_client.get(timeout=timeout)
            item_count = dataset.item_count if dataset else 0
            if end is not None:
                item_count = min(item_count, end)

            while position < item_count:
                page_limit = min(page_size, item_count - position)
                page = list_page(position, page_limit)
                yield from page.items
                position += page_limit

            if end is not None and position >= end:
                return
            if is_finished:
                break
            run = run_client.wait_for_finish(wait_duration=poll_interval, timeout=timeout)

        while True:
            page_limit = min(page_size, end - position) if end is not None else page_size
            page = list_page(position, page_limit)
            yield from page.items
            # Only an empty page marks the end, as filters can shorten a full one. A page that `clean`, `skip_empty` or
            # `unwind` emptied past a lagging `item_count` reports no scanned rows either, so a plain read checks.
            if not page.count and (
                not (clean or skip_empty or unwind)
                or not dataset_client.list_items(offset=position, limit=1, timeout=timeout).items
            ):
                return
            position += page_limit
            if end is not None and position >= end:
                return

    def _wait_with_logs(
        self,
        *,
        logger: logging.Logger | Literal['default'] | None,
        wait_duration: timedelta | None,
        timeout: Timeout,
    ) -> Run | None:
        """Wait for the run to finish while redirecting its log and status messages to `logger`.

        `'default'` redirects to a logger named after the Actor and run, and `None` waits without any redirection. A
        failure to set up the redirection never fails the wait: the run is then waited for without it.
        """
        if logger is None:
            return self.wait_for_finish(wait_duration=wait_duration, timeout=timeout)

        to_logger = None if logger == 'default' else logger

        try:
            # With the default logger, each helper rebuilds the same redirect logger from scratch, so both must exist
            # before either starts polling; otherwise the streamed log reconfigures a logger the status watcher thread
            # is already writing into.
            status_watcher = self.get_status_message_watcher(to_logger=to_logger)
            streamed_log = self.get_streamed_log(to_logger=to_logger)
        except Exception as exc:
            # The run has already started, so the caller must get it even when the redirection cannot be set up.
            library_logger.warning(
                'Waiting for run %s without log redirection, which could not be set up: %r', self.resource_id, exc
            )
            return self.wait_for_finish(wait_duration=wait_duration, timeout=timeout)

        with status_watcher, streamed_log:
            return self.wait_for_finish(wait_duration=wait_duration, timeout=timeout)


@docs_group('Resource clients')
class RunClientAsync(ResourceClientAsync):
    """Sub-client for managing a specific Actor run.

    Provides methods to manage a specific Actor run, e.g. get it, update it, abort it, or wait for it to finish.
    Obtain an instance via an appropriate method on the `ApifyClientAsync` class.
    """

    def __init__(
        self,
        *,
        resource_id: str,
        resource_path: str = 'actor-runs',
        **kwargs: Any,
    ) -> None:
        super().__init__(
            resource_id=resource_id,
            resource_path=resource_path,
            **kwargs,
        )

    async def get(self, *, wait_for_finish: timedelta | int | None = None, timeout: Timeout = 'short') -> Run | None:
        """Return information about the Actor run.

        https://docs.apify.com/api/v2#/reference/actor-runs/run-object/get-run

        Args:
            wait_for_finish: The maximum time the server waits for the run to finish, as a `timedelta` or a number of
                seconds. The API holds the response for at most 60 seconds.
            timeout: Timeout for the API HTTP request. A timeout tier is extended by `wait_for_finish`, so the
                request outlasts the time the API holds the response.

        Returns:
            The retrieved Actor run data.
        """
        wait_for_finish_secs, request_timeout = self._resolve_wait_for_finish(wait_for_finish, timeout)
        result = await self._get(timeout=request_timeout, waitForFinish=wait_for_finish_secs)
        if result is None:
            return None
        return validate_response(RunResponse, result).data

    async def update(
        self,
        *,
        status_message: str | None = None,
        is_status_message_terminal: bool | None = None,
        general_access: GeneralAccess | None = None,
        timeout: Timeout = 'short',
    ) -> Run:
        """Update the run with the specified fields.

        https://docs.apify.com/api/v2#/reference/actor-runs/run-object/update-run

        Args:
            status_message: The new status message for the run.
            is_status_message_terminal: Set this flag to True if this is the final status message of the Actor run.
            general_access: Determines how others can access the run and its storages.
            timeout: Timeout for the API HTTP request.

        Returns:
            The updated run.
        """
        result = await self._update(
            timeout=timeout,
            statusMessage=status_message,
            isStatusMessageTerminal=is_status_message_terminal,
            generalAccess=general_access,
        )
        return validate_response(RunResponse, result).data

    async def abort(self, *, gracefully: bool | None = None, timeout: Timeout = 'medium') -> Run:
        """Abort the Actor run which is starting or currently running and return its details.

        https://docs.apify.com/api/v2#/reference/actor-runs/abort-run/abort-run

        Args:
            gracefully: If True, the Actor run will abort gracefully. It will send `aborting` and `persistStates`
                events into the run and force-stop the run after 30 seconds. It is helpful in cases where you plan
                to resurrect the run later.
            timeout: Timeout for the API HTTP request.

        Returns:
            The data of the aborted Actor run.
        """
        response = await self._http_client.call(
            url=self._build_url('abort'),
            method='POST',
            params=self._build_params(gracefully=gracefully),
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    async def wait_for_finish(
        self,
        *,
        wait_duration: timedelta | None = None,
        timeout: Timeout = 'no_timeout',
    ) -> Run | None:
        """Wait asynchronously until the run finishes or the server times out.

        Args:
            wait_duration: How long does the client wait for run to finish. None for indefinite.
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data. If the status on the object is not one of the terminal statuses (SUCCEEDED, FAILED,
                TIMED-OUT, ABORTED), then the run has not yet finished.
        """
        response = await self._wait_for_finish(
            url=self._build_url(),
            params=self._build_params(),
            wait_duration=wait_duration,
            timeout=timeout,
        )
        return validate_response(Run, response) if response is not None else None

    async def delete(self, *, timeout: Timeout = 'short') -> None:
        """Delete the run.

        https://docs.apify.com/api/v2#/reference/actor-runs/delete-run/delete-run

        Args:
            timeout: Timeout for the API HTTP request.
        """
        await self._delete(timeout=timeout)

    async def metamorph(
        self,
        *,
        target_actor_id: str,
        target_actor_build: str | None = None,
        run_input: ActorInput | None = None,
        content_type: str | None = None,
        timeout: Timeout = 'medium',
    ) -> Run:
        """Transform an Actor run into a run of another Actor with a new input.

        https://docs.apify.com/api/v2#/reference/actor-runs/metamorph-run/metamorph-run

        Args:
            target_actor_id: ID of the target Actor that the run should be transformed into.
            target_actor_build: The build of the target Actor. It can be either a build tag or build number.
                By default, the run uses the build specified in the default run configuration for the target Actor
                (typically the latest build).
            run_input: The input to pass to the new run. See `ActorInput` for the accepted values. A stream, such as an
                open file, an iterable of byte chunks, or a streamed `HttpResponse`, is uploaded in chunks without being
                held in memory. Streaming is experimental, and its behavior may change in future versions.
            content_type: The content type of the input.
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data.
        """
        if run_input is not None:
            run_input, content_type = encode_key_value_store_record_value(run_input, content_type=content_type)

        safe_target_actor_id = to_safe_id(target_actor_id)

        request_params = self._build_params(
            targetActorId=safe_target_actor_id,
            build=target_actor_build,
        )

        response = await self._http_client.call(
            url=self._build_url('metamorph'),
            method='POST',
            headers={'content-type': content_type} if content_type else None,
            data=run_input,
            params=request_params,
            timeout=timeout,
        )

        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    async def resurrect(
        self,
        *,
        build: str | None = None,
        memory_mbytes: int | None = None,
        run_timeout: timedelta | None = None,
        max_items: int | None = None,
        max_total_charge_usd: Decimal | None = None,
        restart_on_error: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> Run:
        """Resurrect a finished Actor run.

        Only finished runs, i.e. runs with status SUCCEEDED, FAILED, ABORTED and TIMED-OUT can be resurrected.
        Run status will be updated to RUNNING and its container will be restarted with the same default storages.

        https://docs.apify.com/api/v2#/reference/actor-runs/resurrect-run/resurrect-run

        Args:
            build: Which Actor build the resurrected run should use. It can be either a build tag or build number.
                By default, the resurrected run uses the same build as before.
            memory_mbytes: New memory limit for the resurrected run, in megabytes. By default, the resurrected run
                uses the same memory limit as before.
            run_timeout: New timeout for the resurrected run. By default, the resurrected run uses the
                same timeout as before.
            max_items: Maximum number of items that the resurrected pay-per-result run will return. By default, the
                resurrected run uses the same limit as before. Limit can be only increased.
            max_total_charge_usd: Maximum cost for the resurrected pay-per-event run in USD. By default, the
                resurrected run uses the same limit as before. Limit can be only increased.
            restart_on_error: Determines whether the resurrected run will be restarted if it fails.
                By default, the resurrected run uses the same setting as before.
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data.
        """
        request_params = self._build_params(
            build=build,
            memory=memory_mbytes,
            timeout=to_seconds(run_timeout, as_int=True),
            maxItems=max_items,
            maxTotalChargeUsd=max_total_charge_usd,
            restartOnError=restart_on_error,
        )

        response = await self._http_client.call(
            url=self._build_url('resurrect'),
            method='POST',
            params=request_params,
            timeout=timeout,
        )

        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    async def reboot(self, *, timeout: Timeout = 'medium') -> Run:
        """Reboot an Actor run. Only runs that are running, i.e. runs with status RUNNING can be rebooted.

        https://docs.apify.com/api/v2#/reference/actor-runs/reboot-run/reboot-run

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The Actor run data.
        """
        response = await self._http_client.call(
            url=self._build_url('reboot'),
            method='POST',
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(RunResponse, result).data

    def dataset(self) -> DatasetClientAsync:
        """Get the client for the default dataset of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the default dataset of this Actor run.
        """
        return self._client_registry.dataset_client(
            resource_path='dataset',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    def key_value_store(self) -> KeyValueStoreClientAsync:
        """Get the client for the default key-value store of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the default key-value store of this Actor run.
        """
        return self._client_registry.key_value_store_client(
            resource_path='key-value-store',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    def request_queue(self) -> RequestQueueClientAsync:
        """Get the client for the default request queue of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the default request_queue of this Actor run.
        """
        return self._client_registry.request_queue_client(
            resource_path='request-queue',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    def log(self) -> LogClientAsync:
        """Get the client for the log of the Actor run.

        https://docs.apify.com/api/v2#/reference/actors/last-run-object-and-its-storages

        Returns:
            A client allowing access to the log of this Actor run.
        """
        return self._client_registry.log_client(
            resource_path='log',
            params=self._default_params,
            **self._base_client_kwargs,
        )

    async def get_streamed_log(
        self,
        to_logger: logging.Logger | None = None,
        *,
        since: datetime | None = None,
        from_start: bool | None = None,
        timeout: Timeout = 'long',
    ) -> StreamedLogAsync:
        """Get `StreamedLog` instance that can be used to redirect logs.

         `StreamedLog` can be explicitly started and stopped or used as a context manager. When the platform closes
         the log stream while the run is still going, for example after the run has logged nothing for several
         minutes, the stream is reopened and the redirection resumes after the last redirected message.

        Args:
            to_logger: `Logger` used for logging the redirected messages. If not provided, a new logger is created
            since: Redirect only the log messages logged at this time or later. A naive datetime is treated as UTC.
                If `None`, the whole log is redirected. Redirecting only the recent messages can be useful for
                long-running Actors, such as Server Actors.
            from_start: Deprecated, use `since` instead. `True` is the same as `since=None`, and `False` the same as
                `since=datetime.now(tz=UTC)`. Will be removed in v4.
            timeout: Timeout for the API HTTP request.

        Returns:
            `StreamedLog` instance for redirected logs.
        """
        since = resolve_since(since=since, from_start=from_start)
        if not to_logger:
            run_data = await self.get(timeout=timeout)
            run_id = f'runId:{run_data.id}' if run_data and run_data.id else ''

            actor_id = run_data.act_id if run_data else ''
            actor_data = None
            if actor_id:
                actor_client = self._client_registry.actor_client(
                    resource_id=actor_id,
                    base_url=self._api_base_url,
                    public_base_url=self._public_base_url,
                    http_client=self._http_client,
                    client_registry=self._client_registry,
                )
                actor_data = await actor_client.get(timeout=timeout)
            actor_name = actor_data.name if actor_data else ''

            name = ' '.join(part for part in (actor_name, run_id) if part)
            to_logger = create_redirect_logger(f'apify.{name}')

        return StreamedLogAsync(log_client=self.log(), to_logger=to_logger, since=since)

    async def charge(
        self,
        event_name: str,
        *,
        count: int = 1,
        idempotency_key: str | None = None,
        request_id: str | None = None,
        timeout: Timeout = 'short',
    ) -> None:
        """Charge for an event of a Pay-Per-Event Actor run.

        https://docs.apify.com/api/v2#/reference/actor-runs/charge-events-in-run

        Args:
            event_name: The name of the event to charge for.
            count: The number of events to charge.
            idempotency_key: A unique key to ensure idempotent charging. If not provided,
                one will be auto-generated.
            request_id: ID of the request served by a multi-tenant Actor Server run, taken from the `X-Actor-Request-ID`
                header of the incoming request. The charge then goes to the account of the caller who made that request,
                not the account that started the run.
            timeout: Timeout for the API HTTP request.

        Raises:
            ValueError: If event_name is empty or not provided.
        """
        if not event_name:
            raise ValueError('event_name is required for charging an event')

        if idempotency_key is None:
            random_suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
            timestamp_ms = int(time.time() * 1000)
            idempotency_key = f'{self._resource_id}-{event_name}-{timestamp_ms}-{random_suffix}'

        body: dict[str, str | int] = {
            'eventName': event_name,
            'count': count,
        }
        if request_id is not None:
            body['requestId'] = request_id

        await self._http_client.call(
            url=self._build_url('charge'),
            method='POST',
            headers={
                'idempotency-key': idempotency_key,
                'content-type': 'application/json',
            },
            data=json.dumps(body),
            timeout=timeout,
        )

    async def get_status_message_watcher(
        self,
        *,
        to_logger: logging.Logger | None = None,
        check_period: timedelta = timedelta(seconds=1),
        timeout: Timeout = 'long',
    ) -> StatusMessageWatcherAsync:
        """Get `StatusMessageWatcher` instance that can be used to redirect status and status messages to logs.

        `StatusMessageWatcher` can be explicitly started and stopped or used as a context manager.

        Args:
            to_logger: `Logger` used for logging the status and status messages. If not provided, a new logger is
            created.
            check_period: The period with which the status message will be polled.
            timeout: Timeout for the API HTTP request.

        Returns:
            `StatusMessageWatcher` instance.
        """
        if not to_logger:
            run_data = await self.get(timeout=timeout)

            run_id = f'runId:{run_data.id}' if run_data and run_data.id else ''

            actor_id = run_data.act_id if run_data else ''
            actor_data = None
            if actor_id:
                actor_client = self._client_registry.actor_client(
                    resource_id=actor_id,
                    base_url=self._api_base_url,
                    public_base_url=self._public_base_url,
                    http_client=self._http_client,
                    client_registry=self._client_registry,
                )
                actor_data = await actor_client.get(timeout=timeout)
            actor_name = actor_data.name if actor_data else ''

            name = ' '.join(part for part in (actor_name, run_id) if part)
            to_logger = create_redirect_logger(f'apify.{name}')

        return StatusMessageWatcherAsync(run_client=self, to_logger=to_logger, check_period=check_period)

    async def iterate_dataset_items(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        clean: bool | None = None,
        fields: list[str] | None = None,
        omit: list[str] | None = None,
        unwind: list[str] | None = None,
        skip_empty: bool | None = None,
        skip_hidden: bool | None = None,
        chunk_size: int | None = None,
        poll_interval: timedelta = timedelta(seconds=5),
        timeout: Timeout = 'long',
    ) -> AsyncIterator[dict]:
        """Iterate over the items of the run's default dataset while the run is still producing them.

        While the run has not finished, each poll yields the rows below the dataset's `item_count` and then waits up to
        `poll_interval` for the run to finish, so the last rows are read as soon as it does. Each page is requested with
        a `limit` that ends at `item_count`, so it covers exactly the rows it asks for, whatever the filters or `unwind`
        do to the items. `item_count` lags a few seconds behind the pushed items, so once the run reaches a terminal
        status, the rows past it are read a page at a time until none are left, and the iterator returns. On a
        `last_run()` client, the iterator sticks to the run that its first request resolves to.

        https://docs.apify.com/api/v2#/reference/datasets/item-collection/get-items

        Args:
            offset: Number of items that should be skipped at the start. The default value is 0.
            limit: Maximum number of dataset rows to scan. Fewer items are yielded when filters drop some, more
                when `unwind` splits a row into several. By default there is no limit.
            clean: If True, returns only non-empty items and skips hidden fields (i.e. fields starting with
                the # character). The clean parameter is just a shortcut for skip_hidden=True and skip_empty=True
                parameters.
            fields: A list of fields which should be picked from the items, only these fields will remain in
                the resulting record objects.
            omit: A list of fields which should be omitted from the items.
            unwind: A list of fields which should be unwound, in order which they should be processed. Each field
                should be either an array or an object. If the field is an array then every element of the array
                will become a separate record and merged with parent object. If the unwound field is an object then
                it is merged with the parent object.
            skip_empty: If True, then empty items are skipped from the output.
            skip_hidden: If True, then hidden fields are skipped from the output, i.e. fields starting with
                the # character.
            chunk_size: Maximum number of dataset rows requested per API call.
            poll_interval: How long to wait for the run to finish between polls.
            timeout: Timeout for each API HTTP request.

        Yields:
            An item from the dataset.
        """
        check_not_negative(limit=limit, offset=offset, chunk_size=chunk_size)
        page_size = chunk_size or DEFAULT_CHUNK_SIZE
        position = offset or 0
        end = position + limit if limit else None

        run = await self.get(timeout=timeout)
        # A `last_run()` client resolves `runs/last` per request, so a newer run would swap the dataset mid-iteration.
        run_client = (
            self._client_registry.run_client(
                resource_id=run.id,
                base_url=self._api_base_url,
                public_base_url=self._public_base_url,
                http_client=self._http_client,
                client_registry=self._client_registry,
            )
            if run is not None and run.id != self._resource_id
            else self
        )
        dataset_client = run_client.dataset()

        async def list_page(page_offset: int, page_limit: int) -> DatasetItemsPage:
            return await dataset_client.list_items(
                offset=page_offset,
                limit=page_limit,
                clean=clean,
                fields=fields,
                omit=omit,
                unwind=unwind,
                skip_empty=skip_empty,
                skip_hidden=skip_hidden,
                timeout=timeout,
            )

        while True:
            is_finished = run is None or run.status in _TERMINAL_STATUSES
            dataset = await dataset_client.get(timeout=timeout)
            item_count = dataset.item_count if dataset else 0
            if end is not None:
                item_count = min(item_count, end)

            while position < item_count:
                page_limit = min(page_size, item_count - position)
                page = await list_page(position, page_limit)
                for item in page.items:
                    yield item
                position += page_limit

            if end is not None and position >= end:
                return
            if is_finished:
                break
            run = await run_client.wait_for_finish(wait_duration=poll_interval, timeout=timeout)

        while True:
            page_limit = min(page_size, end - position) if end is not None else page_size
            page = await list_page(position, page_limit)
            for item in page.items:
                yield item
            # Only an empty page marks the end, as filters can shorten a full one. A page that `clean`, `skip_empty` or
            # `unwind` emptied past a lagging `item_count` reports no scanned rows either, so a plain read checks.
            if not page.count and (
                not (clean or skip_empty or unwind)
                or not (await dataset_client.list_items(offset=position, limit=1, timeout=timeout)).items
            ):
                return
            position += page_limit
            if end is not None and position >= end:
                return

    async def _wait_with_logs(
        self,
        *,
        logger: logging.Logger | Literal['default'] | None,
        wait_duration: timedelta | None,
        timeout: Timeout,
    ) -> Run | None:
        """Wait for the run to finish while redirecting its log and status messages to `logger`.

        `'default'` redirects to a logger named after the Actor and run, and `None` waits without any redirection. A
        failure to set up the redirection never fails the wait: the run is then waited for without it.
        """
        if logger is None:
            return await self.wait_for_finish(wait_duration=wait_duration, timeout=timeout)

        to_logger = None if logger == 'default' else logger

        try:
            # With the default logger, each helper rebuilds the same redirect logger from scratch, so both must exist
            # before either starts polling; otherwise the streamed log reconfigures a logger the status watcher task
            # is already writing into.
            status_watcher = await self.get_status_message_watcher(to_logger=to_logger)
            streamed_log = await self.get_streamed_log(to_logger=to_logger)
        except Exception as exc:
            # The run has already started, so the caller must get it even when the redirection cannot be set up.
            library_logger.warning(
                'Waiting for run %s without log redirection, which could not be set up: %r', self.resource_id, exc
            )
            return await self.wait_for_finish(wait_duration=wait_duration, timeout=timeout)

        async with status_watcher, streamed_log:
            return await self.wait_for_finish(wait_duration=wait_duration, timeout=timeout)
