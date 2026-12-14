#!/bin/bash
# Split the review batch at case boundaries and by DAC density.
set -u
cd "$(dirname "$0")/.." || exit 1
export OPENBLAS_NUM_THREADS=1
limit=${REVIEW_SECONDS:-3600}
PY=${PY:-python3}
status=0
if [ "$#" -eq 0 ]; then
    set -- static cost load alias gain blocker adc residue recovery broadcast \
           silent protection neighbours legal bias link link_pair opus
fi
for name in "$@"; do
    if [ "$name" != legal ] && [ "$name" != bias ]; then
        "$PY" -B review_proof.py "$name" || status=1
        continue
    fi
    for density in 1 2; do
        echo "START $name density $density deadline $limit s"
        timeout --signal=INT --kill-after=30 "$limit" "$PY" -B -u behavioural/calibration.py "$name" "$density"
        code=$?
        if [ "$code" -ne 0 ]; then
            status=1
            if [ "$code" -eq 124 ] || [ "$code" -eq 137 ]; then
                echo "TIMEOUT $name density $density"
            else
                echo "ERROR $name density $density exit $code"
            fi
        fi
    done
done
exit "$status"
