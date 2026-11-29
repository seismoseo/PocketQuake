"""`--cores` caps the location-bootstrap workers too (offline)."""
from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "external" / "korea-cluster-relocation"))

from pocketquake import orchestrate


def _run(monkeypatch, cores):
    from pipeline.core import hypodd
    seen = []
    monkeypatch.setattr(orchestrate, "_load_cluster_cfg",
                        lambda cluster: types.SimpleNamespace(reloc_backend="hypodd", num_cores=10))
    monkeypatch.setattr(hypodd, "bootstrap_relocation",
                        lambda cfg, branch, n, seed, cores=None: seen.append((branch, cores)))
    orchestrate._precompute_bootstraps("demo", cores=cores)
    return seen


def test_cores_reaches_both_bootstraps(monkeypatch):
    assert _run(monkeypatch, 2) == [("dtct", 2), ("dtcc", 2)]


def test_default_keeps_cluster_setting(monkeypatch):
    assert _run(monkeypatch, None) == [("dtct", None), ("dtcc", None)]   # None -> cfg.num_cores inside
