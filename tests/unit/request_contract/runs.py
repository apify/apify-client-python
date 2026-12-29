from __future__ import annotations

import base64
import json
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from .case import (
    ACTOR,
    DATASET,
    EMPTY_LIST_PAGE,
    NOT_FOUND,
    RUN,
    TASK,
    ExpectedRequest,
    RequestCase,
    StubResponse,
    ok,
)

LOGGER = logging.getLogger(__name__)

LOG_TEXT = '2026-01-01T00:00:00.000Z Log line\n'

LOG_RESPONSE = StubResponse(body=LOG_TEXT.encode(), headers={'Content-Type': 'text/plain; charset=utf-8'})

EMPTY_ITEMS_PAGE = StubResponse(
    json=[],
    headers={
        'X-Apify-Pagination-Total': '0',
        'X-Apify-Pagination-Offset': '0',
        'X-Apify-Pagination-Count': '0',
        'X-Apify-Pagination-Limit': '1000',
        'X-Apify-Pagination-Desc': 'false',
    },
)

TASK_INPUT = {'foo': 'bar'}

WEBHOOKS = [{'event_types': ['ACTOR.RUN.SUCCEEDED'], 'request_url': 'https://example.com/webhook'}]

WEBHOOKS_PARAM = base64.b64encode(
    json.dumps([{'eventTypes': ['ACTOR.RUN.SUCCEEDED'], 'requestUrl': 'https://example.com/webhook'}]).encode()
).decode()

RUN_OPTIONS_KWARGS = {
    'build': 'beta',
    'max_items': 100,
    'max_total_charge_usd': Decimal('1.5'),
    'memory_mbytes': 1024,
    'run_timeout': timedelta(seconds=60),
    'restart_on_error': True,
}

RUN_OPTIONS_QUERY = {
    'build': 'beta',
    'maxItems': '100',
    'maxTotalChargeUsd': '1.5',
    'memory': '1024',
    'timeout': '60',
    'restartOnError': 'true',
}

TASK_FIELDS_KWARGS = {
    **RUN_OPTIONS_KWARGS,
    'task_input': TASK_INPUT,
    'title': 'Task title',
    'description': 'Task description',
    'server_desired_requests_per_actor_run': 2,
    'server_max_requests_per_actor_run': 4,
    'server_idle_timeout': timedelta(seconds=90),
    'server_build': 'server',
    'server_memory_mbytes': 2048,
    'public_config_seo_title': 'SEO title',
    'public_config_seo_description': 'SEO description',
    'public_config_input_schema_fields': ['foo', 'baz'],
    'public_config_dataset_name': 'default',
    'public_config_dataset_view': 'overview',
}

TASK_FIELDS_JSON = {
    'title': 'Task title',
    'description': 'Task description',
    'input': TASK_INPUT,
    'publicConfig': {
        'seoTitle': 'SEO title',
        'seoDescription': 'SEO description',
        'inputSchemaFields': ['foo', 'baz'],
        'datasetName': 'default',
        'datasetView': 'overview',
    },
    'options': {
        'build': 'beta',
        'maxItems': 100,
        'maxTotalChargeUsd': 1.5,
        'memoryMbytes': 1024,
        'timeoutSecs': 60,
        'restartOnError': True,
    },
    'actorStandby': {
        'desiredRequestsPerActorRun': 2,
        'maxRequestsPerActorRun': 4,
        'idleTimeoutSecs': 90,
        'build': 'server',
        'memoryMbytes': 2048,
    },
}

DEPRECATED_SERVER_KWARGS = {
    'actor_standby_desired_requests_per_actor_run': 2,
    'actor_standby_max_requests_per_actor_run': 4,
    'actor_standby_idle_timeout': timedelta(seconds=90),
    'actor_standby_build': 'server',
    'actor_standby_memory_mbytes': 2048,
}

DEPRECATED_SERVER_JSON = {'actorStandby': TASK_FIELDS_JSON['actorStandby']}

CASES: list[RequestCase] = [
    RequestCase(
        id='run-get',
        client=lambda c: c.run('run-id'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actor-runs/run-id'),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-get-wait-for-finish',
        client=lambda c: c.run('run-id'),
        method='get',
        kwargs={'wait_for_finish': 30},
        requests=(ExpectedRequest('GET', '/v2/actor-runs/run-id', query={'waitForFinish': '30'}),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-get-last-run-of-task',
        client=lambda c: c.task('task-id').last_run(status='SUCCEEDED', origin='API'),
        method='get',
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/actor-tasks/task-id/runs/last',
                query={'status': 'SUCCEEDED', 'origin': 'API'},
            ),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-update',
        client=lambda c: c.run('run-id'),
        method='update',
        kwargs={
            'status_message': 'Crawled 10 pages',
            'is_status_message_terminal': True,
            'general_access': 'RESTRICTED',
        },
        requests=(
            ExpectedRequest(
                'PUT',
                '/v2/actor-runs/run-id',
                json={
                    'statusMessage': 'Crawled 10 pages',
                    'isStatusMessageTerminal': True,
                    'generalAccess': 'RESTRICTED',
                },
            ),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-update-status-message',
        client=lambda c: c.run('run-id'),
        method='update',
        kwargs={'status_message': 'Crawled 10 pages'},
        requests=(ExpectedRequest('PUT', '/v2/actor-runs/run-id', json={'statusMessage': 'Crawled 10 pages'}),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-delete',
        client=lambda c: c.run('run-id'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actor-runs/run-id'),),
        result=None,
    ),
    RequestCase(
        id='run-abort-gracefully',
        client=lambda c: c.run('run-id'),
        method='abort',
        kwargs={'gracefully': True},
        requests=(ExpectedRequest('POST', '/v2/actor-runs/run-id/abort', query={'gracefully': 'true'}),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-wait-for-finish',
        client=lambda c: c.run('run-id'),
        method='wait_for_finish',
        requests=(ExpectedRequest('GET', '/v2/actor-runs/run-id', query={'waitForFinish': '999999'}),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-wait-for-finish-zero-duration',
        client=lambda c: c.run('run-id'),
        method='wait_for_finish',
        kwargs={'wait_duration': timedelta(0)},
        requests=(ExpectedRequest('GET', '/v2/actor-runs/run-id', query={'waitForFinish': '0'}),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-metamorph-all-params',
        client=lambda c: c.run('run-id'),
        method='metamorph',
        kwargs={
            'target_actor_id': 'username/actor-name',
            'target_actor_build': 'beta',
            'run_input': TASK_INPUT,
            'content_type': 'application/json',
        },
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actor-runs/run-id/metamorph',
                query={'targetActorId': 'username~actor-name', 'build': 'beta'},
                json=TASK_INPUT,
                headers={'Content-Type': 'application/json'},
            ),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-resurrect-all-params',
        client=lambda c: c.run('run-id'),
        method='resurrect',
        kwargs=RUN_OPTIONS_KWARGS,
        requests=(ExpectedRequest('POST', '/v2/actor-runs/run-id/resurrect', query=RUN_OPTIONS_QUERY),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-reboot',
        client=lambda c: c.run('run-id'),
        method='reboot',
        requests=(ExpectedRequest('POST', '/v2/actor-runs/run-id/reboot'),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='run-dataset',
        client=lambda c: c.run('run-id'),
        method='dataset',
        consume='client',
        child_path='/v2/actor-runs/run-id/dataset',
    ),
    RequestCase(
        id='run-dataset-of-last-run',
        client=lambda c: c.task('task-id').last_run(status='SUCCEEDED'),
        method='dataset',
        consume='client',
        child_path='/v2/actor-tasks/task-id/runs/last/dataset',
        child_params={'status': 'SUCCEEDED'},
    ),
    RequestCase(
        id='run-key-value-store',
        client=lambda c: c.run('run-id'),
        method='key_value_store',
        consume='client',
        child_path='/v2/actor-runs/run-id/key-value-store',
    ),
    RequestCase(
        id='run-request-queue',
        client=lambda c: c.run('run-id'),
        method='request_queue',
        consume='client',
        child_path='/v2/actor-runs/run-id/request-queue',
    ),
    RequestCase(
        id='run-log',
        client=lambda c: c.run('run-id'),
        method='log',
        consume='client',
        child_path='/v2/actor-runs/run-id/log',
    ),
    RequestCase(
        id='run-get-streamed-log',
        client=lambda c: c.run('run-id'),
        method='get_streamed_log',
        kwargs={'to_logger': LOGGER, 'since': datetime(2026, 1, 1, tzinfo=UTC)},
        requests=(
            ExpectedRequest('GET', '/v2/actor-runs/run-id'),
            ExpectedRequest('GET', '/v2/actors/actor-id'),
        ),
        responses=(ok(RUN), ok(ACTOR)),
    ),
    RequestCase(
        id='run-get-streamed-log-from-start',
        deprecated=True,
        client=lambda c: c.run('run-id'),
        method='get_streamed_log',
        kwargs={'to_logger': LOGGER, 'from_start': True},
        requests=(
            ExpectedRequest('GET', '/v2/actor-runs/run-id'),
            ExpectedRequest('GET', '/v2/actors/actor-id'),
        ),
        responses=(ok(RUN), ok(ACTOR)),
    ),
    RequestCase(
        id='run-get-status-message-watcher',
        client=lambda c: c.run('run-id'),
        method='get_status_message_watcher',
        kwargs={'to_logger': LOGGER, 'check_period': timedelta(seconds=2)},
        requests=(
            ExpectedRequest('GET', '/v2/actor-runs/run-id'),
            ExpectedRequest('GET', '/v2/actors/actor-id'),
        ),
        responses=(ok(RUN), ok(ACTOR)),
    ),
    RequestCase(
        id='run-charge-all-params',
        client=lambda c: c.run('run-id'),
        method='charge',
        kwargs={
            'event_name': 'page-crawled',
            'count': 3,
            'idempotency_key': 'idempotency-key',
            'request_id': 'request-id',
        },
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actor-runs/run-id/charge',
                json={'eventName': 'page-crawled', 'count': 3, 'requestId': 'request-id'},
                headers={'Idempotency-Key': 'idempotency-key'},
            ),
        ),
        result=None,
    ),
    RequestCase(
        id='run-iterate-dataset-items-all-params',
        client=lambda c: c.run('run-id'),
        method='iterate_dataset_items',
        kwargs={
            'offset': 5,
            'limit': 10,
            'clean': True,
            'fields': ['a', 'b'],
            'omit': ['c'],
            'unwind': ['d'],
            'skip_empty': True,
            'skip_hidden': True,
            'chunk_size': 3,
            'poll_interval': timedelta(seconds=1),
        },
        consume='iterate',
        requests=(
            ExpectedRequest('GET', '/v2/actor-runs/run-id'),
            ExpectedRequest('GET', '/v2/actor-runs/run-id/dataset'),
            ExpectedRequest(
                'GET',
                '/v2/actor-runs/run-id/dataset/items',
                query={
                    'offset': '5',
                    'limit': '3',
                    'clean': 'true',
                    'fields': 'a,b',
                    'omit': 'c',
                    'unwind': 'd',
                    'skipEmpty': 'true',
                    'skipHidden': 'true',
                },
            ),
            ExpectedRequest('GET', '/v2/actor-runs/run-id/dataset/items', query={'offset': '5', 'limit': '1'}),
        ),
        responses=(ok(RUN), ok(DATASET), EMPTY_ITEMS_PAGE),
        result=[],
    ),
    RequestCase(
        id='run-collection-list-all-params',
        client=lambda c: c.runs(),
        method='list',
        kwargs={
            'limit': 10,
            'offset': 5,
            'desc': True,
            'status': ['SUCCEEDED', 'FAILED'],
            'started_before': datetime(2026, 2, 1, 12, 30, tzinfo=UTC),
            'started_after': '2026-01-01T00:00:00.000Z',
        },
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/actor-runs',
                query={
                    'limit': '10',
                    'offset': '5',
                    'desc': 'true',
                    'status': 'SUCCEEDED,FAILED',
                    'startedBefore': '2026-02-01T12:30:00.000Z',
                    'startedAfter': '2026-01-01T00:00:00.000Z',
                },
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='run-collection-list-of-task',
        client=lambda c: c.task('task-id').runs(),
        method='list',
        kwargs={'status': 'RUNNING'},
        requests=(ExpectedRequest('GET', '/v2/actor-tasks/task-id/runs', query={'status': 'RUNNING'}),),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='run-collection-iterate-all-params',
        client=lambda c: c.runs(),
        method='iterate',
        kwargs={
            'limit': 10,
            'offset': 5,
            'desc': True,
            'status': 'SUCCEEDED',
            'started_before': datetime(2026, 2, 1, tzinfo=UTC),
            'started_after': datetime(2026, 1, 1, tzinfo=UTC),
            'chunk_size': 3,
        },
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/actor-runs',
                query={
                    'limit': '3',
                    'offset': '5',
                    'desc': 'true',
                    'status': 'SUCCEEDED',
                    'startedBefore': '2026-02-01T00:00:00.000Z',
                    'startedAfter': '2026-01-01T00:00:00.000Z',
                },
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
        result=[],
    ),
    RequestCase(
        id='log-get-raw',
        client=lambda c: c.log('run-id'),
        method='get',
        kwargs={'raw': True},
        requests=(ExpectedRequest('GET', '/v2/logs/run-id', query={'raw': 'true'}),),
        responses=(LOG_RESPONSE,),
        result=LOG_TEXT,
    ),
    RequestCase(
        id='log-get-not-found',
        client=lambda c: c.log('run-id'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/logs/run-id', query={'raw': 'false'}),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='log-get-of-run',
        client=lambda c: c.run('run-id').log(),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actor-runs/run-id/log', query={'raw': 'false'}),),
        responses=(LOG_RESPONSE,),
        result=LOG_TEXT,
    ),
    RequestCase(
        id='log-get-as-bytes-raw',
        client=lambda c: c.log('run-id'),
        method='get_as_bytes',
        kwargs={'raw': True},
        requests=(ExpectedRequest('GET', '/v2/logs/run-id', query={'raw': 'true'}),),
        responses=(LOG_RESPONSE,),
        result=LOG_TEXT.encode(),
    ),
    RequestCase(
        id='log-get-as-bytes-not-found',
        client=lambda c: c.log('run-id'),
        method='get_as_bytes',
        requests=(ExpectedRequest('GET', '/v2/logs/run-id', query={'raw': 'false'}),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='log-stream-raw',
        client=lambda c: c.log('run-id'),
        method='stream',
        kwargs={'raw': True},
        consume='context',
        requests=(ExpectedRequest('GET', '/v2/logs/run-id', query={'stream': 'true', 'raw': 'true'}),),
        responses=(LOG_RESPONSE,),
    ),
    RequestCase(
        id='log-stream-not-found',
        client=lambda c: c.log('run-id'),
        method='stream',
        consume='context',
        requests=(ExpectedRequest('GET', '/v2/logs/run-id', query={'stream': 'true', 'raw': 'false'}),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='task-get',
        client=lambda c: c.task('task-id'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actor-tasks/task-id'),),
        responses=(ok(TASK),),
    ),
    RequestCase(
        id='task-update-all-params',
        client=lambda c: c.task('task-id'),
        method='update',
        kwargs={'name': 'new-name', 'is_public': False, **TASK_FIELDS_KWARGS},
        requests=(
            ExpectedRequest(
                'PUT',
                '/v2/actor-tasks/task-id',
                json={'name': 'new-name', 'isPublic': False, **TASK_FIELDS_JSON},
            ),
        ),
        responses=(ok(TASK),),
    ),
    RequestCase(
        id='task-update-deprecated-server-args',
        deprecated=True,
        client=lambda c: c.task('task-id'),
        method='update',
        kwargs=DEPRECATED_SERVER_KWARGS,
        requests=(ExpectedRequest('PUT', '/v2/actor-tasks/task-id', json=DEPRECATED_SERVER_JSON),),
        responses=(ok(TASK),),
    ),
    RequestCase(
        id='task-publish',
        client=lambda c: c.task('task-id'),
        method='publish',
        requests=(ExpectedRequest('PUT', '/v2/actor-tasks/task-id', json={'isPublic': True}),),
        responses=(ok(TASK),),
    ),
    RequestCase(
        id='task-unpublish',
        client=lambda c: c.task('task-id'),
        method='unpublish',
        requests=(ExpectedRequest('PUT', '/v2/actor-tasks/task-id', json={'isPublic': False}),),
        responses=(ok(TASK),),
    ),
    RequestCase(
        id='task-delete',
        client=lambda c: c.task('task-id'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actor-tasks/task-id'),),
        result=None,
    ),
    RequestCase(
        id='task-start-all-params',
        client=lambda c: c.task('task-id'),
        method='start',
        kwargs={
            **RUN_OPTIONS_KWARGS,
            'task_input': TASK_INPUT,
            'wait_for_finish': 30,
            'webhooks': WEBHOOKS,
            'wait_for_resources': True,
        },
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actor-tasks/task-id/runs',
                query={**RUN_OPTIONS_QUERY, 'waitForFinish': '30', 'webhooks': WEBHOOKS_PARAM},
                json=TASK_INPUT,
                headers={'Content-Type': 'application/json; charset=utf-8'},
            ),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='task-call-all-params',
        client=lambda c: c.task('task-id'),
        method='call',
        kwargs={
            **RUN_OPTIONS_KWARGS,
            'task_input': TASK_INPUT,
            'webhooks': WEBHOOKS,
            'wait_duration': timedelta(0),
            'wait_for_resources': True,
            'logger': None,
        },
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actor-tasks/task-id/runs',
                query={**RUN_OPTIONS_QUERY, 'webhooks': WEBHOOKS_PARAM},
                json=TASK_INPUT,
            ),
            ExpectedRequest('GET', '/v2/actor-runs/run-id', query={'waitForFinish': '0'}),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='task-get-input',
        client=lambda c: c.task('task-id'),
        method='get_input',
        requests=(ExpectedRequest('GET', '/v2/actor-tasks/task-id/input'),),
        responses=(StubResponse(json=TASK_INPUT),),
        result=TASK_INPUT,
    ),
    RequestCase(
        id='task-update-input',
        client=lambda c: c.task('task-id'),
        method='update_input',
        kwargs={'task_input': TASK_INPUT},
        requests=(ExpectedRequest('PUT', '/v2/actor-tasks/task-id/input', json=TASK_INPUT),),
        responses=(StubResponse(json=TASK_INPUT),),
        result=TASK_INPUT,
    ),
    RequestCase(
        id='task-runs',
        client=lambda c: c.task('task-id'),
        method='runs',
        consume='client',
        child_path='/v2/actor-tasks/task-id/runs',
    ),
    RequestCase(
        id='task-last-run-all-params',
        client=lambda c: c.task('task-id'),
        method='last_run',
        kwargs={'status': 'SUCCEEDED', 'origin': 'API'},
        consume='client',
        child_path='/v2/actor-tasks/task-id/runs/last',
        child_params={'status': 'SUCCEEDED', 'origin': 'API'},
    ),
    RequestCase(
        id='task-webhooks',
        client=lambda c: c.task('task-id'),
        method='webhooks',
        consume='client',
        child_path='/v2/actor-tasks/task-id/webhooks',
    ),
    RequestCase(
        id='task-collection-list-all-params',
        client=lambda c: c.tasks(),
        method='list',
        kwargs={'limit': 10, 'offset': 5, 'desc': True},
        requests=(ExpectedRequest('GET', '/v2/actor-tasks', query={'limit': '10', 'offset': '5', 'desc': 'true'}),),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='task-collection-iterate-all-params',
        client=lambda c: c.tasks(),
        method='iterate',
        kwargs={'limit': 10, 'offset': 5, 'desc': True, 'chunk_size': 3},
        consume='iterate',
        requests=(ExpectedRequest('GET', '/v2/actor-tasks', query={'limit': '3', 'offset': '5', 'desc': 'true'}),),
        responses=(ok(EMPTY_LIST_PAGE),),
        result=[],
    ),
    RequestCase(
        id='task-collection-create-all-params',
        client=lambda c: c.tasks(),
        method='create',
        kwargs={'actor_id': 'actor-id', 'name': 'task-name', **TASK_FIELDS_KWARGS},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actor-tasks',
                json={'actId': 'actor-id', 'name': 'task-name', **TASK_FIELDS_JSON},
            ),
        ),
        responses=(ok(TASK),),
    ),
    RequestCase(
        id='task-collection-create-deprecated-server-args',
        deprecated=True,
        client=lambda c: c.tasks(),
        method='create',
        kwargs={'actor_id': 'actor-id', 'name': 'task-name', **DEPRECATED_SERVER_KWARGS},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actor-tasks',
                json={'actId': 'actor-id', 'name': 'task-name', **DEPRECATED_SERVER_JSON},
            ),
        ),
        responses=(ok(TASK),),
    ),
]

EXCLUDED_METHODS: dict[str, str] = {}
"""Public methods without a case, as `Class.method`, with the reason and the tests that cover them."""

EXCLUDED_PARAMS: dict[str, str] = {}
"""Parameters no case passes, as `Class.method.param`, with the reason and the tests that cover them."""
