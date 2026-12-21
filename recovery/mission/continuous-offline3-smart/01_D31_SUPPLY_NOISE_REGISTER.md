# 1 — D-31 supply-noise spectrum assumption register + backwards PSRR budget

Offline only. No deck run, no spectrum measured, no PSU/LDO chosen.
Labels: [M] measured in existing record · [E] estimate/derived with
stated assumptions · [P] provisional proposal, owner to ratify ·
[U] unknown. **No spectrum below is a fact.** Every spectral shape is
[P] (a scenario to test against) or [U] (to be supplied by PSU/board
data); the register exists so a future PSRR number cannot silently
inherit an invented rail.

## 1. What is actually known [M]

- D-31 Major, open: DAC divider on VDD, ~1.0× input-referred, no
  supply spectrum [M DEFECT_REGISTER / C6 plan].
- Bandgap line sensitivity +17 mV/V DC [M]; AC PSRR(f) unmeasured [M].
  Vref 1.2162 V tt, TC ±29 ppm/K, 0.431 mW tt [M offline2-01].
- OTA (C05) PSRR 109/98/58 dB at 100 Hz/10 kHz/1 MHz [M LAYOUT_IP_NEXT
  §2.2] — OTA-only path, not AFE-total.
- R-EN supply row derived 0.28 %/100 mV, PSU ±11 mV allocation
  [M C6, derived — re-derive before use, do not cite as measured].
- Vcm ripple 32 mVpp in afe3 tran, short-window caveat [M C6];
  divider 105 µA + 90/45 pF decap; buffered Vcm rejected once on
  PPA/ringing [M].
- DC/large-signal supply sensitivity is proven real: nb
  supply-tracking, Rnb −20 % + ff+V3.6 FAIL [M Day-2]; REG C05 deletes
  the resistor-tolerance class, deterministic PASS / MC FAIL retained.
- AFE anchors for budgeting: OTA noise density integral ND 4.72 µV
  [M C6]; SNDR f0 87.45–88.33 dB (C05), fnoicor=1 78.26–79.40 dB FAIL
  retained, 20 mV 67.40–68.28 dB FAIL retained [M MC-contract §4].
- Signal/band anchors: 201 mVpk test amplitude, 500 Hz metrology
  band, fs 819.2 kHz, OSR 128 [M ADC_SPEC]. 85 dB total-noise
  equivalent at 201 mVpk sine = 142.1 mVrms/10^(85/20) ≈ 8.0 µVrms
  [E arithmetic]; RSS remainder after ND 4.72 µV ≈ 6.4 µVrms [E] —
  that remainder must also cover flicker, comparator, switches
  (D-27), and supply; it is **not** a supply allocation.

## 2. Assumption register (each row: status, owner of truth, expiry)

| # | Assumption | Value / form | Label | Source of truth needed | If wrong |
|---|---|---|---|---|---|
| S1 | Rail DC range at die | 3.0–3.6 V corners tested; nominal 3.3 V | [M] corners / [U] product range | PSU/LDO spec (owner) | Corner set re-opens |
| S2 | Rail DC allocation | ±11 mV | [M-derived, re-derive] | R-EN derivation audit | Gain-error row rescales linearly |
| S3 | 50 Hz + harmonics ripple amplitude | — | [U] | Board PSU design/measurement | In-band additive term unbounded |
| S4 | SMPS spur frequency/amplitude | — | [U] (PSU undecided) | PSU topology choice | Alias term (§3) unevaluable |
| S5 | Broadband rail noise density | — | [U] | LDO/PSU datasheet + board | Integrated term unevaluable |
| S6 | Digital load-step spectrum (phi clocks, CPU, LCD, relay) | — | [U]; on-die join of analog/digital rails open [M offline2-03] | PDN/EM-IR + activity model | Self-noise term missing; decap sizing [U] |
| S7 | Scenario A (test vector only): 10 mVrms single spur, swept f | 10 mVrms | [P] | Owner ratifies as test, never as spec | Results are sensitivity, not compliance |
| S8 | Scenario B (test vector only): 1 mVrms in-band spur | 1 mVrms | [P] | as S7 | as S7 |
| S9 | Supply allocation of AFE error budget | 2 µVrms input-referred in-band+aliased | [P] | Owner sets from §3 table | PSRR requirement moves 6 dB per 2× |
| S10 | Package/board transfer PSU→die (bondwire, decap, ESR) | unity | [P, known-false at HF] | Package + board model [U] | HF PSRR requirement overstated/understated |
| S11 | Standards EMC/supply-disturbance limits | — | [U] D-06 licensed texts blocked | Licensed IS/IEC text | No compliance claim possible |

Rule [P]: any future PSRR claim must cite register row IDs + labels;
a claim citing S7/S8 must be worded "sensitivity under scenario",
never "meets supply spec". Register rows expire when PSU/LDO/package
is chosen — re-issue, do not edit history.

## 3. Backwards derivation method [P method, E arithmetic]

Work from the AFE error budget to a required rail, never forwards
from an assumed rail to a comforting error number.

1. **Split error types first** (they budget differently):
   additive input-referred err_add(f) (Vcm/DAC common shift, OTA/
   bias PSRR, comparator delay modulation) vs multiplicative gain
   err_gain = k_g·ΔVDD (DAC spacing / Vref scaling; R-EN row
   0.28 %/100 mV [M-derived] lives here) vs DC operating-point shift
   (nb tracking class, already gated deterministically). Summing
   these into one "PSRR dB" is the D-31 analogue of the MC-contract
   composition defect — keep three rows.
2. **Additive row:** err_add,rms² = Σ_paths ∫|H_i(f)|²·S_VDD(f) df
   over 0–500 Hz **plus alias images** |f − k·819.2 kHz| ≤ 500 Hz
   (SC sampling folds spurs near fs harmonics in-band [E mechanism];
   H_i must therefore be characterised to ≥2·fs, not just in-band).
   Paths i: (a) DAC divider/Vcm, (b) bandgap Vref, (c) OTA+bias
   nb/pb, (d) comparator pb_t1/pb_t2, (e) switch gate-drive (D-27
   dependent), (f) substrate/digital [U] [M C6 path list].
3. **Required PSRR** for a single-spur scenario:
   PSRR_req(dB) = 20·log10(Vspur,rms / alloc). With alloc [P]:

   | alloc [P] | 1 mVrms spur | 10 mVrms spur | 11 mV (S2, if AC) | 100 mVrms |
   |---|---:|---:|---:|---:|
   | 1 µVrms | 60.0 dB | 80.0 dB | 80.8 dB | 100.0 dB |
   | 2 µVrms (S9) | 54.0 dB | 74.0 dB | 74.8 dB | 94.0 dB |
   | 3 µVrms | 50.5 dB | 70.5 dB | 71.3 dB | 90.5 dB |

   [E arithmetic.] Reading against [M] anchors: OTA-only PSRR
   109/98 dB at 100 Hz/10 kHz clears every row above; 58 dB at
   1 MHz clears only the 1 mVrms/2 µV row — and 1 MHz is inside the
   alias-relevant range (fs 819.2 kHz), so HF spur amplitude (S4/S6
   [U]) is the binding unknown, not in-band PSRR. The DAC-divider
   path at ~1.0× [M] clears **no** row: a 2 µVrms allocation needs
   the divider-referred spur itself ≤2 µVrms, i.e. either the rail
   is that quiet at alias frequencies [U], decap/divider filtering
   provides the missing ~74 dB at 10 mVrms scenario [U — 90/45 pF
   decap transfer unmeasured], or buffered/filtered Vcm returns as
   an owner architecture decision (rejected once [M]; revisit only
   on this evidence). This is a conditional statement about
   scenarios, not a FAIL claim about a real rail.
4. **Gain row:** err_gain(%) = 0.28 %/100 mV × ΔVDD [M-derived,
   re-derive]; S2 ±11 mV ⇒ ±0.031 % [E] — inside a Class-1-class
   budget only if the licensed limit (S11 [U]) and other gain terms
   (cap mismatch, Vref TC ±29 ppm/K [M]) leave room; do not book.
   AC gain modulation at 50 Hz sidebands: [U], needs H_b(f) from §4.
5. **DC row:** already gated by deterministic corner rows
   (ss+V3.0 / ff+V3.6); no new budget, but REG adoption (HOLD)
   changes which bias path carries it — re-run identical-condition
   if adoption ever lands.

## 4. Bounded proposal D31-1 (NOT approved, owner-gated)

Refines C6 ≤24-deck sketch; execution needs its own approval.
- **Budget: max 22 ngspice decks** = 15 AC (3 corners tt/ss/ff ×
  5 configurations: combined AFE, DAC/Vcm path only, bandgap only,
  OTA+bias only, comparator only — path isolation by ideal-source
  substitution, substitutions recorded per deck) + 3 transient
  (tt/ss/ff, scenario spur at owner-chosen f from S7, amplitude
  labelled [P]) + 4 contingency (infra/extraction failure only).
  Frequency sweep 10 Hz–2 MHz minimum (alias coverage), log steps
  stated in deck header.
- **Acceptance [P]:** H_i(f) table per path/corner [M from decks];
  additive bound computed for S7/S8 scenarios and labelled
  scenario-sensitivity; gain-row k_g re-derived; register rows
  S3–S6 remain [U] unless owner supplies PSU data — a PASS here is
  "paths characterised", never "D-31 closed".
- **Stop rules:** divider path alone exceeds S9 allocation under
  S8 (1 mVrms) at any alias frequency ⇒ stop, report, buffered-Vcm
  revisit is an owner architecture decision, not a deck-local fix.
  Path-isolation substitution changes DC operating point >5 mV on
  nb/pb/Vcm ⇒ that path row BLOCKED, others continue.
- **PPA:** zero circuit change proposed; any fix (buffer, decap
  area, LDO) is a separate owner-gated proposal with PPA table.
- Unspent decks expire; no carry-over; does not consume B151/A2-207
  (both NOT approved) or any prior budget.

## 5. What this does not do
No spectrum asserted, no PSU/LDO selected, no D-31 closure, no
SNDR-margin claim (fnoicor=1 and 20 mV FAILs retained), no
compliance claim (S11 [U]).
