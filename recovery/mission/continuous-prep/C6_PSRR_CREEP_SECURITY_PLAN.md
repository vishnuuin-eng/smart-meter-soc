# C6 PSRR (D-31) / creep (D-14,D-28) / security ROM (D-09,D-20,D-29) prep

**Prep only. No sim, firmware, or RTL change. No limit invented:**
numeric standards limits BLOCKED on licensed texts (D-06) [M].

## 1. Supply-noise PSRR — D-31 Major, unquantified [M]
Evidence: DAC divider on VDD ~1.0× input-referred, no supply
spectrum [M register]; bandgap line +17 mV/V DC [M], AC PSRR
unmeasured; R-EN supply row derived 0.28%/100 mV, PSU ±11 mV
allocation [M]; Vcm ripple 32 mVpp afe3 tran (short-window caveat)
[M]; divider 105 µA + 90/45 pF decap, buffered Vcm rejected [M];
OTA nb supply-tracking mechanism measured (Rnb −20% + ff+V3.6 FAIL
[M Day-2]) — DC/large-signal supply sensitivity is proven real,
small-signal in-band bound is what's missing.
Paths to itemise (transfer VDD→input-referred error):
(a) DAC divider Vdac/Vcm direct; (b) bandgap Vref PSRR(f) (C3-3);
(c) OTA PSRR + bias nb/pb routing; (d) comparator pb_t1/pb_t2 +
delay modulation; (e) switch gate-drive/feedthrough modulation
(D-27 dependent); (f) substrate/digital coupling [U].
Equations: err_in(f)=Σ H_i(f)·Vdd(f); in-band (≤500 Hz [M spec
band]) + aliased terms at fs harmonics; energy error via R-EN
sensitivity 0.28%/100 mV [M derived — re-derive, label derived].
Supply spectrum scenarios [P, owner/PSU data BLOCKED]: DC ±11 mV
allocation [M], 50 Hz + harmonics ripple, SMPS switching spur
(frequency/amplitude [U — board PSU undecided]), digital load steps.
Bounded proposal [P owner approval]: ≤24 AC/transient decks —
H_i(f) per path tt/ss/ff, then behavioural roll-up vs ND budget
(OTA ND 4.72 µV [M], 85 dB total ≈8 µVrms [E]). Acceptance: in-band
bound table measured/derived labelled; stop if divider path forces
buffered-Vcm revisit ⇒ PPA/architecture owner decision (rejected
once on ringing [M], revisit needs new evidence).

## 2. Creep / no-load — D-14 Major, D-28 Minor [M]
Evidence: creep threshold disabled (0) in main.c, 0.013 W registers
[M register]; gain/phase/creep/energy flash records exist, cal_valid
defaults [M CP003]; creep-Q accumulation open, characterised
fw-policy, patch proposed not applied [M CP005]; HPF +15-code
positive-DC deadband asymmetry D-23, qualify vs creep [M];
starting/creep policy + numeric threshold unconfirmed — licensed
text BLOCKED (D-06), CEA/utility input owner-supplied [M CP006].
Prep contract [P]: threshold as calibrated parameter (not hardcoded
0), P and Q paths symmetric-or-documented-asymmetric, HPF deadband
interaction bounded in watts at meter scaling [U scaling here —
take from metrology deck], no-load test vectors: zero input +
offset/noise-only, sub-threshold load, threshold±ε, power-fail
persistence of creep state (D-24 holdup interaction [M]).
Acceptance [P]: mechanism tests PASS with provisional threshold
labelled [P]; compliance claim BLOCKED until licensed limit.
Bounded proposal: firmware-only test harness ≤1 bounded batch,
no RTL change; applying D-28 patch = owner-visible fw change with
regression (energy exactness 36M-window precedent [M]).

## 3. Security ROM — D-09/D-20/D-29 Major, production FAIL [M]
Evidence [M CP004–CP006]: CRC32-only A/B boot + 13 overlay
payloads, keys/cal/energy in external NOR; CRC ≠ authentication.
Provisional preference: immutable boot ROM root of trust (verify
code + pinned pubkey hash), 8–16 KB SRAM-macro-class area [E], no
mask-ROM macro in open PDK libs — feasibility TBD, custom layout
likely; frozen at tapeout, no algorithm agility. eFuse
gf180mcu_re_efuse 32×8: 256 bit, 0.081 mm² [PDK data], 5 V nominal
vs 3.3 V die, unqualified, wrapper undesigned; bit budget 240–272
tight/over, 128×8 0.170 mm² [E]. Interim AES-CMAC state auth
~0.3–0.6 KB imem [E]. Ed25519 verify 3–6 KB [E unmeasured] +
1–2 KB stack vs reserve 1,666 B, stack margin 212 B ⇒ resident
imem as-is FAIL [M arithmetic CP006]; imem 32 KB +~2.7 mm² breaks
die/PPA [E]. DLMS security suite0/HLS-GMAC host+RTL verified [M
claim C17] — link security ≠ boot authenticity, do not conflate.
Prep plan [P]: (F) measure verify-only RV32IMC build size/cycles/
stack on target toolchain first (bounded, no commitment [M CP006
sequence F→A, E interim]); ROM feasibility study: custom ROM cell/
macro options in GF180 open PDK, area/timing/DFT estimate [E],
mask-change cost implication owner item; anti-rollback monotonic
store design (eFuse vs sec_store fail-closed [M CP004]); key
provisioning/factory flow + cloning risk (symmetric option);
OVL2 header+sig +80 B/slot ×13 [M] + D-29 provisioning rewrite
designed once after auth format frozen.
Bounded proposal [P owner approval]: step F measurement + ROM
feasibility paper study only; no RTL, no freeze impact. Decision
gate: ROM/eFuse scope before freeze confirmation or explicitly
scope first silicon integrity-only [M] — owner decision, unchanged.
