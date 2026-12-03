from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import urlsplit

from pydantic import ValidationError
from pydantic_core import PydanticCustomError

from apify_client._docs import docs_group

if TYPE_CHECKING:
    from typing import LiteralString, Self

    from pydantic_core import ErrorDetails, InitErrorDetails

    from apify_client.http_clients import HttpResponse


@docs_group('Errors')
class ApifyClientError(Exception):
    """Base class for all Apify API client errors."""


@docs_group('Errors')
class ApifyApiError(ApifyClientError):
    """Error raised when the Apify API returns an error response.

    Instantiating `ApifyApiError` dispatches to the subclass matching the HTTP status code (e.g. 404 → `NotFoundError`,
    any 5xx → `ServerError`). Unmapped statuses stay on `ApifyApiError`. Existing `except ApifyApiError` handlers keep
    working because every subclass inherits from this class.

    The `type`, `message` and `data` fields from the response body are exposed for inspection but are treated as
    non-authoritative metadata — dispatch is driven by the status code only.

    Attributes:
        message: The error message from the API response.
        type: The error type identifier from the API response (e.g. `record-not-found`).
        status_code: The HTTP status code of the error response.
        attempt: The attempt number when the error was raised.
        http_method: The HTTP method of the failed request.
        path: The failed request path, without query parameters or credentials (if available).
        data: Additional error data from the API response.
    """

    # Subclasses in `_STATUS_TO_CLASS` must keep the `(response, attempt, *, method='GET', url=None)` constructor
    # signature - Python calls the dispatched subclass's `__init__` with the original arguments.

    def __new__(cls, response: HttpResponse, attempt: int, *, method: str = 'GET', url: str | None = None) -> Self:  # noqa: ARG004
        """Dispatch to the subclass matching the response's HTTP status code, if any."""
        if cls is ApifyApiError:
            status = response.status_code
            mapped = _STATUS_TO_CLASS.get(status)
            if mapped is None and status >= HTTPStatus.INTERNAL_SERVER_ERROR:
                mapped = ServerError
            # Every mapped class subclasses `ApifyApiError`, so the `issubclass` check always holds; it narrows `mapped`
            # to `type[Self]` for the return type.
            if mapped is not None and issubclass(mapped, cls):
                return super().__new__(mapped)
        return super().__new__(cls)

    def __init__(self, response: HttpResponse, attempt: int, *, method: str = 'GET', url: str | None = None) -> None:
        """Initialize the API error from a failed response.

        Args:
            response: The failed HTTP response from the Apify API.
            attempt: The attempt number when the request failed (1-indexed).
            method: The HTTP method of the failed request.
            url: The failed request URL, if available.
        """
        payload = self._extract_error_payload(response)

        self.message: str | None = f'Unexpected error (HTTP {response.status_code})'
        if response.text:
            self.message += f': {response.text}'
        self.type: str | None = None
        self.data = dict[str, str]()

        if payload is not None:
            self.message = payload.get('message') or self.message
            self.type = payload.get('type')
            if 'data' in payload:
                self.data = payload['data']

        self.path = urlsplit(url).path if url is not None else None
        super().__init__(f'{method} {self.path}: {self.message}' if self.path is not None else self.message)

        self.status_code = response.status_code
        self.attempt = attempt
        self.http_method = method

    @staticmethod
    def _extract_error_payload(response: HttpResponse) -> dict[str, Any] | None:
        """Return the `error` dict from the response body, or None if absent or unparsable."""
        try:
            data = response.json()
        except ValueError:
            return None
        if not isinstance(data, dict):
            return None
        error = data.get('error')
        return error if isinstance(error, dict) else None


@docs_group('Errors')
class InvalidRequestError(ApifyApiError):
    """Raised when the Apify API returns an HTTP 400 Bad Request response."""


@docs_group('Errors')
class UnauthorizedError(ApifyApiError):
    """Raised when the Apify API returns an HTTP 401 Unauthorized response."""


@docs_group('Errors')
class ForbiddenError(ApifyApiError):
    """Raised when the Apify API returns an HTTP 403 Forbidden response."""


@docs_group('Errors')
class NotFoundError(ApifyApiError):
    """Raised when the Apify API returns an HTTP 404 Not Found response."""


@docs_group('Errors')
class ConflictError(ApifyApiError):
    """Raised when the Apify API returns an HTTP 409 Conflict response."""


@docs_group('Errors')
class RateLimitError(ApifyApiError):
    """Raised when the Apify API returns an HTTP 429 Too Many Requests response.

    Rate-limited requests are retried automatically; this error is only raised after all retry attempts have been
    exhausted.
    """


@docs_group('Errors')
class ServerError(ApifyApiError):
    """Raised when the Apify API returns an HTTP 5xx response.

    Server errors are retried automatically; this error is only raised after all retry attempts have been exhausted.
    """


@docs_group('Errors')
class InvalidResponseBodyError(ApifyClientError, ValueError):
    """Error raised when a response body cannot be parsed.

    This occurs when the API returns a body that does not match its content type, for example a malformed JSON
    document. It is raised on a response the client already accepted, so it is not retried - a transfer that breaks
    mid-body surfaces as a transport error inside the retry loop instead. It subclasses `ValueError`, the error a
    failed JSON decode raises, so an `except ValueError` handler catches it too.
    """

    def __init__(self, response: HttpResponse) -> None:
        """Initialize the error from an unparsable response.

        Args:
            response: The HTTP response whose body could not be parsed.
        """
        super().__init__('Response body could not be parsed')

        self.code = 'invalid-response-body'
        self.response = response


@docs_group('Errors')
class ResponseValidationError(ApifyClientError, ValidationError):
    """Error raised when an API response does not match the model the client parses it into.

    This usually means the API returns data that this version of the client does not expect. Upgrading the client may
    help; if it does not, report the mismatch at https://github.com/apify/apify-client-python/issues.

    It subclasses `pydantic.ValidationError`, so `errors()` lists the fields that failed validation, and an `except
    pydantic.ValidationError` or `except ValueError` handler catches it too. The original pydantic error is available
    as `__cause__`.

    Attributes:
        http_method: The HTTP method of the request whose response failed validation (if available).
        path: The request path, without query parameters or credentials (if available).
    """

    # Class-level defaults keep `str()` working on an instance built directly with `from_exception_data`, which skips
    # `from_validation_error`.
    http_method: str | None = None
    path: str | None = None

    @classmethod
    def from_validation_error(cls, error: ValidationError, *, method: str | None, url: str | None) -> Self:
        """Create the error from the pydantic error raised while validating a response.

        Args:
            error: The pydantic error raised while validating the response.
            method: The HTTP method of the request, if known.
            url: The request URL, if known.

        Returns:
            The new error, carrying the same validation errors as `error`.
        """
        line_errors = [_to_init_error_details(details) for details in error.errors()]
        response_error = cls.from_exception_data(error.title, line_errors)
        response_error.http_method = method
        response_error.path = urlsplit(url).path if url is not None else None
        return response_error

    def __reduce__(self) -> tuple[Any, ...]:
        """Keep the instance attributes, such as `http_method` and `path`, when the error is pickled or copied."""
        reconstructor, args = cast('tuple[Any, Any]', super().__reduce__())
        return reconstructor, args, self.__dict__

    def __str__(self) -> str:
        """Return the pydantic error message, prefixed with the request and followed by a hint to report it."""
        message = super().__str__()
        if self.http_method is not None and self.path is not None:
            message = f'{self.http_method} {self.path}: {message}'
        return (
            f'{message}\nThe API response does not match the client model. Upgrade apify-client, or report the '
            'mismatch at https://github.com/apify/apify-client-python/issues.'
        )


def _to_init_error_details(details: ErrorDetails) -> InitErrorDetails:
    """Convert an entry of `ValidationError.errors()` to one that `ValidationError.from_exception_data` accepts.

    `from_exception_data` rejects some entries that pydantic itself produces: an unknown custom error type, or a
    `value_error` without the original exception in its context, as `EmailStr` raises. Such an entry is rebuilt as a
    custom error with the same type, message, location, and input.
    """
    # `ErrorDetails` has every key `InitErrorDetails` needs; its extra `msg` and `url` keys are ignored.
    line_error = cast('InitErrorDetails', details)
    try:
        ValidationError.from_exception_data('', [line_error])
    except (KeyError, TypeError):
        error_type = PydanticCustomError(cast('LiteralString', details['type']), cast('LiteralString', details['msg']))
        return {'type': error_type, 'loc': details['loc'], 'input': details['input']}
    return line_error


_STATUS_TO_CLASS: dict[int, type[ApifyApiError]] = {
    400: InvalidRequestError,
    401: UnauthorizedError,
    403: ForbiddenError,
    404: NotFoundError,
    409: ConflictError,
    429: RateLimitError,
}


__all__ = [
    'ApifyApiError',
    'ApifyClientError',
    'ConflictError',
    'ForbiddenError',
    'InvalidRequestError',
    'InvalidResponseBodyError',
    'NotFoundError',
    'RateLimitError',
    'ResponseValidationError',
    'ServerError',
    'UnauthorizedError',
]
