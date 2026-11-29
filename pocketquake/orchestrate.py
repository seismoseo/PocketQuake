"""PocketQuake top-level orchestrator: catalog CSV → relocation summary notebook.

Pipeline:
  1. Scaffold the cluster directory inside the eq-cycle submodule's working tree.
  2. Download per-event waveforms from KMA NECIS into the cluster's `kma_waveforms/`.
  3. Register the cluster in the eq-cycle (write `pipeline/clusters/<name>.py`, edit `config.py`).
  4. Run the eq-cycle pipeline (`stations → … → dtcc [+ focal_mechanism]`).
  5. Build `pipeline/notebooks/03_results_<cluster>.ipynb` and execute it headless.

CLI:
  pocketquake examples/changnyeong/changnyeong_catalog.csv --cluster changnyeong \
              --epicenter 35.463,128.427 --region-bounds 35.3,35.65,128.25,128.65

Standing assumptions: NECIS_USER/NECIS_PASS in .env or env; `hyp1.40`, `ncsn2pha`, `ph2dt`,
`hypoDD`, `mseed2sac` on PATH; `EQNET_DIR` + `EQNET_WEIGHTS` for PhaseNet+; `SKHASH_DIR` for
focal mechanisms.
"""
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from typing import Iterable

from pocketquake import EQCYCLE_DIR
from pocketquake.scaffold import ClusterSpec, scaffold_all
from pocketquake.necis_bridge import download_events, download_kigam_events, record_sources
from pocketquake.stp_bridge import download_events_via_stp
from pocketquake import build_results_nb
from pocketquake import source_dispatch


# --------------------------------------------------------------- helpers
def _run(cmd: list[str], cwd: str | None = None, env: dict | None = None) -> int:
    """Run a subprocess, streaming stdout/stderr live. Raises on non-zero exit."""
    pretty = " ".join(shlex.quote(c) for c in cmd)
    print(f"\n$ (cwd={cwd or '.'}) {pretty}", flush=True)
    proc = subprocess.run(cmd, cwd=cwd, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"command failed (exit {proc.returncode}): {pretty}")
    return proc.returncode


def _run_eqcycle_stage(cluster: str, stage_from: str | None = None,
                       through: str | None = None,
                       picker: str = "phasenet_plus", extra: list[str] | None = None) -> None:
    """Invoke the eq-cycle CLI for a stage range."""
    cmd = [sys.executable, "-m", "pipeline.cli.run_pipeline", "--cluster", cluster, "--picker", picker]
    if stage_from:
        cmd += ["--stage-from", stage_from]
    if through:
        cmd += ["--through", through]
    if extra:
        cmd += extra

    # The CLI imports from `pipeline.*`, so the eq-cycle root must be on sys.path.
    env = os.environ.copy()
    env["PYTHONPATH"] = EQCYCLE_DIR + os.pathsep + env.get("PYTHONPATH", "")
    _run(cmd, cwd=EQCYCLE_DIR, env=env)


def _execute_notebook(path: str, timeout: int = 3600) -> None:
    """jupyter nbconvert --execute --inplace, fail on non-zero exit."""
    _run(["jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
          f"--ExecutePreprocessor.timeout={timeout}", path])


def _precompute_bootstraps(cluster: str, cores: int | None = None) -> None:
    """Compute the notebook's 1000-replica location-uncertainty bootstraps (dt.ct + dt.cc)
    BEFORE executing the notebook, where no nbconvert per-cell timeout applies.

    The notebook's bootstrap cells then load the cached bootstrap_errors.csv instantly.
    Without this, a large cluster (or a loaded shared box) can push a 2x1000-replica
    in-cell bootstrap past nbconvert's 3600 s per-cell timeout and fail the whole run
    (observed: 41-event SVD replicas at ~2.5 min each under load). Failure-safe: on any
    error here the notebook simply computes in-cell as before.

    `cores` caps the replica workers like `--cores` caps the xcorr workers; None keeps the
    cluster's `cfg.num_cores` (typically 10).

    N_BOOT / BOOT_SEED live in the notebook TEMPLATE (they are params of the generated
    notebook, not module attributes), so they are parsed out of it — that keeps the
    precomputed cache keyed identically to what the notebook will ask for; a mismatch
    would simply miss the cache and recompute in-cell."""
    import re
    import time
    try:
        from pocketquake import build_results_nb as _brnb
        _src = open(_brnb.__file__).read()
        n_boot = int(re.search(r"^N_BOOT\s*=\s*(\d+)", _src, re.M).group(1))
        boot_seed = int(re.search(r"^BOOT_SEED\s*=\s*(\d+)", _src, re.M).group(1))
        cfg = _load_cluster_cfg(cluster)
        if getattr(cfg, "reloc_backend", "hypodd") == "relocdd_py":
            from pipeline.core import relocdd_py_backend as _backend
        else:
            from pipeline.core import hypodd as _backend
        for br in ("dtct", "dtcc"):
            t0 = time.time()
            _backend.bootstrap_relocation(cfg, branch=br, n=n_boot, seed=boot_seed, cores=cores)
            print(f"[pocketquake] bootstrap[{br}]: cached for the notebook "
                  f"({time.time() - t0:.0f}s)", flush=True)
    except Exception as e:  # noqa: BLE001 — the notebook can still compute in-cell
        print(f"[pocketquake] bootstrap precompute skipped ({type(e).__name__}: {e})")


def _located_count(cluster: str) -> int:
    """Events located across the cluster's HYPOINVERSE/HypoSVI `.sum` files (header-only = 0).
    Used to bail clearly when nothing was located rather than crash downstream."""
    import glob
    pat = os.path.join(EQCYCLE_DIR, "pipeline", "runs", cluster, "1.HypoInv", "*", "*.sum")
    n = 0
    for p in glob.glob(pat):
        try:
            n = max(n, sum(1 for _ in open(p)) - 1)   # minus the header line
        except OSError:
            pass
    return max(0, n)


def _load_cluster_cfg(cluster: str):
    """Re-load the just-written cluster config so we get the ClusterConfig (with
    stp_sac_root / radius_km / etc.), not the bare ClusterSpec."""
    import importlib
    if EQCYCLE_DIR not in sys.path:
        sys.path.insert(0, EQCYCLE_DIR)
    cluster_mod = importlib.import_module(f"pipeline.clusters.{cluster}")
    return cluster_mod.CONFIG


def _download_stp_for_cluster(cluster: str, *, networks: tuple[str, ...],
                              catalog_csv_override: str | None = None) -> None:
    """Single-source STP fetch — used directly by `--source stp` and as the first half
    of mixed mode. `catalog_csv_override` lets the mixed orchestrator point STP at a
    subset CSV (cutoff-eligible events only) instead of the full cluster catalog."""
    cfg = _load_cluster_cfg(cluster)
    if catalog_csv_override:
        # stp_bridge reads from cfg.event_catalog_csv; override transiently via dataclasses.replace
        from dataclasses import replace as dc_replace
        cfg = dc_replace(cfg, event_catalog_csv=catalog_csv_override)
    download_events_via_stp(cfg, networks=networks)


def _download_necis(catalog_csv: str, out_root: str, *, kigam: bool) -> None:
    """NECIS (KS) for the events of `catalog_csv`, then KIGAM (KG) for the same events if asked."""
    download_events(catalog_csv=catalog_csv, out_root=out_root, data_types=("a", "v"), convert_sac=True)
    if kigam:
        print(f"\n[pocketquake] adding KG from KIGAM Quake → {out_root}/<event>/KIGAM.{{v,a}}")
        download_kigam_events(catalog_csv, out_root)


def _download_mixed_for_cluster(cluster: str, *, spec, info: dict,
                                catalog_csv: str, stp_cutoff: str | None,
                                kigam: bool = False) -> None:
    """Mixed-source orchestration: STP for the early subset, NECIS for the rest.

    Two modes:
      - `stp_cutoff` set → split catalog by UTC origin time first; STP gets the < cutoff
        events, NECIS gets the ≥ cutoff events. No wasted STP round-trips.
      - `stp_cutoff` None → try STP over the FULL catalog (STP silently returns nothing
        for late events), then determine which event_ids came back empty and fetch those
        via NECIS. Robust to drift in STP's coverage frontier without manual tuning.
    """
    src_root = info["src_root"]
    stp_sac_root = os.path.join(src_root, "stp_download", "SAC")
    necis_root = os.path.join(src_root, "kma_waveforms")
    tmp_dir = os.path.join(src_root, "event_catalog")
    stp_sub_csv = os.path.join(tmp_dir, "event_catalog_stp.csv")
    necis_sub_csv = os.path.join(tmp_dir, "event_catalog_necis.csv")

    if stp_cutoff:
        print(f"\n[pocketquake] mixed mode — strict date cutoff at {stp_cutoff} (UTC)")
        stp_df, necis_df = source_dispatch.split_by_cutoff(catalog_csv, stp_cutoff)
        print(f"  STP-eligible (UTC origin < {stp_cutoff}): {len(stp_df)} events")
        print(f"  NECIS-only   (UTC origin ≥ {stp_cutoff}): {len(necis_df)} events")
        source_dispatch.write_subset(stp_df, stp_sub_csv)
        source_dispatch.write_subset(necis_df, necis_sub_csv)
        if len(stp_df):
            print(f"\n[pocketquake] fetching {len(stp_df)} early events via STP → {stp_sac_root}")
            _download_stp_for_cluster(cluster, networks=tuple(spec.networks),
                                      catalog_csv_override=stp_sub_csv)
        if len(necis_df):
            print(f"\n[pocketquake] fetching {len(necis_df)} late events via NECIS → {necis_root}")
            _download_necis(necis_sub_csv, necis_root, kigam=kigam)
        return

    # Default mode: try STP over the full catalog, NECIS-fallback for events that came back empty.
    print(f"\n[pocketquake] mixed mode — try-STP-first, NECIS fallback (no cutoff)")
    print(f"[pocketquake] attempting STP for all {sum(1 for _ in open(catalog_csv)) - 1} events → {stp_sac_root}")
    _download_stp_for_cluster(cluster, networks=tuple(spec.networks))
    failed = source_dispatch.find_failed_events(stp_sac_root, catalog_csv)
    print(f"\n[pocketquake] STP empty for {len(failed)} events — falling back to NECIS")
    if len(failed):
        source_dispatch.write_subset(failed, necis_sub_csv)
        _download_necis(necis_sub_csv, necis_root, kigam=kigam)
    else:
        print("  (every event got SACs from STP — no NECIS fetch needed)")


# --------------------------------------------------------------- the orchestrator
def orchestrate(catalog_csv: str, cluster: str, epicenter: tuple[float, float],
                region_bounds: tuple[float, float, float, float], *,
                region: str | None = None,
                networks: Iterable[str] | None = None,
                picker: str = "phasenet_plus",
                dtct_isolv: int = 1,
                wf_backend: str = "necis",
                loc_backend: str = "hypoinverse",
                reloc_backend: str = "hypodd",
                stp_cutoff: str | None = None,
                run_focal_mechanism: bool = True,
                skip_download: bool = False,
                skip_pipeline: bool = False,
                cores: int | None = None,
                velmodel: str = "kim1983",
                kigam: bool = False,
                fetcher=None,
                spec_extra: dict | None = None,
                s_on_t: bool = False,
                orientation_csv: str | None = None,
                orientation_missing: str = "error",
                rotation_reference: tuple[float, float] | None = None) -> dict:
    """End-to-end: scaffold → waveform download → register → eq-cycle pipeline → results notebook.

    `wf_backend` picks the waveform source:
      - "necis": KMA NECIS event-segment archive (post-2020 events, the default).
      - "stp":   SNU SAC Transfer Protocol via the sgtlab account (older events that NECIS
                 no longer serves as downloadable segments).
      - "mixed": split per-event between STP and NECIS so a single catalog can span the
                 transition. Default routing is **try-STP-first with NECIS fallback** for
                 every event; pass `stp_cutoff="YYYY-MM-DD"` to instead skip STP for events
                 with UTC origin ≥ cutoff (no failed-STP round-trips for known-late events).

    `networks` is the station-network roster. **`None` resolves to a backend-appropriate default**:
      - `wf_backend="necis"` → `("KS",)`  — NECIS only bundles KS in its event-segment zips.
      - `wf_backend="stp"`   → `("KS", "KG")`  — STP serves BOTH networks for the same event,
        and dropping KG would lose ~60 stations of azimuthal coverage on every cluster, which
        matters most for focal-mechanism inversions. Pass `networks=("KS",)` to revert to the
        v1.4.2 single-network behaviour.
      - `wf_backend="mixed"` → `("KS", "KG")` — the STP-half of the catalog gains KG just like
        a pure STP cluster; the NECIS-half is KS-only natively (NECIS event ZIPs do not bundle
        KG). The eq-cycle station table comes from STP so it's the historical-inclusive roster.
      - `kigam=True` (necis / mixed) → `("KS", "KG")`: the events NECIS serves also get KG
        waveforms from KIGAM Quake (`<event>/KIGAM.{v,a}/`, origin -240 s .. +360 s), so the
        NECIS-era events gain the same KG coverage as STP-era ones. Opt-in because it changes
        the station set, and so the results, of a cluster. Recorded in
        `<src_root>/waveform_sources.json` so `--augment` fetches new events the same way.

    `wf_backend="external"` (PocketQuake-global): `fetcher(catalog_csv, waveforms_dir)` fills
    `kma_waveforms/`; `spec_extra` carries the ClusterSpec fields that supply the station tables and
    the cluster factory (station_tables_fn, station_master_files, factory, factory_imports,
    factory_args). Everything after the download is the same pipeline as the domestic backends.

    Returns paths/handles of the produced artifacts."""
    if wf_backend == "external" and fetcher is None:
        raise SystemExit("[pocketquake] wf_backend='external' needs a fetcher(catalog_csv, waveforms_dir)")
    if kigam and wf_backend == "stp":
        print("[pocketquake] --kigam ignored: STP already serves KG for every event")
        kigam = False
    if wf_backend == "external":
        networks = tuple(networks or ())                 # the fetcher's station tables decide
    elif networks is None:
        networks = ("KS",) if (wf_backend == "necis" and not kigam) else ("KS", "KG")
    elif kigam and "KG" not in networks:
        raise SystemExit("[pocketquake] --kigam fetches KG waveforms but --networks has no KG: "
                         "add KG to --networks or drop --kigam")
    elif wf_backend == "necis" and "KG" in networks and not kigam:
        print("[pocketquake] WARNING: KG is in --networks but NECIS serves no KG waveforms, so the "
              "KG stations will have no data — add --kigam to fetch KG from KIGAM Quake")
    region = region or cluster.capitalize()
    spec = ClusterSpec(
        name=cluster, region=region, catalog_csv=catalog_csv,
        epicenter=tuple(epicenter), region_bounds=tuple(region_bounds),
        networks=tuple(networks), dtct_isolv=dtct_isolv, wf_backend=wf_backend,
        loc_backend=loc_backend, reloc_backend=reloc_backend,
        s_on_t=s_on_t, orientation_csv=orientation_csv,
        orientation_missing=orientation_missing, rotation_reference=rotation_reference,
        **(spec_extra or {}),
    )

    # 1. scaffold + register (idempotent)
    info = scaffold_all(spec)
    if wf_backend == "stp":
        waveforms_dir = os.path.join(info["src_root"], "stp_download", "SAC")
    elif wf_backend == "mixed":
        # Mixed clusters live in BOTH trees; report the STP root as the "primary" handle
        # but the orchestrator fetches into both below.
        waveforms_dir = os.path.join(info["src_root"], "stp_download", "SAC")
    else:
        waveforms_dir = os.path.join(info["src_root"], "kma_waveforms")
    print(f"[pocketquake] cluster scaffolded at {info['src_root']}")
    print(f"[pocketquake] cluster module:  {info['module']}")
    print(f"[pocketquake] config.py changes:  names={info['names_changed']}  src_dirs={info['src_dirs_changed']}")
    record_sources(info["src_root"], kigam=kigam, networks=spec.networks,
                   backend=(getattr(fetcher, "backend_name", None) or "external") if wf_backend == "external" else None)
    print(f"[pocketquake] wf_backend:     {wf_backend}"
          + (f"  (stp_cutoff={stp_cutoff})" if wf_backend == "mixed" and stp_cutoff else "")
          + ("  + KG from KIGAM Quake" if kigam else ""))
    print(f"[pocketquake] loc_backend:    {loc_backend}    reloc_backend:  {reloc_backend}")
    if spec.s_on_t:
        print(f"[pocketquake] cross-correlation: P on Z, S on T; orientation="
              f"{spec.orientation_csv or 'nominal zero'}; missing={spec.orientation_missing}; "
              f"source={spec.rotation_reference or 'per-event SAC coordinates'}")

    # 2. waveform download
    if not skip_download:
        catalog_in_cluster = os.path.join(info["src_root"], "event_catalog", "event_catalog.csv")
        if wf_backend == "stp":
            print(f"\n[pocketquake] fetching waveforms via STP → {waveforms_dir}")
            _download_stp_for_cluster(cluster, networks=tuple(spec.networks))
        elif wf_backend == "mixed":
            _download_mixed_for_cluster(cluster, spec=spec, info=info,
                                        catalog_csv=catalog_in_cluster,
                                        stp_cutoff=stp_cutoff, kigam=kigam)
        elif wf_backend == "external":
            print(f"\n[pocketquake] downloading waveforms via {getattr(fetcher, 'backend_name', 'external fetcher')} → {waveforms_dir}")
            fetcher(catalog_in_cluster, waveforms_dir)
        else:
            print(f"\n[pocketquake] downloading waveforms via NECIS → {waveforms_dir}")
            _download_necis(catalog_in_cluster, waveforms_dir, kigam=kigam)
    else:
        print("[pocketquake] --skip-download set; assuming waveforms are already in place")

    # 3. eq-cycle pipeline through dt.cc
    if not skip_pipeline:
        # --arc-velmodel drives ph2dt + the dt.ct/dt.cc relocation (and the notebook reads the
        # same model's .sum). For the Fortran path this fully selects the velocity model; for
        # --python the HypoSVI EikoNet still follows its bundled weights.
        extra = ["--arc-velmodel", velmodel]
        if cores is not None:
            extra += ["--cores", str(cores)]
        print("\n[pocketquake] running the eq-cycle relocation chain"
              + (f"  (velmodel {velmodel}"
                 + (f", xcorr workers capped at {cores}" if cores is not None else "") + ")"))
        _run_eqcycle_stage(cluster, through="dtcc", picker=picker, extra=extra)

        # Guard: if 0 events were located (e.g. --skip-download with no waveforms on disk,
        # or every pick below threshold), the .sum is header-only and the focal-mechanism +
        # notebook stages have nothing to read. Stop with a clear, actionable message instead
        # of crashing deep inside a reader.
        if _located_count(cluster) == 0:
            print("\n[pocketquake] ✗ 0 events located — nothing to relocate or plot.\n"
                  "    Most likely: no waveforms on disk. If you passed --skip-download, the\n"
                  f"    waveforms must already be under {waveforms_dir} — drop --skip-download\n"
                  "    to fetch them, or point at the slug that already has them.\n"
                  "    (Also check picks cleared threshold: see the 'picking: N picks' line above.)")
            return dict(src_root=info["src_root"], cluster_module=info["module"],
                        waveforms_dir=waveforms_dir, notebook=None)

        # 4. focal mechanisms (separate stage; PhaseNet+ picks already exist)
        if run_focal_mechanism:
            print("\n[pocketquake] running the focal_mechanism stage")
            _run_eqcycle_stage(cluster, stage_from="focal_mechanism",
                               through="focal_mechanism", picker=picker,
                               extra=["--fm-velmodel", velmodel])

    # 5. build + execute the results notebook (only when the pipeline ran — the notebook
    # reads the sum files the pipeline produces; skipping the pipeline + executing the
    # notebook is guaranteed to FileNotFoundError on Yeongyang.sum / etc.)
    if not skip_pipeline:
        print("\n[pocketquake] precomputing the bootstrap error bars (outside the notebook)")
        _precompute_bootstraps(cluster, cores=cores)
        print("\n[pocketquake] generating + executing the results notebook")
        nb_path = build_results_nb.build(cluster, velmodel=velmodel)
        _execute_notebook(nb_path)
        # 6. compile the standard beamer PDF run summary (a failure-safe tail stage, so a
        # missing tectonic / bad figure logs "report: SKIPPED" and never fails the run).
        print("\n[pocketquake] compiling the beamer PDF run summary")
        _run_eqcycle_stage(cluster, stage_from="report", through="report",
                           picker=picker, extra=["--fm-velmodel", velmodel])
    else:
        print("\n[pocketquake] --skip-pipeline set; skipping the results notebook too "
              "(it requires sum files the pipeline produces)")
        nb_path = None

    return dict(src_root=info["src_root"], cluster_module=info["module"],
                waveforms_dir=waveforms_dir, notebook=nb_path)


# --------------------------------------------------------------- CLI
def _parse_pair(s: str, n: int, name: str) -> tuple[float, ...]:
    vals = [v.strip() for v in s.split(",") if v.strip()]
    if len(vals) != n:
        raise argparse.ArgumentTypeError(f"{name} must be {n} comma-separated floats, got {len(vals)}: {s!r}")
    return tuple(float(v) for v in vals)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="PocketQuake — catalog CSV to relocation summary, end-to-end.")
    ap.add_argument("catalog", help="Event catalog CSV (KMA columns: Year,Month,Day,Hour,Minute,Second,Latitude,Longitude,Magnitude,Depth — KST)")
    ap.add_argument("--cluster", required=True, help="Cluster slug (lowercase, no spaces), e.g. changnyeong")
    ap.add_argument("--region", default=None, help="Display name (default: cluster.capitalize())")
    ap.add_argument("--epicenter", default=None, type=lambda s: _parse_pair(s, 2, "--epicenter"),
                    help="Cluster centroid as 'lat,lon' (e.g. 35.463,128.427). "
                         "Required except with --augment (the existing cluster module has it).")
    ap.add_argument("--region-bounds", default=None,
                    type=lambda s: _parse_pair(s, 4, "--region-bounds"),
                    help="Box as 'lat0,lat1,lon0,lon1' (e.g. 35.3,35.65,128.25,128.65). "
                         "Required except with --augment.")
    ap.add_argument("--augment", action="store_true",
                    help="Incremental mode: the catalog is an AUGMENTED version of an "
                         "already-processed cluster's catalog. Downloads/picks/locates only "
                         "the new events, reuses existing picks + dt.cc pairs, and re-runs "
                         "the whole-cluster relocation (strictly additive — aborts if the "
                         "catalog is missing events that exist in the run)")
    ap.add_argument("--dry-run", action="store_true",
                    help="With --augment: print the catalog diff (new/missing events) and exit")
    ap.add_argument("--networks", default=None,
                    help="Comma-separated station networks to bundle. "
                         "Default depends on --wf-backend: NECIS → 'KS' (only network NECIS bundles); "
                         "STP → 'KS,KG' (both networks are in the STP archive, and KG roughly "
                         "doubles azimuthal coverage on the southeastern peninsula). "
                         "Pass --networks=KS to force single-network on either backend.")
    ap.add_argument("--picker", default="phasenet_plus", choices=("stead", "phasenet_plus"),
                    help="PhaseNet weights to use for picking")
    ap.add_argument("--dtct-isolv", type=int, default=1, choices=(1, 2),
                    help="HypoDD dt.ct inversion: 1=SVD (small clusters), 2=LSQR (large)")
    ap.add_argument("--loc-backend", default="hypoinverse", choices=("hypoinverse", "hyposvi"),
                    help="Absolute-location backend: hypoinverse (Fortran hyp1.40, default) | "
                         "hyposvi (Python, needs a trained EikoNet via HYPOSVI_EIKONET_P/S)")
    ap.add_argument("--reloc-backend", default="hypodd", choices=("hypodd", "relocdd_py"),
                    help="Relative-relocation backend: hypodd (Fortran ph2dt+hypoDD, default) | "
                         "relocdd_py (Python port, needs the clone via RELOCDD_PY_DIR)")
    ap.add_argument("--no-focal-mechanism", action="store_true", help="Skip the focal_mechanism stage")
    ap.add_argument("--s-on-t", action="store_true",
                    help="Cross-correlate S exclusively on transverse T (P stays on Z)")
    ap.add_argument("--orientation-csv",
                    help="Time-dependent sensor orientation CSV; implies --s-on-t")
    ap.add_argument("--orientation-missing", choices=("error", "zero", "skip"), default=None,
                    help="Missing station/epoch policy with an orientation table (default: error)")
    ap.add_argument("--rotation-reference", type=lambda s: _parse_pair(s, 2, "--rotation-reference"),
                    help="Fixed source latitude,longitude for rotation (default: each event)")
    ap.add_argument("--skip-download", action="store_true",
                    help="Skip waveform download (waveforms already exist in the cluster dir)")
    ap.add_argument("--skip-pipeline", action="store_true",
                    help="Skip the eq-cycle pipeline run (debugging the scaffolding / notebook only)")
    ap.add_argument("--wf-backend", default="necis", choices=("necis", "stp", "mixed"),
                    help="Waveform source: necis (KMA NECIS, default, post-2020 events) | "
                         "stp (SNU SAC Transfer Protocol, older events) | "
                         "mixed (per-event dispatch; default try-STP-first with NECIS fallback, "
                         "or strict date split via --stp-cutoff)")
    ap.add_argument("--kigam", action="store_true",
                    help="Also fetch KG-network waveforms from KIGAM Quake (FDSN) for the events "
                         "NECIS serves (--wf-backend necis or mixed), so they get KG stations like "
                         "STP-era events do; implies --networks KS,KG. Needs the KIGAM open-API key "
                         "(KIGAM_TOKEN or ~/.config/kigam/openapi_token) and, from an IP not "
                         "registered with KIGAM, KIGAM_SSH_TUNNEL=user@host or KIGAM_PROXY")
    ap.add_argument("--stp-cutoff", default=None,
                    help="Only meaningful with --wf-backend=mixed. ISO date (e.g. 2024-10-01); "
                         "events with UTC origin ≥ this date skip STP and go straight to NECIS. "
                         "Omit to use try-STP-first with NECIS fallback for every event.")
    ap.add_argument("--cores", type=int, default=None,
                    help="Worker cap for the eq-cycle xcorr stage and the location bootstrap. "
                         "Forwarded as `--cores N` to `pipeline.cli.run_pipeline`, which uses a "
                         "ProcessPoolExecutor capped at "
                         "min(N, |sched_getaffinity|). Default (None) → uses each cluster's "
                         "`cfg.num_cores` (typically 10). Set lower on memory-constrained boxes "
                         "(observed: ~24 GB / worker on Yeoncheon's dt.cc xcorr).")
    ap.add_argument("--velmodel", default="kim1983",
                    help="Velocity model for the relocation (ph2dt + dt.ct/dt.cc via "
                         "--arc-velmodel), focal mechanisms, and the results notebook. The "
                         "location stage still computes all cfg.velocity_models. Default kim1983.")
    args = ap.parse_args(argv)

    if (not args.s_on_t and not args.orientation_csv
            and (args.orientation_missing is not None or args.rotation_reference is not None)):
        ap.error("orientation settings require --s-on-t or --orientation-csv")
    if args.augment:
        # Incremental mode: reuse the existing cluster's config/scaffold; only the new
        # events are downloaded/picked, then the whole cluster is re-relocated.
        bad = [f for f, v in (("--skip-pipeline", args.skip_pipeline),
                              ("--epicenter", args.epicenter),
                              ("--region-bounds", args.region_bounds),
                              ("--kigam", args.kigam),
                              ("--s-on-t", args.s_on_t),
                              ("--orientation-csv", args.orientation_csv),
                              ("--orientation-missing", args.orientation_missing),
                              ("--rotation-reference", args.rotation_reference)) if v]
        if bad:
            ap.error(f"--augment reuses the existing cluster config (and its recorded waveform "
                     f"sources); drop {', '.join(bad)}")
        from pocketquake import augment
        augment.augment_cluster(
            catalog_csv=args.catalog,
            cluster=args.cluster,
            picker=args.picker,
            velmodel=args.velmodel,
            cores=args.cores,
            run_focal_mechanism=not args.no_focal_mechanism,
            skip_download=args.skip_download,
            dry_run=args.dry_run,
        )
        return
    if args.epicenter is None or args.region_bounds is None:
        ap.error("--epicenter and --region-bounds are required (except with --augment)")

    orchestrate(
        catalog_csv=args.catalog,
        cluster=args.cluster,
        epicenter=args.epicenter,
        region_bounds=args.region_bounds,
        region=args.region,
        networks=(tuple(s.strip() for s in args.networks.split(",") if s.strip())
                  if args.networks else None),
        picker=args.picker,
        dtct_isolv=args.dtct_isolv,
        wf_backend=args.wf_backend,
        loc_backend=args.loc_backend,
        reloc_backend=args.reloc_backend,
        stp_cutoff=args.stp_cutoff,
        run_focal_mechanism=not args.no_focal_mechanism,
        skip_download=args.skip_download,
        skip_pipeline=args.skip_pipeline,
        cores=args.cores,
        velmodel=args.velmodel,
        kigam=args.kigam,
        s_on_t=args.s_on_t,
        orientation_csv=args.orientation_csv,
        orientation_missing=args.orientation_missing or "error",
        rotation_reference=args.rotation_reference,
    )


if __name__ == "__main__":
    main()
