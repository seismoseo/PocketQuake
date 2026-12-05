#!/bin/bash
# The Chungju sequence of February 2025 (North Chungcheong): the ML 3.1 of 7 February 2025 02:35 KST and three
# smaller events within 32 hours, at 37.14 N, 127.76 E (KMA). The four KMA events, frozen in
# examples/chungju2025/kma_events.csv (NECIS IDs; provenance in kma_events.request.json).
# KMA NECIS event waveforms of the KS network; velocity model Kim (1983); the ML 3.1 is treated as the mainshock
# (its pairs are cross-correlated on the onset only).
#
#   ./examples/chungju2025.sh                    dry run: the catalog, the settings and the command, nothing run
#   ./examples/chungju2025.sh apply              download the waveforms from NECIS and run the whole chain
#   SKIP_DOWNLOAD=1 ./examples/chungju2025.sh apply
#                                                the same with the waveforms already in
#                                                external/korea-cluster-relocation/Chungju2025_cluster/kma_waveforms/
#                                                (the reference run did this, with the waveforms downloaded from NECIS)
#
# Then: python examples/chungju2025/check.py and figure.py (examples/chungju2025/README.md).
# Needs NECIS_USER / NECIS_PASS in .env for the download. The run takes about 20 minutes on a GPU.
set -euo pipefail

SLUG=chungju2025                  # cluster name; must not exist yet in this checkout
DATA=examples/chungju2025
CATALOG=$DATA/chungju2025_catalog.csv    # KST origin times, as KMA lists them
SOURCE=necis                      # KMA NECIS event waveforms (KS network)
VELMODEL=kim1983                  # Kim (1983): 3 layers, P and S models (HypoDD: Vp/Vs 1.73)
EPI=37.140,127.760                # the catalog centroid; stations within 100 km of it
BOUNDS=36.940,37.340,127.560,127.960       # the catalog's extent + 0.2 deg (maps and search box)
MAINSHOCK=20250206173534          # UTC event id of the ML 3.1: pairs with it use the onset window (0.05 s, 1-40 Hz)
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
