# Mission087 physical — A75 DRT long window

2026-12-25. Local only, no push, production frozen/HOLD. A75 DRT
**iter0 COMPLETED** (first time); iter1 partial to 70% at the 55-min
cap; convergence NOT claimed.

## Setup (identical to Mission086, controlled)

Preserved Mission069 step-40 ODB (post-GRT/antenna, sha256 prefix
23733881675fb14c), placement/netlist/PDN frozen; re-GRT with Metal2
layer adjustment 0.5 → **0.75**, DRT seed 42, 4 threads,
`droute_end_iter 2`, `timeout 3300` (55 min, within the 45–60 bound).
Start 16:07:23 UTC, cap-killed exit 124 at 17:02:23 UTC during iter1.
Load varied 0.2–10.9 (parallel missions contending on 1.5-CPU VM), so
wall times are contended, not clean benchmarks.

GRT reproduced Mission086 A75 **exactly**: congestion 3, M2 demand
67,347 (−44% vs baseline 119,531), M4 demand 163,422, WL 4,951,909 µm
(+1.3%), vias 410,645 (+11%). Setup valid.

## Numbers [M]

DRT iter0 trajectory, violations at equal completion %:

| % | baseline (hist) | A (0.9) | B | **A75 (0.75)** | A75 vs baseline |
|---|---|---|---|---|---|
| 30 | 2,192 | 964 | 888 | **1,166** | −46.8% |
| 40 | 2,192 | 964 | — | **1,166** | −46.8% |
| 50 | 2,192 | — | — | **1,166** | −46.8% |
| 60 | 4,393 | — | — | **2,500** | −43.1% |
| 80 | 6,270 | — | — | **3,563** | −43.2% |
| 100 | 8,351 | — | — | **4,833** | −42.1% |
| **iter0 final** | **10,588** | NOT_RUN to completion | — | **6,694** | **−36.8%** |

Iter0 elapsed 35:30 (cpu 22:58), peak mem 1,922 MB. Iter0 final
violations by layer: Metal2 5,143/6,694 = 76.8% (baseline 9,221 =
87.1%; M2 absolute −44.2%, matching the −44% GRT M2 demand cut),
Metal3 1,128, Metal4 277, rest vias/M1/M5. Largest classes: M2 Metal
Spacing 2,337, M2 Short 1,870, Recheck M2 926 / M3 713. DRT wire
length 3,858,666 µm (M2 686,883 / M3 1,186,929 / M4 1,327,955 /
M5 656,898), DRT vias 325,207.

Iter1 (partial, cap-killed after 70% checkpoint @11:00 iter elapsed):
6,694 → 5,594 @30% → 4,244 @60–70% (−36.6% within iter1 so far).
Iter1 final, iter2: **NOT_RUN**. 4,244 @70% is still above the
baseline iter1 *final* 3,456 — no iter1 superiority claim is possible
until A75 iter1 completes; the drop pattern (steps at 30/60%) suggests
further drops at 80–100%, but that is unmeasured.

## Verdict

- **A75 DRT relief is now measured, not just GRT-inferred**: iter0
  final −36.8% vs baseline, trajectory −42…−47% at every equal
  completion point ≥30%. The best-trade candidate survives DRT.
- **A vs A75 trade, quantified at trajectory level**: A has −17.3%
  fewer violations than A75 at 30/40% (964 vs 1,166) for +14.6% more
  GRT vias (470,544 vs 410,645) and +0.76% WL. A's iter0 final is
  still unmeasured, so final ordering A<A75 is likely but unproven.
- **Convergence remains unproven**: 6,694 iter0 violations is far from
  clean, iter1/2 tail slope for A75 is unknown, and the baseline tail
  flattened (3,456 → 3,183 @60% iter2). A75 starts ~37% lower; whether
  its tail reaches zero is exactly what iter1–2 completion must show.
  Placement/channel-halo relief remains the fallback.
- Production config unchanged (`GRT_LAYER_ADJUSTMENTS` not applied);
  that stays gated on DRT iter2 + post-route STA/DRC/LVS.

## Exact next run

At observed contended pace, A75 iter1 completion is ~5–8 min past the
cap and iter2 a further ~10–15 min [estimate], so a ~75–90 min
uncontended window should finish A75 iter0–2 from the same ODB
(`exact_run.sh` in mission086_routing, A75 first). Then A iter0–2 for
the final A/A75 ordering, C (Metal1) DRT, and STA/DRC/LVS on the
winner. Do not run variants in parallel (1.5 CPU).

Files: SUMMARY.md (this), results.json, run_variant.tcl (Mission086
copy, end_iter 2), parse.py, logs/A75.log, logs/A75_run.meta
(after_grt.guide pruned, regenerable). No push, production HOLD.
