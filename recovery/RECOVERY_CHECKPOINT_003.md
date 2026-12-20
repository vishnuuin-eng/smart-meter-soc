# GF180-SMART-METER-RECOVERY-001 — Checkpoint 003

Resume ae5d80d. CP002 CONDITIONAL_PASS accepted, M1 freeze HOLD, no 4b
redesign / topology change / standalone chopping / SNDR relaxation.
No ADC closure or tapeout readiness declared.

## A. Executive decision: CONDITIONAL_PASS; OWNER_APPROVAL_REQUIRED (M1 gate)
Acceptance: (1) multibit defect reproduced+corrected, 96.9% retired ✓
(2) Verilog CIC+droop sample-exact vs integer reference ✓
(3) apparent SNDR failure resolved as estimator defect (see below) ✓
(4) accumulator overflow fixed failing-first ✓ (5) CIC saturation
reproduced+fixed ✓ (6) cal persistence implemented, creep investigated ✓
(7) fw 14,736B reserve 1,648B ≥1,639, regressions pass ✓
(8) analog LVS/PEX primitives+cap array PASS; routing not launched
(stale netlist) ✓/blocked (9) registers updated ✓ (10) owner decision §H ✓.

## B. Baseline
ae5d80d; fw 14,462→14,736 B (reserve 1,648 B, +274 of +283 allowance);
die 3.3×3.3 mm, logic ~1.03 mm² (+117 generic cells CIC fix ×3),
SRAM 3.109 mm², keepout 0.33 mm², AFE 4.77 mW tt. PDK gf180mcuD
rev 354ca965, env_check 11/11 FULL PASS.

## C/D. Completed + quantitative
- CP003-01 multibit (cp003/adc/): Alita table reproduced EXACT.
  15lvl ideal225 fb88.604/dig88.604 29/32; DAC σ0.5% fb88.957
  (=retired 96.9%)/dig67.202 1/32; σ2% 89.836/55.277 0/32;
  σ0.5% 50Hz 87.784/60.563 0/32. Processed digital same → real
  in-band DAC distortion. Ideal-DAC processed 91.000 dB = same
  input-noise floor as 1-bit; multibit buys nothing here. Future
  multibit requires DEM/element-selection/threshold/settling model.
- CP003-02 1-bit actual chain: Alita reproduced (<0.005 dB, pass
  exact) σ1.23mV 201mV: 50Hz raw69.429→processed91.007 64/64;
  225Hz 68.473→91.102 64/64; 475Hz 69.017→90.949 32/32;
  N262144 75.360→90.633 32/32; 20mV 49.672→70.853 0/32.
  Root cause = historical rect-FFT of truncated raw bits leaking
  shaped OOB noise into 500 Hz (synthetic shaped noise true
  129.81 dB reads 67.02 raw / 126.39 continuous CIC). NOT circuit
  locking; offset is DC-only. Floor = modelled input noise
  (noise-off 107.94 dB). Dynamic range: 85 dB median crossing
  ≈102 mV — spec amplitude must freeze. RTL equivalence Icarus:
  CIC 512/512 exact ×3 trials + edges, droop 512/512 ×3ch,
  cascade chip_top timing 512/512, metrology p_sum exact.
  Full chip_top not simulated (stated). Recommend RETAIN 1-bit,
  no multibit/chopping for SNDR, pending owner measurement freeze.
  Dual report: R-SNDR processed PASS at 201 mV (min ~89.15 dB),
  FAIL at 20 mV; R-EN unchanged 0.454% worst vs unconfirmed 0.5%.
- CP003-03 accumulator FIXED failing-first: UBSan overflow window
  1253 exact; remainder-only accumulator, saturating registers,
  fault clamp, Q remainder; 36M windows (~2.3 yr) exact vs
  __int128, sanitizer clean.
- CP003-04 CIC saturation FIXED: −1→+131071 reproduced Verilog;
  sign-aware clamp; directed+random sample-exact, tb_soc_cic PASS;
  yosys 884→923 cells/CIC; GF180 STA not run.
- CP003-05 cal persistence: gain/phase/creep/energy+remainders in
  CRC commit-last flash records, torn/corrupt fallback,
  cal_valid=false defaults; Q gain-scaled ratio 1.000000; save
  ≤120 s dirty (power-fail holdup trigger flagged). HPF +15-code
  DC deadband documented; metrology_v4 26-bit step-wrap candidate
  flagged not fixed. Creep default disabled, no invented threshold.
- CP003-06 fw PASS: 8 host suites CP002-identical counts + 2 new
  (27+15 checks), tb_soc_fw PASS; CRC overlay prototype-grade,
  authenticated plan updated (11 images, verify code needs
  relocation, 9 B above reserve floor). RISK: worst-case stack
  +IRQ 784 B vs 732 B space (over 52 B, pre-existing class).
- CP003-07 analog: port promotion SOLVED (flatten+offset labels+
  port make; PNP hierarchical exception). 5 primitives DRC0/LVS
  clean/PEX, KLayout density-only. Connected cap array
  127.19×55.99 µm DRC0 LVS PASS, ratio 2.00020 model /
  1.99911 +PEX fringe vs 2.000. Routing NOT launched: preserved
  netlist stale (pre overlay mux + CIC fix); ODB inspection:
  GRT M2 34.6%/M3 36% capacity fine, tail pin-access/PDN shorts,
  347 insts keepout-edge band. 259@iter4 historical, 231 UNVERIFIED.
- CP003-08 product definition D1–D9 owner doc; recommended
  single-phase direct class-1 conditional, IS15959 Pt2 DLMS,
  A+ conditional; exact licensed standards list, no invented limits.

## E. Evidence classification
Reproduced: both Alita tables, RTL sample equivalence, overflow,
saturation, cal persistence, primitive/cap LVS/PEX, env 11/11.
Retired/FAILED: 96.9% multibit (feedback measurement), raw-FFT
SNDR failure as circuit claim, standalone chopping, 231 routing.
Blocked: standard limits, routing campaign (RTL freeze+resynth),
full AFE layout (M1 gate), GF180 STA for CIC fix.

## F. Defects
D-13 accumulator CLOSED, D-15 cal persistence CLOSED (tooling/
holdup follow-ups), D-18 port promotion CLOSED. D-01 reframed:
estimator defect; residual spec-amplitude/dynamic-range freeze.
New: D-21 stack+IRQ over 52B, D-22 metrology_v4 step-wrap
candidate, D-23 HPF DC deadband, D-24 power-fail save trigger/
NOR endurance, D-25 routing netlist stale. D-02/D-06/D-14/D-16/
D-17/D-20 remain. See DEFECT_REGISTER.md CP003 update.

## G. Resources
3 parallel bounded streams; ADC run 168 s, analog run_all ~2.9 min;
no expensive campaign launched.

## H. Next task / owner decision
Owner freeze: (1) measurement point/estimator (continuous CIC+droop
output, coherent 500 Hz), spec amplitude (201 mV passes, ~102 mV
crossing, 20 mV fails), DC treatment, pass-rate criterion — then
retain 1-bit ADC, no redesign; (2) product definition D1–D9 +
licensed standards purchase; (3) stack/RAM decision (52 B over).
No-regret next: RTL freeze → resynthesis → bounded routing campaign
current netlist; metrology_v4 wrap investigation; power-fail save
trigger; factory cal tooling. Budget bounded per step.
