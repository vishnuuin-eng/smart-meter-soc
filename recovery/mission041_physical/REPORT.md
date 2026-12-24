# Mission041 Priority B — physical validation of Mission040 OTA core (2026-12-24)

Verdict: **CONDITIONAL_PASS for core-array physical proof** — 040 core layout
generated, foundry DRC 0 with fill, LVS PASS vs as-laid netlist, Magic PEX +
post-layout AC/settle run. **F3 floorplan area NOT proven**: real core alone
is 21,874 µm² bbox vs F3 14,938 µm² incl. aux — F3 h12 segment model is
understated vs 034 geometry (below). Production HOLD, no push/ZIP.
KLayout 0.30.14 gf180mcuD decks, Magic, ngspice-42, −40..+105 °C.
Note: KLayout app libs (Qt5/ruby/git2) absent in current env; restored in
/tmp (pip PyQt5-Qt5 wheel + apt-downloaded debs extracted, no system install),
wrapper klayout041.sh — /tmp libs will not persist, recreate if rerunning.

## 1) Reconcile 040 sizes vs F3 (154×97=14,938 µm², poly24.3/COMP39.0/empty31.5%)
F3 was sized for pre-040 FC-mid (tail6/L2, in10/L2). 040: tail16/L1, in8/L2,
fold8/L6, ncasc3/L4, pmir4/L2, pcas16/L3, Wunit10 (per side; tail total 16).
Floorplan model (w=nf·(L+2.6)+3.4, h12, same segment counts):
- TAIL seg m3→m8: w 17.2→32.2, seg area 413→773 µm² (+360)
- INP seg m5→m4: w 26.4→21.8, seg area 1,267→1,046 µm² (−221)
- FOLD/NCASC/PMIR/PCASC unchanged. Core seg 7,215→7,354 µm² (+139, +1.9%)
- +aux/CAP 3,016 → seg total 10,370; at F3 empty 31.5% → **15,139 µm²**
  (154×98.3, +1.3% vs F3). Density model: poly 24.3→24.0%, COMP 39.0→39.6%
  at 14,938 — still PASS global (COMP≤70, poly≥14). FOLD block-local COMP
  73.1% hotspot unchanged.
So in floorplan-model terms 040 ≈ F3. **But the model is optimistic**:
real 034 finger geometry is h=16.2 µm (nwell −4.2..+12 incl. tap strip)
before bus channel, not h12; segment widths carry +3.4 allowance, not
2 dummy fingers/segment; trunks/buses not in segment area. Detailed layout
below is the honest area.

## 2) Layout generated (gen041.py, adapted from mission034 gen034.py)
034 geometry verbatim (pitch L+2.6, tap strips, 220 nm contacts, LV 03v3),
ABBA, end dummies (16 dummy / 94 core fingers = 110 total), PCASC split
nwell (bulk nb/no), PMOS rows north / NMOS south (F3 zoning), row pitch
19 µm (034: 24), M1→via1→M2→via2→M3 bus→via3→M4 east trunks, trunk length
only spanning its net's buses. 8 rows: PCASC×2 (18f L3, w106.8), PMIR
(10f L2), TAIL (18f L1), INP (18f L2), FOLD×2 (10f L6), NCASC (8f L4).
**Bbox 142.5×153.5 µm = 21,874 µm² core only** (no chop/trim/bias/CAP —
g1/g2, nd1a/2a, nd1b/2b, nd1c/2c, pb_tail/pb_fold/nb_cascn are pins).
That is +46% vs F3 total incl. aux: **F3 14,938 µm² is not achievable with
034-style arrays+trunk routing**; closing it needs segmented mirrored
placement with shared dummies/taps, routing over arrays, aux in gaps —
not proven here. Row-band sum (aw×19) = 11,940 µm²; rest is trunk column
(~28 µm wide), ragged row widths, bus channels.
Coverage core: COMP 28.1%, poly 17.1% (both above density mins already),
M1 7.5/M2 4.5/M3 10.1/M4 1.7/M5 0/MT 0%.

## 3) Foundry DRC (full gf180mcuD deck, variant gf180mcuD)
- Core (ota041_core_lv.gds): **7 violations, all die-level density**
  (DCF.1a×1, M1.4/M2.4/M3.4/M4.4/M5.4/MT.3×1 ea). Zero geometry/via/
  contact/antenna/well violations at pitch 19 — compaction 24→19 proven.
- Fill (ota041_fill_lv.gds, 034 dummy scheme, metal fill 100% keep):
  **DRC SUCCESS, 0 violations.** Coverage COMP 37.4, poly 20.1,
  M1 30.8/M2 34.8/M3 33.1/M4 35.3/M5 37.0/MT 37.0% (all >30 metal min,
  COMP≤70 max). Block-level only; window/uniformity + die integration
  NOT qualified. Fill cap not in PEX/post-layout.

## 4) LVS (gf180mcu.lvs, 11K/5LM, deep, combine, top-lvl pins)
- vs augmented as-laid netlist (040 core + 16 dummies + NCASC bulk=vss):
  **PASS "Netlists match", 18/18 device groups**, core and fill GDS.
- vs 040 core schematic as simulated (no dummies, NCASC bulk=nd1c/nd2c):
  **FAIL, exactly 2 classes**: 7 dummy groups absent from schematic;
  NCASC bulk vss (substrate) vs nd1c/nd2c. 9/11 core devices match.
  Same open decision as 034: DNWELL triple-well vs schematic bulk change.
  §6 quantifies bulk=vss electrically: gain −6 dB, still ≫80 dB pref.

## 5) PEX capacitance (cap-only; no RC extraction)
Magic extraction (magic_pex/ota041_magic_pex.spice): 110 fingers
(82 pfet + 28 nfet), 858 caps, 720 fF total. Named-net sums (coupling
counted both sides): NA 78.4, NB 65.7, NT 56.5, OUT 49.0, NO 47.8,
PB_FOLD 42.9, ND1B 38.3, ND2B 38.0, PB_TAIL 26.6, ND1A 24.7, G2 23.3,
G1 22.6, NB_CASCN 20.5, ND1C 20.4, ND2C 20.3, ND2A 19.8, VDD 42.2,
VSS 117.5 fF. Analytic estimate (pex041.py, 034 coefficients) agrees
within ~15% (NA 78.4, OUT 49.9, ND1C 17.3 fF; total 680 fF).
vs 034 layout: NA 116→78, nd* 50–65→17–38, OUT 74→49 fF (compaction +
shorter trunks). Junction/gate cap in device AS/AD/models, not wire nos.

## 6) Post-layout AC/settle (040 decks verbatim + Magic caps to vss)
Caps on 16 nets (conservative: coupling both-sides to gnd; dummy-finger
cap excluded). Base rerun reproduces 040 exactly (validates harness).
AC gain/UGB/PM (hard ≥60/≥5/≥28, pref ≥80/≥8/≥35):
| corner | base | +PEX caps | +PEX & NCASC bulk=vss |
|---|---|---|---|
| tt27 | 118.2 / 8.03 / 42.8 | 118.1 / 7.69 / 41.1 | 112.1 / 7.65 / 43.1 |
| ss105 | 115.2 / 6.66 / 36.4 | 115.1 / 6.39 / 35.1 | 109.1 / 6.34 / 36.1 |
| ff−40 | 113.4 / 9.52 / 44.3 | 113.4 / 9.10 / 42.3 | 111.9 / 9.12 / 45.6 |
PEX cost: UGB −4%, PM −1.3..−2.0°; ss105 PM 35.1° still ≥35 pref (margin
0.1° — thin), UGB pref FAIL retained (6.39<8, same class as 040).
Bulk=vss costs ~6 dB gain, PM recovers +1..3.3° — electrically acceptable
if owner picks schematic change over DNWELL; D/MC/noise under bulk=vss
NOT_RUN.
Settle (0.8 V follower step, 1% gate ≤534 ns):
| | tt27 base→PEX | ss105 base→PEX |
|---|---|---|
| SR up/dn V/µs | 12.2/10.0 → 11.9/9.8 | 8.8/7.8 → 8.6/7.6 |
| 1% up/dn ns | 206/161 → 262/171 PASS | 270/222 → 267/278 PASS |
| 0.1% up ns | 322 → 386 | ≥2,900 → ≥2,900 **FAIL retained** |
Bulk=vss settle ≈ PEX (tt 259/174, ss 277/275 ns 1%; ss 0.1% still FAIL).

## 7) NOT_RUN / BLOCKED / limits
- Chop switches/clamps, trim DAC, bias gen, CAP, aux: NOT laid out.
- F3 segmented mirrored placement / aux-in-gaps area closure: NOT_RUN —
  core bbox 21,874 µm² is an upper-bound-style proof, not F3 fit.
- RC (resistance) PEX, EM/IR (0.6 µm trunks connectivity-proof only),
  antenna beyond deck check, window density/CMP, fill-cap impact: NOT_RUN.
- Post-layout D/MC/noise/PSRR/CMRR/startup, bulk=vss D/MC: NOT_RUN.
- PCASC A/B-half grouping (matching tradeoff, as 034); INP/FOLD ABBA ok.
- Retained 040 FAILs unchanged: 20 mV SNDR, ss 0.1% settle, CMRR DC ss
  full-range, UGB pref, PSRR@fchop, noise referral — layout does not fix.

## Files
gen041.py, ota041_core_lv.gds (sha256 79dd62c9…), ota041_fill_lv.gds
(3631dcad…), info_*.json, drc_*.lyrdb + logs/, lvs_*.lvsdb, lvs_parse.txt,
ota041_schem_{augmented,040core}.spice, extracted_040core.cir,
pex041.py, PEX_ESTIMATE.md, pex_caps.json, magic_pex/ (run.tcl, spice,
per_net_caps.json), postlayout041.py, postlayout_results.json, decks/,
klayout041.sh. Raw sim output deleted (regenerable: postlayout041.py).
Next: NCASC bulk decision; segmented F3 placement attempt w/ shared
dummies + aux, or restate OTA area budget ≥~22k core + aux; RC PEX;
post-layout D/noise.
