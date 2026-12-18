from __future__ import annotations

from base64 import b64encode
from datetime import timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any
from urllib.parse import urljoin

from .case import (
    ACTOR,
    BUILD,
    EMPTY_LIST_PAGE,
    ENV_VAR,
    NOT_FOUND,
    RUN,
    TIMESTAMP,
    VERSION,
    ExpectedRequest,
    RequestCase,
    StubResponse,
    ok,
)

if TYPE_CHECKING:
    from apify_client._resource_clients import ActorServerClient, ActorServerClientAsync

EMPTY_UNPAGINATED_LIST = {'total': 0, 'items': []}

OPENAPI_SPEC = {'openapi': '3.0.0', 'info': {'title': 'Server', 'version': '1.0'}, 'paths': {}}

SERVER_ACTOR = {
    **ACTOR,
    'standbyUrl': 'https://username--actor-name.apify.actor',
    'taggedBuilds': {'latest': {'buildId': 'build-id'}},
}

SERVER_ACTOR_WITH_BUILD_NUMBER = {
    **SERVER_ACTOR,
    'actorStandby': {'isEnabled': True, 'build': '0.0.1'},
}

BUILD_WITH_SERVER_SCHEMA = {**BUILD, 'actorDefinition': {'webServerSchema': OPENAPI_SPEC}}

BUILDS_PAGE = {
    **EMPTY_LIST_PAGE,
    'total': 1,
    'count': 1,
    'desc': True,
    'items': [{'id': 'build-id', 'status': 'SUCCEEDED', 'startedAt': TIMESTAMP, 'buildNumber': '0.0.1'}],
}

WEBHOOKS_BASE64 = b64encode(
    b'[{"eventTypes": ["ACTOR.RUN.SUCCEEDED"], "requestUrl": "https://example.com/webhook"}]'
).decode()

LARGE_JSON_BODY = {'items': ['x' * 100] * 100}

ACTOR_FIELD_KWARGS: dict[str, Any] = {
    'title': 'Actor title',
    'description': 'Actor description',
    'seo_title': 'SEO title',
    'seo_description': 'SEO description',
    'versions': [{'versionNumber': '0.1', 'sourceType': 'GIT_REPO', 'gitRepoUrl': 'https://github.com/a/b'}],
    'restart_on_error': True,
    'is_public': True,
    'is_deprecated': False,
    'categories': ['DEVELOPER_TOOLS'],
    'default_run_build': 'beta',
    'default_run_max_items': 100,
    'default_run_memory_mbytes': 1024,
    'default_run_timeout': timedelta(minutes=5),
    'default_run_force_permission_level': 'FULL_PERMISSIONS',
    'example_run_input_body': '{"foo": "bar"}',
    'example_run_input_content_type': 'application/json',
    'server_is_enabled': True,
    'server_desired_requests_per_actor_run': 2,
    'server_max_requests_per_actor_run': 4,
    'server_idle_timeout': timedelta(minutes=1),
    'server_build': 'latest',
    'server_memory_mbytes': 512,
    'server_disable_fields_override': True,
    'server_should_pass_actor_input': False,
    'server_tenancy': 'SINGLE_TENANT',
    'actor_permission_level': 'LIMITED_PERMISSIONS',
}

ACTOR_FIELD_BODY: dict[str, Any] = {
    'title': 'Actor title',
    'description': 'Actor description',
    'seoTitle': 'SEO title',
    'seoDescription': 'SEO description',
    'versions': [{'versionNumber': '0.1', 'sourceType': 'GIT_REPO', 'gitRepoUrl': 'https://github.com/a/b'}],
    'isPublic': True,
    'isDeprecated': False,
    'categories': ['DEVELOPER_TOOLS'],
    'defaultRunOptions': {
        'build': 'beta',
        'maxItems': 100,
        'memoryMbytes': 1024,
        'timeoutSecs': 300,
        'forcePermissionLevel': 'FULL_PERMISSIONS',
        'restartOnError': True,
    },
    'exampleRunInput': {'body': '{"foo": "bar"}', 'contentType': 'application/json'},
    'actorStandby': {
        'isEnabled': True,
        'desiredRequestsPerActorRun': 2,
        'maxRequestsPerActorRun': 4,
        'idleTimeoutSecs': 60,
        'build': 'latest',
        'memoryMbytes': 512,
        'disableStandbyFieldsOverride': True,
        'shouldPassActorInput': False,
        'tenancy': 'SINGLE_TENANT',
    },
    'actorPermissionLevel': 'LIMITED_PERMISSIONS',
}

START_KWARGS: dict[str, Any] = {
    'run_input': {'foo': 'bar'},
    'content_type': 'application/json',
    'build': 'beta',
    'max_items': 100,
    'max_total_charge_usd': Decimal('1.5'),
    'restart_on_error': True,
    'memory_mbytes': 512,
    'run_timeout': timedelta(minutes=5),
    'force_permission_level': 'LIMITED_PERMISSIONS',
    'webhooks': [{'event_types': ['ACTOR.RUN.SUCCEEDED'], 'request_url': 'https://example.com/webhook'}],
    'wait_for_resources': True,
}

START_QUERY = {
    'build': 'beta',
    'maxItems': '100',
    'maxTotalChargeUsd': '1.5',
    'restartOnError': 'true',
    'memory': '512',
    'timeout': '300',
    'forcePermissionLevel': 'LIMITED_PERMISSIONS',
    'webhooks': WEBHOOKS_BASE64,
}

VERSION_FIELD_KWARGS: dict[str, Any] = {
    'build_tag': 'beta',
    'env_vars': [{'name': 'ENV_VAR_NAME', 'value': 'value', 'isSecret': True}],
    'apply_env_vars_to_build': True,
    'source_type': 'SOURCE_FILES',
    'source_files': [
        {'name': 'src', 'folder': True},
        {'name': 'src/main.py', 'format': 'TEXT', 'content': 'print(1)'},
    ],
    'git_repo_url': 'https://github.com/a/b',
    'tarball_url': 'https://example.com/source.zip',
    'github_gist_url': 'https://gist.github.com/a/b',
    'actor_path': 'actors/my-actor',
}

VERSION_FIELD_BODY: dict[str, Any] = {
    'buildTag': 'beta',
    'envVars': [{'name': 'ENV_VAR_NAME', 'value': 'value', 'isSecret': True}],
    'applyEnvVarsToBuild': True,
    'sourceType': 'SOURCE_FILES',
    'sourceFiles': [
        {'name': 'src', 'folder': True},
        {'name': 'src/main.py', 'format': 'TEXT', 'content': 'print(1)'},
    ],
    'gitRepoUrl': 'https://github.com/a/b',
    'tarballUrl': 'https://example.com/source.zip',
    'gitHubGistUrl': 'https://gist.github.com/a/b',
    'actorPath': 'actors/my-actor',
}


def server_on_local_api(client: Any) -> ActorServerClient | ActorServerClientAsync:
    """Return the server client of an Actor whose server URL points at the local API server."""
    server = client.actor('actor-id').server()
    server._url = urljoin(client._base_url, '/server')
    return server


CASES: list[RequestCase] = [
    RequestCase(
        id='actor-get',
        client=lambda c: c.actor('actor-id'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id'),),
        responses=(ok(ACTOR),),
    ),
    RequestCase(
        id='actor-get-not-found',
        client=lambda c: c.actor('actor-id'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='actor-update-name',
        client=lambda c: c.actor('actor-id'),
        method='update',
        kwargs={'name': 'new-name'},
        requests=(ExpectedRequest('PUT', '/v2/actors/actor-id', json={'name': 'new-name'}),),
        responses=(ok(ACTOR),),
    ),
    RequestCase(
        id='actor-update-all-fields',
        known_bug='`update` sends the `pricing_infos` datetimes as `str(datetime)` and not ISO 8601.',
        client=lambda c: c.actor('actor-id'),
        method='update',
        kwargs={
            'name': 'new-name',
            **ACTOR_FIELD_KWARGS,
            'pricing_infos': [
                {
                    'pricingModel': 'FREE',
                    'apifyMarginPercentage': 0.2,
                    'createdAt': TIMESTAMP,
                    'startedAt': TIMESTAMP,
                }
            ],
            'tagged_builds': {'latest': {'buildId': 'build-id'}, 'beta': None},
        },
        requests=(
            ExpectedRequest(
                'PUT',
                '/v2/actors/actor-id',
                json={
                    'name': 'new-name',
                    **ACTOR_FIELD_BODY,
                    'pricingInfos': [
                        {
                            'pricingModel': 'FREE',
                            'apifyMarginPercentage': 0.2,
                            'createdAt': '2026-01-01T00:00:00Z',
                            'startedAt': '2026-01-01T00:00:00Z',
                        }
                    ],
                    'taggedBuilds': {'latest': {'buildId': 'build-id'}, 'beta': None},
                },
            ),
        ),
        responses=(ok(ACTOR),),
    ),
    RequestCase(
        id='actor-delete',
        client=lambda c: c.actor('actor-id'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actors/actor-id'),),
        responses=(StubResponse(status=204),),
        result=None,
    ),
    RequestCase(
        id='actor-delete-not-found',
        client=lambda c: c.actor('actor-id'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actors/actor-id'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='actor-start-without-input',
        known_bug='`start` without `run_input` sends a JSON `null` body, not an empty one.',
        client=lambda c: c.actor('actor-id'),
        method='start',
        requests=(ExpectedRequest('POST', '/v2/actors/actor-id/runs'),),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='actor-start-all-params',
        client=lambda c: c.actor('actor-id'),
        method='start',
        kwargs={**START_KWARGS, 'wait_for_finish': timedelta(seconds=10)},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/runs',
                query={**START_QUERY, 'waitForFinish': '10'},
                json={'foo': 'bar'},
                headers={'Content-Type': 'application/json'},
            ),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='actor-start-text-input',
        client=lambda c: c.actor('actor-id'),
        method='start',
        kwargs={'run_input': 'hello', 'content_type': 'text/plain'},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/runs',
                body=b'hello',
                headers={'Content-Type': 'text/plain'},
            ),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='actor-call-all-params',
        client=lambda c: c.actor('actor-id'),
        method='call',
        kwargs={**START_KWARGS, 'wait_duration': timedelta(0), 'logger': None},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/runs',
                query=START_QUERY,
                json={'foo': 'bar'},
                headers={'Content-Type': 'application/json'},
            ),
            ExpectedRequest('GET', '/v2/actor-runs/run-id', query={'waitForFinish': '0'}),
        ),
        responses=(ok(RUN),),
    ),
    RequestCase(
        id='actor-build',
        client=lambda c: c.actor('actor-id'),
        method='build',
        kwargs={'version_number': '0.1'},
        requests=(ExpectedRequest('POST', '/v2/actors/actor-id/builds', query={'version': '0.1'}),),
        responses=(ok(BUILD),),
    ),
    RequestCase(
        id='actor-build-all-params',
        client=lambda c: c.actor('actor-id'),
        method='build',
        kwargs={
            'version_number': '0.1',
            'beta_packages': True,
            'tag': 'beta',
            'use_cache': True,
            'wait_for_finish': timedelta(seconds=10),
        },
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/builds',
                query={
                    'version': '0.1',
                    'betaPackages': 'true',
                    'tag': 'beta',
                    'useCache': 'true',
                    'waitForFinish': '10',
                },
            ),
        ),
        responses=(ok(BUILD),),
    ),
    RequestCase(
        id='actor-builds',
        client=lambda c: c.actor('actor-id'),
        method='builds',
        consume='client',
        child_path='/v2/actors/actor-id/builds',
    ),
    RequestCase(
        id='actor-runs',
        client=lambda c: c.actor('actor-id'),
        method='runs',
        consume='client',
        child_path='/v2/actors/actor-id/runs',
    ),
    RequestCase(
        id='actor-default-build',
        client=lambda c: c.actor('actor-id'),
        method='default_build',
        consume='client',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/builds/default'),),
        responses=(ok(BUILD),),
        child_path='/v2/actor-builds/build-id',
    ),
    RequestCase(
        id='actor-default-build-wait-for-finish',
        client=lambda c: c.actor('actor-id'),
        method='default_build',
        kwargs={'wait_for_finish': 10},
        consume='client',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/builds/default', query={'waitForFinish': '10'}),),
        responses=(ok(BUILD),),
        child_path='/v2/actor-builds/build-id',
    ),
    RequestCase(
        id='actor-last-run',
        client=lambda c: c.actor('actor-id'),
        method='last_run',
        consume='client',
        child_path='/v2/actors/actor-id/runs/last',
    ),
    RequestCase(
        id='actor-last-run-filtered',
        client=lambda c: c.actor('actor-id'),
        method='last_run',
        kwargs={'status': 'SUCCEEDED', 'origin': 'API'},
        consume='client',
        child_path='/v2/actors/actor-id/runs/last',
        child_params={'status': 'SUCCEEDED', 'origin': 'API'},
    ),
    RequestCase(
        id='actor-versions',
        client=lambda c: c.actor('actor-id'),
        method='versions',
        consume='client',
        child_path='/v2/actors/actor-id/versions',
    ),
    RequestCase(
        id='actor-version',
        client=lambda c: c.actor('actor-id'),
        method='version',
        kwargs={'version_number': '0.1'},
        consume='client',
        child_path='/v2/actors/actor-id/versions/0.1',
    ),
    RequestCase(
        id='actor-webhooks',
        client=lambda c: c.actor('actor-id'),
        method='webhooks',
        consume='client',
        child_path='/v2/actors/actor-id/webhooks',
    ),
    RequestCase(
        id='actor-validate-input',
        client=lambda c: c.actor('actor-id'),
        method='validate_input',
        kwargs={'run_input': {'foo': 'bar'}},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/validate-input',
                json={'foo': 'bar'},
                headers={'Content-Type': 'application/json; charset=utf-8'},
            ),
        ),
        responses=(ok({'valid': True}),),
        result=True,
    ),
    RequestCase(
        id='actor-validate-input-all-params',
        client=lambda c: c.actor('actor-id'),
        method='validate_input',
        kwargs={'run_input': b'{"foo": "bar"}', 'build': 'beta', 'content_type': 'application/json'},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/validate-input',
                query={'build': 'beta'},
                body=b'{"foo": "bar"}',
                headers={'Content-Type': 'application/json'},
            ),
        ),
        responses=(ok({'valid': True}),),
        result=True,
    ),
    RequestCase(
        id='actor-server',
        client=lambda c: c.actor('actor-id'),
        method='server',
        consume='client',
        child_path='/v2/actors/actor-id',
    ),
    RequestCase(
        id='actor-standby',
        deprecated=True,
        client=lambda c: c.actor('actor-id'),
        method='standby',
        consume='client',
        child_path='/v2/actors/actor-id',
    ),
    RequestCase(
        id='actor-collection-list',
        client=lambda c: c.actors(),
        method='list',
        requests=(ExpectedRequest('GET', '/v2/actors', query={'sortBy': 'createdAt'}),),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='actor-collection-list-all-params',
        client=lambda c: c.actors(),
        method='list',
        kwargs={'my': True, 'limit': 10, 'offset': 5, 'desc': True, 'sort_by': 'stats.lastRunStartedAt'},
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/actors',
                query={'my': 'true', 'limit': '10', 'offset': '5', 'desc': 'true', 'sortBy': 'stats.lastRunStartedAt'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='actor-collection-iterate',
        client=lambda c: c.actors(),
        method='iterate',
        kwargs={
            'my': True,
            'limit': 10,
            'offset': 5,
            'desc': True,
            'sort_by': 'stats.lastRunStartedAt',
            'chunk_size': 3,
        },
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/actors',
                query={'my': 'true', 'limit': '3', 'offset': '5', 'desc': 'true', 'sortBy': 'stats.lastRunStartedAt'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
        result=[],
    ),
    RequestCase(
        id='actor-collection-create',
        client=lambda c: c.actors(),
        method='create',
        kwargs={'name': 'actor-name'},
        requests=(ExpectedRequest('POST', '/v2/actors', json={'name': 'actor-name'}),),
        responses=(ok(ACTOR),),
    ),
    RequestCase(
        id='actor-collection-create-all-fields',
        client=lambda c: c.actors(),
        method='create',
        kwargs={'name': 'actor-name', **ACTOR_FIELD_KWARGS},
        requests=(ExpectedRequest('POST', '/v2/actors', json={'name': 'actor-name', **ACTOR_FIELD_BODY}),),
        responses=(ok(ACTOR),),
    ),
    RequestCase(
        id='actor-version-get',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions/0.1'),),
        responses=(ok(VERSION),),
    ),
    RequestCase(
        id='actor-version-get-not-found',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions/0.1'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='actor-version-update-build-tag',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='update',
        kwargs={'build_tag': 'beta'},
        requests=(ExpectedRequest('PUT', '/v2/actors/actor-id/versions/0.1', json={'buildTag': 'beta'}),),
        responses=(ok(VERSION),),
    ),
    RequestCase(
        id='actor-version-update-all-fields',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='update',
        kwargs=VERSION_FIELD_KWARGS,
        requests=(ExpectedRequest('PUT', '/v2/actors/actor-id/versions/0.1', json=VERSION_FIELD_BODY),),
        responses=(ok(VERSION),),
    ),
    RequestCase(
        id='actor-version-delete',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actors/actor-id/versions/0.1'),),
        responses=(StubResponse(status=204),),
        result=None,
    ),
    RequestCase(
        id='actor-version-delete-not-found',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actors/actor-id/versions/0.1'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='actor-version-env-vars',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='env_vars',
        consume='client',
        child_path='/v2/actors/actor-id/versions/0.1/env-vars',
    ),
    RequestCase(
        id='actor-version-env-var',
        client=lambda c: c.actor('actor-id').version('0.1'),
        method='env_var',
        kwargs={'env_var_name': 'ENV_VAR_NAME'},
        consume='client',
        child_path='/v2/actors/actor-id/versions/0.1/env-vars/ENV_VAR_NAME',
    ),
    RequestCase(
        id='actor-version-collection-list',
        client=lambda c: c.actor('actor-id').versions(),
        method='list',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions'),),
        responses=(ok(EMPTY_UNPAGINATED_LIST),),
    ),
    RequestCase(
        id='actor-version-collection-iterate',
        client=lambda c: c.actor('actor-id').versions(),
        method='iterate',
        consume='iterate',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions'),),
        responses=(ok(EMPTY_UNPAGINATED_LIST),),
        result=[],
    ),
    RequestCase(
        id='actor-version-collection-create',
        client=lambda c: c.actor('actor-id').versions(),
        method='create',
        kwargs={'version_number': '0.1', 'source_type': 'GIT_REPO', 'git_repo_url': 'https://github.com/a/b'},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/versions',
                json={'versionNumber': '0.1', 'sourceType': 'GIT_REPO', 'gitRepoUrl': 'https://github.com/a/b'},
            ),
        ),
        responses=(ok(VERSION),),
    ),
    RequestCase(
        id='actor-version-collection-create-all-fields',
        client=lambda c: c.actor('actor-id').versions(),
        method='create',
        kwargs={'version_number': '0.1', **VERSION_FIELD_KWARGS},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/versions',
                json={'versionNumber': '0.1', **VERSION_FIELD_BODY},
            ),
        ),
        responses=(ok(VERSION),),
    ),
    RequestCase(
        id='actor-env-var-get',
        client=lambda c: c.actor('actor-id').version('0.1').env_var('ENV_VAR_NAME'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions/0.1/env-vars/ENV_VAR_NAME'),),
        responses=(ok(ENV_VAR),),
    ),
    RequestCase(
        id='actor-env-var-get-not-found',
        client=lambda c: c.actor('actor-id').version('0.1').env_var('ENV_VAR_NAME'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions/0.1/env-vars/ENV_VAR_NAME'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='actor-env-var-update',
        client=lambda c: c.actor('actor-id').version('0.1').env_var('ENV_VAR_NAME'),
        method='update',
        kwargs={'name': 'ENV_VAR_NAME', 'value': 'value'},
        requests=(
            ExpectedRequest(
                'PUT',
                '/v2/actors/actor-id/versions/0.1/env-vars/ENV_VAR_NAME',
                json={'name': 'ENV_VAR_NAME', 'value': 'value'},
            ),
        ),
        responses=(ok(ENV_VAR),),
    ),
    RequestCase(
        id='actor-env-var-update-secret',
        client=lambda c: c.actor('actor-id').version('0.1').env_var('ENV_VAR_NAME'),
        method='update',
        kwargs={'name': 'ENV_VAR_NAME', 'value': 'value', 'is_secret': True},
        requests=(
            ExpectedRequest(
                'PUT',
                '/v2/actors/actor-id/versions/0.1/env-vars/ENV_VAR_NAME',
                json={'name': 'ENV_VAR_NAME', 'value': 'value', 'isSecret': True},
            ),
        ),
        responses=(ok(ENV_VAR),),
    ),
    RequestCase(
        id='actor-env-var-delete',
        client=lambda c: c.actor('actor-id').version('0.1').env_var('ENV_VAR_NAME'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actors/actor-id/versions/0.1/env-vars/ENV_VAR_NAME'),),
        responses=(StubResponse(status=204),),
        result=None,
    ),
    RequestCase(
        id='actor-env-var-delete-not-found',
        client=lambda c: c.actor('actor-id').version('0.1').env_var('ENV_VAR_NAME'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actors/actor-id/versions/0.1/env-vars/ENV_VAR_NAME'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='actor-env-var-collection-list',
        client=lambda c: c.actor('actor-id').version('0.1').env_vars(),
        method='list',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions/0.1/env-vars'),),
        responses=(ok(EMPTY_UNPAGINATED_LIST),),
    ),
    RequestCase(
        id='actor-env-var-collection-iterate',
        client=lambda c: c.actor('actor-id').version('0.1').env_vars(),
        method='iterate',
        consume='iterate',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id/versions/0.1/env-vars'),),
        responses=(ok(EMPTY_UNPAGINATED_LIST),),
        result=[],
    ),
    RequestCase(
        id='actor-env-var-collection-create',
        client=lambda c: c.actor('actor-id').version('0.1').env_vars(),
        method='create',
        kwargs={'name': 'ENV_VAR_NAME', 'value': 'value'},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/versions/0.1/env-vars',
                json={'name': 'ENV_VAR_NAME', 'value': 'value'},
            ),
        ),
        responses=(ok(ENV_VAR),),
    ),
    RequestCase(
        id='actor-env-var-collection-create-secret',
        client=lambda c: c.actor('actor-id').version('0.1').env_vars(),
        method='create',
        kwargs={'name': 'ENV_VAR_NAME', 'value': 'value', 'is_secret': True},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/actors/actor-id/versions/0.1/env-vars',
                json={'name': 'ENV_VAR_NAME', 'value': 'value', 'isSecret': True},
            ),
        ),
        responses=(ok(ENV_VAR),),
    ),
    RequestCase(
        id='actor-server-get-url',
        client=lambda c: c.actor('actor-id').server(),
        method='get_url',
        requests=(ExpectedRequest('GET', '/v2/actors/actor-id'),),
        responses=(ok(SERVER_ACTOR),),
        result='https://username--actor-name.apify.actor',
    ),
    RequestCase(
        id='actor-server-get-openapi-spec-from-tag',
        client=lambda c: c.actor('actor-id').server(),
        method='get_openapi_spec',
        requests=(
            ExpectedRequest('GET', '/v2/actors/actor-id'),
            ExpectedRequest('GET', '/v2/actor-builds/build-id'),
        ),
        responses=(ok(SERVER_ACTOR), ok(BUILD_WITH_SERVER_SCHEMA)),
        result=OPENAPI_SPEC,
    ),
    RequestCase(
        id='actor-server-get-openapi-spec-from-build-number',
        client=lambda c: c.actor('actor-id').server(),
        method='get_openapi_spec',
        requests=(
            ExpectedRequest('GET', '/v2/actors/actor-id'),
            ExpectedRequest('GET', '/v2/actors/actor-id/builds', query={'limit': '0', 'offset': '0', 'desc': 'true'}),
            ExpectedRequest('GET', '/v2/actor-builds/build-id'),
        ),
        responses=(ok(SERVER_ACTOR_WITH_BUILD_NUMBER), ok(BUILDS_PAGE), ok(BUILD_WITH_SERVER_SCHEMA)),
        result=OPENAPI_SPEC,
    ),
    RequestCase(
        id='actor-server-request',
        client=server_on_local_api,
        method='request',
        requests=(ExpectedRequest('GET', '/server/', headers={'X-Apify-Authorization': 'Bearer test'}),),
        responses=(StubResponse(json={'ok': True}),),
    ),
    RequestCase(
        id='actor-server-request-json-all-params',
        client=server_on_local_api,
        method='request',
        kwargs={
            'path': '/items',
            'method': 'POST',
            'params': {'q': 'apify', 'exact': True},
            'headers': {'X-Custom': 'value'},
            'json': LARGE_JSON_BODY,
            'parent_request_id': 'parent-request-id',
            'compression': 'gzip',
            'stream': False,
        },
        requests=(
            ExpectedRequest(
                'POST',
                '/server/items',
                query={'q': 'apify', 'exact': 'true'},
                json=LARGE_JSON_BODY,
                headers={
                    'X-Apify-Authorization': 'Bearer test',
                    'X-Custom': 'value',
                    'X-Actor-Request-ID': 'parent-request-id',
                    'Content-Encoding': 'gzip',
                },
            ),
        ),
        responses=(StubResponse(json={'ok': True}),),
    ),
    RequestCase(
        id='actor-server-request-raw-data',
        client=server_on_local_api,
        method='request',
        kwargs={'path': '/upload', 'method': 'PUT', 'data': b'raw body'},
        requests=(ExpectedRequest('PUT', '/server/upload', body=b'raw body'),),
        responses=(StubResponse(json={'ok': True}),),
    ),
    RequestCase(
        id='build-get',
        client=lambda c: c.build('build-id'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actor-builds/build-id'),),
        responses=(ok(BUILD),),
    ),
    RequestCase(
        id='build-get-wait-for-finish',
        client=lambda c: c.build('build-id'),
        method='get',
        kwargs={'wait_for_finish': timedelta(seconds=10)},
        requests=(ExpectedRequest('GET', '/v2/actor-builds/build-id', query={'waitForFinish': '10'}),),
        responses=(ok(BUILD),),
    ),
    RequestCase(
        id='build-get-not-found',
        client=lambda c: c.build('build-id'),
        method='get',
        requests=(ExpectedRequest('GET', '/v2/actor-builds/build-id'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='build-delete',
        client=lambda c: c.build('build-id'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actor-builds/build-id'),),
        responses=(StubResponse(status=204),),
        result=None,
    ),
    RequestCase(
        id='build-delete-not-found',
        client=lambda c: c.build('build-id'),
        method='delete',
        requests=(ExpectedRequest('DELETE', '/v2/actor-builds/build-id'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='build-abort',
        client=lambda c: c.build('build-id'),
        method='abort',
        requests=(ExpectedRequest('POST', '/v2/actor-builds/build-id/abort'),),
        responses=(ok(BUILD),),
    ),
    RequestCase(
        id='build-get-open-api-definition',
        client=lambda c: c.build('build-id'),
        method='get_open_api_definition',
        requests=(ExpectedRequest('GET', '/v2/actor-builds/build-id/openapi.json'),),
        responses=(StubResponse(json=OPENAPI_SPEC),),
        result=OPENAPI_SPEC,
    ),
    RequestCase(
        id='build-wait-for-finish',
        client=lambda c: c.build('build-id'),
        method='wait_for_finish',
        requests=(ExpectedRequest('GET', '/v2/actor-builds/build-id', query={'waitForFinish': '999999'}),),
        responses=(ok(BUILD),),
    ),
    RequestCase(
        id='build-wait-for-finish-zero-duration',
        client=lambda c: c.build('build-id'),
        method='wait_for_finish',
        kwargs={'wait_duration': timedelta(0)},
        requests=(ExpectedRequest('GET', '/v2/actor-builds/build-id', query={'waitForFinish': '0'}),),
        responses=(ok(BUILD),),
    ),
    RequestCase(
        id='build-log',
        client=lambda c: c.build('build-id'),
        method='log',
        consume='client',
        child_path='/v2/actor-builds/build-id/log',
    ),
    RequestCase(
        id='build-collection-list',
        client=lambda c: c.builds(),
        method='list',
        requests=(ExpectedRequest('GET', '/v2/actor-builds'),),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='build-collection-list-all-params',
        client=lambda c: c.actor('actor-id').builds(),
        method='list',
        kwargs={'limit': 10, 'offset': 5, 'desc': True},
        requests=(
            ExpectedRequest('GET', '/v2/actors/actor-id/builds', query={'limit': '10', 'offset': '5', 'desc': 'true'}),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='build-collection-iterate',
        client=lambda c: c.builds(),
        method='iterate',
        kwargs={'limit': 10, 'offset': 5, 'desc': True, 'chunk_size': 3},
        consume='iterate',
        requests=(ExpectedRequest('GET', '/v2/actor-builds', query={'limit': '3', 'offset': '5', 'desc': 'true'}),),
        responses=(ok(EMPTY_LIST_PAGE),),
        result=[],
    ),
]

STANDBY_ALIAS_REASON = (
    'Deprecated alias of a `server_*` parameter, covered by `tests/unit/test_actor_update_fields.py`.'
)

EXCLUDED_METHODS: dict[str, str] = {}
"""Public methods without a case, as `Class.method`, with the reason and the tests that cover them."""

EXCLUDED_PARAMS: dict[str, str] = {
    **{
        f'{class_method}.actor_standby_{name}': STANDBY_ALIAS_REASON
        for class_method in ('ActorClient.update', 'ActorCollectionClient.create')
        for name in (
            'is_enabled',
            'desired_requests_per_actor_run',
            'max_requests_per_actor_run',
            'idle_timeout',
            'build',
            'memory_mbytes',
            'disable_standby_fields_override',
            'should_pass_actor_input',
            'tenancy',
        )
    },
    'ActorClient.validate_input.build_tag': (
        'Deprecated alias of `build`, covered by `tests/unit/test_actor_validate_input.py`.'
    ),
}
"""Parameters no case passes, as `Class.method.param`, with the reason and the tests that cover them."""
