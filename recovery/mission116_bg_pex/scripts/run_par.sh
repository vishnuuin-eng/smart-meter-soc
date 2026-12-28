#!/bin/bash
# usage: run_par.sh name...
cd "$(dirname "$0")/.."
printf '%s\n' "$@" | xargs -P 6 -I{} sh -c '~/workspace/tools/ngspice/bin/ngspice -b decks/{}.spice > logs/{}.log 2>&1; echo done {}'
python3 scripts/collect116.py
