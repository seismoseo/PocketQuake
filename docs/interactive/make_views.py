"""Interactive 3-D views of the examples' relocated sequences, for the documentation site.

    python docs/interactive/make_views.py          # writes docs/interactive/<example>_3d.html

Reads only files committed with the examples: the relocated catalog (<example>_relocated.csv) and the reference values
(reference.json, for the mainshock's nodal planes). Each view shows, at true scale, in km east and north of KMA's
epicenter of the mainshock and in depth:
  - the events relocated with cross-correlation (HypoDD dt.cc), by group, sized by magnitude, with their bootstrap
    95 % errors on hover; the mainshock as a diamond;
  - the same events where KMA puts them (hidden at first; click the legend to show them);
  - the two nodal planes of this run's SKHASH mechanism of the mainshock, through its relocated hypocenter, as
    translucent rectangles.
The pages embed the HTML in an iframe; plotly.js comes from its CDN.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1] / "examples"
KM_PER_DEG = 111.195

EXAMPLES = {
    "chungju2025": dict(
        title="Chungju 2025: the ML 3.1 and three later events",
        mainshock="20250206173534", main_label="ML 3.1, 7 February 2025 (KST)", key="ml31",
        groups=[("Later events, 7-8 February 2025", lambda e: True, "#0072B2")],
        camera=dict(x=1.78, y=-0.79, z=0.45)),       # from the ESE, along the WNW plane (edge-on)
    "gwangyang2021": dict(
        title="Gwangyang: six events in 2021 and five in 2026",
        mainshock="20210827220322", main_label="ML 2.2, 28 August 2021 (KST)", key="ml22",
        groups=[("2021, July-August", lambda e: e.startswith("2021"), "#0072B2"),
                ("2026, January-February", lambda e: e.startswith("2026"), "#009E73")],
        camera=dict(x=-0.76, y=-1.79, z=0.45)),      # from the SSW, across the WNW-ESE line of events
}
PLANE_COLORS = ["#E69F00", "#CC79A7"]
MAIN = "#D55E00"


def enu(lat, lon, lat0, lon0):
    return ((np.asarray(lon, float) - lon0) * KM_PER_DEG * np.cos(np.radians(lat0)),
            (np.asarray(lat, float) - lat0) * KM_PER_DEG)


def plane_mesh(strike, dip, p0, half_len, half_width, name, color):
    """A rectangle of the plane (strike, dip; right-hand rule) through p0 = (east, north, depth)."""
    s, d = np.radians(strike), np.radians(dip)
    u = np.array([np.sin(s), np.cos(s), 0.0])                                 # along strike
    v = np.array([np.cos(s) * np.cos(d), -np.sin(s) * np.cos(d), np.sin(d)])  # down dip (depth positive)
    c = [np.asarray(p0) + a * half_len * u + b * half_width * v for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    x, y, z = zip(*c)
    return go.Mesh3d(x=x, y=y, z=z, i=[0, 0], j=[1, 2], k=[2, 3], color=color, opacity=0.25, name=name,
                     showlegend=True, hoverinfo="name", flatshading=True)


def view(name, cfg):
    df = pd.read_csv(EX / name / f"{name}_relocated.csv", dtype={"event": str, "necis_id": str})
    ref = json.loads((EX / name / "reference.json").read_text())["mechanisms"][cfg["key"]]
    ms = df[df.event == cfg["mainshock"]].iloc[0]
    lat0, lon0 = float(ms.kma_latitude), float(ms.kma_longitude)           # frame: KMA's epicenter of the mainshock
    rel = df[df.dtcc_latitude.notna()].copy()
    rel["x"], rel["y"] = enu(rel.dtcc_latitude, rel.dtcc_longitude, lat0, lon0)
    rel["z"] = rel.dtcc_depth_km
    kma = df.copy()
    kma["x"], kma["y"] = enu(kma.kma_latitude, kma.kma_longitude, lat0, lon0)
    kma["z"] = kma.kma_depth_km
    size = lambda m: np.clip(4 + 4.0 * (np.asarray(m, float) - 1.0), 4, 16)

    def hover(d, err):
        return [f"{r.event} (NECIS {r.necis_id})<br>{str(r.time)[:19].replace('T', ' ')} UTC<br>ML {r.magnitude:g}"
                f"<br>depth {r.z:.3f} km" + (f"<br>95 % errors E/N/Z: {r.dtcc_err95_east_m:.0f} / {r.dtcc_err95_north_m:.0f} / "
                                            f"{r.dtcc_err95_depth_m:.0f} m" if err else "")
                for r in d.itertuples()]
    fig = go.Figure()
    fig.add_trace(go.Scatter3d(x=kma.x, y=kma.y, z=kma.z, mode="markers", name="KMA (the network's locations)",
                               visible="legendonly", marker=dict(size=size(kma.magnitude) * 0.8,
                                                                 color="rgba(120,120,120,0.55)", line=dict(width=0)),
                               text=hover(kma, False), hovertemplate="%{text}<extra>KMA</extra>"))
    others = rel[rel.event != cfg["mainshock"]]
    for label, pick, color in cfg["groups"]:
        g = others[[pick(e) for e in others.event]]
        fig.add_trace(go.Scatter3d(x=g.x, y=g.y, z=g.z, mode="markers", name=f"{label} ({len(g)})",
                                   marker=dict(size=size(g.magnitude), color=color, line=dict(width=0.5, color="black")),
                                   text=hover(g, True), hovertemplate="%{text}<extra>relocated</extra>"))
    msr = rel[rel.event == cfg["mainshock"]].iloc[0]
    fig.add_trace(go.Scatter3d(x=[msr.x], y=[msr.y], z=[msr.z], mode="markers", name=cfg["main_label"],
                               marker=dict(size=10, color=MAIN, symbol="diamond", line=dict(width=1, color="black")),
                               text=hover(rel[rel.event == cfg["mainshock"]], True),
                               hovertemplate="%{text}<extra>mainshock</extra>"))
    d = np.sqrt((others.x - msr.x) ** 2 + (others.y - msr.y) ** 2 + (others.z - msr.z) ** 2)
    half = float(max(0.25, 1.3 * d.max()))
    (s1, d1, _), (s2, d2, _) = ref["strike_dip_rake"], ref["auxiliary"]
    for (st, dp), col in zip(((s1, d1), (s2, d2)), PLANE_COLORS):
        fig.add_trace(plane_mesh(st, dp, (msr.x, msr.y, msr.z), half, half,
                                 f"ML {ms.magnitude:g} nodal plane {st:.0f}/{dp:.0f} (SKHASH)", col))
    fig.update_layout(
        title=dict(text=cfg["title"], x=0.01, y=0.98, font=dict(size=14)),
        scene=dict(aspectmode="data", domain=dict(x=[0.02, 0.98], y=[0.1, 1.0]),
                   camera=dict(eye=cfg["camera"], center=dict(x=0, y=0, z=0)),
                   xaxis=dict(title="East (km)"), yaxis=dict(title="North (km)"),
                   zaxis=dict(title="Depth (km)", autorange="reversed")),
        legend=dict(orientation="h", y=-0.02, x=0.0, font=dict(size=11), itemsizing="constant",
                    entrywidth=0.5, entrywidthmode="fraction"),
        margin=dict(l=0, r=0, t=36, b=0), height=660, paper_bgcolor="white",
        font=dict(family="Helvetica, Arial, sans-serif"))
    out = HERE / f"{name}_3d.html"
    fig.write_html(out, include_plotlyjs="cdn", full_html=True,
                   config=dict(displaylogo=False, responsive=True, scrollZoom=True,
                               toImageButtonOptions=dict(filename=f"{name}_3d", scale=2)))
    return out, len(others), half


if __name__ == "__main__":
    for name, cfg in EXAMPLES.items():
        out, n, half = view(name, cfg)
        print(f"wrote {out.relative_to(HERE.parents[1])}: {n} events besides the mainshock, planes "
              f"{2000 * half:.0f} m wide, {out.stat().st_size / 1e3:.0f} kB")
