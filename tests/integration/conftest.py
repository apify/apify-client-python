from __future__ import annotations

import json
import os
import sys
import warnings
from functools import wraps
from typing import TYPE_CHECKING, Any
from unittest.mock import Mock

import pytest
from filelock import FileLock
from pydantic import BaseModel

from .._utils import (
    TOKEN_ENV_VAR,
    TOKEN_ENV_VAR_2,
    ClientType,
    DatasetFixture,
    HttpClientClasses,
    KvsFixture,
    get_api_url,
    get_crypto_random_object_id,
    get_random_resource_name,
    open_apify_client,
)
from apify_client import ApifyClient, ApifyClientAsync
from apify_client._resource_clients import user as user_module
from apify_client._utils.crypto import create_hmac_signature, create_storage_content_signature
from apify_client._utils.http import validate_response
from apify_client.http_clients import (
    Httpx2HttpClient,
    Httpx2HttpClientAsync,
    ImpitHttpClient,
    ImpitHttpClientAsync,
)
from apify_client.http_compressors import (
    BrotliHttpCompressor,
    GzipHttpCompressor,
    HttpCompressor,
    ZstdHttpCompressor,
)

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable, Generator

FREE_FORM_MODELS = frozenset({'Datasets', 'KeyValueStores', 'RequestQueues'})
"""Models whose undeclared keys are user-defined names, such as storage aliases, and not API fields."""


class UnknownResponseFieldWarning(UserWarning):
    """An API response has a field that its model does not declare."""


def find_unknown_fields(value: Any, found: set[str]) -> None:
    """Add the undeclared fields of every model in `value` to `found`, as `Model.field`.

    A model without declared fields holds user data, such as a task input or request user data, so its keys are skipped.
    """
    if isinstance(value, BaseModel):
        model_class = type(value)
        if value.model_extra and model_class.model_fields and model_class.__name__ not in FREE_FORM_MODELS:
            found.update(f'{model_class.__name__}.{key}' for key in value.model_extra)
        for field_name in model_class.model_fields:
            find_unknown_fields(getattr(value, field_name), found)
    elif isinstance(value, list | tuple):
        for item in value:
            find_unknown_fields(item, found)
    elif isinstance(value, dict):
        for item in value.values():
            find_unknown_fields(item, found)


def warn_on_unknown_fields(parse: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap a response parser to warn when the parsed models have undeclared fields."""

    @wraps(parse)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        result = parse(*args, **kwargs)
        found: set[str] = set()
        find_unknown_fields(result, found)
        if found:
            warnings.warn(
                f'API response has fields the models do not declare: {", ".join(sorted(found))}',
                UnknownResponseFieldWarning,
                stacklevel=2,
            )
        return result

    return wrapper


@pytest.fixture(autouse=True)
def check_response_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    """Warn when the API returns a field that the generated models do not declare.

    The OpenAPI specification can lag behind the API. Pydantic keeps such a field in `model_extra`, so without this
    check the gap goes unnoticed. The pytest warnings summary lists every such field once, with the tests that saw it.
    """
    checked_validate_response = warn_on_unknown_fields(validate_response)
    for name, module in list(sys.modules.items()):
        if name.startswith('apify_client.') and getattr(module, 'validate_response', None) is validate_response:
            monkeypatch.setattr(module, 'validate_response', checked_validate_response)
    monkeypatch.setattr(user_module, '_parse_user_info', warn_on_unknown_fields(user_module._parse_user_info))


@pytest.fixture(scope='session')
def api_token() -> str:
    """Primary test user API token."""
    token = os.getenv(TOKEN_ENV_VAR)
    if not token:
        raise RuntimeError(f'{TOKEN_ENV_VAR} environment variable is missing, cannot run tests!')
    return token


@pytest.fixture(scope='session')
def api_token_2() -> str:
    """Secondary test user API token for permission tests."""
    token = os.getenv(TOKEN_ENV_VAR_2)
    if not token:
        raise RuntimeError(f'{TOKEN_ENV_VAR_2} environment variable is missing, cannot run permission tests!')
    return token


@pytest.fixture(scope='session')
def test_dataset_of_another_user(api_token_2: str) -> Generator[DatasetFixture]:
    """Dataset owned by secondary user for testing cross-user access restrictions."""
    api_url = get_api_url()
    client = ApifyClient(api_token_2, api_url=api_url)

    # Create dataset with test data
    dataset_name = f'API-test-permissions-{get_crypto_random_object_id()}'
    dataset = client.datasets().get_or_create(name=dataset_name)
    dataset_client = client.dataset(dataset_id=dataset.id)
    expected_content = [{'item1': 1, 'item2': 2, 'item3': 3}, {'item1': 4, 'item2': 5, 'item3': 6}]
    dataset_client.push_items(json.dumps(expected_content))

    # Generate signature for authenticated access
    assert dataset.url_signing_secret_key is not None
    signature = create_storage_content_signature(
        dataset.id,
        dataset.url_signing_secret_key,
    )

    yield DatasetFixture(
        id=dataset.id,
        signature=signature,
        expected_content=expected_content,
    )

    dataset_client.delete()


@pytest.fixture(scope='session')
def test_kvs_of_another_user(api_token_2: str) -> Generator[KvsFixture]:
    """Key-value store owned by secondary user for testing cross-user access restrictions."""
    api_url = get_api_url()
    client = ApifyClient(api_token_2, api_url=api_url)

    # Create key-value store with test data
    kvs_name = f'API-test-permissions-{get_crypto_random_object_id()}'
    kvs = client.key_value_stores().get_or_create(name=kvs_name)
    kvs_client = client.key_value_store(key_value_store_id=kvs.id)
    expected_content = {'key1': 1, 'key2': 2, 'key3': 3}
    for key, value in expected_content.items():
        kvs_client.set_record(key, value)

    # Generate signatures for authenticated access
    signature = create_storage_content_signature(
        kvs.id,
        kvs.url_signing_secret_key or '',
    )

    yield KvsFixture(
        id=kvs.id,
        signature=signature,
        expected_content=expected_content,
        keys_signature={key: create_hmac_signature(kvs.url_signing_secret_key or '', key) for key in expected_content},
    )

    kvs_client.delete()


def _create_actor_with_finished_build(client: ApifyClient) -> tuple[str, str]:
    """Create an Actor owned by the user of `client`, build it, and return the Actor ID and the finished build ID."""
    actor = client.actors().create(
        name=get_random_resource_name('actor'),
        versions=[
            {
                'versionNumber': '0.1',
                'sourceType': 'SOURCE_FILES',
                'buildTag': 'latest',
                'sourceFiles': [
                    {
                        'name': 'main.js',
                        'format': 'TEXT',
                        'content': 'console.log("Hello")',
                    }
                ],
            }
        ],
    )
    actor_client = client.actor(actor.id)

    try:
        build = actor_client.build(version_number='0.1')
        finished_build = client.build(build.id).wait_for_finish()
        assert finished_build is not None
        assert finished_build.status in ('SUCCEEDED', 'FAILED')
    except BaseException:
        actor_client.delete()
        raise

    return actor.id, build.id


@pytest.fixture(scope='session')
def build_id_of_own_actor(
    api_token: str,
    tmp_path_factory: pytest.TempPathFactory,
    worker_id: str,
) -> Generator[str]:
    """ID of a finished build of an Actor owned by the primary test user, built once per test run.

    The API serves a build log only to a user who can write to or build the Actor, so the builds of a public Actor
    such as `apify/hello-world` have no log the test user can read.

    A session-scoped fixture runs once in every xdist worker that needs it. The workers share one Actor through a
    state file guarded by a file lock: the first worker builds the Actor, the others reuse the build, and the last
    worker to finish deletes the Actor.
    """
    api_url = get_api_url()
    client = ApifyClient(api_token, api_url=api_url)

    shared_dir = tmp_path_factory.getbasetemp()
    if worker_id != 'master':
        # The base temporary directory of an xdist worker is a subdirectory of the one of the whole test run.
        shared_dir = shared_dir.parent
    state_path = shared_dir / 'build_of_own_actor.json'
    state_lock = FileLock(f'{state_path}.lock')

    with state_lock:
        state: dict[str, Any]
        if state_path.is_file():
            state = json.loads(state_path.read_text())
        else:
            actor_id, build_id = _create_actor_with_finished_build(client)
            state = {'actor_id': actor_id, 'build_id': build_id, 'worker_count': 0}
        state['worker_count'] += 1
        state_path.write_text(json.dumps(state))

    yield state['build_id']

    with state_lock:
        state = json.loads(state_path.read_text())
        state['worker_count'] -= 1
        if state['worker_count'] == 0:
            state_path.unlink()
            client.actor(state['actor_id']).delete()
        else:
            state_path.write_text(json.dumps(state))


@pytest.fixture(
    params=[
        pytest.param(HttpClientClasses(sync=ImpitHttpClient, async_=ImpitHttpClientAsync), id='impit'),
        pytest.param(HttpClientClasses(sync=Httpx2HttpClient, async_=Httpx2HttpClientAsync), id='httpx2'),
    ]
)
def http_client_classes(request: pytest.FixtureRequest) -> HttpClientClasses:
    """Return the sync and async classes of the HTTP client the test runs with, once per built-in transport."""
    classes = request.param
    assert isinstance(classes, HttpClientClasses)
    return classes


@pytest.fixture(params=[pytest.param('sync', id='sync'), pytest.param('async', id='async')])
def client_type(request: pytest.FixtureRequest) -> ClientType:
    """Parametrize tests to run with both sync and async clients."""
    return request.param


@pytest.fixture
async def client(
    client_type: ClientType,
    api_token: str,
    http_client_classes: HttpClientClasses,
) -> AsyncGenerator[ApifyClient | ApifyClientAsync]:
    """Return each sync/async and HTTP client implementation combination."""
    async with open_apify_client(api_token, client_type, http_client_classes) as client:
        yield client


@pytest.fixture(
    params=[
        pytest.param(GzipHttpCompressor, id='gzip'),
        pytest.param(BrotliHttpCompressor, id='brotli'),
        pytest.param(ZstdHttpCompressor, id='zstd'),
    ]
)
def request_body_compressor(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> HttpCompressor:
    """Return each built-in request-body compressor, with its `compress` wrapped in a `Mock` that records calls."""
    compressor = request.param()
    monkeypatch.setattr(compressor, 'compress', Mock(wraps=compressor.compress))
    return compressor


@pytest.fixture
async def client_with_request_body_compressor(
    api_token: str, request_body_compressor: HttpCompressor
) -> AsyncGenerator[ApifyClient | ApifyClientAsync]:
    """Return a sync Impit client that compresses request bodies with `request_body_compressor`.

    The compressor runs the same way for every sync/async and HTTP client combination, so one combination is enough.
    """
    http_client_classes = HttpClientClasses(sync=ImpitHttpClient, async_=ImpitHttpClientAsync)
    async with open_apify_client(api_token, 'sync', http_client_classes, request_body_compressor) as client:
        yield client


@pytest.fixture
def is_async(client_type: ClientType) -> bool:
    """True if current test is using async client."""
    return client_type == 'async'
