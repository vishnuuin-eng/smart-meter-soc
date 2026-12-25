# Mission062 slice C: passives layout + RC PEX workaround + flicker — CONDITIONAL (local, production HOLD, no push)

2026-12-25. GF180MCU variant D, 5LM, MIM-B 2 fF/µm², poly_res 1k, ≤105 °C
gates unchanged, none relaxed. KLayout 0.30.14 restored (cached debs to
/tmp/syslibs + libpulse-mainloop-glib stub, batch only), Magic 8.3.715,
ngspice-42.

## 1. Passive cells/banks drawn (gen062.py) — DRC geometry-clean, LVS PASS all

Geometry from deck rules, not assumed: MIM-B (5LM) bottom plate = M4
(1.0 µm overlap of FuseTop 75/0, CAP_MK 117/5 + MIM_L_MK 117/10), top via
VIA4 grid to M5 strap + north pad, bottom VIA4 tab south to M5 pad + VIA3
to M3 bus (MIMTM.1–11). Resistor ppolyf_u_1k: POLY W=2 µm, RES_MK 110/5
length = body L, SAB 49/0 wider by 0.4/side, PPLUS heads overlapping SAB
exactly 0.1 µm, RESISTOR 62/0 marker +0.4, contacts on heads (HRES.1–12).
Unit MIM 1 pF = 25×20 µm FuseTop (500 µm²); unit R 10 kΩ = L20/W2.

| GDS | contents | bbox µm | area µm² | DRC | LVS |
|---|---|---|---|---|---|
| unit062 | 1 pF + 10 kΩ + sub tap | 38.4×33.4 | 1,283 | 6 density-only | PASS |
| intcaps062 | Cs=Cd=2 p, Cf=4 p, Cs2=Cd2=0.25 p (12.5×10), Cf2=1 p (11 units) | 171.9×211.4 | 36,340 | 6 density-only | PASS |
| pgacaps062 | Cfb 47 p, Cmid 10 p, Cs 4 p×2, Cnb 10 p (75 units) | 442.5×266.7 | 118,015 | 3 density-only | PASS |
| resbank062 | PGA R1 2k/Rf 16k/Rser 12.5k, ref Rz 2k, LDO Rz 5k, Rnb 90k (9×10k), ref div 47.2k×2 (8×5.9k ea), LDO div 1.05M/1M (21/20×50k, L100/W2) — 71 units | 108.2×469.8 | 50,832 | 8 density-only | PASS |

Zero geometry/via/contact/well/MIMTM/HRES violations in all four; every
violation is die-level density (DCF.1a/b, PL.8, M1–M5.4, MT.3) — these are
standalone banks, density closes only at die level with fill (055 method).
Extracted values exact (extracted_*.cir, combine=true): unit 1.000 pF /
10.00 kΩ; int 2/2/4/0.25/0.25/1 pF; PGA 47/10/4/4/10 pF; resbank
2k/16k/12.5k/2k/5k/90k/47.2k/47.2k/1.05M/1.00M. LVS = vs as-laid
schematic (*_schem.spice), interconnect proof only.
Areas are sparse pitch geometry (31×30 µm/unit vs 500 µm² FuseTop; east
trunk street), NOT compact floorplan/PPA: PGA bank 118k µm² for 75 pF
(FuseTop 37.5k) — compaction (pitch → ~28.5×27, shared bottom plates
≤10k µm² FuseTop per MIMTM.11, common-centroid/dummies for Cs/Cd/Cf
ratio) is next, matching not yet verified. Cfb 47 pF alone = 23,500 µm²
FuseTop is a hard floorplan cost (P0, as 058). Not drawn: BG resistors/
PNP/Cpg50p/Cvref100p (seed-R redesign still P0, 055), OTA aux caps beyond
Cnb, trim/clamp terminations, sel decoder. Resistor terminal resistance
(model rt 85.45 Ω/sq, ~+0.24 kΩ/unit at W2 [E]) not in LVS value —
ratio chains (divider) cancel first-order, absolute Rnb/Rf shift ~+2%
per unit [E], recheck in schematic sim with ppolyf_u_1k model.
Bottom-plate parasitic to substrate (M4 plate) not extracted here.

## 2. RC PEX workaround — Magic extresist UNBLOCKED on flattened OTA

Root cause of "blocked": hierarchical cell + default extresist settings
output only 5/18 nets (bulk/well nets, R up to 23 kΩ from nwell) and
ext2spice rthresh needs integer milliohms + `extresist on`. Working recipe
(magic_rc/rc_sub.tcl): flatten OTA055 (KLayout recursive shapes) →
`extract do resistance; extract all; extresist threshold 1; minresist 1;
skip nwell; skip pwell; force <each of 18 nets>; tolerance 0; mindelay 0;
prune 0; extresist all` → `ext2spice extresist on, scale off,
subcircuits top on, cthresh 0.1, rthresh 1`.
Validation: M3 test line 100×0.6 µm extracted 14.70 Ω vs analytic
166.7 sq × 0.09 Ω/sq = 15.0 Ω; 100×2 µm 4.41 vs 4.50 Ω (rc_test2.spice).
OTA result: 632 R + 267 C + 110 MOS, all 18 nets. Segment R median
14–59 Ω/net (poly gate + diffusion access dominate, metal Rs M1–M4
0.09/M5 0.04 Ω/sq from extract tech); max segments G1 2.22k, PB_TAIL
6.18k (poly), NB 2.18k — distributed, not lumped. Well resistance
skipped (labelled): bulk RC NOT included. OpenRCX: no OpenROAD in
workspace, needs LEF/DEF + RC tech — not attempted; KLayout PDK tech has
no RC/PEX deck (libklayout_pex present, no GF180 rules) — Magic path is
the workaround. Hierarchical (unflattened) extresist still NOT_RUN.

## 3. Post-layout PVT screen (OTA follower, Cl 3 p, CM 1.65, bias049 schem)

postlayout062.py; extracted bulk as laid (NCASC bulk=vss), ND1A/ND1B,
ND2A/ND2B, ND1C/ND1A, ND2C/ND2A linked externally 0.01 Ω (Rnf + NCASC
source net split not drawn in 055 layout — retained discrepancy).

| corner | base gain/UGB/PM | RC-extracted gain/UGB/PM |
|---|---|---|
| tt27 | 106.7 dB / 10.35 MHz / 55.5° | 108.8 dB / 9.44 MHz (−8.8%) / 52.5° |
| ss105 | 105.9 dB / 9.01 MHz / 55.0° | 107.9 dB / **7.84 MHz (−12.9%)** / 52.9° |
| ff−40 | 107.0 dB / 12.45 MHz / 54.9° | 109.3 dB / 11.35 MHz (−8.8%) / 52.2° |

PM ≥35° PASS all; ss105 UGB 7.84 MHz < 8 MHz pref **FAIL retained**
(cap-only PEX gave 8.60 MHz — RC/gate-R is the delta, method now
supersedes cap-only for OTA). Gain rise is as-laid-bulk + diffusion-R
effect, not a schematic improvement claim. Bias generator schematic
(not extracted), chop/trim/aux absent, MC/settling/noise post-layout
NOT_RUN. Comparator/BG/bias/PGA RC extraction NOT_RUN (recipe ready).

## 4. Flicker fnoicor=1 / k≤1.320 / chop (flicker062.py, analysis only)

Anchors unchanged: budget 7.992 µVrms (85 dB @201 mVpk/500 Hz), non-flicker
floor 3.25 µV, flicker allowance 7.302 µV, k_max = 7.302/f0, min
1.3196 @ss125 (grid condition; ≤105 °C gate means ss105 k_max is looser
but unmeasured — do not cite 1.320 as ss105 number). f1/f0 = 3.35.
SNDR: f0 86.9 dB ss125 / 87.8 tt27; k=1.32 → 85.0/86.0; f1 → **77.6/78.8
dB FAIL retained**. Sizing-only closure at f1 needs dominant-device area
×6.4 (ss125) / ×4.9 (tt) — PPA-implausible, as before. Chop residual
fraction r (optimistic, ripple/alias/injection excluded): need
r ≤ 0.394 ss125 (≥8.1 dB flicker suppression) / r ≤ 0.454 tt; r=0.3 →
86.9/87.8 dB, r=0.2 → 89.2/89.9 dB. So chop does not need to be perfect —
~3× residual suppression closes f1 on paper — but residual is set by
charge injection/ripple/white folding, unmeasured at transistor level
for the integrator OTA (PGA chop evidence 044–046: SNDR20 est.
86.9–93 dB with LPF/SC canceller, SC-pin qualification retained FAIL).
20 mV: 67.7 dB f0 tt27 — FAIL retained, PGA×8/sensor freeze path only.
Closure still owner/foundry: fnoicor definition/silicon correlation, or
chop qualification deck (tran-noise, residual vs fchop) — not run here.

## Retained FAIL / NOT_QUALIFIED
Density DRC (die-level) all banks; bank compaction/matching/dummies;
Cfb47p area; BG passives + seed redesign; resistor terminal-R shift;
bottom-plate parasitic; OTA ss105 UGB<8 post-RC; bulk discrepancies +
Rnf/NCASC net splits (055); well RC skipped; comp/BG/PGA RC NOT_RUN;
flicker f1 + 20 mV; OTA M1.4 fill (055) unchanged. Production HOLD.
Next: (1) compact/common-centroid cap banks + fill DRC; (2) RC-extract
comp/PGA/BG with recipe + comp delay redo (cap-only artefact retired);
(3) OTA UGB recovery vs gate-R (contact both poly ends / wider M2 stubs)
then re-extract; (4) chop tran-noise residual deck; (5) BG passive
redesign. No push/ZIP (parent).

## Files
gen062.py, run_verify062.sh, {unit,intcaps,pgacaps,resbank}062.gds +
*_schem.spice + *_info.json, drc_*.lyrdb, lvs_*.lvsdb, extracted_*.cir,
magic_rc/ (ota055_flat.gds, rc_*.tcl/log, ota_flat_rc_sub_clean.spice,
rc_test*), postlayout062.py + postlayout_results.json + decks/logs/raw,
flicker062.py + flicker_results.json, MANIFEST.sha256.
