# Mission 098 rerun

Needs: ngspice (default `~/workspace/tools/ngspice42/usr/bin/ngspice`,
override `NGSPICE`), GF180 ngspice PDK (default
`/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice`, override
`GF180_NGSPICE_PDK`). Dependency blocks are vendored in `deps/`
(blocks049/051/054). Set `M098_BASE` to the directory containing
`mission098_ldo/` (default: the recovery dir in the goal workspace).

```
cd <dir-containing-mission098_ldo>
M098_BASE=$PWD M098_TIMEOUT=240 python3 mission098_ldo/scripts/run098.py probe
M098_BASE=$PWD M098_TIMEOUT=240 python3 mission098_ldo/scripts/run098.py final
```

Phases: diag | screen | screen2 (variants in
`results/screen2_variants.json`) | mc_op (variants in
`results/mc_variants.json`) | final (candidate in
`results/choice098.json`) | probe.
Deck logs/raw are cached by deck name under `logs/`/`raw/` — delete a
deck's log to force rerun. Deep-dip brownout decks take ~40 s alone;
use M098_TIMEOUT ≥240 and expect parallel contention on 1.5 CPU.
Results JSON land in `results/results098_<phase>.json`.
