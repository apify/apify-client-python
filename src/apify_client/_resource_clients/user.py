from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING, Any

from pydantic import ValidationError

from apify_client._docs import docs_group
from apify_client._models import (
    AccountLimits,
    AccountLimitsResponse,
    MonthlyUsage,
    MonthlyUsageResponse,
    UserPrivateInfo,
    UserPrivateInfoResponse,
    UserPublicInfo,
    UserPublicInfoResponse,
)
from apify_client._resource_clients._resource_client import ResourceClient, ResourceClientAsync
from apify_client._utils.http import response_to_dict, validate_response

if TYPE_CHECKING:
    from apify_client.types import Timeout


def _parse_user_info(result: dict) -> UserPublicInfo | UserPrivateInfo:
    """Parse a user response as the private info, or as the public info when the private model does not match."""
    try:
        return UserPrivateInfoResponse.model_validate(result).data
    except ValidationError:
        with suppress(ValidationError):
            return UserPublicInfoResponse.model_validate(result).data
    # The private model has every public field, with the extra ones optional, so its errors list every mismatch.
    return validate_response(UserPrivateInfoResponse, result).data


@docs_group('Resource clients')
class UserClient(ResourceClient):
    """Sub-client for managing user account information.

    Provides methods to manage user account information, e.g. get user data or monthly usage. Obtain an instance via
    an appropriate method on the `ApifyClient` class.
    """

    def __init__(
        self,
        *,
        resource_id: str | None = None,
        resource_path: str = 'users',
        **kwargs: Any,
    ) -> None:
        super().__init__(
            resource_id='me' if resource_id is None else resource_id,
            resource_path=resource_path,
            **kwargs,
        )

    def get(self, *, timeout: Timeout = 'short') -> UserPublicInfo | UserPrivateInfo | None:
        """Return information about user account.

        You receive all or only public info based on your token permissions.

        https://docs.apify.com/api/v2#/reference/users

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The retrieved user data, or None if the user does not exist.
        """
        result = self._get(timeout=timeout)
        if result is None:
            return None
        return _parse_user_info(result)

    def monthly_usage(self, *, timeout: Timeout = 'short') -> MonthlyUsage:
        """Return monthly usage of the user account.

        This includes a complete usage summary for the current usage cycle, an overall sum, as well as a daily breakdown
        of usage. It is the same information which is available on the account's Billing page. The information includes
        use of storage, data transfer, and request queue usage.

        https://docs.apify.com/api/v2/#/reference/users/monthly-usage

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The retrieved monthly usage.

        Raises:
            NotFoundError: If the user does not exist.
        """
        response = self._http_client.call(
            url=self._build_url('usage/monthly'),
            method='GET',
            params=self._build_params(),
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(MonthlyUsageResponse, result).data

    def limits(self, *, timeout: Timeout = 'short') -> AccountLimits:
        """Return a complete summary of the user account's limits.

        It is the same information which is available on the account's Limits page. The returned data includes
        the current usage cycle, a summary of the account's limits, and the current usage.

        https://docs.apify.com/api/v2#/reference/users/account-limits/get-account-limits

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The account limits.

        Raises:
            NotFoundError: If the user does not exist.
        """
        response = self._http_client.call(
            url=self._build_url('limits'),
            method='GET',
            params=self._build_params(),
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(AccountLimitsResponse, result).data

    def update_limits(
        self,
        *,
        max_monthly_usage_usd: int | None = None,
        data_retention_days: int | None = None,
        timeout: Timeout = 'short',
    ) -> None:
        """Update the account's limits manageable on your account's Limits page.

        Args:
            max_monthly_usage_usd: Maximum monthly usage in USD.
            data_retention_days: Data retention period in days.
            timeout: Timeout for the API HTTP request.
        """
        self._http_client.call(
            url=self._build_url('limits'),
            method='PUT',
            params=self._build_params(),
            json=self._clean_json_payload(
                {
                    'maxMonthlyUsageUsd': max_monthly_usage_usd,
                    'dataRetentionDays': data_retention_days,
                }
            ),
            timeout=timeout,
        )


@docs_group('Resource clients')
class UserClientAsync(ResourceClientAsync):
    """Sub-client for managing user account information.

    Provides methods to manage user account information, e.g. get user data or monthly usage. Obtain an instance via
    an appropriate method on the `ApifyClientAsync` class.
    """

    def __init__(
        self,
        *,
        resource_id: str | None = None,
        resource_path: str = 'users',
        **kwargs: Any,
    ) -> None:
        super().__init__(
            resource_id='me' if resource_id is None else resource_id,
            resource_path=resource_path,
            **kwargs,
        )

    async def get(self, *, timeout: Timeout = 'short') -> UserPublicInfo | UserPrivateInfo | None:
        """Return information about user account.

        You receive all or only public info based on your token permissions.

        https://docs.apify.com/api/v2#/reference/users

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The retrieved user data, or None if the user does not exist.
        """
        result = await self._get(timeout=timeout)
        if result is None:
            return None
        return _parse_user_info(result)

    async def monthly_usage(self, *, timeout: Timeout = 'short') -> MonthlyUsage:
        """Return monthly usage of the user account.

        This includes a complete usage summary for the current usage cycle, an overall sum, as well as a daily breakdown
        of usage. It is the same information which is available on the account's Billing page. The information includes
        use of storage, data transfer, and request queue usage.

        https://docs.apify.com/api/v2/#/reference/users/monthly-usage

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The retrieved monthly usage.

        Raises:
            NotFoundError: If the user does not exist.
        """
        response = await self._http_client.call(
            url=self._build_url('usage/monthly'),
            method='GET',
            params=self._build_params(),
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(MonthlyUsageResponse, result).data

    async def limits(self, *, timeout: Timeout = 'short') -> AccountLimits:
        """Return a complete summary of the user account's limits.

        It is the same information which is available on the account's Limits page. The returned data includes
        the current usage cycle, a summary of the account's limits, and the current usage.

        https://docs.apify.com/api/v2#/reference/users/account-limits/get-account-limits

        Args:
            timeout: Timeout for the API HTTP request.

        Returns:
            The account limits.

        Raises:
            NotFoundError: If the user does not exist.
        """
        response = await self._http_client.call(
            url=self._build_url('limits'),
            method='GET',
            params=self._build_params(),
            timeout=timeout,
        )
        result = response_to_dict(response)
        return validate_response(AccountLimitsResponse, result).data

    async def update_limits(
        self,
        *,
        max_monthly_usage_usd: int | None = None,
        data_retention_days: int | None = None,
        timeout: Timeout = 'short',
    ) -> None:
        """Update the account's limits manageable on your account's Limits page.

        Args:
            max_monthly_usage_usd: Maximum monthly usage in USD.
            data_retention_days: Data retention period in days.
            timeout: Timeout for the API HTTP request.
        """
        await self._http_client.call(
            url=self._build_url('limits'),
            method='PUT',
            params=self._build_params(),
            json=self._clean_json_payload(
                {
                    'maxMonthlyUsageUsd': max_monthly_usage_usd,
                    'dataRetentionDays': data_retention_days,
                }
            ),
            timeout=timeout,
        )
