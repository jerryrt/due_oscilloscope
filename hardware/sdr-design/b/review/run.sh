#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d ./calc.XXXXXX)
trap 'rm -f "$out/bound" "$out/clock" "$out/corners"; rmdir "$out"' EXIT
for model in bound clock corners
do
  g++ -std=c++17 -O3 "$model.cpp" -o "$out/$model"
  "$out/$model"
done
python3 dac.py
python3 protect.py
python3 cost.py
