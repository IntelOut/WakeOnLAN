"""Benchmark for :func:`wol_app.crypto.derive_key` PBKDF2 key derivation."""

import timeit


def test_derive_key_performance():
    iterations = 3
    setup = """
import tempfile
import shutil
from wol_app.crypto import derive_key, clear_key_cache

tmp = tempfile.mkdtemp(prefix="wol_bench_")
"""
    stmt = """
clear_key_cache()
derive_key(tmp)
"""
    elapsed = timeit.timeit(stmt, setup=setup, number=iterations)
    per_call = elapsed / iterations
    print(f"\n  derive_key() average: {per_call:.3f}s (over {iterations} runs)")

    assert per_call < 5.0, (
        f"PBKDF2 derivation takes {per_call:.1f}s — "
        "may cause noticeable UI freeze on slow devices"
    )
