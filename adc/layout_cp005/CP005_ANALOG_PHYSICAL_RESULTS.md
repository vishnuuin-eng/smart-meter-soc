# CP005 stream A — analog physical (2026-12-20)
Env gate first: `recovery/cp005_eda/qualify_env.sh` CONDITIONAL_PASS
(magic 8.3.715 + netgen + PDK gf180mcuD rev354ca965 qualified;
KLayout foundry DRC BLOCKED apt 0.28.16 DeepShapeStore — not run,
not claimed). All DRC/LVS/PEX below = Magic/netgen only.
Nominal ratio != mismatch qualification (explicit): PDK resistor MC
params are zero placeholders (mc_rsh/mc_dw_ppolyf*=0) and no cap
mismatch model/silicon data exists, so NO bounded mismatch estimate
is model-supported; none is claimed. No spec changed.

## 1. Cap CC Int1 v3 — dummy ring TIED (PASS, Magic scope)
`make_cap_cc_v3.py` = v2 active routing verbatim + dummy tie:
outer M3 ring, per-dummy TOP stub outward to M4 pad + via4/via3 stack,
per-dummy BOT parent-M4 tab overlapping plate edge clear of mimcap +
via3 to M3 link. Measured dead ends (preserved in script comments):
via3 under mimcap → 504 extraction errors; child BOT node does not
merge without parent M4 overlap.
- Magic DRC **0 errors**, extraction 0 errors (`drc_cap_cc_v3.log`).
- Extracted: Cf 2 units, Cs/Cd 1 each, **all 12 dummy units both
  plates = dummy_vcm** (`cap_cc_int1_v3_lvs.spice`).
- Netgen LVS vs golden (dummy caps dummy_vcm/dummy_vcm):
  **Circuits match uniquely** (`cap_cc_int1_v3.lvs.log`).
- PEX fringe (cthresh 0): Cf 7.861 fF, Cs 2.543 fF, Cd 4.436 fF —
  identical to v2 (active untouched). With unit model 2017.3 fF:
  **Cf/Cs 2.00137, Cf/Cd 1.99950, Cs/Cd 0.99906** (nominal only).
  New dummy coupling: dummy_vcm to each active port 4.47–4.64 fF,
  cf_top/cf_bot to dummy 6.60/7.47 fF, dummy_vcm–VSUBS 51.6 fF.
  dummy_vcm must be a quiet AC ground (Vcm) in AFE wiring.
- Bbox 174×171 µm = **0.02975 mm²/ch** (v2 0.0245; +21% for tie ring),
  ×3 ch = 0.0893 mm² of 0.33 mm² keepout. GDS sha256 efab69ba…
- Still open: KLayout DRC (BLOCKED above), Int2 array, bottom-plate
  orientation in integrator wiring, cap mismatch qual (no model).

## 2. Resistor primitives
- **ppolyf_u_1k primitive PASS**: w4/l114 PCell, CP003 flatten method
  (`make_resistors.tcl`): Magic DRC 0, extracted ppolyf_u_1k 4u/114u,
  netgen LVS **match uniquely** vs golden, PEX A/B–SUB 0.927 fF each.
  (Production lengths 2864/3264/8000 µm still need folded layout;
  primitive device/layer stack now qualified.)
- **Folded R2 PASS**: ppolyf_u w4 snake nx10 (`make_fold_r2.tcl`).
  Bend effect measured: naive segment 107.2 µm extracts 1040.64 µm
  (−2.9%); segment calibrated to 110.33 µm → extracted **1071.94 µm
  vs schematic 1072 (−0.006%)**, DRC 0, LVS **match uniquely** vs
  golden 1072/4, PEX ends–SUB 0.882 fF. Bbox 45.8×113.5 µm =
  **0.00519 mm²** (CP004 plan assumed 80×114=0.00912 — measured 43%
  smaller; PCell pitch tighter than assumed 8 µm).
- **Ratio issue unchanged**: R2/R1 = 1072/114 = **9.4035 non-integer**
  → exact unit common-centroid impossible at current trim. Options
  (not implemented, owner/AFE-layout decision): segmented 9×114 +
  46 µm trim at centroid with R1 split 2×57 (CP004 plan, preserves
  trim), or re-trim R1/R2 to integer ratio (schematic change, gated).
  Folded-R2 above is a qualified primitive, NOT a matched pair layout.
  Resistor mismatch/TC tracking: CONDITIONAL (TC1 −9e-5/K model only).

## PPA
Die 3.3×3.3 mm, logic ~1.03 mm², SRAM 3.109 mm², keepout 0.33 mm²,
AFE 4.77 mW tt — unchanged. Cap array 0.02975 mm²/ch (×3 0.0893),
folded R2 0.00519 mm². R-EN/R-SNDR dual reporting unchanged.
