# Mission044 — physical slice: aux/CAP drawn, DRC/LVS, RC PEX, post-layout AC (2026-12-24)

Verdict: **CONDITIONAL_PASS physical slice.** Restated keepout
**153.7×121.6 = 18,690 µm²** holds core + drawn CHOP/TRIM/BIAS-pfet/CAP
geometry: trim units **31/31**, steer **93/93**, bias pfet **44/44**, chop
complete — overflow absorbed in the aux-shelf spare strip, drawn not
estimated. Foundry DRC **7 violations, all density/dummy-COMP, zero
geometry** (v1 aux geometry was 477). Still does **not** fit as
schematic-drawn: bias resistors, Cnb=10 pF, bias nfet sinks/diff/tail,
ccomp. Post-layout AC ss105 (043 cap PEX, bulk=vss, CM=1.65 ≤ freeze
1.70): gain 107.26 dB / UGB 7.846 MHz / PM 37.3°. RC PEX **BLOCKED**
with evidence. Production HOLD, no push/ZIP (parent). Reconciled LVS
PASS proves interconnect vs revised schematic only — **not
manufacturability**.

## 1) Aux/CAP layout drawn (gen044.py → ota044_aux_geom.gds, no fill)

Inventory from I_merge_GH deck: CHOP 4 TG + 4 branch n W3 + 4 clamp n
W10; TRIM 31 unit p0.6/6 + 93 steer n0.6/0.5; BIAS 44× p0.6/6, 6×
n2.2/7.9, diff/tail, ccomp 20×20, Rset 6618.4×2 + Rbias 5600×2 ppoly;
CAP vs Cnb 10 pF. Shared-diffusion arrays pitch 1.2 µm, S/D contacts
between fingers, poly endcaps beyond COMP, tap rails in shelf gaps,
NWELL bridge + tap over BIAS. Aux nets NOT routed to core, sel[93]
pins/routing not drawn. Screenshots: ota044_aux_geom_nofill.png/.svg.

| block | drawn in keepout | fits |
|---|---|---|
| CHOPa+b (markers 680 µm²) | all TG/branch/clamp both halves | **yes** |
| TRIM (578) + strip | units 24 in-marker +7 strip =31/31; steer 48+45=93/93 | **yes, via strip** |
| BIAS pfet (510) + strip | 20 in-marker +24 strip =44/44 | **yes, via strip** |
| BIAS nfet/diff/tail/ccomp | not placed; resistor stub 52 µm of 12,218 µm | **no** |
| CAPa+b (1,248) | MIM plates 880 µm² = 0.88/1.32/1.76 pF @1.0/1.5/2.0 fF/µm² | vs 10 pF **no** |

Coverage (bbox 18,690): COMP 38.88 / POLY 21.76 / M1 11.40 / M2 6.30 /
M3 8.88 / M4 1.72 / M5 6.77 / MT 4.71%. Window30 max COMP 62.4 /
POLY 49.3%, window50 57.3/42.6% (unchanged core FOLD hotspot; aux adds
no new window max). Global COMP ≤70 / POLY ≥14 met; metal >30% needs
fill (043 fill proof core-only; aux fill NOT_RUN). Note BIASb array/
NWELL extends to x≈141 into the east trunk street (043 marker flaw,
plan overlap with trunks, DRC-silent) — needs marker/street fix before
routing.

## 2) Fit vs restated keepout ≥18.7k

Core_seg 15,378 + aux shelf/strip in bbox 18,690. Trim/steer/bias-pfet
overflow is now drawn inside that bbox (spare strip y113.4–122.4), so
the earlier +372/+820 µm² overflow estimates are retired for those
blocks. **Remaining blockers:** resistor serpentine 12,218 µm length ×
pitch 2.6–3.5 = **31,768–42,764 µm²** (shared 3-ch ≈10,589/OTA @2.6)
and Cnb 10 pF needs 5,000 µm² plate @2.0 fF/µm² (**+4,120** over
drawn), plus bias nfet/ccomp unplaced. Restated 18.7k/OTA is valid
only if bias resistors + Cnb are shared/external/redesigned
(higher-sheet-R, MOS pseudo-R, smaller Cnb with re-verified nb
noise/PSRR) — owner/schematic decision, not a layout fix. Cl=3 pF load
assumed external/next-stage as in deck. No CAP overlay used.

## 3) DRC / LVS (KLayout 0.30.14, gf180mcuD variant D deep)

- DRC aux_geom: **FAILURE 7** — DCF.1a 1 (dummy COMP), M1.4/M2.4/M3.4/
  M4.4/M5.4/MT.3 1 ea (metal density, no fill). **Zero geometry/via/
  contact/well/tap-distance violations.** Iteration evidence retained:
  v1 477 (PL.6 224, CO.11 136, …; drc_aux_geom_v1.lyrdb, gen044_v1.py)
  → 455 → 167 → 31 → 9 → 7 (logs/drc_aux_geom_v*.log). Fixes: poly
  endcaps beyond COMP, contacts between fingers on COMP, NWELL
  enclosure/spacing + bridge, substrate/NWELL tap rails, CAP VIA4 M4
  landing pads, clamp implant spacing.
- LVS core recheck (043 core_seg vs reconciled bulk=vss schematic,
  rerun here): **PASS "Netlists match"** (logs/lvs_core_recheck.log).
- LVS aux_geom vs same core-only schematic: **FAIL "Netlists don't
  match"**, expected — aux unrouted, no frozen aux schematic/pin
  contract. Extraction accounting exact: 206 M devices (115 nfet +
  91 pfet) = core 18 groups + chop 20 + trim 31+93 + bias pfet 44.
  No R/C extracted (resistor stub / CAP markers not recognized).

## 4) RC PEX — BLOCKED (evidence retained)

Magic 8.3.715 extresist on ota043_core_seg.gds, 3 attempts
(magic_rcpex/run_rc*.tcl, logs): .res.ext network covers only VSS/well
nets (232 resist segs, max 194,732 Ω — substrate/well, not metal);
ext2spice rthresh 0 and 1, LVS mode on/off → **0 R lines** in spice
(942 C). No usable metal RC extraction from this tech/hierarchy path.
Analytic bound (assumed sheet 0.06–0.09 Ω/sq, not PDK-verified):
nd/na/out M3 buses ~240×0.44 µm ≈ 545 sq ≈ 33–49 Ω; RC vs ~60 fF
≈ 2–3 ps ≪ UGB period ~128 ns (ss105) — metal R is not the PM/UGB
limiter; cap-only PEX stands.

## 5) Post-layout AC, 043 caps, bulk=vss, CM=1.65 (postlayout044.py)

043 Magic named caps 1,309 fF total, coupling both sides, all to vss
(conservative, 042 method; vdd/vss caps excluded from injection).

| corner | base gain/UGB/PM | +043 PEX gain/UGB/PM |
|---|---|---|
| tt27 | 110.59 / 10.338 / 49.2° | **110.57 / 9.704 / 46.0°** |
| ss105 | 107.28 / 8.360 / 40.5° | **107.26 / 7.846 / 37.3°** |
| ff−40 | 110.19 / 12.471 / 51.7° | **110.18 / 11.714 / 48.7°** |
| ff105 | 107.26 / 9.394 / 50.6° | **107.25 / 8.808 / 47.4°** |

Vs 042 row-layout PEX bulk=vss (tt 9.946 MHz/47.5°, ss105 8.052/38.9°):
segmented routing costs UGB −2.4/−2.6%, PM −1.5/−1.6%. PM ≥37° all
corners post-layout; gain bulk=vss penalty retained (~−7.5 dB vs
bulk=nd 042 base). Slew/D/MC/noise post-layout NOT_RUN. Aux-device
parasitics not in PEX (aux unrouted).

## 6) NOT_RUN / next

Aux routing to core + sel routing, aux LVS vs frozen aux schematic,
fill on aux GDS, bias nfet/ccomp placement, BIASb trunk-street overlap
fix, EM/IR (0.6 µm trunks), guard rings, MC/noise/D post-layout,
window/CMP + die density. Decisions needed: bias-R/Cnb sharing or
redesign (P0 for keepout validity); segmented vs 042 row layout
adoption (042 electrically better, larger core); dedicated PGA is a
schematic sibling (owner-approved), not in this physical slice.

Files: gen044.py (+gen044_v1.py), ota044_aux_geom.gds (sha256
970b138c…), ota044_aux_geom_nofill.png/.svg, make_svg044.py,
info_aux_geom.json, fit044.json, drc_aux_geom.lyrdb (+_v1),
lvs_aux_geom.lvsdb, extracted_aux_geom.cir, lvs_core_recheck.lvsdb,
magic_rcpex/, postlayout044.py, decks/, raw/, postlayout_results.json,
results.json (+results_v1.json), logs/.
