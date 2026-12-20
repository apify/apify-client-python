from __future__ import annotations

import gzip
import io
import json
import string
import sys
from base64 import b64decode, urlsafe_b64decode
from datetime import timedelta
from http import HTTPStatus
from types import ModuleType
from typing import TYPE_CHECKING, Any
from unittest.mock import Mock, patch
from urllib.parse import unquote, urlsplit

import pytest
from hypothesis import assume, example, given
from hypothesis import strategies as st

from apify_client._consts import ALREADY_COMPRESSED_MEDIA_TYPES, COMPRESSIBLE_MEDIA_TYPES
from apify_client._models import CreateWebhookRequest, WebhookCondition
from apify_client._resource_clients._resource_client import ResourceClientBase
from apify_client._utils.crypto import create_hmac_signature, create_storage_content_signature, encode_base62
from apify_client._utils.encoding import encode_key_value_store_record_value, encode_webhooks_to_base64
from apify_client._utils.errors import catch_not_found_or_throw
from apify_client._utils.http import (
    is_compressible_content_type,
    merge_headers,
    response_to_dict,
    response_to_list,
    to_api_base_url,
    to_path_segment,
    to_safe_id,
)
from apify_client._utils.try_import import FailedImport, try_import
from apify_client._utils.validation import check_not_negative
from apify_client.errors import ApifyApiError, InvalidResponseBodyError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable

    from apify_client._typeddicts import WebhookRepresentationDict
    from apify_client.types import WebhooksList

_GZIPPED_DATA = gzip.compress(b'buffer data')


def test_try_import_only_handles_the_named_missing_dependency() -> None:
    """Optional-import handling must not hide a broken transitive dependency or module bug."""
    module_name = 'test_optional_import_module'
    sys.modules[module_name] = ModuleType(module_name)
    try:
        with (
            pytest.raises(ModuleNotFoundError, match='broken-transitive'),
            try_import(module_name, 'OptionalSymbol', dependency_name='optional-package', extra_name='optional-extra'),
        ):
            raise ModuleNotFoundError('broken-transitive', name='broken-transitive')
        assert not hasattr(sys.modules[module_name], 'OptionalSymbol')
    finally:
        del sys.modules[module_name]


def test_try_import_records_the_named_missing_dependency() -> None:
    """A genuinely missing optional dependency becomes a failed-import placeholder that names the extra to install."""
    module_name = 'test_missing_optional_import_module'
    sys.modules[module_name] = ModuleType(module_name)
    try:
        with try_import(
            module_name, 'OptionalSymbol', dependency_name='optional-package', extra_name='optional-extra'
        ) as state:
            raise ModuleNotFoundError("No module named 'optional-package'", name='optional-package')
        assert state.available is False
        assert isinstance(sys.modules[module_name].OptionalSymbol, FailedImport)
        assert sys.modules[module_name].OptionalSymbol.message == (
            "No module named 'optional-package'. Install the optional 'optional-extra' extra to use it: "
            "pip install 'apify-client[optional-extra]'"
        )
    finally:
        del sys.modules[module_name]


def test_try_import_keeps_the_message_of_a_dependency_that_fails_to_load() -> None:
    """An error raised from another one, for an installed dependency that can't load, gets no install hint."""
    module_name = 'test_dependency_fails_to_load_module'
    sys.modules[module_name] = ModuleType(module_name)
    try:
        with try_import(
            module_name, 'OptionalSymbol', dependency_name='_optional', extra_name='optional-extra'
        ) as state:
            raise ModuleNotFoundError('_optional cannot be loaded', name='_optional') from ImportError('broken')
        assert state.available is False
        assert sys.modules[module_name].OptionalSymbol.message == '_optional cannot be loaded'
    finally:
        del sys.modules[module_name]


def test_try_import_treats_a_missing_parent_package_as_the_missing_dependency() -> None:
    """A dotted dependency counts as missing when its parent package is missing, but not a sibling of it."""
    module_name = 'test_missing_parent_package_module'
    sys.modules[module_name] = ModuleType(module_name)
    try:
        with try_import(
            module_name, 'OptionalSymbol', dependency_name='backports.zstd', extra_name='optional-extra'
        ) as state:
            raise ModuleNotFoundError("No module named 'backports'", name='backports')
        assert state.available is False
        assert isinstance(sys.modules[module_name].OptionalSymbol, FailedImport)

        with (
            pytest.raises(ModuleNotFoundError, match=r'backports\.other'),
            try_import(module_name, 'OtherSymbol', dependency_name='backports.zstd', extra_name='optional-extra'),
        ):
            raise ModuleNotFoundError("No module named 'backports.other'", name='backports.other')
    finally:
        del sys.modules[module_name]


def test_to_safe_id() -> None:
    assert to_safe_id('abc') == 'abc'
    assert to_safe_id('abc/def') == 'abc~def'
    assert to_safe_id('abc~def') == 'abc~def'
    assert to_safe_id('user/resource/extra') == 'user~resource~extra'


def test_to_path_segment() -> None:
    """Every character with a meaning in a URL is percent-encoded, and an ordinary value is left alone."""
    assert to_path_segment('abc') == 'abc'
    assert to_path_segment('INPUT.json') == 'INPUT.json'
    assert to_path_segment('a/b') == 'a%2Fb'
    assert to_path_segment('a?b=c') == 'a%3Fb%3Dc'
    assert to_path_segment('a#b') == 'a%23b'
    assert to_path_segment('a b') == 'a%20b'
    # `~` is unreserved, so a `username/name` ID mapped by `to_safe_id` survives unchanged.
    assert to_path_segment('user~resource') == 'user~resource'


@pytest.mark.parametrize(
    'value', [pytest.param('', id='empty'), pytest.param('.', id='current'), pytest.param('..', id='parent')]
)
def test_to_path_segment_rejects_degenerate_values(value: str) -> None:
    """An empty or dot value cannot address anything inside a path segment, so it is refused outright."""
    with pytest.raises(ValueError, match='cannot be used as a URL path segment'):
        to_path_segment(value)


@given(value=st.text(st.characters(codec='utf-8')))
def test_to_path_segment_keeps_any_value_in_one_segment(value: str) -> None:
    """Any value except the degenerate ones becomes exactly one path segment that decodes back to the value."""
    assume(value not in {'', '.', '..'})
    url = f'https://api.apify.com/v2/key-value-stores/store-id/records/{to_path_segment(value)}'

    parts = urlsplit(url)

    assert parts.query == ''
    assert parts.fragment == ''
    assert parts.path.startswith('/v2/key-value-stores/store-id/records/')
    assert unquote(parts.path.rsplit('/', 1)[1]) == value


@given(
    host=st.sampled_from(['https://api.apify.com', 'http://localhost:3000', 'https://v2.example.com']),
    path=st.lists(st.sampled_from(['', 'v2', 'v1', 'api', 'v2x', 'xv2']), max_size=4).map('/'.join),
    trailing_slashes=st.text(alphabet='/', max_size=2),
)
def test_to_api_base_url_appends_version_once(host: str, path: str, trailing_slashes: str) -> None:
    """The base URL ends with one `/v2` segment and no slash, and resolving it again does not change it."""
    url = f'{host}/{path}{trailing_slashes}' if path else f'{host}{trailing_slashes}'

    base_url = to_api_base_url(url)

    assert base_url.endswith('/v2')
    assert base_url in {url.rstrip('/'), f'{url.rstrip("/")}/v2'}
    assert to_api_base_url(base_url) == base_url


@pytest.mark.parametrize(
    'value',
    [
        pytest.param(None, id='not-passed'),
        pytest.param(0, id='zero-int'),
        pytest.param(5, id='positive-int'),
        pytest.param(timedelta(0), id='zero-timedelta'),
        pytest.param(timedelta(seconds=5), id='positive-timedelta'),
    ],
)
def test_check_not_negative_accepts_values_that_are_not_negative(value: int | timedelta | None) -> None:
    """`None`, zero and positive values pass the check."""
    check_not_negative(limit=value)


@pytest.mark.parametrize(
    ('value', 'message'),
    [
        pytest.param(-1, 'limit must not be negative, got -1', id='negative-int'),
        pytest.param(timedelta(milliseconds=-500), r'limit must not be negative, got -0\.5s', id='negative-timedelta'),
    ],
)
def test_check_not_negative_rejects_a_negative_value(value: int | timedelta, message: str) -> None:
    """A negative value raises `ValueError` with the argument name and the value."""
    with pytest.raises(ValueError, match=message):
        check_not_negative(offset=0, limit=value)


def test_encode_webhooks_to_base64() -> None:
    assert encode_webhooks_to_base64([]) is None
    assert (
        encode_webhooks_to_base64(
            [
                CreateWebhookRequest(
                    event_types=['ACTOR.RUN.CREATED'],
                    condition=WebhookCondition(),
                    request_url='https://example.com/run-created',
                ),
                CreateWebhookRequest(
                    event_types=['ACTOR.RUN.SUCCEEDED'],
                    condition=WebhookCondition(),
                    request_url='https://example.com/run-succeeded',
                    payload_template='{"hello": "world", "resource":{{resource}}}',
                ),
            ]
        )
        == 'W3siZXZlbnRUeXBlcyI6IFsiQUNUT1IuUlVOLkNSRUFURUQiXSwgInJlcXVlc3RVcmwiOiAiaHR0cHM6Ly9leGFtcGxlLmNvbS9ydW4tY3JlYXRlZCJ9LCB7ImV2ZW50VHlwZXMiOiBbIkFDVE9SLlJVTi5TVUNDRUVERUQiXSwgInJlcXVlc3RVcmwiOiAiaHR0cHM6Ly9leGFtcGxlLmNvbS9ydW4tc3VjY2VlZGVkIiwgInBheWxvYWRUZW1wbGF0ZSI6ICJ7XCJoZWxsb1wiOiBcIndvcmxkXCIsIFwicmVzb3VyY2VcIjp7e3Jlc291cmNlfX19In1d'  # noqa: E501
    )


@pytest.mark.parametrize(
    'webhooks',
    [
        pytest.param(
            [
                CreateWebhookRequest(
                    event_types=['ACTOR.RUN.SUCCEEDED'],
                    condition=WebhookCondition(),
                    request_url='https://example.com/run-succeeded',
                    idempotency_key='some-key',
                    ignore_ssl_errors=True,
                    do_not_retry=True,
                ),
            ],
            id='webhook-create-model',
        ),
        pytest.param(
            [
                {
                    'event_types': ['ACTOR.RUN.SUCCEEDED'],
                    'request_url': 'https://example.com/run-succeeded',
                    'idempotency_key': 'some-key',
                    'ignore_ssl_errors': True,
                    'do_not_retry': True,
                },
            ],
            id='snake-case-dict',
        ),
        pytest.param(
            [
                {
                    'eventTypes': ['ACTOR.RUN.SUCCEEDED'],
                    'requestUrl': 'https://example.com/run-succeeded',
                    'idempotencyKey': 'some-key',
                    'ignoreSslErrors': True,
                    'doNotRetry': True,
                },
            ],
            id='camel-case-dict',
        ),
    ],
)
def test_encode_webhooks_to_base64_keeps_adhoc_fields(webhooks: WebhooksList) -> None:
    """Test that the idempotency key and the SSL/retry flags survive the projection for every accepted shape."""
    result = encode_webhooks_to_base64(webhooks)

    assert result is not None
    assert json.loads(b64decode(result)) == [
        {
            'eventTypes': ['ACTOR.RUN.SUCCEEDED'],
            'requestUrl': 'https://example.com/run-succeeded',
            'idempotencyKey': 'some-key',
            'ignoreSslErrors': True,
            'doNotRetry': True,
        }
    ]


def test_encode_webhooks_to_base64_from_dicts() -> None:
    """Test that encode_webhooks_to_base64 accepts plain dicts typed as WebhookRepresentationDict."""
    webhooks: list[WebhookRepresentationDict] = [
        {
            'event_types': ['ACTOR.RUN.CREATED'],
            'request_url': 'https://example.com/run-created',
        },
        {
            'event_types': ['ACTOR.RUN.SUCCEEDED'],
            'request_url': 'https://example.com/run-succeeded',
            'payload_template': '{"hello": "world"}',
        },
    ]
    result = encode_webhooks_to_base64(webhooks)

    assert result is not None

    # Also verify round-trip: dicts and CreateWebhookRequest models should produce the same base64
    result_from_models = encode_webhooks_to_base64(
        [
            CreateWebhookRequest(
                event_types=['ACTOR.RUN.CREATED'],
                condition=WebhookCondition(),
                request_url='https://example.com/run-created',
            ),
            CreateWebhookRequest(
                event_types=['ACTOR.RUN.SUCCEEDED'],
                condition=WebhookCondition(),
                request_url='https://example.com/run-succeeded',
                payload_template='{"hello": "world"}',
            ),
        ]
    )

    assert result == result_from_models


@pytest.mark.parametrize(
    ('status_code', 'error_type', 'should_suppress'),
    [
        pytest.param(HTTPStatus.NOT_FOUND, 'record-not-found', True, id='404-record-not-found'),
        pytest.param(HTTPStatus.NOT_FOUND, 'record-or-token-not-found', True, id='404-token-not-found'),
        pytest.param(HTTPStatus.NOT_FOUND, 'some-other-error', True, id='404-other-error-type'),
        pytest.param(HTTPStatus.BAD_REQUEST, 'record-not-found', False, id='400-record-not-found'),
        pytest.param(HTTPStatus.INTERNAL_SERVER_ERROR, 'record-not-found', False, id='500-record-not-found'),
    ],
)
def test_catch_not_found_or_throw(status_code: HTTPStatus, error_type: str, *, should_suppress: bool) -> None:
    """Test that catch_not_found_or_throw suppresses 404 errors correctly."""
    mock_response = Mock()
    mock_response.status_code = status_code
    mock_response.json.return_value = {'error': {'type': error_type, 'message': 'msg'}}
    mock_response.text = f'{{"error":{{"type":"{error_type}"}}}}'

    error = ApifyApiError(mock_response, 1)

    if should_suppress:
        catch_not_found_or_throw(error)
    else:
        with pytest.raises(ApifyApiError):
            catch_not_found_or_throw(error)


@pytest.mark.parametrize(
    ('input_dict', 'expected'),
    [
        pytest.param({'a': 1, 'b': None, 'c': 3}, {'a': 1, 'c': 3}, id='simple-case'),
        pytest.param({'a': {'b': None, 'c': 2}, 'd': None}, {'a': {'b': None, 'c': 2}}, id='keep-nested-none'),
        pytest.param({'a': {'b': {'c': None, 'd': 4}}}, {'a': {'b': {'c': None, 'd': 4}}}, id='deep-nesting'),
        pytest.param({'a': None, 'b': None}, {}, id='empty-dict-after-filtering'),
        pytest.param({'a': {}, 'c': 3}, {'c': 3}, id='remove-empty-dicts'),
        pytest.param({'a': {'b': {}}, 'c': 3}, {'a': {'b': {}}, 'c': 3}, id='keep-nested-empty-dicts'),
        pytest.param({'a': {'b': None}, 'c': 3}, {'a': {'b': None}, 'c': 3}, id='dict-with-only-none-is-kept'),
        pytest.param({'a': [], 'b': [None]}, {'a': [], 'b': [None]}, id='keep-lists-as-passed'),
        pytest.param({'a': 0, 'b': '', 'c': False}, {'a': 0, 'b': '', 'c': False}, id='keep-falsy-non-none-values'),
    ],
)
def test__clean_json_payload(input_dict: dict, expected: dict) -> None:
    """Test cleaning None values and empty dicts from API request payloads."""
    assert ResourceClientBase._clean_json_payload(input_dict) == expected


def test_encode_key_value_store_record_value_dict() -> None:
    """Test that dictionaries are encoded as JSON."""
    value, content_type = encode_key_value_store_record_value({'key': 'value'})
    assert value == b'{"key": "value"}'
    assert content_type == 'application/json; charset=utf-8'


@pytest.mark.parametrize(
    ('input_value', 'input_content_type', 'expected_value', 'expected_content_type'),
    [
        pytest.param('hello', None, 'hello', 'text/plain; charset=utf-8', id='string-is-text-plain'),
        pytest.param(b'binary data', None, b'binary data', 'application/octet-stream', id='bytes-is-octet-stream'),
        pytest.param('hello', 'text/html', 'hello', 'text/html', id='custom-content-type-is-preserved'),
    ],
)
def test_encode_key_value_store_record_value(
    input_value: str | bytes, input_content_type: str | None, expected_value: str | bytes, expected_content_type: str
) -> None:
    """Test encoding of key-value store record values."""
    if input_content_type is not None:
        value, content_type = encode_key_value_store_record_value(input_value, content_type=input_content_type)
    else:
        value, content_type = encode_key_value_store_record_value(input_value)
    assert value == expected_value
    assert content_type == expected_content_type


class Reader:
    """A duck-typed file-like object: a callable `read`, no `io.IOBase` ancestry."""

    def __init__(self, data: bytes) -> None:
        self._buffer = io.BytesIO(data)

    def read(self, size: int = -1) -> bytes:
        return self._buffer.read(size)


class AsyncReader:
    """A file-like object with a coroutine `read`, as `aiofiles` provides."""

    def __init__(self, data: bytes) -> None:
        self._buffer = io.BytesIO(data)

    async def read(self, size: int = -1) -> bytes:
        return self._buffer.read(size)


async def async_chunks() -> AsyncIterator[bytes]:
    yield b'buffer data'


@pytest.mark.parametrize(
    ('make_value', 'expected_content_type'),
    [
        pytest.param(lambda: io.BytesIO(b'buffer data'), 'application/octet-stream', id='binary-file-like'),
        pytest.param(lambda: io.StringIO('buffer data'), 'text/plain; charset=utf-8', id='text-mode-file-like'),
        pytest.param(lambda: Reader(b'buffer data'), 'application/octet-stream', id='duck-typed-reader'),
        pytest.param(lambda: AsyncReader(b'buffer data'), 'application/octet-stream', id='async-reader'),
        pytest.param(lambda: iter([b'buffer', b' data']), 'application/octet-stream', id='bytes-iterator'),
        pytest.param(async_chunks, 'application/octet-stream', id='async-bytes-iterator'),
    ],
)
def test_encode_key_value_store_record_value_passes_streamed_value_through(
    make_value: Callable[[], Any], expected_content_type: str
) -> None:
    """A streamed value is returned unread for the transport to stream, with a content type fitting its kind."""
    value = make_value()

    encoded, content_type = encode_key_value_store_record_value(value)

    assert encoded is value
    assert content_type == expected_content_type


def test_encode_key_value_store_record_value_keeps_explicit_content_type_of_streamed_value() -> None:
    """An explicit content type is kept for a streamed value, whose bytes are never inspected."""
    value = io.BytesIO(b'{"a": 1}')

    encoded, content_type = encode_key_value_store_record_value(value, content_type='application/json')

    assert encoded is value
    assert content_type == 'application/json'


def test_encode_key_value_store_record_value_serializes_list_as_json() -> None:
    """A list is JSON data, not a stream of chunks, even though it can be iterated."""
    value, content_type = encode_key_value_store_record_value([1, 2])

    assert value == b'[1, 2]'
    assert content_type == 'application/json; charset=utf-8'


@pytest.mark.parametrize(
    ('value', 'match'),
    [
        pytest.param('already gzipped, honest', 'Cannot upload a str value', id='string'),
        pytest.param({'a': 1}, 'Cannot upload a dict value', id='json-serializable-object'),
        pytest.param(io.StringIO('buffer data'), 'opened in text mode', id='text-mode-file-like'),
    ],
)
def test_encode_key_value_store_record_value_declared_compression_of_non_bytes_raises(value: Any, match: str) -> None:
    """A value that cannot be compressed is rejected when the content encoding declares a compression."""
    with pytest.raises(TypeError, match=match):
        encode_key_value_store_record_value(value, content_encoding='gzip')


@pytest.mark.parametrize(
    ('value', 'content_encoding', 'expected_value'),
    [
        pytest.param(_GZIPPED_DATA, 'gzip', _GZIPPED_DATA, id='bytes'),
        pytest.param(bytearray(_GZIPPED_DATA), 'gzip', bytearray(_GZIPPED_DATA), id='bytearray'),
        pytest.param('buffer data', 'identity', 'buffer data', id='string-under-identity'),
        pytest.param({'a': 1}, ' Identity ', b'{"a": 1}', id='json-object-under-padded-identity'),
    ],
)
def test_encode_key_value_store_record_value_accepts_declared_encoding(
    value: Any, content_encoding: str, expected_value: bytes | bytearray | str
) -> None:
    """A bytes-like value passes the compression guard, and `identity` declares no compression at all."""
    encoded, _content_type = encode_key_value_store_record_value(value, content_encoding=content_encoding)
    assert encoded == expected_value


@pytest.mark.parametrize(
    'make_value',
    [
        pytest.param(lambda: io.BytesIO(_GZIPPED_DATA), id='binary-file-like'),
        pytest.param(lambda: Reader(_GZIPPED_DATA), id='duck-typed-reader'),
        pytest.param(lambda: iter([_GZIPPED_DATA]), id='bytes-iterator'),
    ],
)
def test_encode_key_value_store_record_value_streams_pre_encoded_value(make_value: Callable[[], Any]) -> None:
    """A streamed value passes the compression guard unread, since only its bytes can carry the encoding."""
    value = make_value()

    encoded, _content_type = encode_key_value_store_record_value(value, content_encoding='GZip')

    assert encoded is value


def test_encode_key_value_store_record_value_non_encodable_with_explicit_content_type_raises() -> None:
    """Test that a non-bytes-like value with a non-JSON content type is rejected before it reaches the transport."""
    with pytest.raises(TypeError, match="Cannot encode a dict value as 'image/png'"):
        encode_key_value_store_record_value({'a': 1}, content_type='image/png')


@pytest.mark.parametrize(
    ('content_type', 'expected'),
    [
        pytest.param(None, True, id='missing'),
        pytest.param('', True, id='empty'),
        pytest.param('application/json', True, id='json'),
        pytest.param('text/plain; charset=utf-8', True, id='text-with-parameters'),
        pytest.param('application/octet-stream', True, id='unknown-binary'),
        pytest.param('application/vnd.api+json', True, id='structured-json-suffix'),
        pytest.param('image/svg+xml', True, id='svg-under-compressed-prefix'),
        pytest.param('IMAGE/SVG+XML; charset=utf-8', True, id='svg-uppercase-with-parameters'),
        pytest.param('image/bmp', True, id='raw-bitmap-under-compressed-prefix'),
        pytest.param('image/tiff', True, id='tiff-under-compressed-prefix'),
        pytest.param('audio/wav', True, id='raw-audio-under-compressed-prefix'),
        pytest.param('audio/L24', True, id='raw-pcm-audio-registered-casing'),
        pytest.param('audio/midi', True, id='midi-under-compressed-prefix'),
        pytest.param('image/png', False, id='image-prefix'),
        pytest.param('video/mp4', False, id='video-prefix'),
        pytest.param('audio/mpeg', False, id='audio-prefix'),
        pytest.param('application/zip', False, id='archive'),
        pytest.param('application/x-gzip', False, id='gzip-archive'),
        pytest.param('application/x-zip-compressed', False, id='windows-zip-archive'),
        pytest.param('application/epub+zip', False, id='zip-container-with-suffix'),
        pytest.param(
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            False,
            id='office-open-xml-document',
        ),
        pytest.param('font/woff2', False, id='web-font'),
        pytest.param('  Image/PNG  ', False, id='surrounding-whitespace-and-mixed-case'),
    ],
)
def test_is_compressible_content_type(content_type: str | None, *, expected: bool) -> None:
    """Already-compressed media types are reported as not worth compressing, everything else as compressible."""
    assert is_compressible_content_type(content_type) is expected


@given(
    media_type=st.sampled_from(
        sorted([*ALREADY_COMPRESSED_MEDIA_TYPES, *COMPRESSIBLE_MEDIA_TYPES, 'image/png', 'text/html', 'image/svg+xml'])
    ),
    case=st.sampled_from([str.lower, str.upper, str.title, str.swapcase]),
    parameters=st.sampled_from(['', ';', '; charset=utf-8', ';charset="UTF-8"; q=1']),
    padding=st.text(alphabet=' \t', max_size=2),
)
def test_is_compressible_content_type_ignores_case_and_parameters(
    *, media_type: str, case: Callable[[str], str], parameters: str, padding: str
) -> None:
    """Letter case, parameters, and surrounding whitespace do not change whether a media type is compressible."""
    content_type = f'{padding}{case(media_type)}{padding}{parameters}'

    assert is_compressible_content_type(content_type) is is_compressible_content_type(media_type)


def test_response_to_dict() -> None:
    """Test parsing response as dictionary."""
    mock_response = Mock()
    mock_response.json.return_value = {'key': 'value'}
    assert response_to_dict(mock_response) == {'key': 'value'}


@pytest.mark.parametrize(
    'json_return_value',
    [
        pytest.param(['list', 'response'], id='list-response'),
        pytest.param('string', id='string-response'),
    ],
)
def test_response_to_dict_raises_for_non_dict(json_return_value: object) -> None:
    """Test that response_to_dict raises for non-dict responses."""
    mock_response = Mock()
    mock_response.json.return_value = json_return_value
    with pytest.raises(ValueError, match='The response is not a dictionary'):
        response_to_dict(mock_response)


def test_response_to_list() -> None:
    """Test parsing response as list."""
    mock_response = Mock()
    mock_response.json.return_value = ['item1', 'item2']
    assert response_to_list(mock_response) == ['item1', 'item2']


def test_response_to_list_wraps_dict_in_list() -> None:
    """Test that response_to_list wraps a dict response in a list."""
    mock_response = Mock()
    mock_response.json.return_value = {'dict': 'response'}
    assert response_to_list(mock_response) == [{'dict': 'response'}]


def test_response_to_list_raises_for_non_list() -> None:
    """Test that response_to_list raises for non-list, non-dict responses."""
    mock_response = Mock()
    mock_response.json.return_value = 'string'
    with pytest.raises(ValueError, match='The response is not a list'):
        response_to_list(mock_response)


@pytest.mark.parametrize(
    'parse',
    [
        pytest.param(response_to_dict, id='response-to-dict'),
        pytest.param(response_to_list, id='response-to-list'),
    ],
)
def test_response_parsing_raises_invalid_response_body_error(parse: Callable[[Any], object]) -> None:
    """A body that is not valid JSON raises `InvalidResponseBodyError`, which is also a `ValueError`."""
    mock_response = Mock()
    mock_response.json.side_effect = json.JSONDecodeError('Expecting value', 'not json', 0)
    with pytest.raises(InvalidResponseBodyError) as exc_info:
        parse(mock_response)
    assert isinstance(exc_info.value, ValueError)
    assert exc_info.value.response is mock_response
    assert isinstance(exc_info.value.__cause__, json.JSONDecodeError)


@pytest.mark.parametrize(
    ('input_value', 'expected'),
    [
        pytest.param(0, '0', id='zero'),
        pytest.param(1, '1', id='one'),
        pytest.param(9, '9', id='last-digit'),
        pytest.param(10, 'a', id='first-lowercase-letter'),
        pytest.param(35, 'z', id='last-lowercase-letter'),
        pytest.param(36, 'A', id='first-uppercase-letter'),
        pytest.param(61, 'Z', id='last-uppercase-letter'),
        pytest.param(62, '10', id='first-two-char-encoding'),
        pytest.param(100, '1C', id='100'),
        pytest.param(123456, 'w7e', id='large-number'),
    ],
)
def test_encode_base62(input_value: int, expected: str) -> None:
    """Test base62 encoding."""
    assert encode_base62(input_value) == expected


BASE62_DIGITS = string.digits + string.ascii_lowercase + string.ascii_uppercase


def decode_base62(encoded: str) -> int:
    """Decode a base62 string with the digit order of `encode_base62`."""
    number = 0
    for char in encoded:
        number = number * 62 + BASE62_DIGITS.index(char)
    return number


@given(number=st.integers(min_value=0, max_value=2**130))
def test_encode_base62_round_trips(number: int) -> None:
    """Any non-negative integer encodes to base62 digits without a leading zero and decodes back to itself."""
    encoded = encode_base62(number)

    assert set(encoded) <= set(BASE62_DIGITS)
    assert encoded == '0' or not encoded.startswith('0')
    assert decode_base62(encoded) == number


def test_create_hmac_signature() -> None:
    """Test HMAC signature creation."""
    # Test with known values
    signature = create_hmac_signature('secret_key', 'test_message')
    assert isinstance(signature, str)
    assert len(signature) > 0

    # Same inputs should produce same output
    signature2 = create_hmac_signature('secret_key', 'test_message')
    assert signature == signature2

    # Different inputs should produce different output
    signature3 = create_hmac_signature('different_key', 'test_message')
    assert signature != signature3

    signature4 = create_hmac_signature('secret_key', 'different_message')
    assert signature != signature4


def test_create_storage_signature() -> None:
    """Test storage signature creation."""
    # Non-expiring signature
    signature = create_storage_content_signature('resource_123', 'secret_key')
    assert isinstance(signature, str)
    assert len(signature) > 0

    # Expiring signature
    signature_expiring = create_storage_content_signature(
        'resource_123',
        'secret_key',
        expires_in=timedelta(seconds=60),
    )

    assert isinstance(signature_expiring, str)
    assert len(signature_expiring) > 0
    assert signature != signature_expiring  # Different because of expiration

    # Different resource IDs produce different signatures
    signature2 = create_storage_content_signature('resource_456', 'secret_key')
    assert signature != signature2

    # Same inputs should produce same output (for non-expiring)
    signature3 = create_storage_content_signature('resource_123', 'secret_key')
    assert signature == signature3

    # Test with version parameter
    signature_v1 = create_storage_content_signature('resource_123', 'secret_key', version=1)
    assert signature != signature_v1


@given(
    resource_id=st.text(st.characters(codec='utf-8'), min_size=1),
    secret_key=st.text(st.characters(codec='utf-8')),
    expires_in=st.none() | st.integers(min_value=1, max_value=10**11).map(lambda ms: timedelta(milliseconds=ms)),
    version=st.integers(min_value=0, max_value=10),
    now=st.floats(min_value=0, max_value=4e9),
)
@example(resource_id='id', secret_key='key', expires_in=timedelta(milliseconds=1001), version=0, now=0)
def test_create_storage_content_signature_encodes_version_expiry_and_hmac(
    *, resource_id: str, secret_key: str, expires_in: timedelta | None, version: int, now: float
) -> None:
    """The signature is base64url of the version, the expiry in milliseconds, and the HMAC of both with the ID."""
    with patch('apify_client._utils.crypto.time', Mock(time=Mock(return_value=now))):
        signature = create_storage_content_signature(resource_id, secret_key, expires_in=expires_in, version=version)

    assert set(signature) <= set(string.ascii_letters + string.digits + '-_=')
    signed_version, signed_expires_at, hmac_signature = urlsafe_b64decode(signature).decode().split('.')
    assert signed_version == str(version)
    if expires_in is None:
        assert signed_expires_at == '0'
    else:
        # The expiry is computed through a float number of seconds, which can round a whole millisecond down, for
        # example 1001 ms to 1000 ms. Accept that until it is fixed.
        expires_at = int(now * 1000) + expires_in // timedelta(milliseconds=1)
        assert int(signed_expires_at) in {expires_at, expires_at - 1}
    assert hmac_signature == create_hmac_signature(secret_key, f'{version}.{signed_expires_at}.{resource_id}')


@pytest.mark.parametrize(
    ('expires_in', 'expires_in_ms'),
    [
        pytest.param(timedelta(milliseconds=1001), 1001, id='one-second-and-one-millisecond'),
        pytest.param(timedelta(milliseconds=1003), 1003, id='one-second-and-three-milliseconds'),
        pytest.param(timedelta(milliseconds=1001, microseconds=999), 1001, id='sub-millisecond-part'),
    ],
)
def test_create_storage_content_signature_signs_every_whole_millisecond_of_expiry(
    expires_in: timedelta, expires_in_ms: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The signed expiry is the current time plus every whole millisecond of `expires_in`."""
    monkeypatch.setattr('apify_client._utils.crypto.time', Mock(time=Mock(return_value=1_700_000_000.0)))

    signature = create_storage_content_signature('resource_123', 'secret_key', expires_in=expires_in)

    expires_at = 1_700_000_000_000 + expires_in_ms
    hmac_signature = create_hmac_signature('secret_key', f'0.{expires_at}.resource_123')
    assert urlsafe_b64decode(signature).decode() == f'0.{expires_at}.{hmac_signature}'


@pytest.mark.parametrize(
    ('base', 'override', 'expected'),
    [
        pytest.param(None, None, {}, id='both-none'),
        pytest.param({'Accept': 'a'}, None, {'Accept': 'a'}, id='override-none'),
        pytest.param(None, {'Accept': 'a'}, {'Accept': 'a'}, id='base-none'),
        pytest.param({'Accept': 'a'}, {'X-Custom': 'b'}, {'Accept': 'a', 'X-Custom': 'b'}, id='disjoint-names'),
        pytest.param({'Authorization': 'x'}, {'Authorization': 'y'}, {'Authorization': 'y'}, id='same-casing'),
        pytest.param({'Authorization': 'x'}, {'authorization': 'y'}, {'authorization': 'y'}, id='lowercase-override'),
        pytest.param({'authorization': 'x'}, {'AUTHORIZATION': 'y'}, {'AUTHORIZATION': 'y'}, id='uppercase-override'),
    ],
)
def test_merge_headers(
    base: dict[str, str] | None,
    override: dict[str, str] | None,
    expected: dict[str, str],
) -> None:
    """merge_headers merges case-insensitively, override values win and keep their casing."""
    assert merge_headers(base, override) == expected
