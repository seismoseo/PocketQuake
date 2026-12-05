"""Shared code of the examples' check.py and figure.py: read a finished PocketQuake run, compare it with KMA's
catalog (and bulletin mechanisms where an example has them), write its relocated catalog.

Every reader takes the run's slug (= the example's name) and returns a pandas DataFrame indexed by the UTC event id
(YYYYMMDDhhmmss, the name of the event's waveform folder).
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
KCR = ROOT / "external" / "korea-cluster-relocation"
EXAMPLES = ROOT / "examples"
if str(KCR) not in sys.path:
    sys.path.insert(0, str(KCR))


def run_dir(slug):
    return KCR / "pipeline" / "runs" / slug


def _cusp_map(slug):
    """{cuspid -> UTC event id}, from the run's own mapping."""
    from pipeline import config
    from pipeline.core.evmap import dir_of_cuspid
    return {int(k): os.path.basename(str(v)) for k, v in dir_of_cuspid(config.load_cluster(slug)).items()}


def kma(name):
    """KMA's catalog rows of the example (examples/<name>/kma_events.csv)."""
    d = pd.read_csv(EXAMPLES / name / "kma_events.csv", dtype={"necis_id": str})
    d["event_id"] = d.origin_utc.str.replace(r"[-: ]", "", regex=True)
    return d.set_index("event_id")


def hypoinverse(slug, velmodel="kim1983"):
    """HYPOINVERSE locations from 1.HypoInv/<velmodel>/<Region>.sum."""
    (path,) = list((run_dir(slug) / "1.HypoInv" / velmodel).glob("*.sum"))
    cm = _cusp_map(slug)
    rows = []
    for line in path.read_text().splitlines()[1:]:
        f = line.split(",")
        if len(f) < 16 or not f[15].strip():
            continue
        day, hm = f[0].split()
        t = pd.Timestamp(day.replace("/", "-") + " " + hm) + pd.to_timedelta(float(f[1]), unit="s")
        rows.append(dict(event_id=cm[int(f[15])], time=t, latitude=float(f[2]), longitude=float(f[3]),
                         depth_km=float(f[4]), n_phases=int(f[8]), gap=float(f[9]), rms_s=float(f[11]),
                         erh_km=float(f[12]), erz_km=float(f[13])))
    return pd.DataFrame(rows).set_index("event_id")


def _reloc(path):
    cols = ["id", "lat", "lon", "depth", "x", "y", "z", "ex", "ey", "ez", "yr", "mo", "dy", "hr", "mi", "sc", "mag",
            "nccp", "nccs", "nctp", "ncts", "rcc", "rct", "cid"]
    return pd.read_csv(path, sep=r"\s+", header=None, names=cols)


def _boot(path):
    return pd.read_csv(path, comment="#").set_index("id")


def relocation(slug, branch="dtcc", treated=True):
    """HypoDD relocation of one branch, with bootstrap 95 % half-widths (m).

    branch: "dtct" (catalog differential times) or "dtcc" (with cross-correlation). In a --mainshock run the
    dt.cc files are the mainshock-treated ones and the default pass is kept beside them with the suffix
    .untreated: treated=False reads those.
    """
    d = run_dir(slug) / "2.HypoDD" / {"dtct": "01.dt.ct", "dtcc": "02.dt.cc"}[branch]
    sfx = "" if treated else ".untreated"
    r = _reloc(d / f"hypoDD.reloc{sfx}")
    b = _boot(d / f"bootstrap_errors.csv{sfx}") if (d / f"bootstrap_errors.csv{sfx}").exists() else None
    cm = _cusp_map(slug)
    out = pd.DataFrame(dict(
        event_id=[cm[int(i)] for i in r.id],
        time=[pd.Timestamp(int(y), int(m), int(dd), int(h), int(mi)) + pd.to_timedelta(s, unit="s")
              for y, m, dd, h, mi, s in zip(r.yr, r.mo, r.dy, r.hr, r.mi, r.sc)],
        latitude=r.lat, longitude=r.lon, depth_km=r.depth, x_m=r.x, y_m=r.y, z_m=r.z,
        cc_p=r.nccp, cc_s=r.nccs, ct_p=r.nctp, ct_s=r.ncts, cuspid=r.id))
    if b is not None:
        for k, c in (("err95_east_m", "ex95"), ("err95_north_m", "ey95"), ("err95_depth_m", "ez95")):
            out[k] = [b[c].get(int(i), np.nan) for i in r.id]
    return out.set_index("event_id")


def replicas(slug, branch="dtcc"):
    """The bootstrap replicas: {event_id: array (n_boot, 3)}, metres east, north, down from the cluster centroid.

    The run stores each event's replicas in replica order, so replica i of two events is the same relocation
    only when every event kept the same replicas. Raises if their numbers differ (then pairwise ranges are
    not available)."""
    sub = {"dtct": "01.dt.ct", "dtcc": "02.dt.cc"}[branch]
    a = np.load(run_dir(slug) / "2.HypoDD" / sub / "bootstrap_samples.npz")["data"]
    cm = _cusp_map(slug)
    out = {cm[int(i)]: a[a[:, 0] == i, 1:] for i in np.unique(a[:, 0])}
    n = {len(v) for v in out.values()}
    if len(n) != 1:
        raise ValueError(f"events kept different numbers of replicas ({sorted(n)}): no pairwise ranges")
    return out


def pair_offsets(slug, a, b, branch="dtcc"):
    """Event b relative to event a in the solution and the replicas: distance, horizontal distance and b's
    depth below a (m), each as [solution, 2.5th percentile, 97.5th percentile]."""
    r = relocation(slug, branch)
    dv = (r.loc[b, ["x_m", "y_m", "z_m"]] - r.loc[a, ["x_m", "y_m", "z_m"]]).to_numpy(float)
    rp = replicas(slug, branch)
    v = rp[b] - rp[a]

    def three(sol, arr):
        return [round(float(sol)), round(float(np.percentile(arr, 2.5))), round(float(np.percentile(arr, 97.5)))]
    return dict(distance_m=three(np.linalg.norm(dv), np.linalg.norm(v, axis=1)),
                horizontal_m=three(np.hypot(dv[0], dv[1]), np.hypot(v[:, 0], v[:, 1])),
                deeper_m=three(dv[2], v[:, 2]))


def group_offset(slug, g1, g2, branch="dtcc"):
    """Centroid of events g2 relative to the centroid of events g1 (m): distance, horizontal distance and depth
    below, each as [solution, 2.5th, 97.5th percentile over the bootstrap replicas]."""
    r = relocation(slug, branch)
    dv = (r.loc[g2, ["x_m", "y_m", "z_m"]].mean() - r.loc[g1, ["x_m", "y_m", "z_m"]].mean()).to_numpy(float)
    rp = replicas(slug, branch)
    v = np.mean([rp[e] for e in g2], axis=0) - np.mean([rp[e] for e in g1], axis=0)

    def three(sol, arr):
        return [round(float(sol)), round(float(np.percentile(arr, 2.5))), round(float(np.percentile(arr, 97.5)))]
    return dict(distance_m=three(np.linalg.norm(dv), np.linalg.norm(v, axis=1)),
                horizontal_m=three(np.hypot(dv[0], dv[1]), np.hypot(v[:, 0], v[:, 1])),
                deeper_m=three(dv[2], v[:, 2]))


def mechanisms(slug, velmodel="kim1983", all_solutions=False):
    """SKHASH focal mechanisms (3.FocalMech/<velmodel>/OUT/out.csv). An event with more than one solution
    (mult_solution_flag) has one row per solution, SKHASH's preferred first: by default only that one is kept,
    with n_solutions counting them all."""
    m = pd.read_csv(run_dir(slug) / "3.FocalMech" / velmodel / "OUT" / "out.csv")
    cm = _cusp_map(slug)
    m["event_id"] = [cm[int(i)] for i in m.event_id]
    m["n_solutions"] = m.groupby("event_id").event_id.transform("size")
    if not all_solutions:
        m = m.drop_duplicates("event_id", keep="first")
    return m.set_index("event_id")


def auto_picks(slug):
    """PhaseNet+ picks of the run, one per (event, station, phase): the most probable one."""
    fs = sorted((run_dir(slug) / "picks").glob("*_picks.csv"))
    p = pd.concat([pd.read_csv(f, dtype={"Event_ID": str}) for f in fs], ignore_index=True)
    p["time"] = pd.to_datetime(p.Time.str.rstrip("Z"))
    p = p.sort_values("Probability", ascending=False).drop_duplicates(["Event_ID", "Station", "Phase"])
    return p.rename(columns={"Event_ID": "event_id", "Station": "station", "Phase": "phase"})


def offsets_m(lat, lon, dep_km, lat0, lon0, dep0_km):
    """East, north, down offsets (m) of (lat, lon, dep) from (lat0, lon0, dep0)."""
    k = 111194.9
    e = (np.asarray(lon) - np.asarray(lon0)) * k * np.cos(np.radians(np.asarray(lat0)))
    n = (np.asarray(lat) - np.asarray(lat0)) * k
    d = (np.asarray(dep_km) - np.asarray(dep0_km)) * 1000.0
    return e, n, d


# ---- focal mechanisms ------------------------------------------------------------------------------------------
def _frame(strike, dip, rake):
    """T, P, B axes (columns) of a double couple, north-east-down (Aki & Richards 2002, eq. 4.88)."""
    s, d, r = np.radians([strike, dip, rake])
    n = np.array([-np.sin(d) * np.sin(s), np.sin(d) * np.cos(s), -np.cos(d)])
    u = np.array([np.cos(r) * np.cos(s) + np.sin(r) * np.cos(d) * np.sin(s),
                  np.cos(r) * np.sin(s) - np.sin(r) * np.cos(d) * np.cos(s),
                  -np.sin(r) * np.sin(d)])
    t, p = (n + u) / math.sqrt(2), (n - u) / math.sqrt(2)
    return np.column_stack([t, p, np.cross(t, p)])


def kagan(m1, m2):
    """Kagan angle (deg) between two double couples given as (strike, dip, rake)."""
    a, b = _frame(*m1), _frame(*m2)
    best = 180.0
    for s in (np.diag([1, 1, 1]), np.diag([1, -1, -1]), np.diag([-1, 1, -1]), np.diag([-1, -1, 1])):
        c = (np.trace(b @ s @ a.T) - 1) / 2
        best = min(best, math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    return best


def auxiliary(strike, dip, rake):
    """The other nodal plane (strike, dip, rake)."""
    a = _frame(strike, dip, rake)
    t, p = a[:, 0], a[:, 1]
    n2, u2 = (t - p) / math.sqrt(2), (t + p) / math.sqrt(2)      # swap normal and slip
    if n2[2] > 0:
        n2, u2 = -n2, -u2
    dip2 = math.degrees(math.acos(-n2[2]))
    strike2 = math.degrees(math.atan2(-n2[0], n2[1])) % 360
    s, d = math.radians(strike2), math.radians(dip2)
    rake2 = math.degrees(math.atan2(-u2[2] / math.sin(d), u2[0] * math.cos(s) + u2[1] * math.sin(s)))
    return round(strike2, 1), round(dip2, 1), round(rake2, 1)


def plane_distance_m(points_enu_m, origin_enu_m, strike, dip):
    """Distances (m) of points from a plane (strike, dip) through origin; points as east, north, up."""
    s, d = math.radians(strike), math.radians(dip)
    n_ned = np.array([-math.sin(d) * math.sin(s), math.sin(d) * math.cos(s), -math.cos(d)])
    n_enu = np.array([n_ned[1], n_ned[0], -n_ned[2]])
    return np.abs((np.asarray(points_enu_m) - np.asarray(origin_enu_m)) @ n_enu)


# ---- the relocated catalog in one file ---------------------------------------------------------------------------
def relocated_catalog(name, slug=None, velmodel="kim1983"):
    """One row per KMA event: KMA's location, then HYPOINVERSE, HypoDD dt.ct and dt.cc, then the mechanism."""
    slug = slug or name
    k = kma(name)
    out = pd.DataFrame(index=k.index)
    out["necis_id"] = k.necis_id
    out["time"] = pd.to_datetime(k.origin_utc).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    out["magnitude"], out["magnitude_type"] = k.magnitude, "ml"
    out["kma_latitude"], out["kma_longitude"], out["kma_depth_km"] = k.latitude, k.longitude, k.depth_km
    h = hypoinverse(slug, velmodel)
    out["hypoinverse_time"] = h.time.dt.strftime("%Y-%m-%dT%H:%M:%S.%f").str[:-4] + "Z"
    for c in ("latitude", "longitude", "depth_km", "rms_s"):
        out[f"hypoinverse_{c}"] = h[c]
    for br in ("dtct", "dtcc"):
        r = relocation(slug, br)
        out[f"{br}_time"] = r.time.dt.strftime("%Y-%m-%dT%H:%M:%S.%f").str[:-4] + "Z"
        for c in ("latitude", "longitude", "depth_km"):
            out[f"{br}_{c}"] = r[c]
        for c in ("err95_east_m", "err95_north_m", "err95_depth_m"):
            out[f"{br}_{c}"] = r[c].round(0).astype("Int64") if c in r else pd.NA
    m = mechanisms(slug, velmodel)
    for c in ("strike", "dip", "rake", "quality", "num_p_pol"):
        out[f"mechanism_{c}"] = m[c]
    out = out.rename(columns={"mechanism_num_p_pol": "mechanism_polarities"})
    out.index.name = "event"
    return out


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def compare_to_reference(now, ref, prefix=""):
    """Print every number of `now` beside the reference value."""
    for k, v in now.items():
        r = ref.get(k) if isinstance(ref, dict) else None
        if isinstance(v, dict):
            compare_to_reference(v, r or {}, prefix + k + ".")
        else:
            flag = "" if r == v else "   <- reference: " + json.dumps(r)
            print(f"  {prefix}{k}: {json.dumps(v)}{flag}")


# ---- the numbers both examples report ----------------------------------------------------------------------------
def _med3(df, cols):
    return [int(round(float(df[c].median()))) for c in cols]


def common_numbers(name, mainshock, slug=None, velmodel="kim1983"):
    """Picks, locations, the mainshock's onset window, KMA offsets and mechanism qualities of a finished run."""
    slug = slug or name
    k, p = kma(name), auto_picks(slug)
    h, ct, cc = hypoinverse(slug, velmodel), relocation(slug, "dtct"), relocation(slug, "dtcc")
    cc0 = relocation(slug, "dtcc", treated=False)
    m = mechanisms(slug, velmodel)
    err = ["err95_east_m", "err95_north_m", "err95_depth_m"]
    e, n, d = offsets_m(cc.latitude, cc.longitude, cc.depth_km, k.loc[cc.index, "latitude"],
                        k.loc[cc.index, "longitude"], k.loc[cc.index, "depth_km"])
    others = [i for i in cc.index if i != mainshock]

    def rel(r):                                     # the mainshock from the centroid of the other events (m)
        return (r.loc[mainshock, ["x_m", "y_m", "z_m"]] - r.loc[others, ["x_m", "y_m", "z_m"]].mean()).to_numpy(float)
    moved = rel(cc) - rel(cc0)
    return {
        "picks": {"P": int((p.phase == "P").sum()), "S": int((p.phase == "S").sum()),
                  "stations_with_picks": int(p.station.nunique())},
        "located": {"events": len(k), "hypoinverse": len(h), "hypoinverse_median_rms_s": round(float(h.rms_s.median()), 3),
                    "hypodd_dtct": len(ct), "hypodd_dtcc": len(cc),
                    "dtct_err95_median_m": _med3(ct, err), "dtcc_err95_median_m": _med3(cc, err)},
        "vs_kma": {"dtcc_median_offset_east_north_down_m": [int(round(float(np.median(x)))) for x in (e, n, d)],
                   "note": "KMA lists latitude and longitude to 0.01 deg (about 1 km) and depth to 1 km"},
        "mainshock": {"event": mainshock, "magnitude": float(k.loc[mainshock, "magnitude"]),
                      "dtcc_cc_p_s": [int(cc.loc[mainshock, "cc_p"]), int(cc.loc[mainshock, "cc_s"])],
                      "dtcc_err95_m": [int(round(float(cc.loc[mainshock, c]))) for c in err],
                      "without_onset_window_cc_p_s": [int(cc0.loc[mainshock, "cc_p"]), int(cc0.loc[mainshock, "cc_s"])],
                      "without_onset_window_err95_m": [int(round(float(cc0.loc[mainshock, c]))) for c in err],
                      "onset_window_moves_it_east_north_down_m": [int(round(float(x))) for x in moved],
                      "onset_window_moves_it_m": int(round(float(np.linalg.norm(moved))))},
        "mechanisms": {"events": len(m), "quality": {q: int((m.quality == q).sum()) for q in "ABCD"},
                       "events_with_more_than_one_solution": int((m.n_solutions > 1).sum()),
                       "sp_ratios_used": int(m.num_sp_ratios.sum())},
    }


def plane_test(slug, mainshock, planes, events=None, branch="dtcc"):
    """Median distance (m) of `events` (default: all others) from each plane (strike, dip) through the mainshock's
    hypocenter: [solution, 2.5th, 97.5th percentile over the bootstrap replicas]."""
    r = relocation(slug, branch)
    events = [e for e in (events or r.index) if e != mainshock]
    rp = replicas(slug, branch)

    def enu(xyz):                                       # hypoDD x east, y north, z down -> east, north, up
        xyz = np.asarray(xyz, float)
        return np.stack([xyz[..., 0], xyz[..., 1], -xyz[..., 2]], axis=-1)
    sol = enu(r.loc[events, ["x_m", "y_m", "z_m"]].to_numpy())
    o = enu(r.loc[mainshock, ["x_m", "y_m", "z_m"]].to_numpy())
    reps = np.stack([enu(rp[e]) for e in events], axis=1)              # (n_boot, n_events, 3)
    ro = enu(rp[mainshock])
    out = {}
    for strike, dip in planes:
        s = float(np.median(plane_distance_m(sol, o, strike, dip)))
        b = np.array([np.median(plane_distance_m(reps[i], ro[i], strike, dip)) for i in range(len(ro))])
        out[f"{strike:g}/{dip:g}"] = [round(s), round(float(np.percentile(b, 2.5))), round(float(np.percentile(b, 97.5)))]
    return out


def fitted_plane(slug, events=None, branch="dtcc"):
    """Strike and dip (deg) of the plane through the events' dt.cc hypocenters (smallest singular vector)."""
    r = relocation(slug, branch)
    x = r.loc[events or r.index, ["x_m", "y_m", "z_m"]].to_numpy(float)
    x = np.stack([x[:, 0], x[:, 1], -x[:, 2]], axis=1)
    _, sv, vt = np.linalg.svd(x - x.mean(axis=0))
    n = vt[2] if vt[2][2] >= 0 else -vt[2]                 # upward normal (east, north, up)
    dip = math.degrees(math.acos(min(1.0, n[2])))
    strike = (math.degrees(math.atan2(n[0], n[1])) - 90) % 360   # the normal leans toward the dip direction = strike + 90
    return round(strike), round(dip), [round(float(v), 1) for v in sv / math.sqrt(len(x))]


def plane_angle(p1, p2):
    """Angle (deg, 0-90) between two planes given as (strike, dip)."""
    def normal(strike, dip):
        s, d = math.radians(strike), math.radians(dip)
        return np.array([math.cos(s) * math.sin(d), -math.sin(s) * math.sin(d), math.cos(d)])
    c = abs(float(normal(*p1) @ normal(*p2)))
    return round(math.degrees(math.acos(min(1.0, c))), 1)


# ---- figures -----------------------------------------------------------------------------------------------------
def style():
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "Nimbus Sans", "DejaVu Sans"],
                         "font.size": 9, "axes.linewidth": 0.8, "pdf.fonttype": 42, "legend.framealpha": 1.0,
                         "legend.edgecolor": "0.6", "legend.facecolor": "white", "axes.unicode_minus": False})


def letter(ax, c):
    ax.text(0.0, 1.02, f"({c})", transform=ax.transAxes, ha="left", va="bottom", fontsize=10, fontweight="bold")


def save(fig, path):
    import matplotlib.pyplot as plt
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {path}")


def stations(slug):
    return pd.read_csv(run_dir(slug) / "station_table" / "used_stations_100km.csv")


def local_frame(slug, origin, branch="dtcc"):
    """dt.cc hypocenters in metres east, north and down from event `origin`, with each event's replicas in the
    same frame: (DataFrame east/north/down, {event_id: array (n_boot, 3)})."""
    r = relocation(slug, branch)
    xyz = r[["x_m", "y_m", "z_m"]].to_numpy(float) - r.loc[origin, ["x_m", "y_m", "z_m"]].to_numpy(float)
    pos = pd.DataFrame(xyz, index=r.index, columns=["east", "north", "down"])
    rp = replicas(slug, branch)                       # each event's scatter, centred on its solution
    reps = {e: rp[e] - np.median(rp[e], axis=0) + xyz[i] for i, e in enumerate(r.index)}
    return pos, reps


def bars(reps, e, vec):
    """95 % half-width of event e's replicas projected on unit vector vec (east, north, down)."""
    v = reps[e] @ np.asarray(vec, float)
    return (np.percentile(v, 97.5) - np.percentile(v, 2.5)) / 2


def unit(az, down=0.0):
    """Horizontal unit vector toward azimuth az (east, north, down)."""
    return np.array([math.sin(math.radians(az)), math.cos(math.radians(az)), down])


def long_axis(slug, events=None, branch="dtcc"):
    """Direction of the events' largest spread: azimuth (deg, 0-180), plunge (deg) and the rms spread along it (m)."""
    r = relocation(slug, branch)
    x = r.loc[events or r.index, ["x_m", "y_m", "z_m"]].to_numpy(float)       # east, north, down
    _, sv, vt = np.linalg.svd(x - x.mean(axis=0))
    v = vt[0] if vt[0][2] >= 0 else -vt[0]                                   # pointing down
    az = math.degrees(math.atan2(v[0], v[1])) % 180
    plunge = math.degrees(math.asin(min(1.0, abs(v[2]))))
    return round(az), round(plunge), round(float(sv[0] / math.sqrt(len(x))), 1)
