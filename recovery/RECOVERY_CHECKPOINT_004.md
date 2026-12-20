# GF180-SMART-METER-RECOVERY-001 — Checkpoint 004
Architecture retention, engineering correction and integration readiness.
Resume 69e7c65 (CP003). 1-bit ΔΣ ADC retained provisional baseline;
no chopping/multibit redesign (no new correctly-measured evidence of
architectural limitation); superseded conclusions marked, not deleted.
Provisional internal qual: SNDR ≥85 dB, 201 mVpk, 500 Hz, after
continuous CIC+droop, startup discard after continuous filtering,
DC excluded/offset separate, coherent validated estimator, R-SNDR /
R-EN separate. NOT customer-approved or regulatory specification.
No ADC closure, compliance or tapeout readiness declared.

## A. Executive decision: CONDITIONAL_PASS; OWNER_APPROVAL_REQUIRED
Stack/RAM mandatory gate PASS in existing SRAM. FW-01/FW-02 fixed
failing-first. ADC provisional qual CONDITIONAL_PASS @201 mV,
FAIL @20 mV if 85 dB mandatory there. Analog layout DRC/LVS/PEX
BLOCKED (apt EDA layer wiped again, D-05 reopened). PD signoff
FAIL/NOT_STARTED honestly; current-RTL synth/STA measured.
Security production FAIL (plan delivered). Product provisional.

## B. Baseline / PPA
69e7c65; fw 14,736→14,718 B (reserve 1,666 B, 10.2% ≥1,639 target);
13 overlay payloads ≤1,116 B (provisioning must rewrite all 13,
new base 0x4B80). Die 3.3×3.3 mm, logic 1.029 mm² (36,848 cells
incl. 20 SRAM, current RTL), SRAM 3.109 mm², keepout 0.33 mm²,
AFE 4.77 mW tt (cited evidence). HPF fix +354 generic cells,
CIC fix +39/CIC (CP003); GF180 STA pre-PnR setup tt +60.81 /
ss +57.09 / ff +60.91 ns. PDK gf180mcuD rev 354ca965.
env_check FULL FAIL at CP004 analog run (core 9/9, Magic libGLU
missing, KLayout absent) — CP003 FULL PASS does not carry over.

## C/D. Completed + quantitative (streams in cp004_adc/, cp004_fw/,
cp004_analog_pd/)
- ADC (CONDITIONAL_PASS): estimator validated, CP003 reference
  reproduced exact 91.102 dB 64/64. MC256/freq @201 mV
  50/125/225/475 Hz medians 91.01/91.01/91.00/90.97 dB, min
  87.91, 256/256 each; Clopper–Pearson 95% lower 98.57%
  (zero failures ≠ yield; 99.9% needs n=2995). ENOB ~14.8 b;
  DC offset sd 1.195 mV separate; amp err median −0.14…−0.17%
  sd 0.22% (gain cal mandatory). Amplitude: 20 mV 70.93 dB 0/64
  FAIL; 102 mV 85.09 33/64 (~101 mV crossing descriptive, NOT
  approved threshold); 150–380 mV pass; 400 mV FS collapse
  74.89 dB 3/64. If 85 dB mandatory @20 mV: ND ≤0.795 µVrms vs
  current 4.00; white noise ×0.141 to ≤16.8 µV/sample median
  (×0.125→85.68 51/64; ×0.0625→87.14 63/64) — noise-floor
  redesign, not offset/chopping. Impairments M=32: offset/comp/
  cap-mismatch/settling/jitter≤100 ns/feedthrough pass ~91 dB.
  Blockers: white noise 227 µV/sample →85.58 dB 21/32 (218 µVrms
  transistor-noise equivalence unresolved); flicker 10 µVrms
  86.37 25/32, 30→78.58 (no flicker corner, BLOCKED); slew
  proxy threshold 0.5–0.75 V/µs (no measured SR); ref noise
  200 µV→85.12 18/32. PVT proxy corners 9/9 32/32 worst
  ss-hot 89.76. Idle spur ≤−102.5 dBFS; overload recovery
  ~7.4 ms sine / ~10.1–10.6 ms DC. 3ch V/I ~90.3–90.5 dB,
  I-neutral@20 mV ~70 dB, P err median −0.25%/sd 0.34% uncal
  (R-EN separate; 0.454% budget unre-verified CP004).
- FW-01 (PASS, D-15 reopened→closed w/ auth limit): failing-first
  7 defects reproduced. Record v2, cal marker 0xA5 only via
  ms_provision_cal()/save of provisioned state; legacy/invalid/
  out-of-range cal rejected portion-only (energy kept, defaults,
  flagged); periodic save cannot activate; setters clear
  cal_valid; diagnostic ms_status + mailbox 32 + DLMS
  1.0.96.5.0.255. Limit: magic+CRC, no crypto auth (D-20 BLOCKED).
- FW-02 (PASS): BLANK/CORRUPT/TORN/READERR/ROLLBACK/NO_VALID/
  REFUSED distinct; rollback never clean success; save refuses
  writes/erases on read error (hash-verified); rollover never
  erases newest-valid; wrap-safe seq FFFFFFFE→FFFFFFFF→1 via
  real saves; two-phase overlay save. Fault injection power cut
  every program byte 0..97, erase fail/partial, 130 saves/3
  transitions, 37 checks PASS. NOR page-split/verify/partition
  code-checked, hardware-unverified; wear 32 yr @100k (120 s).
- Stack/RAM (PASS gate): CP003 784 B understated — true worst
  1,216 vs 732 B. Closed in existing SRAM (boot outline main
  352→64, HW rk 176→16, profile ring 64→48, drbg_rk 176→16,
  overlay window 1024→1152): space 1,012 B, worst chain 800 B
  (DLMS decipher+IRQ), margin 212 B ≥128 PASS; stack-paint
  high-water 436 B sim, tb_soc_fw PASS. Gap: overlay+IRQ
  static-proven only (no flash model in sim). No RAM change.
- Metrology (CONDITIONAL): HPF 28-bit saturating difference +
  magnitude-ceil leak (DC→exactly 0, FS step correct sign;
  D-22/D-23 addressed, GF180 STA of HPF fix not run standalone);
  19 physical checks (PF0.5 lag/lead, 47.5/52.5 Hz Q ≤0.4%,
  harmonics, 2.3 W fractional, gain 1.25, saturation, wrap);
  36M-window regression preserved. Creep-Q accumulation open;
  thresholds BLOCKED unconfirmed. 12 host suites ALL PASS,
  320 ok-checks; tb_soc_fw + tb_hpf_cp004 PASS.
- Analog (CONDITIONAL/BLOCKED): readiness matrix 10 blocks ×
  10 steps. Schematic CONDITIONAL/PASS (OTA v3 69 dB/24 MHz;
  ~65 dB/29–31 MHz is v2; bandgap 1.216 V ±29 ppm/K).
  Sampling switches + level shifters NOT_STARTED (ideal ron).
  Common-centroid Int1 cap GDS (adc/layout_cp004/cap_cc_int1.gds,
  centroid exact, 12-unit dummy ring untied TODO, 0.0240 mm²)
  geometry only, DRC/LVS/PEX BLOCKED env. Ratio 1.99911 nominal
  NOT mismatch qual. Folded resistor: R2/R1=9.4035 non-integer,
  exact unit CC impossible at trim; ppolyf_u_1k unqualified.
  Full AFE integration gated.
- PD (FAIL/NOT_STARTED signoff, readiness measured): no DRT on
  stale netlist; RTL freeze candidate hashed; current-RTL synth
  36,848 cells logic 1.029 mm² STA above. SRAM row keepout-edge
  no halo = structural tail; PDN tie proven, PSM flags remain;
  EM/IR NOT_STARTED. Campaign A0–A4 identical constraints, exit
  criteria, snapshot≠router state. 259@iter4 historical,
  231 UNVERIFIED. Zero-viol/DRC/LVS/antenna/density/EM-IR open.
- Security (production FAIL, plan PASS): CRC≠auth, keys in NOR.
  Immutable ROM root-of-trust, OVL2 Ed25519 slot/model/version
  binding 11+ images (now 13 payloads), AES-CMAC state/cal/energy,
  factory cal auth, interrupted provisioning. gf180mcu_re_efuse
  exists (32×8=0.081 mm²) but 5 V vs 3.3 V die, unqualified, no
  access control → CONDITIONAL. Ed25519 verify est. 3–6 KB
  exceeds reserve margin → relocation/imem decision required.
  Impact estimates labelled.
- Product (provisional): single-phase direct GF180, Class 1
  target not claim, 230 V/50 Hz/10(60) A evaluate, active
  billing, reactive informational, DLMS/COSEM, load-switch.
  D1–D9 updated, obsolete multibit/cal/reactive removed.
  Shunt vs CT table (hybrid shunt-phase+CT-neutral candidate).
  Standards editions only: IS 16444 Pt1:2015 reaff.2020 4 amdt
  (Amdt4 Aug2026 secondary—verify at purchase), IS 15959
  Pt1:2011 Amdt6 / Pt2:2016 Amdt3, IS 13779:2020, IEC
  62052-31:2024 Ed.2, QCO 2023 S.O.3154(E). No limits invented,
  no purchase. R-EN 0.454% vs proposed 0.5% conditional.

## E. Evidence classification
Measured CP004: ADC MC/sweeps (behavioural), FW fault injection/
regressions/stack paint, synth/STA current RTL, cap CC geometry
self-check. Inherited: AFE power, OTA/bandgap schematic, cap
ratio, PDN tie, R-EN budget. Estimates labelled: security impact,
shunt/CT, RAM options (not needed), slew/flicker proxies.
Blocked: Magic/KLayout DRC/LVS/PEX, flicker corner, OTA noise
equivalence, standard limits, crypto auth, EM/IR.
Superseded marked: offset-locking collapse, multibit 96.9%,
chopping-only-fix, CP003 stack 784 B, CP003 env FULL PASS carryover.

## F. Defects
D-15 reopened (FW-01) then CLOSED w/ D-20 auth limit. D-21 stack
CLOSED (212 B margin). D-22/D-23 addressed (HPF fix; STA pending).
D-05 REOPENED (apt wiped). New: D-26 OTA white-noise equivalence +
flicker corner (ADC margin 6 dB vs 0.6 dB undecided), D-27
sampling switches/level shifters NOT_STARTED, D-28 creep-Q
accumulation, D-29 overlay provisioning rewrite (13 images,
base 0x4B80) + Ed25519 imem relocation. D-01 residual amplitude
freeze, D-02/D-06/D-09/D-14/D-16/D-17/D-20/D-24/D-25 remain.

## G. Resources
3 parallel bounded streams; ADC 405.5 s, FW regressions bounded,
analog/PD synth/STA bounded; no long DRT, no transistor campaign.

## H. Owner decisions / next task
(1) Apt-layer EDA restore approval → Magic/KLayout DRC/LVS/PEX,
cap CC + resistor qualification. (2) ADC spec freeze: amplitude
(201 mV pass / 20 mV fail), pass-rate, DC — retain 1-bit.
(3) Transistor SC-loop noise + flicker sim (D-26) before margin
claim. (4) RTL freeze declaration (post HPF fix) → bounded
routing campaign A0–A4 current netlist. (5) Product baseline +
licensed standards purchase. (6) ROM vs eFuse root-of-trust +
Ed25519 relocation/imem. Stop CP004; no fabrication/procurement/
irreversible change without owner approval.
