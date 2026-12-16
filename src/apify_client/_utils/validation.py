from __future__ import annotations

from datetime import timedelta

from apify_client._utils.time import to_seconds


def check_not_negative(**arguments: int | timedelta | None) -> None:
    """Raise `ValueError` for the first argument whose value is negative.

    A `None` value means the caller did not pass the argument, so it is skipped. A `timedelta` is shown in seconds in
    the error message.

    Args:
        **arguments: The values to check, keyed by the argument name that the error message shows.

    Raises:
        ValueError: If any of the values is negative.
    """
    for name, value in arguments.items():
        if value is None:
            continue
        if isinstance(value, timedelta):
            if value < timedelta(0):
                raise ValueError(f'{name} must not be negative, got {to_seconds(value)}s')
        elif value < 0:
            raise ValueError(f'{name} must not be negative, got {value}')
