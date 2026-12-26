from __future__ import annotations

import json
from base64 import urlsafe_b64decode
from datetime import timedelta
from unittest import mock
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

import pytest

from apify_client import ApifyClient, ApifyClientAsync
from apify_client._consts import DEFAULT_API_URL
from apify_client._utils.crypto import create_hmac_signature, create_storage_content_signature

pytestmark = pytest.mark.usefixtures('http_client_classes')

MOCKED_DATASET_RESPONSE = """{
  "data": {
    "id": "someID",
    "name": "name",
    "userId": "userId",
    "createdAt": "2025-09-11T08:48:51.806Z",
    "modifiedAt": "2025-09-11T08:48:51.806Z",
    "accessedAt": "2025-09-11T08:48:51.806Z",
    "itemCount": 0,
    "cleanItemCount": 0,
    "actId": null,
    "actRunId": null,
    "schema": null,
    "stats": {
      "readCount": 0,
      "writeCount": 0,
      "deleteCount": 0,
      "listCount": 0,
      "storageBytes": 0
    },
    "fields": [],
    "consoleUrl": "https://console.apify.com/storage/datasets/someID",
    "itemsPublicUrl": "https://api.apify.com/v2/datasets/someID/items",
    "generalAccess": "FOLLOW_USER_SETTING",
    "urlSigningSecretKey": "urlSigningSecretKey"
  }
}"""

MOCKED_KVS_ID = 'someID'


def _get_mocked_kvs_response(signing_key: str | None = None) -> Mock:
    """Create a mock API response for key-value store."""
    response_data = {
        'data': {
            'id': MOCKED_KVS_ID,
            'name': 'name',
            'userId': 'userId',
            'createdAt': '2025-09-11T08:48:51.806Z',
            'modifiedAt': '2025-09-11T08:48:51.806Z',
            'accessedAt': '2025-09-11T08:48:51.806Z',
            'actId': None,
            'actRunId': None,
            'schema': None,
            'stats': {'readCount': 0, 'writeCount': 0, 'deleteCount': 0, 'listCount': 0, 'storageBytes': 0},
            'consoleUrl': 'https://console.apify.com/storage/key-value-stores/someID',
            'keysPublicUrl': 'https://api.apify.com/v2/key-value-stores/someID/keys',
            'generalAccess': 'FOLLOW_USER_SETTING',
        }
    }
    if signing_key:
        response_data['data']['urlSigningSecretKey'] = signing_key

    mock_response = Mock()
    mock_response.json.return_value = response_data
    return mock_response


# Parametrize decorator for testing various API URL and public URL combinations
parametrized_api_urls = pytest.mark.parametrize(
    ('api_url', 'api_public_url'),
    [
        pytest.param('https://api.apify.com', 'https://api.apify.com', id='public-url-same-as-api-url'),
        pytest.param('https://api.apify.com', None, id='no-public-url'),
        pytest.param('https://api.apify.com', 'https://custom-public-url.com', id='custom-public-url'),
        pytest.param(
            'https://api.apify.com', 'https://custom-public-url.com/with/custom/path', id='custom-public-url-with-path'
        ),
        pytest.param(
            'https://api.apify.com',
            'https://custom-public-url.com/with/custom/path/',
            id='custom-public-url-with-path-trailing-slash',
        ),
        pytest.param('http://10.0.88.214:8010', 'https://api.apify.com', id='internal-api-url'),
        pytest.param('http://10.0.88.214:8010', None, id='internal-api-url-no-public-url'),
    ],
)


@parametrized_api_urls
def test_dataset_public_url_sync(api_url: str, api_public_url: str | None) -> None:
    """Test public URL generation for datasets with sync client."""
    client = ApifyClient(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    dataset = client.dataset('someID')

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = dataset.create_items_public_url()

        assert public_url == (
            f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/datasets/'
            f'someID/items?signature={public_url.split("signature=")[1]}'
        )


@parametrized_api_urls
async def test_dataset_public_url_async(api_url: str, api_public_url: str | None) -> None:
    """Test public URL generation for datasets with async client."""
    client = ApifyClientAsync(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    dataset = client.dataset('someID')

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = await dataset.create_items_public_url()

        assert public_url == (
            f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/datasets/'
            f'someID/items?signature={public_url.split("signature=")[1]}'
        )


def test_dataset_public_url_normalizes_params_sync() -> None:
    """Bool and list query params must be API-normalized (bool→true/false, list→comma-joined), not Python reprs."""
    client = ApifyClient(token='dummy-token', api_url='https://api.apify.com')
    dataset = client.dataset('someID')

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = dataset.create_items_public_url(clean=True, desc=False, fields=['title', 'url'])

    query = parse_qs(urlparse(public_url).query)
    assert query['clean'] == ['true']
    assert query['desc'] == ['false']
    assert query['fields'] == ['title,url']


async def test_dataset_public_url_normalizes_params_async() -> None:
    """Bool and list query params must be API-normalized (bool→true/false, list→comma-joined), not Python reprs."""
    client = ApifyClientAsync(token='dummy-token', api_url='https://api.apify.com')
    dataset = client.dataset('someID')

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = await dataset.create_items_public_url(clean=True, desc=False, fields=['title', 'url'])

    query = parse_qs(urlparse(public_url).query)
    assert query['clean'] == ['true']
    assert query['desc'] == ['false']
    assert query['fields'] == ['title,url']


def test_dataset_public_url_sends_item_format_sync() -> None:
    """`item_format` becomes the `format` query parameter of the public URL."""
    client = ApifyClient(token='dummy-token', api_url='https://api.apify.com')
    dataset = client.dataset('someID')

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = dataset.create_items_public_url(item_format='csv')

    query = parse_qs(urlparse(public_url).query)
    assert query['format'] == ['csv']


async def test_dataset_public_url_sends_item_format_async() -> None:
    """`item_format` becomes the `format` query parameter of the public URL."""
    client = ApifyClientAsync(token='dummy-token', api_url='https://api.apify.com')
    dataset = client.dataset('someID')

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = await dataset.create_items_public_url(item_format='csv')

    query = parse_qs(urlparse(public_url).query)
    assert query['format'] == ['csv']


@pytest.mark.parametrize(
    'signing_key',
    [pytest.param(None, id='no-signing-key'), pytest.param('custom-signing-key', id='custom-signing-key')],
)
@parametrized_api_urls
def test_kvs_public_url_sync(api_url: str, api_public_url: str | None, signing_key: str | None) -> None:
    """Test public URL generation for key-value stores with sync client."""
    client = ApifyClient(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    kvs = client.key_value_store(MOCKED_KVS_ID)

    with mock.patch.object(client._http_client, 'call', return_value=_get_mocked_kvs_response(signing_key=signing_key)):
        public_url = kvs.create_keys_public_url()

        if signing_key:
            signature_value = create_storage_content_signature(MOCKED_KVS_ID, signing_key)
            expected_signature = f'?signature={signature_value}'
        else:
            expected_signature = ''

        assert public_url == (
            f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/'
            f'{MOCKED_KVS_ID}/keys{expected_signature}'
        )


@pytest.mark.parametrize(
    'signing_key',
    [pytest.param(None, id='no-signing-key'), pytest.param('custom-signing-key', id='custom-signing-key')],
)
@parametrized_api_urls
async def test_kvs_public_url_async(api_url: str, api_public_url: str | None, signing_key: str | None) -> None:
    """Test public URL generation for key-value stores with async client."""
    client = ApifyClientAsync(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    kvs = client.key_value_store(MOCKED_KVS_ID)

    with mock.patch.object(
        client._http_client,
        'call',
        return_value=_get_mocked_kvs_response(signing_key=signing_key),
    ):
        public_url = await kvs.create_keys_public_url()

        if signing_key:
            signature_value = create_storage_content_signature(MOCKED_KVS_ID, signing_key)
            expected_signature = f'?signature={signature_value}'
        else:
            expected_signature = ''

        assert public_url == (
            f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/'
            f'{MOCKED_KVS_ID}/keys{expected_signature}'
        )


@pytest.mark.parametrize(
    'signing_key',
    [pytest.param(None, id='no-signing-key'), pytest.param('custom-signing-key', id='custom-signing-key')],
)
@parametrized_api_urls
def test_kvs_record_public_url_sync(api_url: str, api_public_url: str | None, signing_key: str | None) -> None:
    """Test record public URL generation for key-value stores with sync client."""
    client = ApifyClient(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    key = 'some_key'
    kvs = client.key_value_store(MOCKED_KVS_ID)

    with mock.patch.object(client._http_client, 'call', return_value=_get_mocked_kvs_response(signing_key=signing_key)):
        public_url = kvs.get_record_public_url(key=key)

        expected_signature = f'?signature={create_hmac_signature(signing_key, key)}' if signing_key else ''
        assert public_url == (
            f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/{MOCKED_KVS_ID}/'
            f'records/{key}{expected_signature}'
        )


@pytest.mark.parametrize(
    'signing_key',
    [pytest.param(None, id='no-signing-key'), pytest.param('custom-signing-key', id='custom-signing-key')],
)
@parametrized_api_urls
async def test_kvs_record_public_url_async(api_url: str, api_public_url: str | None, signing_key: str | None) -> None:
    """Test record public URL generation for key-value stores with async client."""
    client = ApifyClientAsync(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    key = 'some_key'
    kvs = client.key_value_store(MOCKED_KVS_ID)

    with mock.patch.object(client._http_client, 'call', return_value=_get_mocked_kvs_response(signing_key=signing_key)):
        public_url = await kvs.get_record_public_url(key=key)

        expected_signature = f'?signature={create_hmac_signature(signing_key, key)}' if signing_key else ''
        assert public_url == (
            f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/{MOCKED_KVS_ID}/'
            f'records/{key}{expected_signature}'
        )


parametrized_versioned_api_urls = pytest.mark.parametrize(
    ('api_url', 'expected_base_url'),
    [
        pytest.param('https://api.apify.com', 'https://api.apify.com/v2', id='no-version'),
        pytest.param('https://api.apify.com/', 'https://api.apify.com/v2', id='no-version-trailing-slash'),
        pytest.param('https://api.apify.com/v2', 'https://api.apify.com/v2', id='with-version'),
        pytest.param('https://api.apify.com/v2/', 'https://api.apify.com/v2', id='with-version-trailing-slash'),
        pytest.param('http://10.0.88.214:8010/v2', 'http://10.0.88.214:8010/v2', id='internal-url-with-version'),
        pytest.param('https://proxy.example.com/apify/v2', 'https://proxy.example.com/apify/v2', id='custom-path'),
        pytest.param('https://v2.example.com', 'https://v2.example.com/v2', id='version-only-in-host'),
    ],
)


@parametrized_versioned_api_urls
def test_api_url_version_appended_once_sync(api_url: str, expected_base_url: str) -> None:
    """The `/v2` segment is appended to `api_url` and `api_public_url` only when missing, with sync client."""
    client = ApifyClient(token='dummy-token', api_url=api_url, api_public_url=api_url)
    kvs = client.key_value_store(MOCKED_KVS_ID)

    with mock.patch.object(client._http_client, 'call', return_value=_get_mocked_kvs_response()) as call_mock:
        public_url = kvs.get_record_public_url(key='some_key')

    assert call_mock.call_args.kwargs['url'] == f'{expected_base_url}/key-value-stores/{MOCKED_KVS_ID}'
    assert public_url == f'{expected_base_url}/key-value-stores/{MOCKED_KVS_ID}/records/some_key'


@parametrized_versioned_api_urls
async def test_api_url_version_appended_once_async(api_url: str, expected_base_url: str) -> None:
    """The `/v2` segment is appended to `api_url` and `api_public_url` only when missing, with async client."""
    client = ApifyClientAsync(token='dummy-token', api_url=api_url, api_public_url=api_url)
    kvs = client.key_value_store(MOCKED_KVS_ID)

    with mock.patch.object(client._http_client, 'call', return_value=_get_mocked_kvs_response()) as call_mock:
        public_url = await kvs.get_record_public_url(key='some_key')

    assert call_mock.call_args.kwargs['url'] == f'{expected_base_url}/key-value-stores/{MOCKED_KVS_ID}'
    assert public_url == f'{expected_base_url}/key-value-stores/{MOCKED_KVS_ID}/records/some_key'


parametrized_non_positive_expires_in = pytest.mark.parametrize(
    'expires_in',
    [
        pytest.param(timedelta(0), id='zero'),
        pytest.param(timedelta(seconds=-1), id='negative'),
    ],
)


@parametrized_non_positive_expires_in
def test_dataset_public_url_rejects_non_positive_expires_in_sync(expires_in: timedelta) -> None:
    """A non-positive `expires_in` raises `ValueError` before any request is sent, with sync client."""
    client = ApifyClient(token='dummy-token')

    dataset = client.dataset('someID')

    with (
        mock.patch.object(client._http_client, 'call') as call_mock,
        pytest.raises(ValueError, match='expires_in must be positive'),
    ):
        dataset.create_items_public_url(expires_in=expires_in)

    call_mock.assert_not_called()


@parametrized_non_positive_expires_in
async def test_dataset_public_url_rejects_non_positive_expires_in_async(expires_in: timedelta) -> None:
    """A non-positive `expires_in` raises `ValueError` before any request is sent, with async client."""
    client = ApifyClientAsync(token='dummy-token')

    dataset = client.dataset('someID')

    with (
        mock.patch.object(client._http_client, 'call') as call_mock,
        pytest.raises(ValueError, match='expires_in must be positive'),
    ):
        await dataset.create_items_public_url(expires_in=expires_in)

    call_mock.assert_not_called()


@parametrized_non_positive_expires_in
def test_kvs_public_url_rejects_non_positive_expires_in_sync(expires_in: timedelta) -> None:
    """A non-positive `expires_in` raises `ValueError` before any request is sent, with sync client."""
    client = ApifyClient(token='dummy-token')

    kvs = client.key_value_store(MOCKED_KVS_ID)

    with (
        mock.patch.object(client._http_client, 'call') as call_mock,
        pytest.raises(ValueError, match='expires_in must be positive'),
    ):
        kvs.create_keys_public_url(expires_in=expires_in)

    call_mock.assert_not_called()


@parametrized_non_positive_expires_in
async def test_kvs_public_url_rejects_non_positive_expires_in_async(expires_in: timedelta) -> None:
    """A non-positive `expires_in` raises `ValueError` before any request is sent, with async client."""
    client = ApifyClientAsync(token='dummy-token')

    kvs = client.key_value_store(MOCKED_KVS_ID)

    with (
        mock.patch.object(client._http_client, 'call') as call_mock,
        pytest.raises(ValueError, match='expires_in must be positive'),
    ):
        await kvs.create_keys_public_url(expires_in=expires_in)

    call_mock.assert_not_called()


def test_dataset_public_url_signs_positive_expires_in() -> None:
    """A positive `expires_in` produces a signature with a non-zero expiry."""
    client = ApifyClient(token='dummy-token')
    dataset = client.dataset('someID')

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = dataset.create_items_public_url(expires_in=timedelta(seconds=1))

    signature = parse_qs(urlparse(public_url).query)['signature'][0]
    _, expires_at, _ = urlsafe_b64decode(signature).decode().split('.')
    assert int(expires_at) > 0


@parametrized_api_urls
def test_chained_dataset_public_url_sync(api_url: str, api_public_url: str | None) -> None:
    """Chained dataset client resolves the dataset ID and omits last_run default params."""
    client = ApifyClient(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    dataset = client.actor('actor-id').last_run(status='SUCCEEDED').dataset()

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = dataset.create_items_public_url(limit=10)

    parsed = urlparse(public_url)
    query = parse_qs(parsed.query)
    expected_base = f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/datasets/someID/items'
    assert f'{parsed.scheme}://{parsed.netloc}{parsed.path}' == expected_base
    assert query['limit'] == ['10']
    assert 'signature' in query
    assert 'status' not in query


@parametrized_api_urls
async def test_chained_dataset_public_url_async(api_url: str, api_public_url: str | None) -> None:
    """Chained async dataset client resolves the dataset ID and omits last_run default params."""
    client = ApifyClientAsync(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    dataset = client.actor('actor-id').last_run(status='SUCCEEDED').dataset()

    mock_response = Mock()
    mock_response.json.return_value = json.loads(MOCKED_DATASET_RESPONSE)

    with mock.patch.object(client._http_client, 'call', return_value=mock_response):
        public_url = await dataset.create_items_public_url(limit=10)

    parsed = urlparse(public_url)
    query = parse_qs(parsed.query)
    expected_base = f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/datasets/someID/items'
    assert f'{parsed.scheme}://{parsed.netloc}{parsed.path}' == expected_base
    assert query['limit'] == ['10']
    assert 'signature' in query
    assert 'status' not in query


@parametrized_api_urls
def test_chained_kvs_keys_public_url_sync(api_url: str, api_public_url: str | None) -> None:
    """Chained KVS client resolves the store ID for keys public URL and omits last_run default params."""
    client = ApifyClient(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    kvs = client.actor('actor-id').last_run(status='SUCCEEDED').key_value_store()

    with mock.patch.object(
        client._http_client, 'call', return_value=_get_mocked_kvs_response(signing_key='custom-signing-key')
    ):
        public_url = kvs.create_keys_public_url(prefix='foo')

    parsed = urlparse(public_url)
    query = parse_qs(parsed.query)
    expected_base = f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/{MOCKED_KVS_ID}/keys'
    assert f'{parsed.scheme}://{parsed.netloc}{parsed.path}' == expected_base
    assert query['prefix'] == ['foo']
    assert 'signature' in query
    assert 'status' not in query


@parametrized_api_urls
async def test_chained_kvs_keys_public_url_async(api_url: str, api_public_url: str | None) -> None:
    """Chained async KVS client resolves the store ID for keys public URL and omits last_run default params."""
    client = ApifyClientAsync(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    kvs = client.actor('actor-id').last_run(status='SUCCEEDED').key_value_store()

    with mock.patch.object(
        client._http_client, 'call', return_value=_get_mocked_kvs_response(signing_key='custom-signing-key')
    ):
        public_url = await kvs.create_keys_public_url(prefix='foo')

    parsed = urlparse(public_url)
    query = parse_qs(parsed.query)
    expected_base = f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/{MOCKED_KVS_ID}/keys'
    assert f'{parsed.scheme}://{parsed.netloc}{parsed.path}' == expected_base
    assert query['prefix'] == ['foo']
    assert 'signature' in query
    assert 'status' not in query


@parametrized_api_urls
def test_chained_kvs_record_public_url_sync(api_url: str, api_public_url: str | None) -> None:
    """Chained KVS client resolves the store ID for record public URL and omits last_run default params."""
    client = ApifyClient(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    kvs = client.actor('actor-id').last_run(status='SUCCEEDED').key_value_store()

    with mock.patch.object(
        client._http_client, 'call', return_value=_get_mocked_kvs_response(signing_key='custom-signing-key')
    ):
        public_url = kvs.get_record_public_url('some_key')

    expected_signature = create_hmac_signature('custom-signing-key', 'some_key')
    assert public_url == (
        f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/{MOCKED_KVS_ID}/'
        f'records/some_key?signature={expected_signature}'
    )


@parametrized_api_urls
async def test_chained_kvs_record_public_url_async(api_url: str, api_public_url: str | None) -> None:
    """Chained async KVS client resolves the store ID for record public URL and omits last_run default params."""
    client = ApifyClientAsync(token='dummy-token', api_url=api_url, api_public_url=api_public_url)
    kvs = client.actor('actor-id').last_run(status='SUCCEEDED').key_value_store()

    with mock.patch.object(
        client._http_client, 'call', return_value=_get_mocked_kvs_response(signing_key='custom-signing-key')
    ):
        public_url = await kvs.get_record_public_url('some_key')

    expected_signature = create_hmac_signature('custom-signing-key', 'some_key')
    assert public_url == (
        f'{(api_public_url or DEFAULT_API_URL).strip("/")}/v2/key-value-stores/{MOCKED_KVS_ID}/'
        f'records/some_key?signature={expected_signature}'
    )


def test_chained_public_url_raises_when_resource_not_found_sync() -> None:
    """Chained clients raise ValueError if the storage does not exist and no resource_id is known."""
    client = ApifyClient(token='dummy-token')
    dataset = client.run('missing-run').dataset()
    kvs = client.run('missing-run').key_value_store()

    with mock.patch.object(dataset, 'get', return_value=None), pytest.raises(ValueError, match='resource ID'):
        dataset.create_items_public_url()

    with mock.patch.object(kvs, 'get', return_value=None), pytest.raises(ValueError, match='resource ID'):
        kvs.create_keys_public_url()

    with mock.patch.object(kvs, 'get', return_value=None), pytest.raises(ValueError, match='resource ID'):
        kvs.get_record_public_url('some_key')


async def test_chained_public_url_raises_when_resource_not_found_async() -> None:
    """Chained async clients raise ValueError if the storage does not exist and no resource_id is known."""
    client = ApifyClientAsync(token='dummy-token')
    dataset = client.run('missing-run').dataset()
    kvs = client.run('missing-run').key_value_store()

    with mock.patch.object(dataset, 'get', return_value=None), pytest.raises(ValueError, match='resource ID'):
        await dataset.create_items_public_url()

    with mock.patch.object(kvs, 'get', return_value=None), pytest.raises(ValueError, match='resource ID'):
        await kvs.create_keys_public_url()

    with mock.patch.object(kvs, 'get', return_value=None), pytest.raises(ValueError, match='resource ID'):
        await kvs.get_record_public_url('some_key')
