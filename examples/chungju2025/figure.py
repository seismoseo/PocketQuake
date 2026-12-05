"""The figures of the chungju2025 example (docs/examples/chungju2025.md), from your run.

    python examples/chungju2025/figure.py [--out DIR]       default DIR: docs/images

Writes chungju2025_overview.png and chungju2025_planes.png. Run it after ./examples/chungju2025.sh apply.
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

NAME = "chungju2025"
MAINSHOCK = "20250206173534"
MAIN, AFTER, KMA_C, HYP_C = "#D55E00", "#0072B2", "0.45", "0.6"


def _size(m):
    return 10 + 28 * (np.asarray(m, float) - 1.0) ** 1.5


def overview(out):
    T.style()
    k, h, cc, sta = T.kma(NAME), T.hypoinverse(NAME), T.relocation(NAME, "dtcc"), T.stations(NAME)
    b = T.pd.read_csv(HERE / "bulletin_mechanisms.csv").set_index("source")
    lat0, lon0 = cc.loc[MAINSHOCK, "latitude"], cc.loc[MAINSHOCK, "longitude"]
    kx = 111.195 * np.cos(np.radians(lat0))

    def en(lat, lon):
        return (np.asarray(lon) - lon0) * kx, (np.asarray(lat) - lat0) * 111.195
    W, H = 8.0, 3.2                                   # inches; panels placed in inches so their tops align
    fig = plt.figure(figsize=(W, H))

    def at(x, y, w, h):
        return fig.add_axes([x / W, y / H, w / W, h / H])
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
    bx.scatter(xk[:1], yk[:1], s=60, facecolor="none", edgecolor=KMA_C, lw=1.0, zorder=2, label="KMA")
    xg, yg = en(b.loc["KIGAM", "latitude"], b.loc["KIGAM", "longitude"])
    bx.scatter([xg], [yg], s=40, marker="D", facecolor="none", edgecolor=KMA_C, lw=0.9, zorder=2, label="KIGAM (ML 3.1)")
    xh, yh = en(h.latitude, h.longitude)
    bx.scatter(xh, yh, s=_size(k.loc[h.index, "magnitude"]), color=HYP_C, edgecolor="none", zorder=3,
               label="HYPOINVERSE")
    xc, yc = en(cc.latitude, cc.longitude)
    mag = k.loc[cc.index, "magnitude"]
    bx.scatter(xc, yc, s=_size(mag), color=[MAIN if e == MAINSHOCK else AFTER for e in cc.index], edgecolor="k",
               lw=0.4, zorder=4, label="HypoDD dt.cc")
    bx.set_xlim(-1.5, 1.5)
    bx.set_ylim(-1.5, 1.5)
    bx.set_aspect(1)
    bx.set_xlabel("East (km)")
    bx.set_ylabel("North (km)")
    T.letter(bx, "b")

    cx = at(6.35, 0.55, 0.99, 2.3)
    cx.scatter(xk, k.depth_km, s=_size(k.magnitude), facecolor="none", edgecolor=KMA_C, lw=1.0, zorder=2)
    cx.scatter([xg], [b.loc["KIGAM", "depth_km"]], s=40, marker="D", facecolor="none", edgecolor=KMA_C, lw=0.9, zorder=2)
    cx.scatter(xh, h.depth_km, s=_size(k.loc[h.index, "magnitude"]), color=HYP_C, edgecolor="none", zorder=3)
    cx.scatter(xc, cc.depth_km, s=_size(mag), color=[MAIN if e == MAINSHOCK else AFTER for e in cc.index],
               edgecolor="k", lw=0.4, zorder=4)
    cx.set_xlim(-1.5, 1.5)
    cx.set_ylim(11.5, 4.5)                            # true scale
    cx.set_xlabel("East (km)")
    cx.set_ylabel("Depth (km)")
    T.letter(cx, "c")
    h_, l_ = bx.get_legend_handles_labels()
    cx.legend(h_, l_, loc="upper left", bbox_to_anchor=(1.12, 1.0), fontsize=7.5, borderaxespad=0).set_zorder(50)
    T.save(fig, Path(out) / f"{NAME}_overview.png")


def planes(out):
    T.style()
    k, m = T.kma(NAME), T.mechanisms(NAME)
    b = T.pd.read_csv(HERE / "bulletin_mechanisms.csv").set_index("source")
    pos, reps = T.local_frame(NAME, MAINSHOCK)
    ms = tuple(m.loc[MAINSHOCK, ["strike", "dip", "rake"]].astype(float))
    nne, wnw = (ms[0], ms[1]), T.auxiliary(*ms)[:2]
    mag = k.loc[pos.index, "magnitude"]
    col = [MAIN if e == MAINSHOCK else AFTER for e in pos.index]
    fig = plt.figure(figsize=(7.6, 4.9))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.5], hspace=0.3, wspace=0.42)

    ax = fig.add_subplot(gs[0, 0])
    L = 260
    for (s, d), ls in ((nne, "-"), (wnw, (0, (4, 2)))):
        u = T.unit(s)
        ax.plot([-L * u[0], L * u[0]], [-L * u[1], L * u[1]], color="k", lw=1.0, ls=ls, zorder=1)
    for e, c in zip(pos.index, col):
        ax.errorbar(pos.loc[e, "east"], pos.loc[e, "north"], xerr=T.bars(reps, e, [1, 0, 0]),
                    yerr=T.bars(reps, e, [0, 1, 0]), color=c, lw=0.8, capsize=0, zorder=2)
    ax.scatter(pos.east, pos.north, s=_size(mag), color=col, edgecolor="k", lw=0.4, zorder=3)
    off = {"20250206173534": (6, 5, "left"), "20250206175438": (-4, -11, "right"), "20250206184904": (6, -3, "left"),
           "20250208011323": (-4, 6, "right")}
    for e in pos.index:
        dx_, dy_, ha = off.get(e, (5, 4, "left"))
        ax.annotate(f"ML {mag[e]:.1f}", (pos.loc[e, "east"], pos.loc[e, "north"]), xytext=(dx_, dy_),
                    textcoords="offset points", fontsize=7, ha=ha)
    ax.set_xlim(-L, L)
    ax.set_ylim(-L, L)
    ax.set_aspect(1)
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    T.letter(ax, "a")

    for j, ((s, d), other, ls, lab) in enumerate(((wnw, nne, (0, (4, 2)), "b"), (nne, wnw, "-", "c"))):
        sx = fig.add_subplot(gs[0, 1 + j])
        toward = (s + 90) % 360                       # the plane's dip direction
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
        sx.set_ylabel("Below the ML 3.1 (m)")
        sx.set_title(f"Across the {'WNW' if j == 0 else 'NNE'} plane", fontsize=8, loc="right")
        T.letter(sx, lab)
    ax.legend(handles=[Line2D([], [], color="k", lw=1.0, label=f"NNE plane ({nne[0]:.0f}/{nne[1]:.0f})"),
                        Line2D([], [], color="k", lw=1.0, ls=(0, (4, 2)), label=f"WNW plane ({wnw[0]:.0f}/{wnw[1]:.0f})"),
                        Line2D([], [], marker="o", ls="", color=MAIN, mec="k", mew=0.4, label="ML 3.1"),
                        Line2D([], [], marker="o", ls="", color=AFTER, mec="k", mew=0.4, label="Later events")],
              loc="lower left", bbox_to_anchor=(0.0, 1.13), ncol=4, fontsize=7.5, frameon=True,
              borderaxespad=0).set_zorder(50)

    dx = fig.add_subplot(gs[1, :])
    balls = [("ML 3.1\nthis run, " + m.loc[MAINSHOCK, "quality"], ms, MAIN),
             ("ML 3.1\nKMA", tuple(b.loc["KMA", ["strike1", "dip1", "rake1"]]), KMA_C),
             ("ML 3.1\nKIGAM", tuple(b.loc["KIGAM", ["strike1", "dip1", "rake1"]]), KMA_C)]
    balls += [(f"ML {mag[e]:.1f}\nthis run, {m.loc[e, 'quality']}", tuple(m.loc[e, ["strike", "dip", "rake"]].astype(float)), AFTER)
              for e in pos.index if e != MAINSHOCK]
    for i, (lab, fm, c) in enumerate(balls):
        dx.add_collection(beach(list(fm), xy=(i * 1.5, 0), width=1.0, linewidth=0.6, facecolor=c, edgecolor="k"))
        dx.text(i * 1.5, -0.68, lab, ha="center", va="top", fontsize=7)
    dx.set_xlim(-0.8, (len(balls) - 1) * 1.5 + 0.8)
    dx.set_ylim(-1.35, 0.6)
    dx.set_aspect(1)
    dx.axis("off")
    dx.text(-0.8, 0.62, "(d)", ha="left", va="bottom", fontsize=10, fontweight="bold")
    T.save(fig, Path(out) / f"{NAME}_planes.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(T.ROOT / "docs" / "images"))
    a = ap.parse_args()
    overview(a.out)
    planes(a.out)
