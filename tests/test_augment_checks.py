"""augment: pair counts by file time (a resumed cross-correlation may invalidate cached pairs)."""
import os
import time

from pocketquake.augment import pair_counts


def test_pair_counts_by_file_time(tmp_path):
    old = [tmp_path / f"dt.cc_P_{i}_{i + 1}" for i in range(3)]
    for f in old:
        f.write_text("x")
        os.utime(f, (time.time() - 100, time.time() - 100))
    since = time.time() - 10
    (tmp_path / "dt.cc_P_7_8").write_text("x")                  # written by the stage
    assert pair_counts(str(tmp_path), since) == (3, 4)
    os.utime(old[0], None)                                       # recomputed (rewritten) by the stage
    assert pair_counts(str(tmp_path), since) == (2, 4)
