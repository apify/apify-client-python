from __future__ import annotations

from datetime import timedelta


def check_not_negative(**arguments: int | timedelta | None) -> None:
    """Raise `ValueError` for the first argument whose value is negative.

    A `None` value means the caller did not pass the argument, so it is skipped.

    Args:
        **arguments: The values to check, keyed by the argument name that the error message shows.

    Raises:
        ValueError: If any of the values is negative.
    """
    for name, value in arguments.items():
        if value is None:
            continue
        is_negative = value < timedelta(0) if isinstance(value, timedelta) else value < 0
        if is_negative:
            raise ValueError(f'{name} must not be negative, got {value}')
