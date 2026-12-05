"""The figures of the gwangyang2021 example (docs/examples/gwangyang2021.md), from your run.

    python examples/gwangyang2021/figure.py [--out DIR]       default DIR: docs/images

Writes gwangyang2021_overview.png and gwangyang2021_planes.png. Run it after ./examples/gwangyang2021.sh apply.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import example_tools as T  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from obspy.imaging.beachball import beach  # noqa: E402

NAME = "gwangyang2021"
MAINSHOCK = "20210827220322"
MAIN, Y21, Y26, KMA_C, HYP_C = "#D55E00", "#0072B2", "#009E73", "0.45", "0.6"


def _size(m):
    return 10 + 28 * np.clip(np.asarray(m, float) - 0.8, 0, None) ** 1.5


def _color(e):
    return MAIN if e == MAINSHOCK else (Y21 if e.startswith("2021") else Y26)


def overview(out):
    T.style()
    k, h, cc, sta = T.kma(NAME), T.hypoinverse(NAME), T.relocation(NAME, "dtcc"), T.stations(NAME)
    lat0, lon0 = cc.loc[MAINSHOCK, "latitude"], cc.loc[MAINSHOCK, "longitude"]
    kx = 111.195 * np.cos(np.radians(lat0))

    def en(lat, lon):
        return (np.asarray(lon) - lon0) * kx, (np.asarray(lat) - lat0) * 111.195
    W, H = 8.0, 3.2
    fig = plt.figure(figsize=(W, H))

    def at(x, y, w, h_):
        return fig.add_axes([x / W, y / H, w / W, h_ / H])
    ax = at(0.55, 0.55, 2.3, 2.3)
    ax.scatter(sta.Longitude, sta.Latitude, marker="^", s=26, color="w", edgecolor="k", lw=0.6, zorder=3)
    ax.plot(lon0, lat0, marker="*", ms=12, color=MAIN, mec="k", mew=0.5, zorder=5)
    ax.set_aspect(1 / np.cos(np.radians(lat0)), adjustable="datalim")
    half = 1.2
    ax.set_xlim(lon0 - half / np.cos(np.radians(lat0)), lon0 + half / np.cos(np.radians(lat0)))
    ax.set_ylim(lat0 - half, lat0 + half)
    x0, y0 = ax.get_xlim()[0] + 0.08, ax.get_ylim()[0] + 0.08
    ax.plot([x0, x0 + 50 / kx], [y0, y0], color="k", lw=1.5)
    ax.text(x0 + 25 / kx, y0 + 0.03, "50 km", ha="center", va="bottom", fontsize=7)
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    ax.set_title(f"{len(sta)} stations", fontsize=8.5)
    T.letter(ax, "a")

    bx = at(3.5, 0.55, 2.3, 2.3)
    xk, yk = en(k.latitude, k.longitude)
    bx.scatter(xk, yk, s=_size(k.magnitude), facecolor="none", edgecolor=KMA_C, lw=1.0, zorder=2, label="KMA")
    xh, yh = en(h.latitude, h.longitude)
    bx.scatter(xh, yh, s=_size(k.loc[h.index, "magnitude"]), color=HYP_C, edgecolor="none", zorder=3,
               label="HYPOINVERSE")
    xc, yc = en(cc.latitude, cc.longitude)
    mag = k.loc[cc.index, "magnitude"]
    col = [_color(e) for e in cc.index]
    bx.scatter(xc, yc, s=_size(mag), color=col, edgecolor="k", lw=0.4, zorder=4)
    bx.set_xlim(-2, 2)
    bx.set_ylim(-2, 2)
    bx.set_aspect(1)
    bx.set_xlabel("East (km)")
    bx.set_ylabel("North (km)")
    T.letter(bx, "b")

    cx = at(6.35, 0.55, 0.99, 2.3)
    cx.scatter(xk, k.depth_km, s=_size(k.magnitude), facecolor="none", edgecolor=KMA_C, lw=1.0, zorder=2)
    cx.scatter(xh, h.depth_km, s=_size(k.loc[h.index, "magnitude"]), color=HYP_C, edgecolor="none", zorder=3)
    cx.scatter(xc, cc.depth_km, s=_size(mag), color=col, edgecolor="k", lw=0.4, zorder=4)
    cx.set_xlim(-2, 2)
    cx.set_ylim(19.3, 9.9)                            # true scale
    cx.set_xlabel("East (km)")
    cx.set_ylabel("Depth (km)")
    T.letter(cx, "c")
    handles = [Line2D([], [], marker="o", ls="", mfc="none", mec=KMA_C, ms=7, label="KMA"),
               Line2D([], [], marker="o", ls="", color=HYP_C, ms=7, label="HYPOINVERSE"),
               Line2D([], [], marker="o", ls="", color=MAIN, mec="k", mew=0.4, ms=7, label="HypoDD dt.cc: ML 2.2"),
               Line2D([], [], marker="o", ls="", color=Y21, mec="k", mew=0.4, ms=6, label="HypoDD dt.cc: 2021"),
               Line2D([], [], marker="o", ls="", color=Y26, mec="k", mew=0.4, ms=6, label="HypoDD dt.cc: 2026")]
    cx.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.12, 1.0), fontsize=7.5, borderaxespad=0).set_zorder(50)
    T.save(fig, Path(out) / f"{NAME}_overview.png")


def planes(out):
    T.style()
    k, m = T.kma(NAME), T.mechanisms(NAME)
    pos, reps = T.local_frame(NAME, MAINSHOCK)
    ms = tuple(m.loc[MAINSHOCK, ["strike", "dip", "rake"]].astype(float))
    nne, wnw = (ms[0], ms[1]), T.auxiliary(*ms)[:2]
    mag = k.loc[pos.index, "magnitude"]
    col = [_color(e) for e in pos.index]
    fig = plt.figure(figsize=(7.6, 5.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.62], hspace=0.42, wspace=0.42)
    L = 170

    ax = fig.add_subplot(gs[0, 0])
    for (s, d), ls in ((nne, "-"), (wnw, (0, (4, 2)))):
        u = T.unit(s)
        ax.plot([-L * u[0], L * u[0]], [-L * u[1], L * u[1]], color="k", lw=1.0, ls=ls, zorder=1)
    for e, c in zip(pos.index, col):
        ax.errorbar(pos.loc[e, "east"], pos.loc[e, "north"], xerr=T.bars(reps, e, [1, 0, 0]),
                    yerr=T.bars(reps, e, [0, 1, 0]), color=c, lw=0.8, capsize=0, zorder=2)
    ax.scatter(pos.east, pos.north, s=_size(mag), color=col, edgecolor="k", lw=0.4, zorder=3)
    ax.set_xlim(-L, L)
    ax.set_ylim(-L, L)
    ax.set_aspect(1)
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    T.letter(ax, "a")
    ax.legend(handles=[Line2D([], [], color="k", lw=1.0, label=f"NNE plane ({nne[0]:.0f}/{nne[1]:.0f})"),
                       Line2D([], [], color="k", lw=1.0, ls=(0, (4, 2)), label=f"WNW plane ({wnw[0]:.0f}/{wnw[1]:.0f})"),
                       Line2D([], [], marker="o", ls="", color=MAIN, mec="k", mew=0.4, label="ML 2.2"),
                       Line2D([], [], marker="o", ls="", color=Y21, mec="k", mew=0.4, label="2021"),
                       Line2D([], [], marker="o", ls="", color=Y26, mec="k", mew=0.4, label="2026")],
              loc="lower left", bbox_to_anchor=(0.0, 1.13), ncol=5, fontsize=7.5, frameon=True,
              borderaxespad=0).set_zorder(50)

    for j, ((s, d), ls, lab) in enumerate(((wnw, (0, (4, 2)), "b"), (nne, "-", "c"))):
        sx = fig.add_subplot(gs[0, 1 + j])
        toward = (s + 90) % 360
        u = T.unit(toward)
        x = pos[["east", "north", "down"]].to_numpy() @ u
        zz = np.array([-L, L])
        sx.plot(zz / np.tan(np.radians(d)), zz, color="k", lw=1.0, ls=ls, zorder=1)
        for i, (e, c) in enumerate(zip(pos.index, col)):
            sx.errorbar(x[i], pos.loc[e, "down"], xerr=T.bars(reps, e, u), yerr=T.bars(reps, e, [0, 0, 1]),
                        color=c, lw=0.8, capsize=0, zorder=2)
        sx.scatter(x, pos.down, s=_size(mag), color=col, edgecolor="k", lw=0.4, zorder=3)
        sx.set_xlim(-L, L)
        sx.set_ylim(L, -L)
        sx.set_aspect(1)
        sx.set_xlabel(f"Toward {toward:.0f}° (m)")
        sx.set_ylabel("Below the ML 2.2 (m)")
        sx.set_title(f"Across the {'WNW' if j == 0 else 'NNE'} plane", fontsize=8, loc="right")
        T.letter(sx, lab)

    dx = fig.add_subplot(gs[1, :2])
    order = list(pos.index)                           # chronological
    dist = np.linalg.norm(pos[["east", "north", "down"]].to_numpy(), axis=1)
    for i, e in enumerate(order):
        if e == MAINSHOCK:
            continue
        o = T.pair_offsets(NAME, MAINSHOCK, e)["distance_m"]
        dx.errorbar(i, o[0], yerr=[[o[0] - o[1]], [o[2] - o[0]]], color=_color(e), lw=0.8, capsize=0, zorder=2)
    dx.scatter(range(len(order)), dist, s=_size(mag), color=col, edgecolor="k", lw=0.4, zorder=3)
    dx.set_xticks(range(len(order)))
    dx.set_xticklabels([f"{int(k.loc[e, 'origin_kst'][5:7])}/{int(k.loc[e, 'origin_kst'][8:10])}\nML {k.loc[e, 'magnitude']:.1f}"
                        for e in order], fontsize=6.5)
    n21 = sum(e.startswith("2021") for e in order)
    dx.axvline(n21 - 0.5, color="0.5", lw=0.7, ls=(0, (2, 2)))
    for x_, yr in (((n21 - 1) / 2, "2021 (KST)"), ((n21 + len(order) - 1) / 2, "2026 (KST)")):
        dx.text(x_, 152, yr, ha="center", va="top", fontsize=7.5)
    dx.set_xlim(-0.6, len(order) - 0.4)
    dx.set_ylim(0, 165)
    dx.set_ylabel("From the ML 2.2 (m)")
    T.letter(dx, "d")

    ex = fig.add_subplot(gs[1, 2])
    good = m[m.quality.isin(["A", "B"])]
    for i, e in enumerate(good.index):
        fm = list(good.loc[e, ["strike", "dip", "rake"]].astype(float))
        ex.add_collection(beach(fm, xy=(i * 1.35, 0), width=1.0, linewidth=0.6, facecolor=_color(e), edgecolor="k"))
        ex.text(i * 1.35, -0.62, f"ML {k.loc[e, 'magnitude']:.1f}\n{k.loc[e, 'origin_kst'][:10]}\n{good.loc[e, 'quality']}",
                ha="center", va="top", fontsize=6.5)
    ex.set_xlim(-0.7, (len(good) - 1) * 1.35 + 0.7)
    ex.set_ylim(-1.6, 0.6)
    ex.set_aspect(1)
    ex.axis("off")
    ex.text(-0.7, 0.62, "(e)", ha="left", va="bottom", fontsize=10, fontweight="bold")
    T.save(fig, Path(out) / f"{NAME}_planes.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(T.ROOT / "docs" / "images"))
    a = ap.parse_args()
    overview(a.out)
    planes(a.out)
