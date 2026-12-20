from __future__ import annotations

from bisect import bisect_right
from typing import TYPE_CHECKING, NamedTuple

from hypothesis import given
from hypothesis import strategies as st

from apify_client._models import KeyValueStoreKey, ListOfKeys, ListOfRequests, RequestResource
from apify_client._pagination import (
    get_cursor_iterator,
    get_cursor_iterator_async,
    get_items_iterator,
    get_items_iterator_async,
)

if TYPE_CHECKING:
    from collections.abc import Callable

ITEMS_PER_ROW = st.lists(st.integers(min_value=0, max_value=3), max_size=30)
"""Dataset rows as the number of items each gives: `0` for a row a filter drops, more than `1` for an unwound row."""

API_PAGE_SIZES = st.integers(min_value=1, max_value=7)
"""The most rows or items the fake API returns in one page, whatever `limit` asks for."""


class PagingArguments(NamedTuple):
    """The `limit`, `offset`, and `chunk_size` arguments of an iterator, where `None` and `0` mean not set."""

    limit: int | None
    offset: int | None
    chunk_size: int | None


@st.composite
def paging_arguments(draw: st.DrawFn, size: int) -> PagingArguments:
    """Draw paging arguments for a collection of `size` rows or items.

    The arguments stay near `size`, and `chunk_size` is mostly small, so the collection spans several pages.
    """
    counts = st.none() | st.integers(min_value=0, max_value=size + 2)
    chunk_sizes = st.integers(min_value=1, max_value=4) | counts
    return PagingArguments(limit=draw(counts), offset=draw(counts), chunk_size=draw(chunk_sizes))


class FakeOffsetPage:
    """Offset-paginated page whose `count` (rows scanned) and `len(items)` can differ in either direction."""

    def __init__(self, items: list[tuple[int, int]], count: int) -> None:
        self.items = items
        self.count = count


def row_items(items_per_row: list[int], rows: range) -> list[tuple[int, int]]:
    """Return the items the given dataset rows give, as `(row, part)` pairs."""
    return [(row, part) for row in rows for part in range(items_per_row[row])]


def make_dataset_callback(
    items_per_row: list[int],
    *,
    max_page_rows: int | None = None,
    count_lag: Callable[[int], int] = lambda scanned: scanned,
) -> Callable[..., FakeOffsetPage]:
    """Make a callback that pages through dataset rows like the dataset items endpoint.

    Like that endpoint, it applies `limit` as sent and returns every remaining row without one. `max_page_rows` caps a
    page like the `maxLimit` of the collection endpoints, whose items never unwind. The `count` of each page is the
    number of rows it scanned, passed through `count_lag`.
    """

    def callback(*, limit: int, offset: int) -> FakeOffsetPage:
        page_rows = limit or len(items_per_row)
        if max_page_rows:
            page_rows = min(page_rows, max_page_rows)
        rows = range(min(offset, len(items_per_row)), min(offset + page_rows, len(items_per_row)))
        return FakeOffsetPage(items=row_items(items_per_row, rows), count=count_lag(len(rows)))

    return callback


def expected_dataset_items(items_per_row: list[int], arguments: PagingArguments) -> list[tuple[int, int]]:
    """Return the items of the rows that start at `offset`, at most `limit` rows of them."""
    first_row = min(arguments.offset or 0, len(items_per_row))
    last_row = len(items_per_row)
    if arguments.limit:
        last_row = min(first_row + arguments.limit, last_row)
    return row_items(items_per_row, range(first_row, last_row))


@given(items_per_row=ITEMS_PER_ROW, data=st.data())
def test_items_iterator_yields_items_of_requested_rows(*, items_per_row: list[int], data: st.DataObject) -> None:
    """The offset iterator yields the items of the requested rows once and in order, with filtered and unwound rows."""
    arguments = data.draw(paging_arguments(len(items_per_row)))
    callback = make_dataset_callback(items_per_row)

    items = list(get_items_iterator(callback, **arguments._asdict()))

    assert items == expected_dataset_items(items_per_row, arguments)


@given(items_per_row=ITEMS_PER_ROW, data=st.data())
async def test_items_iterator_async_yields_items_of_requested_rows(
    *, items_per_row: list[int], data: st.DataObject
) -> None:
    """The async offset iterator yields the items of the requested rows once and in order."""
    arguments = data.draw(paging_arguments(len(items_per_row)))
    callback = make_dataset_callback(items_per_row)

    async def async_callback(*, limit: int, offset: int) -> FakeOffsetPage:
        return callback(limit=limit, offset=offset)

    items = [item async for item in get_items_iterator_async(async_callback, **arguments._asdict())]

    assert items == expected_dataset_items(items_per_row, arguments)


@given(row_count=st.integers(min_value=0, max_value=30), api_page_size=API_PAGE_SIZES, data=st.data())
def test_items_iterator_yields_requested_rows_when_count_lags(
    *, row_count: int, api_page_size: int, data: st.DataObject
) -> None:
    """A `count` lower than the rows a page scanned does not make the offset iterator skip or repeat rows."""
    arguments = data.draw(paging_arguments(row_count))
    items_per_row = [1] * row_count
    callback = make_dataset_callback(
        items_per_row,
        max_page_rows=api_page_size,
        count_lag=lambda scanned: data.draw(st.integers(min_value=0, max_value=scanned)),
    )

    items = list(get_items_iterator(callback, **arguments._asdict()))

    assert items == expected_dataset_items(items_per_row, arguments)


def make_key(key: str) -> KeyValueStoreKey:
    """Make a key-value store key item with the given key."""
    return KeyValueStoreKey(key=key, size=1, record_public_url=f'https://api.apify.com/v2/records/{key}')


def make_keys_callback(keys: list[str], *, api_page_size: int) -> Callable[..., ListOfKeys]:
    """Make a callback that pages through sorted keys like the key-value store keys endpoint."""

    def callback(*, limit: int, cursor: str | None) -> ListOfKeys:
        page_size = min(limit, api_page_size) if limit else api_page_size
        start = bisect_right(keys, cursor) if cursor is not None else 0
        page = keys[start : start + page_size]
        is_truncated = start + len(page) < len(keys)
        return ListOfKeys(
            items=[make_key(key) for key in page],
            count=len(page),
            limit=page_size,
            exclusive_start_key=cursor,
            is_truncated=is_truncated,
            next_exclusive_start_key=page[-1] if is_truncated else None,
        )

    return callback


KEYS = st.sets(st.text(alphabet='abc', min_size=1, max_size=3), max_size=30).map(sorted)
"""Sorted, unique key-value store keys."""

START_CURSORS = st.none() | st.text(alphabet='abc', min_size=1, max_size=3)
"""Keys to start iterating after, which may or may not be in the store."""


def expected_keys(keys: list[str], *, cursor: str | None, limit: int | None) -> list[str]:
    """Return the keys after `cursor`, at most `limit` of them."""
    remaining = keys[bisect_right(keys, cursor) :] if cursor is not None else keys
    return remaining[:limit] if limit else remaining


@given(keys=KEYS, api_page_size=API_PAGE_SIZES, cursor=START_CURSORS, data=st.data())
def test_cursor_iterator_yields_keys_after_cursor(
    *, keys: list[str], api_page_size: int, cursor: str | None, data: st.DataObject
) -> None:
    """The cursor iterator yields the keys after the start cursor once and in order, at most `limit` of them."""
    arguments = data.draw(paging_arguments(len(keys)))
    callback = make_keys_callback(keys, api_page_size=api_page_size)

    iterator = get_cursor_iterator(callback, cursor=cursor, limit=arguments.limit, chunk_size=arguments.chunk_size)
    items = list(iterator)

    assert [item.key for item in items] == expected_keys(keys, cursor=cursor, limit=arguments.limit)


@given(keys=KEYS, api_page_size=API_PAGE_SIZES, cursor=START_CURSORS, data=st.data())
async def test_cursor_iterator_async_yields_keys_after_cursor(
    *, keys: list[str], api_page_size: int, cursor: str | None, data: st.DataObject
) -> None:
    """The async cursor iterator yields the keys after the start cursor once and in order, at most `limit` of them."""
    arguments = data.draw(paging_arguments(len(keys)))
    callback = make_keys_callback(keys, api_page_size=api_page_size)

    async def async_callback(*, limit: int, cursor: str | None) -> ListOfKeys:
        return callback(limit=limit, cursor=cursor)

    iterator = get_cursor_iterator_async(
        async_callback, cursor=cursor, limit=arguments.limit, chunk_size=arguments.chunk_size
    )
    items = [item async for item in iterator]

    assert [item.key for item in items] == expected_keys(keys, cursor=cursor, limit=arguments.limit)


def make_requests_callback(request_count: int, *, api_page_size: int) -> Callable[..., ListOfRequests]:
    """Make a callback that pages through requests like the request queue requests endpoint.

    Like the API, it returns a next cursor only for a full page.
    """

    def callback(*, limit: int, cursor: str | None) -> ListOfRequests:
        page_size = min(limit, api_page_size) if limit else api_page_size
        start = int(cursor) if cursor is not None else 0
        indexes = range(start, min(start + page_size, request_count))
        requests = [
            RequestResource(id=str(index), unique_key=str(index), url=f'https://example.com/{index}')
            for index in indexes
        ]
        return ListOfRequests(
            items=requests,
            limit=page_size,
            cursor=cursor,
            next_cursor=str(indexes.stop) if len(indexes) == page_size else None,
        )

    return callback


def expected_request_ids(request_count: int, *, limit: int | None) -> list[str]:
    """Return the IDs of the first `limit` requests, or of all of them without a limit."""
    request_ids = [str(index) for index in range(request_count)]
    return request_ids[:limit] if limit else request_ids


@given(request_count=st.integers(min_value=0, max_value=30), api_page_size=API_PAGE_SIZES, data=st.data())
def test_cursor_iterator_yields_each_request_once(
    *, request_count: int, api_page_size: int, data: st.DataObject
) -> None:
    """The cursor iterator yields each request once and in order, at most `limit` of them."""
    arguments = data.draw(paging_arguments(request_count))
    callback = make_requests_callback(request_count, api_page_size=api_page_size)

    items = list(get_cursor_iterator(callback, limit=arguments.limit, chunk_size=arguments.chunk_size))

    assert [item.id for item in items] == expected_request_ids(request_count, limit=arguments.limit)


@given(request_count=st.integers(min_value=0, max_value=30), api_page_size=API_PAGE_SIZES, data=st.data())
async def test_cursor_iterator_async_yields_each_request_once(
    *, request_count: int, api_page_size: int, data: st.DataObject
) -> None:
    """The async cursor iterator yields each request once and in order, at most `limit` of them."""
    arguments = data.draw(paging_arguments(request_count))
    callback = make_requests_callback(request_count, api_page_size=api_page_size)

    async def async_callback(*, limit: int, cursor: str | None) -> ListOfRequests:
        return callback(limit=limit, cursor=cursor)

    iterator = get_cursor_iterator_async(async_callback, limit=arguments.limit, chunk_size=arguments.chunk_size)
    items = [item async for item in iterator]

    assert [item.id for item in items] == expected_request_ids(request_count, limit=arguments.limit)
