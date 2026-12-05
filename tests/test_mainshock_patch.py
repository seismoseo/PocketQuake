"""The --mainshock pass patches the cluster module in place; the result must still parse.

Before v1.18.2 the appended `xcorr_pair_overrides` block closed with `}})`, so every
`--mainshock` run stopped with a SyntaxError in pipeline/clusters/<slug>.py.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _patch_snippet() -> str:
    sh = (ROOT / "pocketquake.sh").read_text()
    m = re.search(r'"\$PY" - "\$CLUSTER_PY" "\$MAINSHOCK" <<\'PY\'\n(.*?)\nPY\n', sh, re.S)
    assert m, "mainshock patch heredoc not found in pocketquake.sh"
    return m.group(1)


def test_mainshock_patch_writes_a_valid_module(tmp_path):
    mod = tmp_path / "demo.py"
    mod.write_text('CONFIG = dict(\n    name="demo",\n    dtct_isolv=2,\n)\n')
    code = _patch_snippet()
    for _ in range(2):  # a repeated --mainshock run must leave the module unchanged
        subprocess.run([sys.executable, "-c", code, str(mod), "20260320002638"], check=True)
    src = mod.read_text()
    compile(src, str(mod), "exec")
    assert src.count("xcorr_pair_overrides") == 1
    assert src.count('mainshock_event_id="20260320002638"') == 1
    assert 'frozenset({"20260320002638"}): dict(pre=0.05, post=0.05, bandpass=(1, 40))' in src


def test_mainshock_pass_keeps_velmodel_and_cores():
    """The treated xcorr -> dtcc re-run must use the run's velocity model and worker cap.

    Before v1.19.1 it called run_pipeline without --arc-velmodel (so the cluster's first model, kim1983, even
    with --velmodel kim2011) and without --cores."""
    sh = (ROOT / "pocketquake.sh").read_text()
    m = re.search(r'MS_CMD=\((.*?)\)\n(.*?)\n.*?run_pipeline "\$\{MS_CMD\[@\]\}"', sh, re.S)
    assert m, "mainshock-pass run_pipeline command not found"
    assert '--stage-from xcorr --through dtcc' in m.group(1)
    assert '--arc-velmodel "$VELMODEL"' in m.group(1)
    assert 'MS_CMD+=(--cores "$CORES")' in m.group(2)
