"""Check the chungju2025 example: your run's numbers beside the reference values.

    python examples/chungju2025/check.py                     print them
    python examples/chungju2025/check.py --write-catalog     write chungju2025_relocated.csv from your run
    python examples/chungju2025/check.py --write-reference   (maintainers) store them as reference.json

Run it after ./examples/chungju2025.sh apply. It reads external/korea-cluster-relocation/pipeline/runs/chungju2025/.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import example_tools as T  # noqa: E402

NAME = "chungju2025"
MAINSHOCK = "20250206173534"            # the ML 3.1, UTC


def numbers():
    out = T.common_numbers(NAME, MAINSHOCK)
    cc = T.relocation(NAME, "dtcc")
    out["aftershocks_from_the_ml31"] = {e: T.pair_offsets(NAME, MAINSHOCK, e) for e in cc.index if e != MAINSHOCK}
    m = T.mechanisms(NAME)
    b = T.pd.read_csv(HERE / "bulletin_mechanisms.csv").set_index("source")
    ms = tuple(m.loc[MAINSHOCK, ["strike", "dip", "rake"]].astype(float))
    out["mechanisms"]["ml31"] = {
        "strike_dip_rake": list(ms), "auxiliary": list(T.auxiliary(*ms)), "quality": m.loc[MAINSHOCK, "quality"],
        "polarities": int(m.loc[MAINSHOCK, "num_p_pol"]), "polarity_misfit_pct": float(m.loc[MAINSHOCK, "polarity_misfit"]),
        "kagan_to_kma_deg": round(T.kagan(ms, tuple(b.loc["KMA", ["strike1", "dip1", "rake1"]])), 1),
        "kagan_to_kigam_deg": round(T.kagan(ms, tuple(b.loc["KIGAM", ["strike1", "dip1", "rake1"]])), 1),
        "kma_to_kigam_deg": round(T.kagan(tuple(b.loc["KMA", ["strike1", "dip1", "rake1"]]),
                                          tuple(b.loc["KIGAM", ["strike1", "dip1", "rake1"]])), 1)}
    out["mechanisms"]["kagan_to_the_ml31_deg"] = {
        e: round(T.kagan(ms, tuple(m.loc[e, ["strike", "dip", "rake"]].astype(float))), 1) for e in m.index if e != MAINSHOCK}
    # which of the ML 3.1's nodal planes the other three events follow
    planes = [tuple(ms[:2]), tuple(out["mechanisms"]["ml31"]["auxiliary"][:2])]
    fit = T.fitted_plane(NAME)
    out["planes"] = {"others_from_planes_through_the_ml31_m": T.plane_test(NAME, MAINSHOCK, planes),
                     "fitted_through_all_four": {"strike_dip": list(fit[:2]), "rms_spread_m": fit[2],
                                                 "angle_to_planes_deg": [T.plane_angle(fit[:2], q) for q in planes]}}
    out["planes"]["long_axis_azimuth_plunge_rms_m"] = list(T.long_axis(NAME))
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
