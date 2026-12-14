#!/bin/bash
# Unmodified production run, no synthetic clock attestation.
set -eu
cd "$(dirname "$0")/.."
export SDR_DESIGN="$PWD/behavioural/seeded"
export SDR_RESULTS="$PWD/behavioural/results.json"
export SDR_JOURNAL="$PWD/behavioural/journal"
export SDR_WORKERS="${SDR_WORKERS:-2}"
unset SDR_CLOCK_REVIEW
exec ${PY:-python3} -B -u run.py "$@"
