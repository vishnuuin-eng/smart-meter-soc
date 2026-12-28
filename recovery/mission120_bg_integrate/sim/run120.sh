#!/bin/bash
# run all Mission120B decks (3-way parallel), logs in logs/
cd "$(dirname "$0")"
run(){ n=$(basename "$1" .spice); ngspice -b "$1" > "logs/$n.log" 2>&1; echo "done $n"; }
export -f run
ls decks/*.spice | xargs -P 3 -I{} bash -c 'run {}'
