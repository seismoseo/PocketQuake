"""Check the gwangyang2021 example: your run's numbers beside the reference values.

    python examples/gwangyang2021/check.py                     print them
    python examples/gwangyang2021/check.py --write-catalog     write gwangyang2021_relocated.csv from your run
    python examples/gwangyang2021/check.py --write-reference   (maintainers) store them as reference.json

Run it after ./examples/gwangyang2021.sh apply. It reads external/korea-cluster-relocation/pipeline/runs/gwangyang2021/.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import example_tools as T  # noqa: E402

NAME = "gwangyang2021"
MAINSHOCK = "20210827220322"            # the ML 2.2, UTC


def numbers():
    out = T.common_numbers(NAME, MAINSHOCK)
    cc = T.relocation(NAME, "dtcc")
    y21 = [e for e in cc.index if e.startswith("2021")]
    y26 = [e for e in cc.index if e.startswith("2026")]
    out["from_the_ml22"] = {e: T.pair_offsets(NAME, MAINSHOCK, e) for e in cc.index if e != MAINSHOCK}
    out["2026_from_2021"] = {"events": [len(y21), len(y26)], "centroid": T.group_offset(NAME, y21, y26),
                             "rms_spread_m": [T.fitted_plane(NAME, g)[2] for g in (y21, y26)]}
    m = T.mechanisms(NAME)
    ms = tuple(m.loc[MAINSHOCK, ["strike", "dip", "rake"]].astype(float))
    good = m[m.quality.isin(["A", "B"])]
    out["mechanisms"]["ml22"] = {"strike_dip_rake": list(ms), "auxiliary": list(T.auxiliary(*ms)),
                                 "quality": m.loc[MAINSHOCK, "quality"], "polarities": int(m.loc[MAINSHOCK, "num_p_pol"]),
                                 "polarity_misfit_pct": float(m.loc[MAINSHOCK, "polarity_misfit"])}
    out["mechanisms"]["a_or_b"] = {e: {"strike_dip_rake": [float(v) for v in good.loc[e, ["strike", "dip", "rake"]]],
                                       "quality": good.loc[e, "quality"], "polarities": int(good.loc[e, "num_p_pol"]),
                                       "kagan_to_the_ml22_deg": round(T.kagan(ms, tuple(good.loc[e, ["strike", "dip", "rake"]].astype(float))), 1)}
                                   for e in good.index}
    planes = [tuple(ms[:2]), tuple(T.auxiliary(*ms)[:2])]
    fit = T.fitted_plane(NAME)
    out["planes"] = {"others_from_planes_through_the_ml22_m": T.plane_test(NAME, MAINSHOCK, planes),
                     "fitted_through_all": {"strike_dip": list(fit[:2]), "rms_spread_m": fit[2],
                                            "angle_to_planes_deg": [T.plane_angle(fit[:2], q) for q in planes]}}
    out["planes"]["long_axis_azimuth_plunge_rms_m"] = list(T.long_axis(NAME))
    out["planes"]["2021_long_axis_azimuth_plunge_rms_m"] = list(T.long_axis(NAME, y21))
    out["planes"]["2026_long_axis_azimuth_plunge_rms_m"] = list(T.long_axis(NAME, y26))
    out["planes"]["2021_from_planes_through_the_ml22_m"] = T.plane_test(NAME, MAINSHOCK, planes, events=y21)
    out["planes"]["2026_from_planes_through_the_ml22_m"] = T.plane_test(NAME, MAINSHOCK, planes, events=y26)
    return out


if __name__ == "__main__":
    now = numbers()
    if "--write-reference" in sys.argv:
        T.write_json(HERE / "reference.json", now)
        print(f"wrote {HERE / 'reference.json'}")
    if "--write-catalog" in sys.argv:
        T.relocated_catalog(NAME).to_csv(HERE / f"{NAME}_relocated.csv")
        print(f"wrote {HERE / f'{NAME}_relocated.csv'}")
    ref = json.loads((HERE / "reference.json").read_text()) if (HERE / "reference.json").exists() else {}
    print(f"{NAME}: your run (a '<- reference' note marks a value that differs)")
    T.compare_to_reference(now, ref)
