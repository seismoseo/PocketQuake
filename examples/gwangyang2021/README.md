# Gwangyang 2021

Six events in July and August 2021, 7 km north-north-east of Gwangyang, with the ML 2.2 of 28 August 2021, 07:03 KST,
and five more at the same place in January and February 2026. The description, the results, the figures and an
interactive 3-D view are on the [example's page](https://pocketquake.readthedocs.io/en/latest/examples/gwangyang2021/).

```bash
./examples/gwangyang2021.sh                  # dry run: the catalog, the settings and the command
./examples/gwangyang2021.sh apply            # NECIS download and the whole chain
python examples/gwangyang2021/check.py       # your numbers beside the reference values
python examples/gwangyang2021/figure.py      # the two figures, into docs/images/
```

| file | what |
|---|---|
| `kma_events.csv` (+ `.request.json`) | KMA's catalog rows of the eleven events with their NECIS IDs; where they come from and the SHA-256 |
| `gwangyang2021_catalog.csv` | the PocketQuake input made from them (KST origin times) |
| `gwangyang2021_relocated.csv` | the relocated catalog of the reference run |
| `reference.json` | the reference values of the run |
| `check.py`, `figure.py` | your run's numbers beside them; the figures (shared code: `../example_tools.py`) |
| `gwangyang2021.ipynb` | the numbers and figures in one notebook, executed on the reference run |
