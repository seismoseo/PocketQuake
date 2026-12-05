# Gwangyang 2021: a small sequence that came back in 2026

Six events in July and August 2021, 7 km north-north-east of Gwangyang in South Jeolla, with an ML 2.2 on 28 August
2021, 07:03 KST (27 August, 22:03 UTC), and five more at the same place in January and February 2026 (ML 1.1–1.6).
KMA puts all eleven at 12–16 km depth. These eleven are the catalog. KMA lists one more event at the
same place since (27 May 2026, ML 1.6); it is not included.

What this example adds:

- **Two episodes four and a half years apart**, relocated together: where the 2026 events lie relative to the 2021
  ones.
- **Which nodal plane the events follow**, as for Chungju.

![Stations, and the eleven events in KMA's catalog, HYPOINVERSE and the relocation](../images/gwangyang2021_overview.png)

*(a) The 73 stations within 100 km; the star is the ML 2.2. (b, c) The eleven events in map view and in depth, in km
from the ML 2.2's relocated epicenter. Open circles: KMA's locations (to 0.01° and 1 km). Gray: HYPOINVERSE. Filled:
HypoDD with cross-correlation (vermilion: the ML 2.2; blue: the other 2021 events; green: 2026). Symbol size grows
with magnitude. (c) is at true scale.*

## In 3-D

<iframe src="../../interactive/gwangyang2021_3d.html" width="100%" height="680" style="border: 1px solid #ddd; border-radius: 4px;"
        title="gwangyang2021: interactive 3-D view of the relocated sequence" loading="lazy"></iframe>

*Interactive: the eleven relocated events with the two nodal planes of this run's mechanism of the ML 2.2, NNE
(23/87) and WNW (293/87). Seen from the south-south-west, across the line of events. Drag to rotate, scroll to zoom, double-click to reset. Hover over
an event for its time, magnitude and 95 % errors. Click a legend entry to hide or show it: **KMA (the network's
locations)** is hidden at first. True scale; km from KMA's epicenter of the ML 2.2.
[Open it full screen](../interactive/gwangyang2021_3d.html).*

## Settings

| | |
|---|---|
| catalog | the eleven KMA events, KST, as KMA lists them ([`kma_events.csv`](https://github.com/seismoseo/PocketQuake/blob/main/examples/gwangyang2021/kma_events.csv), with the NECIS IDs) |
| waveforms | KMA's event waveforms from NECIS, KS network: the 73 stations within 100 km of the catalog's centroid |
| picks | PhaseNet+ |
| velocity model | Kim (1983), separate P and S models for HYPOINVERSE; three layers and Vp/Vs 1.73 for HypoDD |
| cross-correlation | 0.5 s before and after each pick, 5–20 Hz, coefficient ≥ 0.7; P on the vertical, S on the horizontals |
| onset window | pairs with the ML 2.2 (`--mainshock 20210827220322`): 0.05 s before and after the pick, 1–40 Hz |
| mechanisms | SKHASH, first-motion polarities only, from PhaseNet+ picks of probability ≥ 0.5 |

## Results

- **Picks:** PhaseNet+ picked 388 P and 438 S arrivals at 71 of the 73 stations.
- **Locations:** HYPOINVERSE located all eleven events (median RMS 0.21 s); HypoDD relocated all eleven with catalog
  differential times and all eleven with cross-correlation. The bootstrap's 95 % errors with cross-correlation are
  4, 2 and 4 m (median; east, north, depth), against 20, 11 and 24 m with catalog differential times alone.
- **Against KMA's catalog:** the relocated events lie a median 0.66 km east of KMA's epicenters, 0.11 km south and
  0.78 km deeper, all at 14.76–14.80 km against KMA's 12–16 km. KMA rounds to 0.01° (about 1 km) and to 1 km in
  depth.
- **The onset window moves the ML 2.2 by 13 m**, 11 m of it downward. It keeps 47 P and 63 S differential times from
  cross-correlation (74 and 110 without the window); its 95 % errors are 12, 7 and 14 m (11, 9 and 21 m without).

## Two episodes, one line

![The eleven events, the ML 2.2's two nodal planes, the distances from it, and the mechanisms](../images/gwangyang2021_planes.png)

*In metres from the ML 2.2's relocated hypocenter (vermilion); blue: the other 2021 events; green: 2026. (a) Map
with the traces of its two nodal planes. (b, c) True-scale sections across each plane (the plane's dip direction to
the right). (d) Each event's distance from the ML 2.2, in time order. Bars: 95 % bootstrap errors (in d, of the
distance). (e) The mechanisms of quality A or B (lower hemisphere, compressional quadrants filled).*

- **All eleven events lie on one line** 148 m long, nearly horizontal, toward 107° (WNW–ESE; plunge 7°). Across it
  they spread 10 m and 3 m (rms).
- **The 2026 events came back to the 2021 patch.** Their centroid lies 41 m (95 %: 38–45 m) from that of the 2021
  events, 14 m deeper. The first two 2026 events (ML 1.4 and ML 1.4, 1 January 2026) lie 8 and 7 m from the ML 2.2
  (95 %: up to 26 and 23 m); the later three, 29–50 m from it.
- **In both episodes the later events lie farther along the line:** in 2021, the two events before the ML 2.2 lie
  within 15 m of it and the three after it 74–135 m away, east-south-east of it; in 2026, 8, 7, 29, 39 and 50 m
  in time order.
- **The ML 2.2's mechanism** is strike-slip: 23.4/87.3/−177 (quality A, 41 polarities, 12.7 % misfit). Its nodal
  planes are a steep NNE plane with right-lateral slip and a steep WNW plane (293/87) with left-lateral slip. The two
  other events with a mechanism of quality A or B, both of 2021, are 14° and 3° (Kagan) from it. The 2026 events,
  ML 1.1–1.6, have mechanisms of quality D only.
- **The events follow the WNW plane.** The 2021 events lie a median 10 m (95 %: 6–21 m) from the ML 2.2's WNW plane
  and 73 m (59–83 m) from its NNE plane. A plane fitted through all eleven (107/89) is 7° from the WNW plane. The 2026 events lie within
  50 m of the ML 2.2, so they do not tell the two planes apart (6 and 7 m). On the WNW plane, the slip of the ML 2.2
  is left-lateral.

## Run it

```bash
./examples/gwangyang2021.sh                  # dry run: the catalog, the settings and the command
./examples/gwangyang2021.sh apply            # NECIS download and the whole chain
python examples/gwangyang2021/check.py       # your numbers beside the reference values
python examples/gwangyang2021/figure.py      # the two figures
```

Needs a NECIS account (`NECIS_USER` and `NECIS_PASS` in `.env`) and about 19 GB of disk: 4.3 GB of waveforms and
14 GB in the run folder, most of it the cross-correlation cache. After the download, the reference run took
12 minutes with a GPU and 6 workers.

**Download the relocated catalog:**
[`gwangyang2021_relocated.csv`](https://raw.githubusercontent.com/seismoseo/PocketQuake/main/examples/gwangyang2021/gwangyang2021_relocated.csv):
11 events, all relocated with cross-correlation; median 95 % errors 4 m east, 2 m north and 4 m in depth.

Every input and file: [`examples/gwangyang2021/`](https://github.com/seismoseo/PocketQuake/tree/main/examples/gwangyang2021).
