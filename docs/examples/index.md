# Examples

Two Korean earthquake sequences, each run end to end with PocketQuake from KMA's catalog and KMA's event waveforms.
Each example page has an **interactive 3-D view** of the relocated sequence that you can rotate and zoom. Each
example comes with a script that holds every setting, its frozen inputs, the reference values of its run, a check
script, figures, an executed notebook, and **its relocated catalog as one CSV that you can download without running
anything**.

| | [Chungju 2025](chungju2025.md) | [Gwangyang 2021](gwangyang2021.md) |
|---|---|---|
| role | the default run: four events, one command | two episodes four and a half years apart, relocated together |
| mainshock | ML 3.1, 7 February 2025 (KST) | ML 2.2, 28 August 2021 (KST) |
| setting | strike-slip at 8 km depth, 22 km north-west of Chungju | strike-slip at 15 km depth, 7 km north-north-east of Gwangyang |
| events | 4 | 11: six in 2021, five in 2026 |
| data | KMA's NECIS event waveforms, KS network | KMA's NECIS event waveforms, KS network |
| velocity model | Kim (1983) | Kim (1983) |
| stations | 72 | 73 |
| relocated with cross-correlation | 4 of 4 | 11 of 11 |
| median 95 % error (dt.cc; east, north, depth) | 5, 7, 20 m | 4, 2, 4 m |
| checked against | KMA's catalog; KMA's and KIGAM's mechanisms of the ML 3.1 | KMA's catalog |
| relocated catalog | [CSV](https://raw.githubusercontent.com/seismoseo/PocketQuake/main/examples/chungju2025/chungju2025_relocated.csv) | [CSV](https://raw.githubusercontent.com/seismoseo/PocketQuake/main/examples/gwangyang2021/gwangyang2021_relocated.csv) |

In both, the events line up along the steep WNW nodal plane of the mainshock's strike-slip mechanism, the plane with
left-lateral slip.

## What every example has

| file | what |
|---|---|
| `examples/<name>.sh` | the run: every setting in one place. `./examples/<name>.sh` is a dry run; `apply` runs it |
| `examples/<name>/kma_events.csv` (+ `.request.json`) | KMA's catalog rows of the sequence with their NECIS IDs, where they come from, and the SHA-256 |
| `examples/<name>/<name>_catalog.csv` | the PocketQuake input made from them: KST origin times, as KMA lists them |
| `examples/<name>/<name>_relocated.csv` | the relocated catalog of the reference run (columns below) |
| `examples/<name>/reference.json` | the reference values of the run |
| `examples/<name>/check.py` | prints your run's numbers beside the reference values |
| `examples/<name>/figure.py` | the figures on these pages |
| `examples/<name>/<name>.ipynb` | the numbers and figures in one notebook, committed as executed on the reference run |

Chungju adds `bulletin_mechanisms.csv`, KMA's and KIGAM's published mechanisms of the ML 3.1. `check.py` and
`figure.py` share `examples/example_tools.py`.

## A relocated catalog in one file

One row per KMA event, written by `check.py --write-catalog`:

| columns | what |
|---|---|
| `event`, `necis_id`, `time`, `magnitude`, `magnitude_type` | the event's UTC id (the name of its waveform folder), KMA's NECIS ID, origin time (UTC) and magnitude, as KMA lists them |
| `kma_latitude`, `kma_longitude`, `kma_depth_km` | KMA's location |
| `hypoinverse_*` | the absolute location from PocketQuake's picks: time, latitude, longitude, depth, RMS |
| `dtct_*` | the relocation from catalog differential times, with bootstrap 95 % half-widths east, north and depth (m) |
| `dtcc_*` | the relocation with cross-correlation (with the mainshock's onset window), with its half-widths |
| `mechanism_*` | SKHASH's mechanism: strike, dip, rake, quality and number of polarities |

## Reproducing an example

```bash
./examples/chungju2025.sh                  # dry run: the catalog, the settings and the command
./examples/chungju2025.sh apply            # NECIS download and the whole chain
python examples/chungju2025/check.py       # your numbers beside the reference values
```

The cluster name (`chungju2025`, `gwangyang2021`) must not exist yet in your checkout. The download needs a NECIS
account (`NECIS_USER` and `NECIS_PASS` in `.env`). The reference runs reused waveforms downloaded from NECIS
earlier (30 May 2026 for Chungju, 18 March 2026 for Gwangyang) with `SKIP_DOWNLOAD=1`; after the download they took
4 and 12 minutes.

Another PyTorch build or GPU can change a few picks, and the numbers with them: counts by a few picks, medians by
milliseconds, positions by metres. The reference runs used PocketQuake v1.19.0 with PyTorch 2.11 and CUDA 12.8 on an
NVIDIA RTX PRO 6000 Blackwell.
