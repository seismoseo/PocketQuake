# Chungju 2025

The ML 3.1 earthquake of 7 February 2025, 02:35 KST, 22 km north-west of Chungju, and the three smaller events KMA
lists at the same place within 32 hours. The description, the results, the figures and an interactive 3-D view are on
the [example's page](https://pocketquake.readthedocs.io/en/latest/examples/chungju2025/).

```bash
./examples/chungju2025.sh                  # dry run: the catalog, the settings and the command
./examples/chungju2025.sh apply            # NECIS download and the whole chain
python examples/chungju2025/check.py       # your numbers beside the reference values
python examples/chungju2025/figure.py      # the two figures, into docs/images/
```

| file | what |
|---|---|
| `kma_events.csv` (+ `.request.json`) | KMA's catalog rows of the four events with their NECIS IDs; where they come from and the SHA-256 |
| `chungju2025_catalog.csv` | the PocketQuake input made from them (KST origin times) |
| `bulletin_mechanisms.csv` | KMA's first-motion solution and KIGAM's moment tensor of the ML 3.1, from their 2025 bulletins |
| `chungju2025_relocated.csv` | the relocated catalog of the reference run |
| `reference.json` | the reference values of the run |
| `check.py`, `figure.py` | your run's numbers beside them; the figures (shared code: `../example_tools.py`) |
| `chungju2025.ipynb` | the numbers and figures in one notebook, executed on the reference run |
