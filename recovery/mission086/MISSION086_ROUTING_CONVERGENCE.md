# Mission086 P3 — physical routing M2 relief A/B/C

2026-12-25. Local only, no push, production HOLD. Controlled experiment
RAN (bounded, partial DRT); convergence NOT claimed for any variant.

## Baseline evidence (reproduced)

Mission068 1.5 mm² AFE-keepout trial: GRT congestion 3, DRT not run.
Mission069 regenerated it and ran DRT: iter0 **10,588** → iter1
**3,456** → iter2 3,183 @60% cap-killed. Iter1 Metal2 violations
3,362/3,456 = **97.3%** (Short 2,230 + Metal Spacing 1,117 + NS 9 +
SpacingRange 6). Iter0 Metal2 9,221/10,588 = 87.1%.

Root cause is **local pin-access/channel congestion, not global
capacity**: GRT Metal2 usage only 33.76% (demand 119,089 / resource
352,803), Metal4 (also vertical) 10.87% — idle. Metal2 width+spacing
= 0.28+0.28 = 0.56 µm = track pitch exactly: zero slack, so off-track
pin-access geometry shorts/spacing-violates. All SRAM pins are Metal2,
stdcell pins Metal1 with min routing layer Metal2, forcing M2 access
stubs everywhere. Spatial parse of preserved iter1 DRC report
(3,456 parsed): inter-macro channels x800–1000 µm: 696, x1400–1600:
653, north strip y≥2800: 515, within 60 µm of a macro rect: 970
(28%), inside AFE keepout: **0** — AFE flyover relief is a non-lever.

## Experiment design

Identical preserved step-40 ODB (Mission069 run, post-GRT/antenna),
placement/netlist/PDN frozen; re-GRT + DRT iter0 only, seed 42,
4 threads, 30-min cap/variant (1.5-CPU VM: ~8–10 min just to iter0
start, so iter0 did not complete — trajectory comparison at equal
completion % is the discriminator). Baseline GRT reproduction check:
congestion 3, WL 4,889,673 vs historical 4,887,229 µm (+0.05%, diode
nets), M2 demand 119,531 vs 119,089 — setup valid.

- **A**: Metal2 GRT layer adjustment 0.5 → **0.9** (push vertical to M4)
- **A75** (GRT-only): Metal2 adjustment 0.5 → **0.75**
- **B**: Metal2 **0.9** + Metal3 0.5 → **0.9** (push to M4/M5)
- **C** (GRT-only): signal min routing layer Metal2 → **Metal1**

## Numbers [M]

| variant | GRT cong | M2 demand | M4 demand | WL µm | GRT vias | DRT iter0 @30% | @40% |
|---|---|---|---|---|---|---|---|
| baseline (rerun GRT / hist DRT) | 3 | 119,531 | 111,025 | 4,889,673 | 370,068 | 2,192 | 2,192 |
| A (M2 adj 0.9) | 3 | 30,102 (−75%) | 200,719 | 4,989,658 (+2.0%) | 470,544 (+27%) | **964 (−56%)** | **964** |
| A75 (M2 adj 0.75, GRT only) | 3 | 67,347 (−44%) | 163,422 | 4,951,909 (+1.3%) | 410,645 (+11%) | NOT_RUN | — |
| B (M2+M3 adj 0.9) | 3 | 25,463 | 223,555 | 5,082,772 (+4.0%) | 570,965 (+54%) | 888 (−60%) | killed |
| C (Metal1 min, GRT only) | **0** | 117,876 | 113,845 | 4,872,294 (−0.4%) | 305,864 (−17%) | NOT_RUN | — |

A killed by 30-min cap at ~40–50% of iter0 (exit 124); B stopped
after its 30% checkpoint once the verdict was clear; C DRT not run.

## Verdict

- **A direction PROVEN at trajectory level**: −56% iter0 violations
  at equal completion, by moving vertical routing M2→idle M4.
  Cost: +27% vias, +2.0% WL (antenna/RC re-check owed).
- **A75 is the best-trade candidate** for the exact run: −44% M2
  demand for only +11% vias / +1.3% WL [GRT-measured; DRT unproven].
- **B REJECTED**: only −8% violations vs A at 30% (888 vs 964) for
  +54% vias / +4.0% WL and M5 congestion appearing.
- **C promising but UNPROVEN**: only variant with GRT congestion 0,
  fewer vias/WL, but Metal1 routing vs power rails/pin geometry is
  exactly what DRT must judge — do not adopt on GRT alone.
- No variant completed iter0; **routing convergence remains
  unproven** (baseline tail 3,456→3,183@60% flattening stands).
  Placement-density/channel-halo relief was not tested (needs full
  re-placement) and remains the fallback if A75/A DRT tail stalls.

## Exact next run

`exact_run.sh`: A75, A, C sequentially, DRT iter0–2 from the same
step-40 ODB, 4-h cap each, multi-hour uncontended window, then
post-route STA/DRC/LVS on the winner. Production-flow equivalent of
A75: `GRT_LAYER_ADJUSTMENTS: [0, 0.75, 0.5, 0, 0]` in
config_trial.yaml (only after DRT+STA/DRC/LVS pass; trial RTL/config
still not production).

Files: SUMMARY.md (this), results.json, run_variant.tcl, run_all.sh,
exact_run.sh, parse.py, logs/{smoke_baseline_grt,A,A75_grt,B,C_grt}.log
(guides pruned, regenerable). No push, production HOLD.
