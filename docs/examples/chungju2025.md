# Chungju 2025: an ML 3.1 and three later events

The ML 3.1 earthquake of 7 February 2025, 02:35 KST (6 February, 17:35 UTC), 22 km north-west of Chungju in North
Chungcheong, was felt with intensity up to V. KMA lists three smaller events at the same place within 32 hours:
ML 1.4 at 02:54, ML 1.5 at 03:49 and ML 1.6 on 8 February at 10:13 KST. These four are the catalog. KMA lists no
other event within 0.06° of them from January 2025 to 6 November 2026.

What this example adds:

- **The default run.** A four-line catalog, KMA's event waveforms from NECIS, and one command.
- **The mainshock's onset window** (`--mainshock`): what it changes for the ML 3.1.
- **Mechanisms checked against two bulletins**, KMA's first-motion solution and KIGAM's moment tensor of the ML 3.1.
- **Which nodal plane the events follow.**

![Stations, and the four events in KMA's catalog, HYPOINVERSE and the relocation](../images/chungju2025_overview.png)

*(a) The 72 stations within 100 km; the star is the ML 3.1. (b, c) The four events in map view and in depth, in km
from the ML 3.1's relocated epicenter. Open circles: KMA's locations (to 0.01° and 1 km; all four epicenters are the
same point). Open diamond: KIGAM's location of the ML 3.1. Gray: HYPOINVERSE. Filled: HypoDD with cross-correlation
(vermilion: the ML 3.1). Symbol size grows with magnitude. (c) is at true scale.*

## In 3-D

<iframe src="../../interactive/chungju2025_3d.html" width="100%" height="680" style="border: 1px solid #ddd; border-radius: 4px;"
        title="chungju2025: interactive 3-D view of the relocated sequence" loading="lazy"></iframe>

*Interactive: the four relocated events with the two nodal planes of this run's mechanism of the ML 3.1, NNE (204/88)
and WNW (114/87). Seen from the east-south-east, along the WNW plane, which is then edge-on. Drag to rotate, scroll to zoom, double-click to
reset. Hover over an event for its time, magnitude and 95 % errors. Click a legend entry to hide or show it: **KMA
(the network's locations)** is hidden at first. True scale; km from KMA's epicenter of the ML 3.1.
[Open it full screen](../interactive/chungju2025_3d.html).*

## Settings

| | |
|---|---|
| catalog | the four KMA events, KST, as KMA lists them ([`kma_events.csv`](https://github.com/seismoseo/PocketQuake/blob/main/examples/chungju2025/kma_events.csv), with the NECIS IDs) |
| waveforms | KMA's event waveforms from NECIS, KS network: the 72 stations within 100 km of the catalog's centroid |
| picks | PhaseNet+ |
| velocity model | Kim (1983), separate P and S models for HYPOINVERSE; three layers and Vp/Vs 1.73 for HypoDD |
| cross-correlation | 0.5 s before and after each pick, 5–20 Hz, coefficient ≥ 0.7; P on the vertical, S on the horizontals |
| onset window | pairs with the ML 3.1 (`--mainshock 20250206173534`): 0.05 s before and after the pick, 1–40 Hz |
| mechanisms | SKHASH, first-motion polarities only, from PhaseNet+ picks of probability ≥ 0.5 |

## Results

- **Picks:** PhaseNet+ picked 213 P and 210 S arrivals at the 72 stations.
- **Locations:** HYPOINVERSE located all four events (median RMS 0.26 s); HypoDD relocated all four with catalog
  differential times and all four with cross-correlation. The bootstrap's 95 % errors with cross-correlation are 5, 7
  and 20 m (median; east, north, depth), against 21, 24 and 50 m with catalog differential times alone.
- **Against KMA's catalog:** the relocated events lie a median 0.34 km north of KMA's epicenters and 1.2 km deeper,
  at 8.19–8.36 km against KMA's 6–9 km. KMA rounds to 0.01° (about 1 km) and to 1 km in depth. KIGAM puts the ML 3.1
  0.90 km farther south and 0.34 km deeper (8.7 km) than this run.
- **The onset window moves the ML 3.1 by 160 m** relative to the other three events, 143 m of it downward. It keeps
  31 P and 18 S differential times from cross-correlation (73 and 61 without the window), so its 95 % errors are 44,
  40 and 65 m, against 5, 4 and 20 m without the window. Both runs are in the output: the `.untreated` files in
  `2.HypoDD/02.dt.cc/` and the two notebooks, `03_results_chungju2025.ipynb` and `03_results_chungju2025_main.ipynb`.

## The fault plane

![The four events, the ML 3.1's two nodal planes, and the mechanisms](../images/chungju2025_planes.png)

*In metres from the ML 3.1's relocated hypocenter. (a) Map with the traces of its two nodal planes. (b, c) True-scale
sections across each plane (the plane's dip direction to the right), so a plane is the line through 0. Bars: 95 %
bootstrap errors along each axis. (d) The mechanisms (lower hemisphere, compressional quadrants filled): the ML 3.1
from this run, from KMA and from KIGAM, and the three later events, with SKHASH's quality.*

- **The ML 3.1's mechanism** is strike-slip: 204.5/88.2/−177 (quality B, 68 polarities, 2.5 % misfit). Its nodal
  planes are a steep NNE plane with right-lateral slip and a steep WNW plane (114/87) with left-lateral slip. It is
  12.0° (Kagan) from KMA's first-motion solution (119/81/8) and 18.8° from KIGAM's moment tensor (298/88/−16).
  The two bulletins are 13.7° apart.
- **The three later events have the same mechanism**, 6–15° from the ML 3.1's (qualities B, C and D).
- **The events follow the WNW plane.** The three later events lie 84–218 m from the ML 3.1, a median 29 m from its
  WNW plane (95 %: 4–47 m) and 78 m from its NNE plane (69–165 m). A plane fitted through all four (297/80) is 13°
  from the WNW plane. Four events are few: this describes their arrangement, and is not a measurement of the fault.
  On the WNW plane, the slip of the ML 3.1 is left-lateral.

## Run it

```bash
./examples/chungju2025.sh                  # dry run: the catalog, the settings and the command
./examples/chungju2025.sh apply            # NECIS download and the whole chain
python examples/chungju2025/check.py       # your numbers beside the reference values
python examples/chungju2025/figure.py      # the two figures
```

Needs a NECIS account (`NECIS_USER` and `NECIS_PASS` in `.env`) and about 8 GB of disk: 1.4 GB of waveforms and
6.3 GB in the run folder, most of it the cross-correlation cache. After the download, the reference run took 4 minutes
with a GPU and 6 workers.

**Download the relocated catalog:**
[`chungju2025_relocated.csv`](https://raw.githubusercontent.com/seismoseo/PocketQuake/main/examples/chungju2025/chungju2025_relocated.csv):
4 events, all relocated with cross-correlation; median 95 % errors 5 m east, 7 m north and 20 m in depth.

Every input and file: [`examples/chungju2025/`](https://github.com/seismoseo/PocketQuake/tree/main/examples/chungju2025).
