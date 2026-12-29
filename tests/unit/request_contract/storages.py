from __future__ import annotations

import gzip
from datetime import timedelta

from .case import (
    DATASET,
    EMPTY_LIST_PAGE,
    KEY_VALUE_STORE,
    NOT_FOUND,
    REQUEST_QUEUE,
    TIMESTAMP,
    ExpectedRequest,
    RequestCase,
    StubResponse,
    ok,
)

DATASET_ID = 'dataset-id'
KVS_ID = 'kvs-id'
RQ_ID = 'rq-id'

DATASET_PATH = f'/v2/datasets/{DATASET_ID}'
KVS_PATH = f'/v2/key-value-stores/{KVS_ID}'
RQ_PATH = f'/v2/request-queues/{RQ_ID}'


def items_page(items: list[dict], *, total: int, offset: int, count: int, limit: int) -> StubResponse:
    """Return a dataset items response, which carries the pagination in headers."""
    return StubResponse(
        json=items,
        headers={
            'x-apify-pagination-total': str(total),
            'x-apify-pagination-offset': str(offset),
            'x-apify-pagination-count': str(count),
            'x-apify-pagination-limit': str(limit),
            'x-apify-pagination-desc': 'false',
        },
    )


def keys_page(keys: list[str], *, limit: int, next_key: str | None) -> StubResponse:
    """Return a key-value store keys page with `keys`, continued from `next_key` when it is set."""
    items = [
        {'key': key, 'size': 1, 'recordPublicUrl': f'https://api.apify.com/v2/key-value-stores/{KVS_ID}/records/{key}'}
        for key in keys
    ]
    return ok(
        {
            'items': items,
            'count': len(items),
            'limit': limit,
            'isTruncated': next_key is not None,
            'nextExclusiveStartKey': next_key,
        }
    )


RQ_HEAD = {'limit': 10, 'queueModifiedAt': TIMESTAMP, 'hadMultipleClients': False, 'items': []}

RQ_LOCKED_HEAD = {**RQ_HEAD, 'lockSecs': 60}

REQUEST = {'id': 'request-id', 'uniqueKey': 'https://example.com', 'url': 'https://example.com'}

REQUEST_REGISTRATION = {'requestId': 'request-id', 'wasAlreadyPresent': False, 'wasAlreadyHandled': False}

EMPTY_REQUEST_PAGE = {'items': [], 'limit': 10}


def added_request(unique_key: str) -> dict:
    return {
        'requestId': f'id-{unique_key}',
        'uniqueKey': unique_key,
        'wasAlreadyPresent': False,
        'wasAlreadyHandled': False,
    }


def batch_add_result(processed: list[str], unprocessed: list[str]) -> StubResponse:
    """Return a batch add response that reports the given unique keys as processed or unprocessed."""
    return ok(
        {
            'processedRequests': [added_request(key) for key in processed],
            'unprocessedRequests': [{'uniqueKey': key, 'url': key} for key in unprocessed],
        }
    )


BATCH_URLS = [f'https://example.com/{index}' for index in range(26)]

GZIPPED_RECORD = gzip.compress(b'{"hello": "world"}')

CASES: list[RequestCase] = [
    RequestCase(
        id='dataset-get',
        client=lambda c: c.dataset(DATASET_ID),
        method='get',
        requests=(ExpectedRequest('GET', DATASET_PATH),),
        responses=(ok(DATASET),),
    ),
    RequestCase(
        id='dataset-update-all-params',
        client=lambda c: c.dataset(DATASET_ID),
        method='update',
        kwargs={'name': 'new-name', 'title': 'New title', 'general_access': 'RESTRICTED'},
        requests=(
            ExpectedRequest(
                'PUT',
                DATASET_PATH,
                json={'name': 'new-name', 'title': 'New title', 'generalAccess': 'RESTRICTED'},
            ),
        ),
        responses=(ok(DATASET),),
    ),
    RequestCase(
        id='dataset-delete',
        client=lambda c: c.dataset(DATASET_ID),
        method='delete',
        requests=(ExpectedRequest('DELETE', DATASET_PATH),),
        responses=(StubResponse(status=204, body=b''),),
        result=None,
    ),
    RequestCase(
        id='dataset-list-items-all-params',
        client=lambda c: c.dataset(DATASET_ID),
        method='list_items',
        kwargs={
            'offset': 5,
            'limit': 10,
            'clean': True,
            'desc': True,
            'fields': ['a', 'b'],
            'omit': ['c', 'd'],
            'unwind': ['e', 'f'],
            'skip_empty': True,
            'skip_hidden': False,
            'flatten': ['g', 'h'],
            'view': 'overview',
            'signature': 'items-signature',
        },
        requests=(
            ExpectedRequest(
                'GET',
                f'{DATASET_PATH}/items',
                query={
                    'offset': '5',
                    'limit': '10',
                    'clean': 'true',
                    'desc': 'true',
                    'fields': 'a,b',
                    'omit': 'c,d',
                    'unwind': 'e,f',
                    'skipEmpty': 'true',
                    'skipHidden': 'false',
                    'flatten': 'g,h',
                    'view': 'overview',
                    'signature': 'items-signature',
                },
            ),
        ),
        responses=(items_page([], total=0, offset=5, count=0, limit=10),),
    ),
    RequestCase(
        id='dataset-iterate-items-all-params',
        client=lambda c: c.dataset(DATASET_ID),
        method='iterate_items',
        kwargs={
            'offset': 5,
            'limit': 3,
            'clean': True,
            'desc': True,
            'fields': ['a', 'b'],
            'omit': ['c'],
            'unwind': ['e'],
            'skip_empty': True,
            'skip_hidden': True,
            'flatten': ['g'],
            'view': 'overview',
            'signature': 'items-signature',
            'chunk_size': 2,
        },
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                f'{DATASET_PATH}/items',
                query={
                    'offset': '5',
                    'limit': '2',
                    'clean': 'true',
                    'desc': 'true',
                    'fields': 'a,b',
                    'omit': 'c',
                    'unwind': 'e',
                    'skipEmpty': 'true',
                    'skipHidden': 'true',
                    'flatten': 'g',
                    'view': 'overview',
                    'signature': 'items-signature',
                },
            ),
            ExpectedRequest(
                'GET',
                f'{DATASET_PATH}/items',
                query={
                    'offset': '7',
                    'limit': '1',
                    'clean': 'true',
                    'desc': 'true',
                    'fields': 'a,b',
                    'omit': 'c',
                    'unwind': 'e',
                    'skipEmpty': 'true',
                    'skipHidden': 'true',
                    'flatten': 'g',
                    'view': 'overview',
                    'signature': 'items-signature',
                },
            ),
        ),
        responses=(
            items_page([{'a': 1}, {'a': 2}], total=10, offset=5, count=2, limit=2),
            items_page([{'a': 3}], total=10, offset=7, count=1, limit=1),
        ),
        result=[{'a': 1}, {'a': 2}, {'a': 3}],
    ),
    RequestCase(
        id='dataset-get-items-as-bytes-all-params',
        client=lambda c: c.dataset(DATASET_ID),
        method='get_items_as_bytes',
        kwargs={
            'item_format': 'csv',
            'offset': 5,
            'limit': 10,
            'desc': True,
            'clean': True,
            'bom': False,
            'delimiter': ';',
            'fields': ['a', 'b'],
            'omit': ['c'],
            'unwind': ['e'],
            'skip_empty': True,
            'skip_header_row': True,
            'skip_hidden': True,
            'xml_root': 'root',
            'xml_row': 'row',
            'flatten': ['g'],
            'view': 'overview',
            'attachment': True,
            'signature': 'items-signature',
        },
        requests=(
            ExpectedRequest(
                'GET',
                f'{DATASET_PATH}/items',
                query={
                    'format': 'csv',
                    'offset': '5',
                    'limit': '10',
                    'desc': 'true',
                    'clean': 'true',
                    'bom': 'false',
                    'delimiter': ';',
                    'fields': 'a,b',
                    'omit': 'c',
                    'unwind': 'e',
                    'skipEmpty': 'true',
                    'skipHeaderRow': 'true',
                    'skipHidden': 'true',
                    'xmlRoot': 'root',
                    'xmlRow': 'row',
                    'flatten': 'g',
                    'view': 'overview',
                    'attachment': 'true',
                    'signature': 'items-signature',
                },
            ),
        ),
        responses=(StubResponse(body=b'a,b\n1,2\n', headers={'Content-Type': 'text/csv'}),),
        result=b'a,b\n1,2\n',
    ),
    RequestCase(
        id='dataset-stream-items-all-params',
        client=lambda c: c.dataset(DATASET_ID),
        method='stream_items',
        kwargs={
            'item_format': 'xml',
            'offset': 5,
            'limit': 10,
            'desc': False,
            'clean': False,
            'bom': True,
            'delimiter': '\t',
            'fields': ['a'],
            'omit': ['c', 'd'],
            'unwind': ['e', 'f'],
            'skip_empty': False,
            'skip_header_row': False,
            'skip_hidden': False,
            'xml_root': 'root',
            'xml_row': 'row',
            'flatten': ['g', 'h'],
            'view': 'overview',
            'attachment': False,
            'signature': 'items-signature',
        },
        consume='context',
        requests=(
            ExpectedRequest(
                'GET',
                f'{DATASET_PATH}/items',
                query={
                    'format': 'xml',
                    'offset': '5',
                    'limit': '10',
                    'desc': 'false',
                    'clean': 'false',
                    'bom': 'true',
                    'delimiter': '\t',
                    'fields': 'a',
                    'omit': 'c,d',
                    'unwind': 'e,f',
                    'skipEmpty': 'false',
                    'skipHeaderRow': 'false',
                    'skipHidden': 'false',
                    'xmlRoot': 'root',
                    'xmlRow': 'row',
                    'flatten': 'g,h',
                    'view': 'overview',
                    'attachment': 'false',
                    'signature': 'items-signature',
                },
            ),
        ),
        responses=(StubResponse(body=b'<root></root>', headers={'Content-Type': 'application/xml'}),),
    ),
    RequestCase(
        id='dataset-push-items-list',
        client=lambda c: c.dataset(DATASET_ID),
        method='push_items',
        kwargs={'items': [{'a': 1}, {'b': 2}]},
        requests=(
            ExpectedRequest(
                'POST',
                f'{DATASET_PATH}/items',
                json=[{'a': 1}, {'b': 2}],
                headers={'Content-Type': 'application/json; charset=utf-8'},
            ),
        ),
        responses=(StubResponse(status=201, json={}),),
        result=None,
    ),
    RequestCase(
        id='dataset-push-items-string',
        client=lambda c: c.dataset(DATASET_ID),
        method='push_items',
        kwargs={'items': '[{"a": 1}]'},
        requests=(
            ExpectedRequest(
                'POST',
                f'{DATASET_PATH}/items',
                body=b'[{"a": 1}]',
                headers={'Content-Type': 'application/json; charset=utf-8'},
            ),
        ),
        responses=(StubResponse(status=201, json={}),),
        result=None,
    ),
    RequestCase(
        id='dataset-get-statistics',
        client=lambda c: c.dataset(DATASET_ID),
        method='get_statistics',
        requests=(ExpectedRequest('GET', f'{DATASET_PATH}/statistics'),),
        responses=(ok({'fieldStatistics': {}}),),
    ),
    RequestCase(
        id='dataset-create-items-public-url-all-params',
        client=lambda c: c.dataset(DATASET_ID),
        method='create_items_public_url',
        kwargs={
            'item_format': 'csv',
            'offset': 5,
            'limit': 10,
            'clean': True,
            'desc': True,
            'fields': ['a'],
            'omit': ['c'],
            'unwind': ['e'],
            'skip_empty': True,
            'skip_hidden': True,
            'flatten': ['g'],
            'view': 'overview',
            'expires_in': timedelta(hours=1),
        },
        requests=(ExpectedRequest('GET', DATASET_PATH),),
        responses=(ok({**DATASET, 'urlSigningSecretKey': 'secret-key'}),),
    ),
    RequestCase(
        id='dataset-collection-list-all-params',
        client=lambda c: c.datasets(),
        method='list',
        kwargs={'unnamed': True, 'limit': 10, 'offset': 5, 'desc': True, 'ownership': 'ownedByMe'},
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/datasets',
                query={'unnamed': 'true', 'limit': '10', 'offset': '5', 'desc': 'true', 'ownership': 'ownedByMe'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='dataset-collection-iterate',
        client=lambda c: c.datasets(),
        method='iterate',
        kwargs={
            'unnamed': True,
            'limit': 10,
            'offset': 5,
            'desc': True,
            'ownership': 'sharedWithMe',
            'chunk_size': 3,
        },
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/datasets',
                query={'unnamed': 'true', 'limit': '3', 'offset': '5', 'desc': 'true', 'ownership': 'sharedWithMe'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
        result=[],
    ),
    RequestCase(
        id='dataset-collection-get-or-create-all-params',
        client=lambda c: c.datasets(),
        method='get_or_create',
        kwargs={'name': 'my-dataset', 'schema': {'actorSpecification': 1}},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/datasets',
                query={'name': 'my-dataset'},
                json={'schema': {'actorSpecification': 1}},
            ),
        ),
        responses=(ok(DATASET),),
    ),
    RequestCase(
        id='key-value-store-get',
        client=lambda c: c.key_value_store(KVS_ID),
        method='get',
        requests=(ExpectedRequest('GET', KVS_PATH),),
        responses=(ok(KEY_VALUE_STORE),),
    ),
    RequestCase(
        id='key-value-store-update-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='update',
        kwargs={'name': 'new-name', 'title': 'New title', 'general_access': 'ANYONE_WITH_ID_CAN_READ'},
        requests=(
            ExpectedRequest(
                'PUT',
                KVS_PATH,
                json={'name': 'new-name', 'title': 'New title', 'generalAccess': 'ANYONE_WITH_ID_CAN_READ'},
            ),
        ),
        responses=(ok(KEY_VALUE_STORE),),
    ),
    RequestCase(
        id='key-value-store-delete',
        client=lambda c: c.key_value_store(KVS_ID),
        method='delete',
        requests=(ExpectedRequest('DELETE', KVS_PATH),),
        responses=(StubResponse(status=204, body=b''),),
        result=None,
    ),
    RequestCase(
        id='key-value-store-list-keys-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='list_keys',
        kwargs={
            'limit': 10,
            'exclusive_start_key': 'start-key',
            'collection': 'images',
            'prefix': 'img-',
            'signature': 'keys-signature',
        },
        requests=(
            ExpectedRequest(
                'GET',
                f'{KVS_PATH}/keys',
                query={
                    'limit': '10',
                    'exclusiveStartKey': 'start-key',
                    'collection': 'images',
                    'prefix': 'img-',
                    'signature': 'keys-signature',
                },
            ),
        ),
        responses=(keys_page([], limit=10, next_key=None),),
    ),
    RequestCase(
        id='key-value-store-iterate-keys-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='iterate_keys',
        kwargs={
            'limit': 3,
            'exclusive_start_key': 'start-key',
            'collection': 'images',
            'prefix': 'img-',
            'signature': 'keys-signature',
            'chunk_size': 2,
        },
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                f'{KVS_PATH}/keys',
                query={
                    'limit': '2',
                    'exclusiveStartKey': 'start-key',
                    'collection': 'images',
                    'prefix': 'img-',
                    'signature': 'keys-signature',
                },
            ),
            ExpectedRequest(
                'GET',
                f'{KVS_PATH}/keys',
                query={
                    'limit': '1',
                    'exclusiveStartKey': 'img-2',
                    'collection': 'images',
                    'prefix': 'img-',
                    'signature': 'keys-signature',
                },
            ),
        ),
        responses=(
            keys_page(['img-1', 'img-2'], limit=2, next_key='img-2'),
            keys_page(['img-3'], limit=1, next_key='img-3'),
        ),
    ),
    RequestCase(
        id='key-value-store-get-record-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='get_record',
        kwargs={'key': 'my-key', 'signature': 'record-signature'},
        requests=(
            ExpectedRequest(
                'GET',
                f'{KVS_PATH}/records/my-key',
                query={'signature': 'record-signature', 'attachment': 'true'},
            ),
        ),
        responses=(StubResponse(body=b'hello', headers={'Content-Type': 'text/plain'}),),
        result={'key': 'my-key', 'value': 'hello', 'content_type': 'text/plain'},
    ),
    RequestCase(
        id='key-value-store-get-record-not-found',
        client=lambda c: c.key_value_store(KVS_ID),
        method='get_record',
        kwargs={'key': 'my-key'},
        requests=(ExpectedRequest('GET', f'{KVS_PATH}/records/my-key', query={'attachment': 'true'}),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='key-value-store-record-exists',
        client=lambda c: c.key_value_store(KVS_ID),
        method='record_exists',
        kwargs={'key': 'my-key'},
        requests=(ExpectedRequest('HEAD', f'{KVS_PATH}/records/my-key'),),
        responses=(StubResponse(body=b''),),
        result=True,
    ),
    RequestCase(
        id='key-value-store-record-exists-not-found',
        client=lambda c: c.key_value_store(KVS_ID),
        method='record_exists',
        kwargs={'key': 'my-key'},
        requests=(ExpectedRequest('HEAD', f'{KVS_PATH}/records/my-key'),),
        responses=(StubResponse(body=b'', status=404),),
        result=False,
    ),
    RequestCase(
        id='key-value-store-get-record-as-bytes-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='get_record_as_bytes',
        kwargs={'key': 'my-key', 'signature': 'record-signature'},
        requests=(
            ExpectedRequest(
                'GET',
                f'{KVS_PATH}/records/my-key',
                query={'signature': 'record-signature', 'attachment': 'true'},
            ),
        ),
        responses=(StubResponse(body=b'\x00\x01', headers={'Content-Type': 'application/octet-stream'}),),
        result={'key': 'my-key', 'value': b'\x00\x01', 'content_type': 'application/octet-stream'},
    ),
    RequestCase(
        id='key-value-store-get-record-as-bytes-not-found',
        client=lambda c: c.key_value_store(KVS_ID),
        method='get_record_as_bytes',
        kwargs={'key': 'my-key'},
        requests=(ExpectedRequest('GET', f'{KVS_PATH}/records/my-key', query={'attachment': 'true'}),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='key-value-store-stream-record-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='stream_record',
        kwargs={'key': 'my-key', 'signature': 'record-signature'},
        consume='context',
        requests=(
            ExpectedRequest(
                'GET',
                f'{KVS_PATH}/records/my-key',
                query={'signature': 'record-signature', 'attachment': 'true'},
            ),
        ),
        responses=(StubResponse(body=b'\x00\x01', headers={'Content-Type': 'application/octet-stream'}),),
    ),
    RequestCase(
        id='key-value-store-stream-record-not-found',
        client=lambda c: c.key_value_store(KVS_ID),
        method='stream_record',
        kwargs={'key': 'my-key'},
        consume='context',
        requests=(ExpectedRequest('GET', f'{KVS_PATH}/records/my-key', query={'attachment': 'true'}),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='key-value-store-set-record-json',
        client=lambda c: c.key_value_store(KVS_ID),
        method='set_record',
        kwargs={'key': 'my-key', 'value': {'a': 1}},
        requests=(
            ExpectedRequest(
                'PUT',
                f'{KVS_PATH}/records/my-key',
                json={'a': 1},
                headers={'Content-Type': 'application/json; charset=utf-8'},
            ),
        ),
        responses=(StubResponse(status=201, json={}),),
        result=None,
    ),
    RequestCase(
        id='key-value-store-set-record-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='set_record',
        kwargs={
            'key': 'my-key',
            'value': GZIPPED_RECORD,
            'content_type': 'application/json',
            'content_encoding': 'gzip',
        },
        requests=(
            ExpectedRequest(
                'PUT',
                f'{KVS_PATH}/records/my-key',
                body=b'{"hello": "world"}',
                headers={'Content-Type': 'application/json', 'Content-Encoding': 'gzip'},
            ),
        ),
        responses=(StubResponse(status=201, json={}),),
        result=None,
    ),
    RequestCase(
        id='key-value-store-delete-record',
        client=lambda c: c.key_value_store(KVS_ID),
        method='delete_record',
        kwargs={'key': 'my-key'},
        requests=(ExpectedRequest('DELETE', f'{KVS_PATH}/records/my-key'),),
        responses=(StubResponse(status=204, body=b''),),
        result=None,
    ),
    RequestCase(
        id='key-value-store-get-record-public-url',
        client=lambda c: c.key_value_store(KVS_ID),
        method='get_record_public_url',
        kwargs={'key': 'my-key'},
        requests=(ExpectedRequest('GET', KVS_PATH),),
        responses=(ok({**KEY_VALUE_STORE, 'urlSigningSecretKey': 'secret-key'}),),
    ),
    RequestCase(
        id='key-value-store-create-keys-public-url-all-params',
        client=lambda c: c.key_value_store(KVS_ID),
        method='create_keys_public_url',
        kwargs={
            'limit': 10,
            'exclusive_start_key': 'start-key',
            'collection': 'images',
            'prefix': 'img-',
            'expires_in': timedelta(hours=1),
        },
        requests=(ExpectedRequest('GET', KVS_PATH),),
        responses=(ok({**KEY_VALUE_STORE, 'urlSigningSecretKey': 'secret-key'}),),
    ),
    RequestCase(
        id='key-value-store-collection-list-all-params',
        client=lambda c: c.key_value_stores(),
        method='list',
        kwargs={'unnamed': True, 'limit': 10, 'offset': 5, 'desc': True, 'ownership': 'ownedByMe'},
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/key-value-stores',
                query={'unnamed': 'true', 'limit': '10', 'offset': '5', 'desc': 'true', 'ownership': 'ownedByMe'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='key-value-store-collection-iterate',
        client=lambda c: c.key_value_stores(),
        method='iterate',
        kwargs={
            'unnamed': False,
            'limit': 10,
            'offset': 5,
            'desc': False,
            'ownership': 'sharedWithMe',
            'chunk_size': 3,
        },
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/key-value-stores',
                query={'unnamed': 'false', 'limit': '3', 'offset': '5', 'desc': 'false', 'ownership': 'sharedWithMe'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
        result=[],
    ),
    RequestCase(
        id='key-value-store-collection-get-or-create-all-params',
        client=lambda c: c.key_value_stores(),
        method='get_or_create',
        kwargs={'name': 'my-store', 'schema': {'actorKeyValueStoreSchemaVersion': 1}},
        requests=(
            ExpectedRequest(
                'POST',
                '/v2/key-value-stores',
                query={'name': 'my-store'},
                json={'schema': {'actorKeyValueStoreSchemaVersion': 1}},
            ),
        ),
        responses=(ok(KEY_VALUE_STORE),),
    ),
    RequestCase(
        id='request-queue-get',
        client=lambda c: c.request_queue(RQ_ID),
        method='get',
        requests=(ExpectedRequest('GET', RQ_PATH),),
        responses=(ok(REQUEST_QUEUE),),
    ),
    RequestCase(
        id='request-queue-update-all-params',
        client=lambda c: c.request_queue(RQ_ID),
        method='update',
        kwargs={'name': 'new-name', 'title': 'New title', 'general_access': 'FOLLOW_USER_SETTING'},
        requests=(
            ExpectedRequest(
                'PUT',
                RQ_PATH,
                json={'name': 'new-name', 'title': 'New title', 'generalAccess': 'FOLLOW_USER_SETTING'},
            ),
        ),
        responses=(ok(REQUEST_QUEUE),),
    ),
    RequestCase(
        id='request-queue-delete',
        client=lambda c: c.request_queue(RQ_ID),
        method='delete',
        requests=(ExpectedRequest('DELETE', RQ_PATH),),
        responses=(StubResponse(status=204, body=b''),),
        result=None,
    ),
    RequestCase(
        id='request-queue-list-head-all-params',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='list_head',
        kwargs={'limit': 10},
        requests=(ExpectedRequest('GET', f'{RQ_PATH}/head', query={'limit': '10', 'clientKey': 'client-key'}),),
        responses=(ok(RQ_HEAD),),
    ),
    RequestCase(
        id='request-queue-list-and-lock-head-all-params',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='list_and_lock_head',
        kwargs={'lock_duration': timedelta(minutes=2), 'limit': 10},
        requests=(
            ExpectedRequest(
                'POST',
                f'{RQ_PATH}/head/lock',
                query={'lockSecs': '120', 'limit': '10', 'clientKey': 'client-key'},
            ),
        ),
        responses=(ok(RQ_LOCKED_HEAD),),
    ),
    RequestCase(
        id='request-queue-add-request-all-params',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='add_request',
        kwargs={
            'request': {
                'url': 'https://example.com',
                'unique_key': 'POST|https://example.com',
                'method': 'POST',
                'payload': 'data',
                'user_data': {'label': 'DETAIL'},
            },
            'forefront': True,
        },
        requests=(
            ExpectedRequest(
                'POST',
                f'{RQ_PATH}/requests',
                query={'forefront': 'true', 'clientKey': 'client-key'},
                json={
                    'url': 'https://example.com',
                    'uniqueKey': 'POST|https://example.com',
                    'method': 'POST',
                    'payload': 'data',
                    'userData': {'label': 'DETAIL'},
                },
            ),
        ),
        responses=(ok(REQUEST_REGISTRATION),),
    ),
    RequestCase(
        id='request-queue-get-request',
        client=lambda c: c.request_queue(RQ_ID),
        method='get_request',
        kwargs={'request_id': 'request-id'},
        requests=(ExpectedRequest('GET', f'{RQ_PATH}/requests/request-id'),),
        responses=(ok(REQUEST),),
    ),
    RequestCase(
        id='request-queue-get-request-not-found',
        client=lambda c: c.request_queue(RQ_ID),
        method='get_request',
        kwargs={'request_id': 'request-id'},
        requests=(ExpectedRequest('GET', f'{RQ_PATH}/requests/request-id'),),
        responses=(NOT_FOUND,),
        result=None,
    ),
    RequestCase(
        id='request-queue-update-request-all-params',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='update_request',
        kwargs={'request': {**REQUEST, 'userData': {'label': 'DETAIL'}}, 'forefront': True},
        requests=(
            ExpectedRequest(
                'PUT',
                f'{RQ_PATH}/requests/request-id',
                query={'forefront': 'true', 'clientKey': 'client-key'},
                json={**REQUEST, 'userData': {'label': 'DETAIL'}},
            ),
        ),
        responses=(ok(REQUEST_REGISTRATION),),
    ),
    RequestCase(
        id='request-queue-delete-request',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='delete_request',
        kwargs={'request_id': 'request-id'},
        requests=(ExpectedRequest('DELETE', f'{RQ_PATH}/requests/request-id', query={'clientKey': 'client-key'}),),
        responses=(StubResponse(status=204, body=b''),),
        result=None,
    ),
    RequestCase(
        id='request-queue-prolong-request-lock-all-params',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='prolong_request_lock',
        kwargs={'request_id': 'request-id', 'forefront': True, 'lock_duration': timedelta(minutes=1)},
        requests=(
            ExpectedRequest(
                'PUT',
                f'{RQ_PATH}/requests/request-id/lock',
                query={'clientKey': 'client-key', 'forefront': 'true', 'lockSecs': '60'},
            ),
        ),
        responses=(ok({'lockExpiresAt': TIMESTAMP}),),
    ),
    RequestCase(
        id='request-queue-delete-request-lock-all-params',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='delete_request_lock',
        kwargs={'request_id': 'request-id', 'forefront': True},
        requests=(
            ExpectedRequest(
                'DELETE',
                f'{RQ_PATH}/requests/request-id/lock',
                query={'clientKey': 'client-key', 'forefront': 'true'},
            ),
        ),
        responses=(StubResponse(status=204, body=b''),),
        result=None,
    ),
    RequestCase(
        id='request-queue-batch-add-requests-split-into-batches',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='batch_add_requests',
        kwargs={
            'requests': [{'url': url, 'unique_key': url} for url in BATCH_URLS],
            'forefront': True,
            'max_parallel': 1,
        },
        requests=(
            ExpectedRequest(
                'POST',
                f'{RQ_PATH}/requests/batch',
                query={'clientKey': 'client-key', 'forefront': 'true'},
                json=[{'url': url, 'uniqueKey': url} for url in BATCH_URLS[:25]],
            ),
            ExpectedRequest(
                'POST',
                f'{RQ_PATH}/requests/batch',
                query={'clientKey': 'client-key', 'forefront': 'true'},
                json=[{'url': BATCH_URLS[25], 'uniqueKey': BATCH_URLS[25]}],
            ),
        ),
        responses=(batch_add_result(BATCH_URLS[:25], []), batch_add_result(BATCH_URLS[25:], [])),
    ),
    RequestCase(
        id='request-queue-batch-add-requests-retry-unprocessed',
        client=lambda c: c.request_queue(RQ_ID),
        method='batch_add_requests',
        kwargs={
            'requests': [{'url': url, 'unique_key': url} for url in BATCH_URLS[:2]],
            'max_unprocessed_requests_retries': 1,
            'min_delay_between_unprocessed_requests_retries': timedelta(0),
        },
        requests=(
            ExpectedRequest(
                'POST',
                f'{RQ_PATH}/requests/batch',
                query={'forefront': 'false'},
                json=[{'url': url, 'uniqueKey': url} for url in BATCH_URLS[:2]],
            ),
            ExpectedRequest(
                'POST',
                f'{RQ_PATH}/requests/batch',
                query={'forefront': 'false'},
                json=[{'url': BATCH_URLS[1], 'uniqueKey': BATCH_URLS[1]}],
            ),
        ),
        responses=(batch_add_result(BATCH_URLS[:1], BATCH_URLS[1:2]), batch_add_result(BATCH_URLS[1:2], [])),
    ),
    RequestCase(
        id='request-queue-batch-delete-requests',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='batch_delete_requests',
        kwargs={'requests': [{'id': 'request-id'}, {'unique_key': 'https://example.com'}]},
        requests=(
            ExpectedRequest(
                'DELETE',
                f'{RQ_PATH}/requests/batch',
                query={'clientKey': 'client-key'},
                json=[{'id': 'request-id'}, {'uniqueKey': 'https://example.com'}],
            ),
        ),
        responses=(ok({'processedRequests': [], 'unprocessedRequests': []}),),
    ),
    RequestCase(
        id='request-queue-list-requests-all-params',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='list_requests',
        kwargs={'limit': 10, 'filter': ['pending', 'locked'], 'cursor': 'cursor-1'},
        requests=(
            ExpectedRequest(
                'GET',
                f'{RQ_PATH}/requests',
                query={'limit': '10', 'filter': 'pending,locked', 'clientKey': 'client-key', 'cursor': 'cursor-1'},
            ),
        ),
        responses=(ok(EMPTY_REQUEST_PAGE),),
    ),
    RequestCase(
        id='request-queue-iterate-requests-all-params',
        client=lambda c: c.request_queue(RQ_ID),
        method='iterate_requests',
        kwargs={'limit': 3, 'filter': ['locked'], 'cursor': 'cursor-1', 'chunk_size': 2},
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                f'{RQ_PATH}/requests',
                query={'limit': '2', 'filter': 'locked', 'cursor': 'cursor-1'},
            ),
            ExpectedRequest(
                'GET',
                f'{RQ_PATH}/requests',
                query={'limit': '1', 'filter': 'locked', 'cursor': 'cursor-2'},
            ),
        ),
        responses=(
            ok({'items': [REQUEST, REQUEST], 'limit': 2, 'nextCursor': 'cursor-2'}),
            ok({'items': [REQUEST], 'limit': 1, 'nextCursor': 'cursor-3'}),
        ),
    ),
    RequestCase(
        id='request-queue-unlock-requests',
        client=lambda c: c.request_queue(RQ_ID, client_key='client-key'),
        method='unlock_requests',
        requests=(ExpectedRequest('POST', f'{RQ_PATH}/requests/unlock', query={'clientKey': 'client-key'}),),
        responses=(ok({'unlockedCount': 2}),),
    ),
    RequestCase(
        id='request-queue-collection-list-all-params',
        client=lambda c: c.request_queues(),
        method='list',
        kwargs={'unnamed': True, 'limit': 10, 'offset': 5, 'desc': True, 'ownership': 'ownedByMe'},
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/request-queues',
                query={'unnamed': 'true', 'limit': '10', 'offset': '5', 'desc': 'true', 'ownership': 'ownedByMe'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
    ),
    RequestCase(
        id='request-queue-collection-iterate',
        client=lambda c: c.request_queues(),
        method='iterate',
        kwargs={
            'unnamed': True,
            'limit': 10,
            'offset': 5,
            'desc': True,
            'ownership': 'sharedWithMe',
            'chunk_size': 3,
        },
        consume='iterate',
        requests=(
            ExpectedRequest(
                'GET',
                '/v2/request-queues',
                query={'unnamed': 'true', 'limit': '3', 'offset': '5', 'desc': 'true', 'ownership': 'sharedWithMe'},
            ),
        ),
        responses=(ok(EMPTY_LIST_PAGE),),
        result=[],
    ),
    RequestCase(
        id='request-queue-collection-get-or-create-all-params',
        client=lambda c: c.request_queues(),
        method='get_or_create',
        kwargs={'name': 'my-queue'},
        requests=(ExpectedRequest('POST', '/v2/request-queues', query={'name': 'my-queue'}),),
        responses=(ok(REQUEST_QUEUE),),
    ),
]

EXCLUDED_METHODS: dict[str, str] = {}
"""Public methods without a case, as `Class.method`, with the reason and the tests that cover them."""

EXCLUDED_PARAMS: dict[str, str] = {}
"""Parameters no case passes, as `Class.method.param`, with the reason and the tests that cover them."""
