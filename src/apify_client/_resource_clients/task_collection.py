from __future__ import annotations

from typing import TYPE_CHECKING, Any

from apify_client._docs import docs_group
from apify_client._models import (
    CreateTaskRequest,
    ListOfTasks,
    ListOfTasksResponse,
    Task,
    TaskInput,
    TaskOptions,
    TaskPublicConfig,
    TaskResponse,
)
from apify_client._pagination import get_items_iterator, get_items_iterator_async
from apify_client._resource_clients._resource_client import ResourceClient, ResourceClientAsync
from apify_client._utils.http import validate_response
from apify_client._utils.server_args import build_actor_standby
from apify_client._utils.time import to_seconds
from apify_client._utils.validation import check_not_negative

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator
    from datetime import timedelta
    from decimal import Decimal

    from apify_client._models import TaskListItem
    from apify_client._typeddicts import TaskInputDict
    from apify_client.types import Timeout


@docs_group('Resource clients')
class TaskCollectionClient(ResourceClient):
    """Sub-client for the task collection.

    Provides methods to manage the task collection, e.g. list or create tasks. Obtain an instance via an appropriate
    method on the `ApifyClient` class.
    """

    def __init__(
        self,
        *,
        resource_path: str = 'actor-tasks',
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
        desc: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> ListOfTasks:
        """List the available tasks.

        https://docs.apify.com/api/v2#/reference/actor-tasks/task-collection/get-list-of-tasks

        Args:
            limit: How many tasks to list.
            offset: What task to include as first when retrieving the list.
            desc: Whether to sort the tasks in descending order based on their creation date.
            timeout: Timeout for the API HTTP request.

        Returns:
            The list of available tasks matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset)
        result = self._list(timeout=timeout, limit=limit, offset=offset, desc=desc)
        return validate_response(ListOfTasksResponse, result).data

    def iterate(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        desc: bool | None = None,
        chunk_size: int | None = None,
        timeout: Timeout = 'medium',
    ) -> Iterator[TaskListItem]:
        """Iterate over the available tasks.

        Simple `list` does only one API call, possibly not listing all items matching the criteria. This method
        returns an iterator that is capable of making multiple API calls to retrieve all items matching the criteria.

        https://docs.apify.com/api/v2#/reference/actor-tasks/task-collection/get-list-of-tasks

        Args:
            limit: How many tasks to list.
            offset: What task to include as first when retrieving the list.
            desc: Whether to sort the tasks in descending order based on their creation date.
            chunk_size: Maximum number of tasks requested per API call when iterating across pages.
            timeout: Timeout for the API HTTP request.

        Yields:
            The available tasks matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset, chunk_size=chunk_size)

        def _callback(*, limit: int | None = None, offset: int | None = None) -> ListOfTasks:
            return self.list(limit=limit, offset=offset, desc=desc, timeout=timeout)

        return get_items_iterator(_callback, limit=limit, offset=offset, chunk_size=chunk_size)

    def create(
        self,
        *,
        actor_id: str,
        name: str,
        build: str | None = None,
        run_timeout: timedelta | None = None,
        memory_mbytes: int | None = None,
        max_items: int | None = None,
        max_total_charge_usd: Decimal | None = None,
        restart_on_error: bool | None = None,
        task_input: TaskInputDict | TaskInput | None = None,
        title: str | None = None,
        description: str | None = None,
        server_desired_requests_per_actor_run: int | None = None,
        server_max_requests_per_actor_run: int | None = None,
        server_idle_timeout: timedelta | None = None,
        server_build: str | None = None,
        server_memory_mbytes: int | None = None,
        public_config_seo_title: str | None = None,
        public_config_seo_description: str | None = None,
        public_config_input_schema_fields: list[str] | None = None,  # ty: ignore[invalid-type-form]
        public_config_dataset_name: str | None = None,
        public_config_dataset_view: str | None = None,
        timeout: Timeout = 'medium',
        actor_standby_desired_requests_per_actor_run: int | None = None,
        actor_standby_max_requests_per_actor_run: int | None = None,
        actor_standby_idle_timeout: timedelta | None = None,
        actor_standby_build: str | None = None,
        actor_standby_memory_mbytes: int | None = None,
    ) -> Task:
        """Create a new task.

        The `public_config_*` arguments set the public display configuration of the task's landing page, which
        requires write access to the task's Actor and the task itself. Use `TaskClient.publish` for publishing.

        https://docs.apify.com/api/v2#/reference/actor-tasks/task-collection/create-task

        Args:
            actor_id: Id of the Actor that should be run.
            name: Name of the task.
            build: Actor build to run. It can be either a build tag or build number. By default, the run uses
                the build specified in the task settings (typically latest).
            memory_mbytes: Memory limit for the run, in megabytes. By default, the run uses a memory limit specified
                in the task settings.
            max_items: Maximum number of results that will be returned by runs of this task. If the Actor of this task
                is charged per result, you will not be charged for more results than the given limit.
            max_total_charge_usd: A limit on the total charged amount for pay-per-event Actors.
            run_timeout: Optional timeout for the run. By default, the run uses timeout specified
                in the task settings.
            restart_on_error: If true, the Task run process will be restarted whenever it exits with
                a non-zero status code.
            task_input: Task input object.
            title: A human-friendly equivalent of the name.
            description: Description of the task.
            server_desired_requests_per_actor_run: The desired number of concurrent HTTP requests for a single run of
                the Server Actor.
            server_max_requests_per_actor_run: The maximum number of concurrent HTTP requests for a single run of the
                Server Actor.
            server_idle_timeout: If a run of the Server Actor does not receive any requests for this time, it is shut
                down.
            server_build: The build tag or number that the Server Actor runs.
            server_memory_mbytes: The memory in megabytes for the runs of the Server Actor.
            public_config_seo_title: SEO title of the public task page. Defaults to the task title when not set.
            public_config_seo_description: SEO description of the public task page. Defaults to the task description
                when not set.
            public_config_input_schema_fields: Names of the task input fields displayed on the public task page.
            public_config_dataset_name: Name of the dataset from the Actor's dataset schema whose results are
                displayed on the public task page.
            public_config_dataset_view: View key from the Actor's dataset schema shown on the public task page.
            timeout: Timeout for the API HTTP request.
            actor_standby_desired_requests_per_actor_run: Deprecated alias of `server_desired_requests_per_actor_run`.
                Will be removed in v4.
            actor_standby_max_requests_per_actor_run: Deprecated alias of `server_max_requests_per_actor_run`. Will be
                removed in v4.
            actor_standby_idle_timeout: Deprecated alias of `server_idle_timeout`. Will be removed in v4.
            actor_standby_build: Deprecated alias of `server_build`. Will be removed in v4.
            actor_standby_memory_mbytes: Deprecated alias of `server_memory_mbytes`. Will be removed in v4.

        Returns:
            The created task.
        """
        if task_input is not None and not isinstance(task_input, TaskInput):
            task_input = TaskInput.model_validate(task_input)

        task_fields = CreateTaskRequest(
            act_id=actor_id,
            name=name,
            title=title,
            description=description,
            input=task_input,
            public_config=TaskPublicConfig(
                seo_title=public_config_seo_title,
                seo_description=public_config_seo_description,
                input_schema_fields=public_config_input_schema_fields,
                dataset_name=public_config_dataset_name,
                dataset_view=public_config_dataset_view,
            ),
            options=TaskOptions(
                build=build,
                max_items=max_items,
                max_total_charge_usd=max_total_charge_usd,
                memory_mbytes=memory_mbytes,
                timeout_secs=to_seconds(run_timeout, as_int=True),
                restart_on_error=restart_on_error,
            ),
            actor_standby=build_actor_standby(
                {
                    'server_desired_requests_per_actor_run': server_desired_requests_per_actor_run,
                    'server_max_requests_per_actor_run': server_max_requests_per_actor_run,
                    'server_idle_timeout': server_idle_timeout,
                    'server_build': server_build,
                    'server_memory_mbytes': server_memory_mbytes,
                },
                {
                    'actor_standby_desired_requests_per_actor_run': actor_standby_desired_requests_per_actor_run,
                    'actor_standby_max_requests_per_actor_run': actor_standby_max_requests_per_actor_run,
                    'actor_standby_idle_timeout': actor_standby_idle_timeout,
                    'actor_standby_build': actor_standby_build,
                    'actor_standby_memory_mbytes': actor_standby_memory_mbytes,
                },
            ),
        )
        payload = task_fields.model_dump(by_alias=True, exclude_none=True)
        if task_input is not None:
            # `exclude_none` would also drop the top-level `None` values the caller put in the input.
            payload['input'] = task_input.model_dump()
        result = self._create(timeout=timeout, **payload)
        return validate_response(TaskResponse, result).data


@docs_group('Resource clients')
class TaskCollectionClientAsync(ResourceClientAsync):
    """Sub-client for the task collection.

    Provides methods to manage the task collection, e.g. list or create tasks. Obtain an instance via an appropriate
    method on the `ApifyClientAsync` class.
    """

    def __init__(
        self,
        *,
        resource_path: str = 'actor-tasks',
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
        desc: bool | None = None,
        timeout: Timeout = 'medium',
    ) -> ListOfTasks:
        """List the available tasks.

        https://docs.apify.com/api/v2#/reference/actor-tasks/task-collection/get-list-of-tasks

        Args:
            limit: How many tasks to list.
            offset: What task to include as first when retrieving the list.
            desc: Whether to sort the tasks in descending order based on their creation date.
            timeout: Timeout for the API HTTP request.

        Returns:
            The list of available tasks matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset)
        result = await self._list(timeout=timeout, limit=limit, offset=offset, desc=desc)
        return validate_response(ListOfTasksResponse, result).data

    def iterate(
        self,
        *,
        limit: int | None = None,
        offset: int | None = None,
        desc: bool | None = None,
        chunk_size: int | None = None,
        timeout: Timeout = 'medium',
    ) -> AsyncIterator[TaskListItem]:
        """Iterate over the available tasks.

        Simple `list` does only one API call, possibly not listing all items matching the criteria. This method
        returns an iterator that is capable of making multiple API calls to retrieve all items matching the criteria.

        https://docs.apify.com/api/v2#/reference/actor-tasks/task-collection/get-list-of-tasks

        Args:
            limit: How many tasks to list.
            offset: What task to include as first when retrieving the list.
            desc: Whether to sort the tasks in descending order based on their creation date.
            chunk_size: Maximum number of tasks requested per API call when iterating across pages.
            timeout: Timeout for the API HTTP request.

        Yields:
            The available tasks matching the specified filters.
        """
        check_not_negative(limit=limit, offset=offset, chunk_size=chunk_size)

        async def _callback(*, limit: int | None = None, offset: int | None = None) -> ListOfTasks:
            return await self.list(limit=limit, offset=offset, desc=desc, timeout=timeout)

        return get_items_iterator_async(_callback, limit=limit, offset=offset, chunk_size=chunk_size)

    async def create(
        self,
        *,
        actor_id: str,
        name: str,
        build: str | None = None,
        run_timeout: timedelta | None = None,
        memory_mbytes: int | None = None,
        max_items: int | None = None,
        max_total_charge_usd: Decimal | None = None,
        restart_on_error: bool | None = None,
        task_input: TaskInputDict | TaskInput | None = None,
        title: str | None = None,
        description: str | None = None,
        server_desired_requests_per_actor_run: int | None = None,
        server_max_requests_per_actor_run: int | None = None,
        server_idle_timeout: timedelta | None = None,
        server_build: str | None = None,
        server_memory_mbytes: int | None = None,
        public_config_seo_title: str | None = None,
        public_config_seo_description: str | None = None,
        public_config_input_schema_fields: list[str] | None = None,  # ty: ignore[invalid-type-form]
        public_config_dataset_name: str | None = None,
        public_config_dataset_view: str | None = None,
        timeout: Timeout = 'medium',
        actor_standby_desired_requests_per_actor_run: int | None = None,
        actor_standby_max_requests_per_actor_run: int | None = None,
        actor_standby_idle_timeout: timedelta | None = None,
        actor_standby_build: str | None = None,
        actor_standby_memory_mbytes: int | None = None,
    ) -> Task:
        """Create a new task.

        The `public_config_*` arguments set the public display configuration of the task's landing page, which
        requires write access to the task's Actor and the task itself. Use `TaskClientAsync.publish` for publishing.

        https://docs.apify.com/api/v2#/reference/actor-tasks/task-collection/create-task

        Args:
            actor_id: Id of the Actor that should be run.
            name: Name of the task.
            build: Actor build to run. It can be either a build tag or build number. By default, the run uses
                the build specified in the task settings (typically latest).
            memory_mbytes: Memory limit for the run, in megabytes. By default, the run uses a memory limit specified
                in the task settings.
            max_items: Maximum number of results that will be returned by runs of this task. If the Actor of this task
                is charged per result, you will not be charged for more results than the given limit.
            max_total_charge_usd: A limit on the total charged amount for pay-per-event Actors.
            run_timeout: Optional timeout for the run. By default, the run uses timeout specified
                in the task settings.
            restart_on_error: If true, the Task run process will be restarted whenever it exits with
                a non-zero status code.
            task_input: Task input object.
            title: A human-friendly equivalent of the name.
            description: Description of the task.
            server_desired_requests_per_actor_run: The desired number of concurrent HTTP requests for a single run of
                the Server Actor.
            server_max_requests_per_actor_run: The maximum number of concurrent HTTP requests for a single run of the
                Server Actor.
            server_idle_timeout: If a run of the Server Actor does not receive any requests for this time, it is shut
                down.
            server_build: The build tag or number that the Server Actor runs.
            server_memory_mbytes: The memory in megabytes for the runs of the Server Actor.
            public_config_seo_title: SEO title of the public task page. Defaults to the task title when not set.
            public_config_seo_description: SEO description of the public task page. Defaults to the task description
                when not set.
            public_config_input_schema_fields: Names of the task input fields displayed on the public task page.
            public_config_dataset_name: Name of the dataset from the Actor's dataset schema whose results are
                displayed on the public task page.
            public_config_dataset_view: View key from the Actor's dataset schema shown on the public task page.
            timeout: Timeout for the API HTTP request.
            actor_standby_desired_requests_per_actor_run: Deprecated alias of `server_desired_requests_per_actor_run`.
                Will be removed in v4.
            actor_standby_max_requests_per_actor_run: Deprecated alias of `server_max_requests_per_actor_run`. Will be
                removed in v4.
            actor_standby_idle_timeout: Deprecated alias of `server_idle_timeout`. Will be removed in v4.
            actor_standby_build: Deprecated alias of `server_build`. Will be removed in v4.
            actor_standby_memory_mbytes: Deprecated alias of `server_memory_mbytes`. Will be removed in v4.

        Returns:
            The created task.
        """
        if task_input is not None and not isinstance(task_input, TaskInput):
            task_input = TaskInput.model_validate(task_input)

        task_fields = CreateTaskRequest(
            act_id=actor_id,
            name=name,
            title=title,
            description=description,
            input=task_input,
            public_config=TaskPublicConfig(
                seo_title=public_config_seo_title,
                seo_description=public_config_seo_description,
                input_schema_fields=public_config_input_schema_fields,
                dataset_name=public_config_dataset_name,
                dataset_view=public_config_dataset_view,
            ),
            options=TaskOptions(
                build=build,
                max_items=max_items,
                max_total_charge_usd=max_total_charge_usd,
                memory_mbytes=memory_mbytes,
                timeout_secs=to_seconds(run_timeout, as_int=True),
                restart_on_error=restart_on_error,
            ),
            actor_standby=build_actor_standby(
                {
                    'server_desired_requests_per_actor_run': server_desired_requests_per_actor_run,
                    'server_max_requests_per_actor_run': server_max_requests_per_actor_run,
                    'server_idle_timeout': server_idle_timeout,
                    'server_build': server_build,
                    'server_memory_mbytes': server_memory_mbytes,
                },
                {
                    'actor_standby_desired_requests_per_actor_run': actor_standby_desired_requests_per_actor_run,
                    'actor_standby_max_requests_per_actor_run': actor_standby_max_requests_per_actor_run,
                    'actor_standby_idle_timeout': actor_standby_idle_timeout,
                    'actor_standby_build': actor_standby_build,
                    'actor_standby_memory_mbytes': actor_standby_memory_mbytes,
                },
            ),
        )
        payload = task_fields.model_dump(by_alias=True, exclude_none=True)
        if task_input is not None:
            # `exclude_none` would also drop the top-level `None` values the caller put in the input.
            payload['input'] = task_input.model_dump()
        result = await self._create(timeout=timeout, **payload)
        return validate_response(TaskResponse, result).data
