# GF180 smart-meter RECOVERY Checkpoint 004 — Analog / PD / Security / Product stream

Date 2026-12-20. Resume CP003 (69e7c65 per parent; CP003 report base
ae5d80d). Scope owned: `recovery/cp004_analog_pd/` + `adc/layout_cp004/`.
No fw/, rtl/, cp004_adc/, cp004_fw/ edited. No git push. No ADC closure,
PD closure, compliance or tapeout readiness claimed. 85 dB SNDR
disposition unchanged (owner measurement freeze pending, CP003 §H).

## 0. Executive classification

| Area | Classification | One-line basis |
|---|---|---|
| Analog electrical (schematic) | CONDITIONAL | Blocks meet individual specs at tt/ss/ff + mismatch MC; switches/level-shifters not yet transistor-designed |
| Analog layout | BLOCKED (tool) + NOT_STARTED (blocks) | env_check FULL FAIL today (Magic libGLU, KLayout binary absent — apt layer wiped again); only primitives + cap arrays exist |
| PD / routing | BLOCKED on RTL freeze declaration; NOT closed | Current RTL synthesizes + pre-PnR STA passes all corners (CP004 measured); preserved route is stale; DRT convergence unproven (259@iter4 historical, 231 UNVERIFIED) |
| Security | FAIL for production (prototype-grade), plan ready | CRC-only boot+overlay, keys in external NOR; authenticated design exists (CP002) unimplemented; eFuse macros exist in open PDK but 5 V-domain, unqualified |
| Product | CONDITIONAL provisional baseline | Single-phase direct, Class 1 *target* (not claim), R-EN 0.454% vs proposed 0.5% conditional; licensed limits still BLOCKED |

EDA env today (`logs/env_check_cp004.log`): core 9/9 PASS (python,
ngspice, OpenROAD, yosys, netgen, iverilog, cc, PDK gf180mcuD rev
354ca965 verified); **magic FAIL** (`libGLU.so.1: cannot open shared
object` in workspace magic tclmagic.so), **klayout-drc FAIL** (binary
absent), verilator/ruby/xschem absent. This is D-05 recurring: apt
layer does not survive VM restart; restore is approval-gated
(`recovery/cp002/eda/scripts/restore_apt_layer.sh`). All Magic/KLayout
layout work below is therefore BLOCKED precisely on that restore, not
on design. CP003's FULL PASS does not carry over.

PPA anchor unchanged: die 3.3×3.3 mm, logic ~1.03 mm², SRAM
3.109 mm², AFE keepout 0.33 mm², AFE 4.77 mW tt.

---

## 1. ANALOG — per-block flow readiness

Legend: PASS = evidence in workspace meets stated internal spec;
CONDITIONAL = evidence exists with named gap; FAIL = measured against
spec; BLOCKED = cannot proceed (tool/gate); NOT_STARTED.

| Block | Interface | Equations / design | OP / PVT | Noise | Mismatch | Layout constraints | Custom layout | DRC | LVS | PEX | Post-layout compare |
|---|---|---|---|---|---|---|---|---|---|---|---|
| OTA (ota_fc_v3, x2/ch + servo) | PASS | PASS | PASS | CONDITIONAL | PASS (σ1.23 mV) | CONDITIONAL | NOT_STARTED | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| SC integrators Int1/Int2 (networks) | PASS | PASS | PASS | CONDITIONAL | CONDITIONAL | CONDITIONAL | NOT_STARTED | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| Sampling switches | CONDITIONAL | NOT_STARTED | NOT_STARTED | NOT_STARTED | NOT_STARTED | NOT_STARTED | NOT_STARTED | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| Comparator (double-tail) | PASS | PASS | PASS | CONDITIONAL | PASS (σ0.72 mV) | CONDITIONAL | NOT_STARTED | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| Reference/bias (bandgap+bias_gen+divider) | PASS | PASS | PASS | NOT_STARTED | CONDITIONAL | CONDITIONAL | NOT_STARTED | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| Cap arrays (Int1) | PASS | PASS | n/a | CONDITIONAL (kT/C) | FAIL* (not qual.) | PASS (plan) | CONDITIONAL (CP004 geom.) | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| Resistors (poly) | PASS | PASS | CONDITIONAL | n/a | CONDITIONAL | PASS (plan) | NOT_STARTED | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| Level shifters / phi drivers | CONDITIONAL | NOT_STARTED | NOT_STARTED | NOT_STARTED | NOT_STARTED | NOT_STARTED | NOT_STARTED | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| 1-channel ADC (sd_mod2) | PASS | PASS | PASS | CONDITIONAL | CONDITIONAL | CONDITIONAL | NOT_STARTED (gated) | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |
| 3-channel replication (afe3) | PASS | PASS | PASS | CONDITIONAL | CONDITIONAL | CONDITIONAL | NOT_STARTED (gated) | BLOCKED | BLOCKED | BLOCKED | NOT_STARTED |

\* Cap mismatch: nominal ratio evidence only (see §1.6); no Pelgrom/
mismatch qualification of MIM caps exists — FAIL against a
"mismatch-qualified" criterion, not against nominal ratio.

Full AFE integration layout remains gated (M1/owner ADC baseline).
Block layouts may proceed once Magic returns; nothing below starts
full-AFE integration.

### 1.1 OTA / integrators
- Interface: `ota_fc_v3 inp inn out vdd vss pb_tail pb_fold nb_cascn`
  (no pb_cascp/pb_out — diode cascode mirror internal). Single-ended
  out, follower feedback to inn. Bias: Ibias 12 µA unit (tail 96 µA,
  input pair eff. W120/L2 m12, fold 60 µA/side, cascodes W40/L4,
  mirror sources m3 W30, mirror cascodes m12 W120/L4).
- Equations: folded cascode, gain ≈ gm,in·(Rout,n‖Rout,p); settling
  budget 610 ns half-period at fs 819.2 kHz; integrator β≈0.4.
- OP/PVT PASS: systematic offset 0.00/−0.18/0.00 mV tt/ss/ff @CM1.65,
  worst −0.53 mV over CM 1.2–2.0 (OTA_V3_RESULTS). Gain 69.2/68.9/
  69.4 dB, GBW 23.9–24.8 MHz (v3; the often-quoted ~65 dB /
  29–31 MHz is v2, SC_RESULTS — do not mix). PM 33–35° at β=1
  (known item; β≈0.4 integrator verified). Settling 100 ppm ≤96 ns.
  Thin margin: ss left-cascode na−nd1 = 63 mV — layout/PEX must
  re-check; candidate nb_cascn trim recorded.
- Noise CONDITIONAL: OTA onoise 218 µV rms integrated (5aw), white
  ~15.5 nV/√Hz @1 MHz. No 1/f corner / sampled-noise (aliasing)
  budget vs kT/C yet; behavioural floor is modelled input noise
  (CP003). Close with sampled-noise sim once switches exist.
- Mismatch PASS (schematic): σ offset 1.23 mV tt (1.29 ss / 1.21 ff,
  N=400, par=m corrected), Idd σ1.5 µA. Silicon Pelgrom validity
  UNKNOWN (PDK model unvalidated by us).
- Integrators: Int1 Cs1=Cd1=2 pF, Cf1=4 pF, a1=b1=0.5; Int2
  Cs2=Cd2=0.25 pF, Cf2=1 pF, a2=b2=0.25 (sd_mod2.spice). Coeff.
  error ≤0.25% (v3), step σ≈0.23% MC. Excursions |x1|≤680 mV,
  |x2|≤450 mV behavioural worst-case.
- Layout constraints (to freeze before drawing): input pair
  common-centroid m12 interdigitated + dummies; mirror m3/m12 pairs
  common-centroid; fold/cascode matched pairs symmetric about OTA
  axis; guard rings / substrate ties per PDK; output node (out)
  short, shielded from phi clocks; pb_* bias lines RC-filtered/
  shielded, star-routed from bias_gen; keep OTA away from digital
  south edge and comparator kickback; identical orientation for
  Int1/Int2 OTAs and across 3 channels (gradient tracking).

### 1.2 Sampling switches — the largest analog gap
All modulator sims use ideal switches ron=20 Ω (sd_mod2.spice header;
AFE3_RESULTS limits). No transistor switch exists: no Ron vs Vin,
charge injection, clock feedthrough, leakage, or bottom-plate timing
verification at transistor level. This blocks any silicon SNDR/tone
claim (charge injection was benign 48–52% in CP001 behavioural
injection, but that is not a switch design). Design task (bounded,
ngspice-only, no Magic needed): TG switches sized for Ron·Cs ≪
settling window at ss/hot, dummy-compensated, bottom-plate first-off,
phi/phi_b generation from adc_timing (76 ns dead time), injection
sim vs Vin/CM, leakage at 60 °C vs 2 pF hold. Until then: FAIL/
NOT_STARTED as tabled. Same for Cf reset and DAC-select switches and
15 fF dither caps switching.

### 1.3 Comparator
Double-tail, PMOS input pair W40/L2 m4, diode loads W10/L4, stage-2
NMOS W40/L1 m4 + cross-coupled PMOS W30, precharge; clk2 delayed
76 ns (digital timing). PASS: polarity ±5 mV tt/ss/ff, delay worst
226 ns ss/5 mV inside 381 ns en budget, systematic offset <1 mV,
probit σ0.72 mV, ~22 pJ/decision tt. CONDITIONAL: kickback into
Int2 output not quantified; metastability rate not measured;
input-referred noise not separated. Layout: symmetric latch,
matched input pair common-centroid, shield va/vb, separate supply
decap, distance from Int1 sampling caps.

### 1.4 Reference / bias
Bandgap: opamp-servoed Brokaw, Q1×1 vs Q2×8 PNP 10×10, R1 114/4
ppolyf_u, R2 1072/4, servo ota_fc_v3 at Ibias 3 µA (bias_gen_lp).
PASS: Vref 1.2162 V tt (1.2203 ss / 1.2179 ff), TC ±29 ppm/K
−40..85 °C all corners, line +17 mV/V, startup <30 µs, 0.431 mW tt.
Outputs ibp/ibn 12 µA, icp1 24 µA, icn2 18 µA (corner spread
resistor-dominated, PTAT). Vcm/DAC divider 105 µA shared 3ch +
90/45 pF decap (5ap); buffered-Vcm rejected (ringing, 5x).
CONDITIONAL: servo offset mismatch MC not run (systematic only);
bandgap noise/PSRR at transistor level not measured (supply row in
R-EN is derived: 0.28%/100 mV, PSU ±11 mV allocation); PNP matching
layout (Q2 8× around Q1 common-centroid + dummy ring) not drawn;
mirror mismatch for 6×12 µA bias replicas modelled with ideal
sources in afe3 — production mirror extension not simulated.
Layout: PNP CC array, R1/R2 segmented CC (see §1.7), servo OTA
input pair matched, thermal symmetry (away from relay/driver heat
paths on board, digital hot spots on die), Vref star + decap.

### 1.5 Level shifters / phi drivers
NOT_STARTED: 1.8/3.3 V domain crossing for phi1/phi2/clk2/en/dit
into 3.3 V switches; skew budget generous (76 ns stagger) but driver
sizing into switch-gate + routing load, crowbar, and supply
sequencing are undesigned (TIMING_RESULTS limits). Digital
adc_timing itself PASS (353 checks).

### 1.6 Cap arrays
Evidence: CP003 connected array 127.19×55.99 µm, Magic DRC 0, netgen
LVS PASS, ratio Cf/Cs 2.00020 model / **1.99911 with PEX fringe**
(−0.044%) vs 2.000 — nominal ratio only, **NOT mismatch
qualification** (no cap mismatch model run, no silicon data).
CP004 bounded work (`scripts/make_cap_cc.py`, klayout.db):
common-centroid Int1 array from verbatim CP003 unit cell (2 pF):
Cf diagonal pair (centroid = array centre 77.0,73.4 µm exactly),
Cs/Cd other diagonal (symmetric), 12-unit dummy ring, symmetric
gap-track M4/M5 straps, south ports cs/cd/cf top/bot.
Self-checks PASS: zero same-layer different-net overlaps, min
different-net same-layer spacing 0.6 µm, bbox 154×156 µm =
0.0240 mm² (vs 0.00712 mm² non-CC CP003 array — dummy ring costs
3.4×; 3 channels Int1 = 0.072 mm² of 0.33 mm² keepout).
`adc/layout_cp004/cap_cc_int1.gds` sha256 98d09fc4… (log
`logs/make_cap_cc.log`). Honest limits: **geometry only** — DRC/LVS/
PEX BLOCKED (Magic/KLayout absent); dummy ring untied (floating
dummy is not signoff-acceptable; M3-mesh tie proposed in script,
same-layer M4/M5 mesh would short active straps — measured in
self-check during development); strap parasitics unextracted;
Int2 array (0.25/1 pF) needs a smaller unit cell (PCell regen,
Magic) — do not scale geometry by hand. Bottom-plate (lower
substrate parasitic, CP003: BOT–sub 6.0 fF vs TOP–sub 11.0 fF)
must face virtual-ground node in integrator wiring — recorded,
not yet implemented.

### 1.7 Resistors
CP003 ppolyf_u 4×114 µm primitive DRC0/LVS/PEX PASS. Production
set (bandgap.spice): R1 114/4, R2 1072/4 ppolyf_u; feed 2864/4,
3264/4 and seed 8000/4 ppolyf_u_1k. CP004 fold plan
(`scripts/resistor_fold_plan.py`, log): at 114 µm segment / 8 µm
pitch [assumptions, not PDK rules] R2 = 10 folds 80×114 µm,
seed = 71 folds 568×114 µm / 0.065 mm² (dominant; ppolyf_u_3k
seed remains the area lever). Key finding: R2/R1 = 9.4035 length
units — non-integer, so exact unit common-centroid is impossible
at current trim; segmented option (9×114 + 46 µm trim at centroid,
R1 split 2×57 symmetric) preserves verified trim. ppolyf_u_1k
primitive itself NOT DRC/LVS qualified — first task when Magic
returns, then folded primitive DRC/LVS/PEX. Resistor mismatch/
TC tracking: CONDITIONAL (TC1 −9e-5/K model only).

### 1.8 1-channel / 3-channel ADC
1ch PASS schematic: DC density tt/ss/ff, sine, digital timing,
1.76 mW tt modulator (5w). Processed SNDR (CP003): 91.0 dB median
64/64 @201 mV, 85 dB crossing ≈102 mV, 70.85 dB @20 mV FAIL —
spec amplitude/estimator freeze is owner's (D-17). 3ch PASS:
4.77 mW tt (4.73 ss / 5.03 ff), densities within 1 count all
corners, shared divider/bias scaling measured. CONDITIONAL:
ideal bias replicas, ideal switches, density resolution 6 mV/count,
long-window 3ch density + crosstalk spectrum not done, no layout.
AFE area estimate vs 0.33 mm² keepout: cap arrays (CC Int1
0.072 mm²/3ch + Int2 TBD) + decap ~0.018 + bandgap ~0.075 +
OTAs/comparators/resistors — plausible but unproven until block
layouts exist; do not claim fit.

---

## 2. PD — freeze readiness, bounded checks, routing campaign design

### 2.1 Netlist/RTL freeze readiness: CONDITIONAL (declaration missing)
Preserved PnR run RUN_2026-12-19_20-23-14 is stale: pre overlay
fetch mux (rtl/soc_full.v 2026-12-20) and pre CIC saturation fix
(rtl/cic_decimator.v CP003). Routing it proves nothing about the
current design (CP003 §4, D-25). CP004 froze the candidate set
machine-verifiably: `scripts/rtl_freeze_manifest.py` →
`logs/rtl_freeze_manifest.json` (21 RTL files from pnr/config.yaml
VERILOG_FILES + config/SDC/PDN/make_config, sha256+mtime each).
Only soc_full.v (69356021…) and cic_decimator.v (e191ce46…)
postdate the preserved run; all other RTL ≤2026-12-19. Firmware
stream changes fw/ only and does not affect the netlist (overlay
mux already in). **Freeze is ready to declare** once parent/owner
confirms no further RTL change (incl. metrology_v4 step-wrap
D-22 disposition — if that fixes RTL, freeze after it). No long
DRT was launched on the stale netlist.

### 2.2 Bounded synthesis + STA on current RTL (measured CP004)
`scripts/synth_sta_current_rtl.sh` (logs persisted, exit criteria
met): yosys mapped synth chip_top (GF180_SRAM_MACRO, tt liberty,
flatten) PASS in ~2 min: **36,848 cells incl. 20 SRAM macros,
logic area 1.029 mm²** (sequential 31.8%), netlist
`logs/chip_top_cp004_mapped.v` sha256 67b40641…. Consistent with
~1.03 mm² anchor (+CIC fix cells, +overlay mux absorbed).
OpenROAD pre-PnR STA (chip_top.sdc, ideal clocks, no parasitics)
all corners PASS setup: worst slack tt +60.81 ns, ss_125C/3.0V
+57.09 ns, ff +60.91 ns (100 ns clk; output-path limited).
Hold worst −0.51/−1.08/−0.30 ns is SRAM→SRAM write path pre-CTS
(ideal clock) — not a signoff number; preserved post-CTS hold was
+0.29 ns tt. Classification: synthesis/STA readiness PASS;
multicorner post-route STA NOT_STARTED.

### 2.3 Floorplan / PDN / placement / CTS readiness (preserved evidence)
- Floorplan CONDITIONAL: die 3.3×3.3, core [380,380]–[2920,2920],
  south keepout [380,380]–[2030,580] honoured (0 insts inside,
  5ao), pad ring 89 pads, core inset fixed DRT-0218/GRT edge
  congestion (17,533 → 0, 5aq). GRT usage M2 34.6% / M3 36% —
  global capacity fine; tail is pin-access/PDN shorts.
- SRAM row at keepout edge: macros y=580 exactly on keepout top
  edge, x=380/877/1374/1871/2368 (301.3 wide, ~196 µm channels),
  rows pitch 588 (72 µm horizontal channels), west column abuts
  core edge, **no halo**. CP003 ODB: 347 insts in y575–590 band,
  keepout-edge = 34% of iter4 violations. This is the structural
  tail; halo/row-shift is a campaign variable (§2.4), not yet tried
  on a current netlist.
- PDN CONDITIONAL: SRAM hookup proven (146 VDD + 144 VSS vias/
  macro, 5ay), core-to-pad tie proven (ring 15,057 µm, 48 finger
  straps, checker PASS, 5az). PSM still flags abstract-internal
  shapes (VDD 5,364 / VSS 7,204) — D-11, not a PSM pass. EM/IR
  NOT_STARTED (no activity-annotated power; 70 mW default-activity
  figure is placeholder).
- Placement/CTS CONDITIONAL: density target 35% auto-raises to
  ~47% minimum feasible (keepout+macros shrink free area) — the
  known DRT risk vs 5ac density-35 lesson; repair buffers cut
  6,350→3,593 (5at); CTS NDR root_only; post-CTS STA tt
  +53.5/+0.29 ns preserved. Pin-access congestion localised:
  M2 shorts 74% / Short 73% at iter4 (259 total).

### 2.4 Controlled routing campaign design (not launched)
Identical constraints for every alternative: frozen RTL hashes
(§2.1), same SDC, die/core/keepout, PDN config, DRT_OPT_ITERS=12,
DRT_SAVE_DRC_REPORT_ITERS=1, snapshots on. One variable per run:
A0 baseline (current config); A1 SRAM halo 20 µm + row shift north
off keepout edge; A2 soften south keepout M2/M3 obstruction (allow
M3 crossing, M2 blocked); A3 east-strip density relief / placement
density cap via region; A4 M4/M5 promotion for named tail nets.
Exit criteria per run (bounded): GRT congestion 0; DRT iter0 and
iter1 violation counts + DRC report persisted; stop if iter1 ≥
iter0 (no convergence trend) — do not grind 12 iters on a plateau.
Persist per run: config diff, logs, ODB snapshot + sha256, DRC
reports, STA summary in campaign dir. **Snapshot ≠ router internal
state**: OpenROAD has no true DRT checkpoint restore; split-phase
degrades trajectory (CP002 measured) — snapshots are restart
insurance only, re-baseline at phase boundaries, never claim
259-continuation. 231@iter5 remains UNVERIFIED; 259@iter4 is
historical baseline only.
Acceptance (ultimately, none met yet): 0 DRT violations, 0
unrouted, connectivity clean, multicorner post-route STA setup/
hold ≥0, Magic+KLayout DRC clean (density/fill closed), netgen
LVS clean, antenna clean, density rules clean, EM/IR within
limits. Current classification: **FAIL/NOT_STARTED for signoff;
CONDITIONAL for campaign launch** pending freeze declaration +
Magic/KLayout restore for DRC/LVS steps (routing itself needs
only core env, which passes).

---

## 3. SECURITY plan

Current state (FAIL for production, D-09/D-20): boot A/B slots +
11 overlay images (CP003 count; parallel fw stream is adding more)
authenticated by CRC32 only — **CRC is corruption detection, not
authentication**; overlay code runs privileged; DLMS keys + cal/
energy state in external NOR readable with board access; sec_store
fail-closed provisioning/IC/DRBG logic itself is well tested
(30 checks) but rests on flash secrecy. CP002 Ed25519 design
(`recovery/cp002/fw/AUTHENTICATED_OVERLAY_DESIGN.md`) stands;
below extends it to boot/state/provisioning with measured bounds.

### 3.1 Root of trust / authenticated boot
Overlay signing without boot authentication is moot: flash
attacker replaces resident firmware (boot slot) and owns the
verifier. Boot loader today is a HW FSM (CRC32, A/B seq, fallback).
Options, ranked:
1. **Immutable boot ROM** (metal/stdcell ROM macro, new) holding
   first-stage verify (Ed25519) + pinned public key hash; HW FSM
   loads ROM, ROM verifies boot image, then resident fw verifies
   overlays. Only option with a real root of trust. Cost: ROM
   macro + verify code frozen at tapeout (algorithm agility nil),
   area estimate [estimate] 8–16 KB ROM ≈ SRAM-macro-class area
   if compiled ROM unavailable in open PDK — feasibility TBD.
2. HW FSM + eFuse-pinned key hash + verify in resident fw:
   resident fw still replaceable → detects nothing. Reject as
   authentication (keep as integrity).
3. Secure element / external auth chip: board cost, supply risk.
Recommendation: (1) for production; until then label boot
"integrity-only" in every document. Anti-rollback for boot:
monotonic version floor in eFuse (blow-per-version, limited
count) or sec_store with the caveat that flash rollback of
sec_store itself must fail closed (existing erase-superseded
design helps; whole-flash rollback to a cloned older image
remains possible without eFuse floor — state it).

### 3.2 Overlay authentication (11+ images)
Header v2 OVL2 per CP002: magic|len|entry|slot_id|version|
model_id|payload|Ed25519 sig (64 B) over header+payload.
Slot binding: slot_id in signed data + loader checks expected
slot; model binding: model_id vs provisioned identity (§3.4);
version: per-slot monotonic floor in sec_store, reject below,
raise only after successful authenticated update. A/B copies per
slot required for field update (current single-copy: factory-only
provisioning or brick-on-power-cut for that feature, metering
unaffected by degradation design). Signing: offline HSM, private
key never on device/factory line PC; public key pinned in ROM
(§3.1) — if ROM deferred, pinned in resident image (weaker,
labelled). Verify-then-execute: bounds-check, verify, only then
copy/call; failure = NULL degradation path unchanged. Cache:
verify per load (≤1 KB payload) unless measured latency forces
per-boot bitmap + hash re-check (decision with measurements).
OVL1/CRC-only acceptance must be build-flagged off in production
with assert + negative provisioning test.

### 3.3 State / calibration / energy protection
Meter-state records (gain/phase/creep/energy, CP003) CRC-only:
tampered record with recomputed CRC is accepted today — direct
billing-fraud path. Plan: authenticate each record with
AES-CMAC (HW AES exists) under device key (§3.4), seq + commit-
last retained; or Ed25519 if factory-signed cal only (energy
updates too frequent for signatures — CMAC is right tool).
Protected cal: factory cal write requires authenticated factory
session (§3.5), cal_valid only after MAC verify; energy
accumulators monotonic-check on load (reject decrease beyond
documented reset procedure). Invocation counters/boot_count
already fail-closed — keep, bind records to provisioning seq
(already) + device identity.

### 3.4 Device identity, keys, OTP/secure storage feasibility (PDK-researched)
Open PDK in workspace (`~/workspace/pdk/gf180mcuD/libs.ref/
gf180mcu_re_efuse/`, Apache-2.0, compiler-generated macros):
efuse_async_mem_1x8, efuse_wb_mem_32x8 (222.7×365.8 µm =
0.081 mm², 256 bit), 128x8 (0.170 mm², 1024 bit), 64x32
(0.270 mm²), spi_256x8 (0.311 mm²), 1024x32 (3.75 mm² — larger
than die logic, reject). **All liberty corners are 5 V nominal
(4.5–5.5 V)** vs our 3.3 V die: needs 5 V programming/read rail,
level shifting, pad/PSU decision — not drop-in. No qualification/
reliability/retention documentation in workspace; macro interface
reads out freely (no access control in macro — wrapper must gate
read path: key usable only by CMAC/AES engine, no CPU readback
after provisioning lock bit). No OTP/EEPROM/flash macro, no mask
ROM macro found in open PDK libs.ref. Feasibility verdict:
**CONDITIONAL** — eFuse for identity + key-hash + rollback floor
+ lock bits is plausible (32x8/128x8) pending 5 V rail decision,
wrapper design, programming-current/thermal verification, and
foundry qualification enquiry; bulk key storage in eFuse is
area-prohibitive — store device key wrapped in NOR, unwrap key
(or its hash/commitment) in eFuse. Alternatives: secure element
(board), PUF (uncharacterised on GF180 here — do not invent).
Device ID: eFuse-programmed unique ID + certificate signed by
factory CA; DLMS system title derived/bound to it; provisioning
record MAC-bound to device ID so flash transplant fails.

### 3.5 Factory calibration / provisioning auth + interrupted recovery
Factory flow: authenticated session (challenge-response with
factory credential, per-device), cal coefficients written via
ms_save path + CMAC, readback verify, then lock (eFuse lock bit
disables cal write + eFuse readback + debug). Provisioning
atomicity: write inactive copy → verify MAC/sig → commit byte →
erase superseded (existing sec_store pattern); interrupted
provisioning recovery: torn record fails closed, old record
intact until commit; eFuse programming interrupted = partially
blown bits — design encoding so partial blow reads as
"unprovisioned/locked-out", never as valid alternate identity
(e.g. blow lock/valid bit last, ECC/parity over ID, verify
readback before lock). Recovery procedure: re-provision from
factory state only with physical presence + credential; no
field recovery that bypasses lock. Audit log of provisioning
events in event log (signed seq).

### 3.6 Impact estimates [labelled estimates, to measure]
| Item | Flash | RAM | imem | Time | Power |
|---|---|---|---|---|---|
| OVL2 header+sig per slot | +80 B/slot (2 KB slot unchanged) | +64 B sig buffer | — | — | — |
| Ed25519 verify code | — | ~1–2 KB stack/heap [est] | 3–6 KB [est] — **exceeds 9 B above reserve floor; requires relocation/imem decision (CP003)** | 5–50 ms/verify @10 MHz RV32IMC [est, measure] | negligible (boot/load only) |
| AES-CMAC state auth | +16 B/record | reuse HW AES ctx | ~0.3–0.6 KB [est] | µs/record | negligible |
| eFuse wrapper+ctrl | — | — | ~0.5 KB [est] | program ms/bit-class [TBD] | 5 V rail TBD |
| A/B overlay slots | 2× overlay region (~44 KB) | — | loader +~0.2 KB [est] | — | — |
Stack warning: worst-case stack+IRQ already 784 B vs 732 B (D-21);
verify stack must be budgeted in the RAM decision, not added blind.

Verification plan: CP002 §plan (bit-flip/transplant/rollback/fuzz/
negative-provisioning) + boot-image tamper, state-record MAC
tamper, flash-transplant, interrupted-provisioning fault
injection on simulated NOR, lock-bit irreversibility test.

---

## 4. PRODUCT — provisional baseline + D1–D9 updated

Provisional (owner approval pending): **single-phase, direct-
connected, GF180, Class 1 target (not a claim), 230 V / 50 Hz /
10(60) A to evaluate, active-energy billing, reactive
informational, DLMS/COSEM, internal load-switch interface,
sensor/comms trade open.** R-EN budget **0.454% worst-case vs
proposed internal 0.5% (margin 0.046%) — conditional** on PSU
±11 mV, sensor phase residual ≤0.02°, gain drift ≤0.10%, cal
fixture allocation; not a standards limit. Obsolete CP003
statements removed: multibit 96.9% (retired, feedback-measured),
cal persistence unwired (closed CP003), Q not gain-scaled /
frequency error (fixed 5bc+CP003), SNDR 4.9% as circuit failure
(reframed: estimator defect, processed PASS @201 mV).

- **D1 Direct vs transformer-operated:** direct (provisional).
  Internal CT sensor ≠ transformer-operated product.
- **D2 1φ vs 3φ:** 1φ first product; 3φ = new AFE/pads/PnR.
  Owner confirms target segment/tender.
- **D3 Class:** Class 1 target conditional on licensed tables;
  print no class anywhere yet.
- **D4 Ratings:** evaluate 230 V/50 Hz/10(60) A; freeze Un/Ib/Imax/
  starting/creep policy (creep currently disabled=0, D-14) before
  sensor procurement; programmable gain scaling retained.
- **D5 Sensor:** shunt vs CT, §4.1. Decide with D4+isolation.
- **D6 PSU/clock/cal:** AFE rail ±11 mV [derived], crystal ≤50 ppm
  [derived allocation], cal persistence now wired (CP003) —
  factory fixture uncertainty + holdup trigger (D-24) remain.
- **D7 Billed/claimed:** active + ToU + load profile claim;
  Q/S/Vrms/Irms informational (Q freq-corrected, gain-scaled);
  harmonic energy internal target, droop residual ~3.2% of
  harmonic power at 2.45 kHz [derived] vs unknown standard
  profile. Reactive billing = extra standard/test cost, deferred.
- **D8 ADC spec:** retain 1-bit; freeze measurement point/
  estimator (continuous CIC+droop, coherent 500 Hz), spec
  amplitude (201 mV pass / ~102 mV crossing / 20 mV fail), DC
  treatment, pass-rate. No multibit (retired), no standalone
  chopping (53–58% ideal, collapses with residual), loop redesign
  only if contractual SNDR/THD found in licensed/customer text.
- **D9 Environment/comms/load switch:** indoor/outdoor, temp range
  (−10..60 °C internal assumption), comms physical layer
  (built-in vs plug-in; RF/PLC/cellular open), load-switch rating/
  safety TBD — dropping internal load switch changes IS 16444 Pt1
  applicability itself. Display/prepaid/events/anti-tamper set
  may be imposed by CEA/utility spec beyond BIS.

### 4.1 Shunt vs CT (estimates labelled; no regulatory limits asserted)
| Axis | Shunt | CT (internal) |
|---|---|---|
| Drift | Manganin-class TC low [est]; self-heating at 60 A: 0.72 W @200 µΩ [illustrative] drives gain drift + enclosure heating | Burden+core drift; ratio error current-dependent |
| Phase | ~0 raw, best R-EN margin | 0.1–0.3° raw, current-dependent [mfr literature, CP002]; residual ≤0.02° after cal is the budget risk |
| Noise/signal | mV-level at Ib, needs low-offset AFE (have it); DC-capable, no saturation | Larger signal, saturation under DC-in-AC / fault |
| Thermal | I²R in meter, terminal heating | Low burden heating |
| Isolation | Phase channel at mains potential; neutral channel + comms/display isolation design critical; tamper via neutral/earth paths | Inherent isolation, easier comms safety |
| Tamper | Magnetic tamper largely immune; bypass detection via neutral CT still needed | Magnetic saturation tamper — shielding + detection needed |
| Cost [est] | Element cheap, isolation/thermal engineering cost | CT+shield costlier per unit, simpler isolation |
Derived procurement spec either way [CP002]: total gain drift
≤0.10%, phase residual ≤0.02° over I/T/PF, raw phase in ±2° cal
range, divider ratio TC inside 0.10%. Recommendation unchanged:
decide with D4 rating + isolation architecture; prototype both
only if Imax stays 60 A. Neutral anti-tamper channel may force
CT on neutral regardless — hybrid (shunt phase + CT neutral) is
a legitimate candidate to evaluate.

### 4.2 Standards identification (edition/amendment only; limits BLOCKED)
Web search used for identification only; no numeric limit from
search snippets is used or asserted. Buy current editions with
all amendments; confirm amendment set at purchase.
| Document | Edition identified | Why |
|---|---|---|
| IS 16444 (Part 1) | 2015, reaffirmed 2020, **4 amendments** (BIS programme of work; Amdt 4 established Aug 2026 per secondary reports, transition to Feb 2027 — verify at purchase) | Primary product standard, direct-connected Class 1/2 |
| IS 15959 (Part 1) | 2011, Amendment No. 6 (BIS programme) | DLMS/COSEM companion, static meters |
| IS 15959 (Part 2) | 2016, Amendment No. 3, reaffirmed Jan 2021 (BIS programme) | Smart-meter companion profile |
| IS 13779 | **2020 (Second Revision)**, no amendments listed; 1999 withdrawn 2024 | Referenced/general static watthour requirements — CP003 list updated |
| IS 16444 (Part 2) / IS 15959 (Part 3) | 2017, 1 amendment each | Only if transformer-operated variant |
| IEC 62052-11 / 62053-21 | 2020 editions (CP002) | General + active-energy class requirements if IEC/export invoked |
| IEC 62052-31 | **2024 Ed.2** (IEC webstore; replaces 2015) | Product safety — CP003 "only if claimed" updated: identify now, buy if safety cert. route chosen |
| IEC 62053-23/24, 62056 series, 62059 | as invoked | Reactive claim / DLMS base / dependability, conditional |
| Smart Meters (Quality Control) Order 2023 | S.O. 3154(E) 14 Jul 2023, Gazette 17 Jul 2023 | Compulsory BIS Standard Mark Scheme-I for IS 16444 Pt1/Pt2 (export exempt) — regulatory route, verify current text |
| CEA functional/technical spec + utility tender | owner inputs, not retrieved | May impose comms/prepaid/event/SNDR beyond BIS; decides D8/D9 |
Also: BIS product manual PM/IS 16444 (certification procedure),
IS/IEC 62056-5-3/-6-1/-6-2 adoptions identified in BIS programme.
Safety/perf/regulatory identification done; clause-level limits,
EMC/climatic/insulation levels, RTC accuracy, starting/creep
limits all remain BLOCKED on licensed text. No purchase made.

---

## 5. Defect-register updates proposed (parent to apply)
- D-05 REOPENED: env_check FULL FAIL 2026-12-20 CP004 (magic
  libGLU, klayout absent). Restore approval-gated.
- D-04 partially closed CP003 (primitives+cap LVS/PEX); block-level
  LVS/PEX still open, now tool-blocked again.
- D-01/D-17: residual = owner measurement freeze (unchanged).
- D-02/D-25: freeze candidate hashed CP004; campaign design ready;
  convergence unproven.
- D-09/D-20: security plan §3; eFuse 5 V feasibility conditional.
- New candidate: sampling switches + level shifters undesigned
  (analog gap, §1.2/1.5); dummy-ring tie + Int2 unit cell (§1.6);
  R1/R2 non-integer ratio (§1.7).

## 6. Next steps (bounded, in order)
1. Owner/parent: restore apt layer (approval) → env_check FULL;
   declare RTL freeze (after D-22 disposition) → routing campaign
   A0–A4 (§2.4); freeze ADC measurement spec (D-17); approve
   provisional product baseline + standards purchase list.
2. Analog (ngspice, no Magic needed): transistor sampling switches
   + injection; level shifters; bandgap servo mismatch MC; PSRR.
3. Analog layout (after Magic): ppolyf_u_1k primitive, folded
   resistors, Int2 unit cap, dummy-tie M3 mesh, OTA/comp/bandgap
   block layouts with DRC/LVS/PEX + post-layout compare. Full AFE
   integration stays gated.
4. Security: measure Ed25519 verify size/cycles on target build;
   ROM vs eFuse root-of-trust decision; CMAC state auth design.

## 7. Files
- This report: `recovery/cp004_analog_pd/ANALOG_PD_SECURITY_PRODUCT_CP004.md`
- `logs/env_check_cp004.log`, `logs/rtl_freeze_manifest.{json,log}`,
  `logs/synth_chip_top_cp004.log`, `logs/chip_top_cp004_mapped.v`
  (sha256 67b40641…), `logs/sta_chip_top_cp004_{tt,ss,ff}*.log`,
  `logs/make_cap_cc.log`, `logs/resistor_fold_plan.log`
- `scripts/rtl_freeze_manifest.py`, `scripts/synth_sta_current_rtl.sh`,
  `scripts/make_cap_cc.py`, `scripts/resistor_fold_plan.py`
- `adc/layout_cp004/cap_cc_int1.gds` (sha256 98d09fc4…, geometry only)
