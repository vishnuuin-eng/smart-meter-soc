# MISSION013 pga_fw — PGA servo/drift + FW GET overlay

**Verdicts: (1) PGA drift diagnosed as fixed 5.11 fC/cycle charge
pumping (∝fchop, zero static, nominal Vos≈0 — not Cg·Vos, not
leakage). Synchronous charge-packet compensation PASSes the tt
screen (residual 0.40 µV/µs); continuous servo FAILs (signal
suppression + device noise despite bounded DC); periodic reset
and SC/CDS reset FAIL (signal / gain+noise+flicker). Trim/corner
calibration is mandatory for compensation. (2) FW GET overlay
implemented in isolated copy: integrated 14,708 B, gate margin
+37 B, reduction 1,308 B ≥1,271 needed, reproducible ×2, four
payloads ≤1,152 B, host regressions ALL PASS, fail-closed
temporary-failure. Production NOT approved, no push, production
`fw/` untouched. ngspice 12/12 counted.**

Base: mission012 analog+physical_fw (PGA gain 8.000, nd est
0.527 µV, SNDR20 est 86.6 dB tt, servo FAIL drift 514 µV/µs;
FW integrated 16,016 B, gate 14,745, need ≥1,271 B reduction).
Labels [M] measured · [E] estimate · [P] proposal · [U] unknown.

## 1. PGA drift mechanism — diagnosis (7/12 sims)

Cs8p/Cf1p/Csv0.25p, ideal chop/reset switches (MOS chop already
FAIL 012), tt27 unless stated, reset preset 0–2 µs, vin=vcm.

| deck | drift µV/µs | mV/cycle | note |
|---|---:|---:|---|
| d1 base replicate | +523.7 [M] | +5.114 | ripple 5.16 mVpp late cycle |
| d2 fchop/2 (51.2 kHz) | +261.6 [M] | +5.113 | per-cycle charge invariant |
| d3 no chop (static) | 0.0 [M] | 0 | out = vcm exactly ⇒ nominal Vos≈0 |
| d4 vcm +2 mV | +528.4 [M] | +5.160 | common-mode insensitive |
| d5 vcm −2 mV | +517.8 [M] | +5.056 | (n1 follows vcm; differential stays Vos) |
| d6 input-only chop | −1,345 [M] | −13.12 | ripple 155 mVpp — demodulation broken |
| d7 branch-only chop | −291 [M] | −1.71 | ripple 1,337 mVpp — demodulation broken |

Mechanism: fixed charge 5.11 fC/cycle into Cf (equiv. 524 pA),
proportional to fchop, zero without chopping, and nominal
static offset ≈0 rules out classic Cg·Vos input-bias-current
and leakage (012: 1–10 pA negligible). Gate-node means sit
+2.89 mV above the input average [M], consistent with systematic
charge pumping through the large input-pair gate caps coupled
to chopped branch-node swings (na vs out asymmetry), rectified
at n1. Partial-chop isolation is inconclusive (d6/d7 ripple
collapse, preserved as FAIL evidence): full input+branch chop
is required for offset demodulation, so attribution between
input-gate and branch coupling is [U]. Source-reduction options
[P]: smaller input pair (Cg), reduced branch swing, dummy
compensation caps, larger Cf (drift ∝1/Cf, area), lower fchop
(drift ∝f, flicker/alias tradeoff).

## 2. Architecture comparison (5/12 sims, tt)

Sign: +charge into n1 drives out down (012 sv step); compensation
is +524 pA continuous or +5.11 fC/cycle into n1. Behavioral
servo/comp elements are architecture screens, not transistor
designs; their noise is analytic [E].

| arch | residual drift | out offset | ripple | verdict |
|---|---:|---:|---:|---|
| A1 continuous servo (LPF τ=100 µs, Gm=100 nS current into n1, 1 ms) | −0.88 µV/µs late [M] | +4.11 mV mean [M] | 17.2 mVpp excursion, 2.60 late | **FAIL** |
| B1 fixed comp current +524 pA | +4.46 µV/µs [M] | −0.11 mV [M] | 2.54 mVpp | PASS screen, trim-bound |
| B2 SC packet +5.115 fC/cyc (31 fF, 165 mV swing) | **+0.40 µV/µs** [M] | −2.55 mV [M] | 5.30 mVpp | **PASS screen** |
| C1 periodic reset /chop cycle | ~0 [M] | +1.12 mV mean [M] | 4.37 mVpp | **FAIL signal** |
| C2 SC-PGA/CDS, static OTA, 500 Hz 20 mVpk sampled | slope +0.18 µV/µs [M] | −0.27 mV [M] | resid 0.25 mVrms | **FAIL gain/noise** |

Why the FAILs are structural, not tuning:

- **Continuous servo:** DC is bounded, but a linear servo fast
  enough to catch 524 V/s drift within mV has Gm=100 nS ≫ Cf
  susceptance 0.314 nS @50 Hz (ratio 318; 32 @500 Hz) — it
  collapses signal gain [E]. Slowing it trades excursion
  (τ=1 ms ⇒ ~117 mV [E]). Injection-device noise: subthreshold
  524 pA source i_n≈13 fA/√Hz ⇒ nd est ~39 µV [E] via the 1/f
  n1 transfer. Csv-only servo also has finite charge (0.8 ms
  to rail [E], 012 sign/rate FAIL retained).
- **Periodic reset:** bounds DC but reset samples vin, so
  out = −8·(vin−vin_rst): derivative-like, 50 Hz gain collapse,
  5.1% dead time [E].
- **SC/CDS:** sampled gain 7.126 [M] (sign flip vs continuous
  −8; settling/finite-gain), kT/Cs nd est 2.25 µV [E] ≫ budget
  at Cs=8 pF, unchopped flicker. FAIL.
- **Packet comp noise:** kT/C charge noise 0.011 fC/cycle ⇒
  nd est +0.140 µV [E]; total nd est 0.545 µV, SNDR20 est
  86.4 dB [E] (estimate only; CHOPPED_NOISE_BLOCKED,
  SNDR_NOT_QUALIFIED, fnoicor=1 FAIL all retained from 012).

**Trim reality:** residual 5.24 µV/µs per 1% trim error [E];
104.8 mV excursion per 1% over a 20 ms mains cycle. ff125
drift 385 µV/µs (012) vs tt 524 ⇒ fixed tt trim leaves
−139 µV/µs across corner [E]. Compensation therefore needs
per-device/temp calibration or a slow sampled trim servo
(mains-cycle-averaged DC sense, packet-DAC update between
conversions — synchronous averaging notches the signal, unlike
the linear servo). Packet DAC range/resolution, MOS-switch
packet implementation, and drift distribution over corner/MC
are [U] next bounded work. Recommendation [P]: synchronous
packet compensation + sampled trim servo, keep continuous
chopped PGA; do not pursue continuous servo or reset PGA.

Power unchanged 0.483 mW tt in all decks [M] (behavioral comp
elements draw no modeled power; packet switch drive [U]).

## 3. FW GET overlay — isolated implementation

Isolated copy `fw/src/` (production `fw/` untouched; changed:
dlms_hdlc.c/h, main.c, overlay.h, overlay_dlms.h, host-test
hook installs; new: dlms_get.c/h, overlay_get_{main,one,
profile,trunc}.c; authz/audit/keychange/sec_t07.h copied for
the integrated build). Design follows the block-overlay
precedent with one forced difference: a GET phase must never
load another overlay under its own return address, so
`process_get` becomes a resumable state machine
(`dlms_get_main_step`) yielding per descriptor to resident
code, which runs the next phase and resumes it:

- `GET_MAIN` slot 0x0CD000: state machine + desc_len — 804 B [M]
- `GET_ONE` slot 0x0CD800: get_one core — 730 B [M]
- `GET_PROFILE` slot 0x0CE000: profile non-buffer attrs — 508 B [M]
- `GET_TRUNC` slot 0x0CE800: with-list profile truncation,
  yielding each blk_op to resident code — 932 B [M]

Resident keeps GET-request-next, profile-block streaming, blk
orchestration, bounds-checks overlay-supplied offsets before
use, and answers data-access-result 2 (temporary-failure) for
GET-normal/with-list when the GET overlay is absent/corrupt
(loader NULL ⇒ hook −1). Metering and GET-next never depend on
it. Function bodies are verbatim from pre-relocation
dlms_hdlc.c except profile-buffer routing and the state
machine; semantics preserved per regressions below. First
attempt (main+one only) measured 14,946 B — still over gate —
and GET_ONE alone was 1,182 B over the window; the profile/
truncation phase split above is what closes both. Failures
preserved in this report; intermediate builds were diagnostic
only (meas-ld), not counted as gate evidence.

### Size (actual linked, reproducible)

`scripts/build_fw.sh`: mission012 integrated roots (authz/
audit/keychange 15 roots + sec_provision), production flags
incl. -flto, production `soc_fw.ld` **with** the 14,745 reserve
ASSERT, clang 23.1.8. Built twice: elf/bin/hex byte-identical.

| Quantity | Value |
|---|---|
| Integrated (012) | 16,016 B [M 012] |
| **Integrated (013 GET overlay)** | **14,708 B** [M] sha256 `3c0639a0…` |
| Reduction | **1,308 B ≥ 1,271 needed** [M] |
| Gate margin (≤14,745) | **+37 B PASS** [M] |
| Reserve vs 16,384 imem | 1,676 B = 10.23% [M] |
| .bss | 1,852 → 1,868 B (+16 hook/ctx) [M]; stack ASSERT pass |
| Payloads | 804 / 730 / 508 / 932 B, all ≤1,152 window [M] |

Margin is thin (+37 B): still-excluded additive costs from 012
(DLMS dispatch/SET glue calling authz, session FSM + lockout,
NOR audit-medium policy, bias_valid FW) will eat it — this is
gate closure for the measured integrated set, not production
closure. Next size step if needed: sec_provision overlay
(012 est. net 356–408 B) [P].

### Regressions + integrity (fail-closed)

`scripts/run_regressions.sh` — ALL PASS [M]: dlms_host 59 ok,
dlms_assoc 29 ok (incl. glo-GET through the overlay state
machine), overlay_dlms 27 ok, overlay_loader 10 ok, new
get_overlay 10 ok (direct GET, mixed with-list register+
profile-buffer yield, no-hook temp-failure normal/list,
loader −1 temp-failure, GET-next resident error 16 without
GET overlay, corrupt overlay state offsets dropped without
OOB, GET slot CRC-corrupt/oversize images rejected by loader).

### Adoption blockers (owner/production decisions)

1. Slot allocation: GET slots use 0x0CD000–0x0CF000 from the
   event/billing reserve; production allocation (event log
   start moves) is an owner decision.
2. Provisioning must write 17 images (13 + 4 GET); missing GET
   image degrades GET to temporary-failure (fail-closed,
   metering runs) — availability change vs resident GET.
3. Integrity is CRC-only, like all existing overlays; signing
   is the standing production decision (overlay code runs with
   full privilege).
4. Load latency per descriptor (main + one/profile/trunc +
   blk phases over SPI) unmeasured [U]; GET is 9600-baud rare
   path, precedent block phases ~13 ms/load est. (CP002).
5. No RTL/full-chip run of the new slots; host + link evidence
   only. Authz integration into DLMS dispatch still excluded
   (012) — GET overlay does not by itself integrate authz.

## Files

`report.md`, `results.json`, `MANIFEST.sha256`;
`analog/{decks,logs,scripts/run013.py,scripts/run013_arch.py,
ledger.json,results_*.json}` (12/12 ngspice);
`fw/src/` isolated sources, `fw/tests/get_overlay_test.c`,
`fw/evidence/` (soc_fw elf/bin/hex/map, symbols, 4 payload
elf/bin/img + symbols); `scripts/{build_fw.sh,
run_regressions.sh,analyze013.py}`; `logs/{build_fw.log,
regressions.log,*.log}`. Replay: `bash scripts/build_fw.sh`,
`bash scripts/run_regressions.sh`, `python3
scripts/analyze013.py` (analog replay would exceed the 12 cap;
ledger guard refuses). No push.
