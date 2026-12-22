# Mission004 Phase B/D physical — KLayout Heap-lost + R-PEX + readiness

Verdict: **KLayout foundry DRC BLOCKED (not a pass); R-PEX extresist BLOCKED by
environment loss, analytic R bound obtained.** No installs, no push/ZIP.
Work only in `mission004/physical/`; mission003 GDS/mag copied in read-only use.

## 1. KLayout Heap-lost diagnosis (bounded, reproduced)

Identity (`logs/identity.log`): KLayout **0.28.16** `/usr/bin/klayout`; deck
`gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc` sha256
`a2c8ad1d…caf7c1`, `rule_decks/via.rb` `b7e1ac7f…70870f` — **identical in
gf180mcuA/B/C/D** (variant switch cannot help). GDS (mission003 W60 mirror)
sha256 `736ca9d3…2172a1ab8`. Deck README claims KLayout 0.28.4+ but warns
parallel issues before 0.30.9; rule files carry 2026 copyright — deck is
newer than the installed tool.

| Run | Result |
|---|---|
| deep (default, exact mission003 command) | exit 1, `Heap lost: DeepShapeStore container no longer exists in Region::edges` at **first rule V1.1** (`via.edges.without_length(0.26)` in via.rb) |
| deep, threads=1 | exit 1, identical Heap-lost at V1.1 — not a threading race |
| **flat** (`run_mode=flat`) | **Heap-lost bypassed**: 37 rules completed V1.1–V4.4c + ANT.8, **0 items** in `work/flat.lyrdb` (via rules clean — partial evidence only), then exit 1 `NoMethodError: undefined method evaluate_nets` at antenna_metal1 ANT.16_i_ANT.2. `evaluate_nets` is defined **nowhere** in the deck tree (only called in antenna.rb) — deck/tool API mismatch, independent of layout. |

Classification: **BLOCKED_KLAYOUT_DECK_TOOL_MISMATCH** — deep-mode region
lifetime + missing antenna API on 0.28.16. Not a layout defect (Magic DRC 0,
flat via rules 0 violations). Lyrdb total 0 in deep mode is **not** a pass.

Environment loss mid-task: klayout binary present 17:48 UTC, **absent
17:49 UTC** (apt-layer reset, cf. D-05); follow-ups `flat,decks=all,-antenna`
and `tiling` could not run (`logs/kl_flat_noant.log`, `kl_tiling.log` =
command not found). No installs per task. Next after restore (owner-approved
install of a deck-supported KLayout, likely ≥0.30.x): rerun flat,-antenna for
full geometric coverage, then deep for antenna/connectivity.

## 2. R-PEX investigation

`extresist` could **not run**: workspace Magic 8.3.715 now fails
`tclmagic.so: libGLU.so.1 not found` (same env reset) and hung to the 180 s
timeout (`logs/magic_rpex.log`, `work/rpex.tcl` preserved for replay).

Sheet-R provenance (`gf180mcuD-extract.tech` sha256 `4909f7d3…0ec14`,
"milliohms per square", ref doc 180MCU_YI-141-EP059-01_10): m1/m2/m3
**90 mΩ/sq**, m5 40, ndiff 6300, pdiff 7000, poly 7300; contacts m2c/m3c
**4500 mΩ**, ndc 6300, pc 8000. So extresist has real tech data to use once
Magic runs — it is not a missing-deck problem.

Analytic lumped-R bound instead (`r_analytic.py/.json`, geometry from
mission003 `gen_mirror.py`: m3 buses 85×0.6 µm = 12.75 Ω end-to-end, per-unit
stub ≈12.6–13.1 Ω incl. two 4.5 Ω vias, bus ladder by tap position, tt,
IREF=100 µA, Vout=1.65 V):

| Model | Vgs | IOUT | Err | Rout |
|---|---|---|---|---|
| cap-only (reproduces mission003 exactly) | 0.869162 V | 101.243 µA | +1.243% | 674.79 kΩ |
| + R ladder | 0.871208 V | 101.219 µA | +1.219% | 676.64 kΩ |

Routing R shifts err by **−0.024 pp** — negligible vs the +1.24% device-λ
error; cap-only PEX conclusion stands, but this is an analytic bound, **not**
extresist qualification (no distributed/contact-array fidelity).

## 3. Layout readiness

Ready: Magic DRC 0 hier+flat, netgen LVS PASS, cap-only PEX + analytic R
(mission003, unchanged); flat-mode KLayout via rules V1–V4 clean (new,
partial). **Not ready / blocked:** foundry-deck DRC signoff (deck/tool
mismatch + env loss), antenna rules, extresist R-PEX, density/FEOL decks
never reached. Unblock = restore libGLU + deck-supported KLayout (install =
owner gate), then: (1) flat,-antenna full geometric, (2) deep antenna,
(3) `work/rpex.tcl` extresist + compare vs analytic −0.024 pp.

Files: `results.json`, `r_analytic.py/.json`, `logs/` (identity, kl_*,
magic_rpex, caponly/r_ladder), `work/` (copied GDS/mag, lyrdb, spice, rpex.tcl).
