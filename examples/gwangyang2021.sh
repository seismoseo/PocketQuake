#!/bin/bash
# The Gwangyang sequence (South Jeolla), 8 km north-north-east of Gwangyang: six events in July-August 2021 with the
# ML 2.2 of 28 August 2021 07:03 KST, and five more at the same place in January-February 2026 (ML 1.1-1.6, KMA).
# The eleven KMA events, frozen in examples/gwangyang2021/kma_events.csv (NECIS IDs; provenance in
# kma_events.request.json).
# KMA NECIS event waveforms of the KS network; velocity model Kim (1983); the ML 2.2 is treated as the mainshock
# (its pairs are cross-correlated on the onset only).
#
#   ./examples/gwangyang2021.sh                  dry run: the catalog, the settings and the command, nothing run
#   ./examples/gwangyang2021.sh apply            download the waveforms from NECIS and run the whole chain
#   SKIP_DOWNLOAD=1 ./examples/gwangyang2021.sh apply
#                                                the same with the waveforms already in
#                                                external/korea-cluster-relocation/Gwangyang2021_cluster/kma_waveforms/
#                                                (the reference run did this, with the waveforms downloaded from NECIS)
#
# Then: python examples/gwangyang2021/check.py and figure.py (examples/gwangyang2021/README.md).
# Needs NECIS_USER / NECIS_PASS in .env for the download. The run takes about 30 minutes on a GPU.
set -euo pipefail

SLUG=gwangyang2021                # cluster name; must not exist yet in this checkout
DATA=examples/gwangyang2021
CATALOG=$DATA/gwangyang2021_catalog.csv  # KST origin times, as KMA lists them
SOURCE=necis                      # KMA NECIS event waveforms (KS network)
VELMODEL=kim1983                  # Kim (1983): 3 layers, P and S models (HypoDD: Vp/Vs 1.73)
EPI=35.001,127.722                # the catalog centroid; stations within 100 km of it
BOUNDS=34.790,35.210,127.510,127.930       # the catalog's extent + 0.2 deg (maps and search box)
MAINSHOCK=20210827220322          # UTC event id of the ML 2.2: pairs with it use the onset window (0.05 s, 1-40 Hz)
CORES=${CORES:-6}                 # cross-correlation and bootstrap workers

cd "$(dirname "$0")/.."
ARGS=("$CATALOG" "$SLUG" --source "$SOURCE" --velmodel "$VELMODEL" --epi "$EPI" --bounds "$BOUNDS"
      --mainshock "$MAINSHOCK" --cores "$CORES" --fg)
[ "${SKIP_DOWNLOAD:-0}" = "1" ] && ARGS+=(--skip-download)

if [ "${1:-}" = "apply" ]; then
    ./pocketquake.sh "${ARGS[@]}"
else
    cat "$CATALOG"
    echo
    echo "would run: ./pocketquake.sh ${ARGS[*]}"
    echo "dry run done: rerun with 'apply'"
fi
