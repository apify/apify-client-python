from __future__ import annotations

import pytest

from apify_client import ApifyClient, ApifyClientAsync


@pytest.mark.parametrize('client_cls', [ApifyClient, ApifyClientAsync])
class TestEmptyResourceIdValidation:
    def test_user_allows_none_and_default(self, client_cls: type[ApifyClient | ApifyClientAsync]) -> None:
        client = client_cls(token='test-token')
        assert client.user().resource_id == 'me'
        assert client.user(None).resource_id == 'me'
        assert client.user('some-user').resource_id == 'some-user'

    def test_user_rejects_empty_string(self, client_cls: type[ApifyClient | ApifyClientAsync]) -> None:
        client = client_cls(token='test-token')
        with pytest.raises(ValueError, match='cannot be used as a URL path segment'):
            client.user('')

    @pytest.mark.parametrize(
        'method_name',
        [
            'actor',
            'build',
            'dataset',
            'key_value_store',
            'log',
            'request_queue',
            'run',
            'schedule',
            'task',
            'webhook',
            'webhook_dispatch',
        ],
    )
    def test_root_getters_reject_empty_resource_id(
        self,
        client_cls: type[ApifyClient | ApifyClientAsync],
        method_name: str,
    ) -> None:
        client = client_cls(token='test-token')
        getter = getattr(client, method_name)
        with pytest.raises(ValueError, match='cannot be used as a URL path segment'):
            getter('')
