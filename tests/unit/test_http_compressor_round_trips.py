from __future__ import annotations

import gzip
from typing import TYPE_CHECKING

import brotli
import pytest
from hypothesis import given
from hypothesis import strategies as st

from apify_client.http_compressors import BrotliHttpCompressor, GzipHttpCompressor, ZstdHttpCompressor
from apify_client.http_compressors._zstd import zstd

if TYPE_CHECKING:
    from collections.abc import Callable

REQUEST_BODIES = st.binary(max_size=2000) | st.builds(
    lambda chunk, repeat: chunk * repeat, st.binary(min_size=1, max_size=20), st.integers(min_value=1, max_value=500)
)
"""Request bodies of random bytes, which do not compress, and of a repeated chunk, which compresses well."""


@pytest.mark.parametrize(
    ('compressor_class', 'decompress'),
    [
        pytest.param(GzipHttpCompressor, gzip.decompress, id='gzip'),
        pytest.param(BrotliHttpCompressor, brotli.decompress, id='brotli'),
        pytest.param(ZstdHttpCompressor, zstd.decompress, id='zstd'),
    ],
)
@given(body=REQUEST_BODIES, data=st.data())
def test_compressor_round_trips_any_body_at_any_quality(
    *,
    compressor_class: type[GzipHttpCompressor | BrotliHttpCompressor | ZstdHttpCompressor],
    decompress: Callable[[bytes], bytes],
    body: bytes,
    data: st.DataObject,
) -> None:
    """A body compressed at any valid quality decompresses back to the same bytes."""
    quality = data.draw(
        st.integers(min_value=compressor_class._min_quality, max_value=compressor_class._max_quality),
        label='quality',
    )
    compressor = compressor_class(quality=quality)

    assert decompress(compressor.compress(body)) == body
