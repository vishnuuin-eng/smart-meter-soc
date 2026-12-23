# AUTONOMY-013 Task D — System integration budgets

**Verdict: no budget closes end-to-end.** Area FAIL (AFE_AREA_LEDGER.md),
FW fits only in isolated overlay form, security CRC-only, POR raw FAIL,
clock/calibration have open architecture items. Numbers below are
[M]/[E]/[P]/[U] labelled; overlapping blocks are flagged — do not sum
rows blindly (shared bandgap/bias is inside several figures).

## 1. Power [M screens, total UNKNOWN]

| Block | Power | Conditions / overlap |
|---|---|---|
| AFE 3-channel | 4.77 mW tt; 1.71 mW one channel incl. shared bandgap | earlier measured baseline; predates chopper/PGA candidates — restatement required |
| Chopper OTA candidate (per integrator deck) | 0.78–0.97 mW (016 clamp+off50: ss−40 0.804, tt 0.893, ff−40 0.977, ff125 0.978, ss125 0.800) | ×3 vs ×6 booking [U] ⇒ 2.4–2.9 mW (×3) or 4.7–5.8 mW (×6) for these OTAs alone if every integrator is this deck — **incompatible with the 4.77 mW AFE figure until reconciled**; ss power +17% restored bias (015) |
| F5 OTA (research candidate) | 0.512 mW | not the chopper candidate; do not mix |
| PGA ×1 | 0.439 mW ss125 / 0.484 mW tt, WL×2 lever zero added power | ideal switches; packet/clock drive [U] small [E] |
| Servo/trim reference | IDD 343.6 µA × 3.3 V ≈ 1.13 mW excl. OUT load, ideal Vref | overlaps bandgap/bias rows; detector crowbar 109 µA disconnected after VALID |
| Digital/SoC, DLMS, LCD, relay | [U] no closed figure in audited sources | — |

Budget action: single-condition power restatement (same corner/supply,
candidate freeze) before any PPA claim; bias-current lever for PGA flicker
is a dead lever [M 016] — do not spend power there.

## 2. Area

Die 3.3×3.3 mm, core [380,380]–[2920,2920] µm, logic ~1.03 mm² class,
20 SRAM macros, AFE south strip (see ledger: nominal+PGA1+chop×3
427.202k vs A usable 297.0k / C usable 420.75k — FAIL both).
C+ 290 µm or D2 two-region are owner renegotiations stealing logic/core
area at ~47% minimum-feasible placement density with DRT unconverged
(259 iter4, M2 192/M3 67, keepout-edge 89, VDD/VSS 117/259) — routability
of any enlarged analog region is [U] until freeze/A0-class evidence.

## 3. Firmware / memory [M builds]

| Quantity | Value |
|---|---|
| Baseline resident | 14,718 B, gate margin +27 B (gate ≤14,745 B = 16,384 imem −10% reserve) |
| Integrated authz/audit/keychange+sec_provision | 16,016 B, margin **−1,271 B FAIL**, reserve 2.25% (012 measured; 838 B host estimate understated, sec_provision 478 B) |
| GET-overlay isolated (013) | **14,708 B, margin +37 B, reserve 1,676 B = 10.23%**, reproducible ×2, 4 payloads ≤1,152 B window, host regressions PASS, fail-closed temporary-failure |
| Still excluded/additive [U] | DLMS dispatch/SET glue, session FSM+lockout, NOR audit policy, bias_valid FW cost, alignment — true need >1,271 B recovered; +37 B margin absorbs none of it |
| Overlay slots | GET_MAIN 0x0CD000 / GET_ONE 0x0CD800 / GET_PROFILE 0x0CE000 / GET_TRUNC 0x0CE800 in isolated copy; production slot allocation from flash ≥0x0CD000 (event/billing reserved) is an owner/product decision |
| Security | **CRC32-only overlay authenticity FAIL**; crypto cluster must not move to overlay before signing; calibration record likewise unauthenticated (flash write ⇒ owns calibration, 008 audit); Ed25519 exceeds reserve, ROM RoT plan open |

FW verdict: isolated PASS, production integration NOT approved/done.

## 4. Clock / timing

- Chop: PGA fchop 102.4→**204.8 kHz** is the flicker-closure lever (016,
  estimate) — system must confirm fchop can move: 015 packet phases
  (charge 0.2–2.2 µs, dump 2.4–4.4 µs) do not fit the 4.88 µs period,
  packet timing re-layout + DAC/switch settling ~1 µs phases unmeasured,
  demod gain@204k 6.67 vs 8.00 outside PSD estimate, ADC fs/chop sync
  relation [U], MOS-switch injection rate ×2, clock drive ≈×2 [E small].
  Fallback if fchop frozen: WL×2+fold WL×4 est. 85.35 dB, +5.682k area,
  needs confirmation deck.
- Chopper branch offset **+50 ns** (016; +300 ns not needed for D, clamp
  required with it; 100 ns skew erodes mp gate stress to 2.909 V ff):
  sequencer must deliver 50 ns class timing from phi/chop clocks [E/U],
  jitter/skew evidence open (R10 timing-cancellation gate: jitter+skew+
  MC n≥30 required for qualified claim; MC currently FAIL σ).
- POR/bias_valid: raw nb overshoot **332–407 mV vs 50 mV limit FAIL
  (6.6–8.1×)**, vref overshoot 2.32–2.73 V vs 1.216 V final (CHV26);
  soft-start Cpg screen preliminary only; zero conversion/relay before
  bias_valid, 20 µs dwell etc. are in the amended POR42 plan —
  **POR42 execution owner-reserved, not run**; no bias_valid in FW/RTL yet.
- Digital timing: post-route STA NOT_RUN (routing unconverged, freeze
  unsigned); CTS/STA closure unproven.

## 5. Calibration

| Item | State |
|---|---|
| Reference trim | trim_rset 128 codes, range 0.80–1.435×Rnom, best-code PVT err −0.864…+0.182% (ideal Vref); fine-step 0.73% vs 0.5% design, quantization ≈±0.44% worst; untrimmed ss/ff −18%/+22% ⇒ trim mandatory; OTP/provisioning path [U] |
| PGA packet compensation | bipolar 10-bit packet DAC + sampled servo PASS screen (015); WL×2 collapses drift in ideal-switch decks — **do not shrink DAC** (MOS switches may reverse trend); per-device/temp calibration mandatory |
| Chopper offset | MC ff−40 σ178 µV, mean+3σ 845 µV > 500 gate FAIL — recentring alone cannot qualify (3σ=535>500); needs σ reduction (upsizing/Pelgrom) and/or offset trim/cal architecture, then fresh MC |
| Metrology gain/phase | R-EN worst 0.387% vs proposed 0.5% internal (not a regulatory spec); bandgap drift + sensor phase dominate, **phase calibration mandatory**; sensor scaling freeze owner-pending (20 mVpk = 28.28 Arms conflict); cal_valid provisioning unwired/authentication FAIL |
| ADC 20 mV / flicker | SNDR≥85 dB provisional target: 20 mV ~70.9 dB FAIL without PGA; PGA lever est. 86.24 dB ss125 fnoicor=1 (016) but CHOPPED_NOISE_BLOCKED — cyclostationary/chopped-noise qualification open; foundry fnoicor query owner-reserved |

## 6. Integration risks (ranked)

1. Candidate freeze absent: chopper (MC σ FAIL), PGA (fchop move + packet
   timing), OTA count ×3/×6, sensor scaling — area/power/clock budgets
   cannot close until frozen. 2. AFE keepout vs DRT geography coupling.
3. POR/bias_valid + security authenticity are product-blocking, not
   paperwork. 4. FW +37 B margin vs unquantified glue. 5. Foundry DRC
   BLOCKED masks real spacing class (995-item precedent).
