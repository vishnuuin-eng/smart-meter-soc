# Offline smart-meter/IP workstream — slice 3 (2026-12-22, offline only)

Resume point smart 003f770 / AEIC 8173315 (per tasking; not
re-verified by push — **nothing pushed, CURRENT_STATE / TASK_QUEUE /
NEXT_ACTION untouched**). F5 preferred research, REG C05
deterministic PASS / MC FAIL, adoption HOLD, flicker fnoicor=1 FAIL
retained, 20 mV FAIL retained, RTL freeze unsigned, routing 259
violations @iter4 preserved [M] (231 unverified — not cited),
chV startup overshoot reported under G0(i). **B151 and A2-207 are
NOT approved; no live sim/MC run, no freeze signing, no routing, no
install, no spec change in this slice.** Labels [M]/[E]/[P]/[U]
throughout; [P] = provisional proposal for owner ratification.

PPA unchanged: die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm²,
AFE 4.77 mW tt class, FW 14,718 B / 1,666 B reserve, CPA unknown
(human time unrecorded — no CPA number stated).

## Deliverables
1. `01_D31_SUPPLY_NOISE_REGISTER.md` — spectrum assumption register
   (S1–S11, every spectral shape [P] scenario or [U], none asserted
   as fact) + backwards PSRR budget method.
2. `02_CHV_BANDGAP_STARTUP_PROPOSAL.md` — evidence table, ranked
   falsifiable hypotheses H1–H5, bounded proposal CHV-1.
3. `03_ADC_CALIBRATION_FEASIBILITY.md` — B split-contract cal-path
   evidence: HPF absorption, residual/drift arithmetic, FW bytes.

## Key findings
- **D-31:** OTA-only PSRR 109/98/58 dB @100 Hz/10 kHz/1 MHz [M]
  clears backwards-derived requirements for in-band spurs, but
  58 dB @1 MHz sits in the alias range (fs 819.2 kHz, 500 Hz band)
  and the DAC-divider path at ~1.0× input-referred [M] clears no
  allocation row: at a [P] 2 µVrms supply allocation, a 10 mVrms
  spur scenario needs 74.0 dB total [E] — the missing rejection
  must come from rail quietness [U], decap filtering [U], or a
  buffered-Vcm revisit (owner architecture, rejected once [M]).
  Additive / gain (0.28 %/100 mV [M-derived, re-derive]) / DC rows
  must budget separately — same composition-defect class as the
  MC contract. Binding unknowns are SMPS/digital spur spectrum
  (S4/S6 [U]), not in-band PSRR.
- **chV:** C05 overshoot 332/407/375 mV @1 µs (typ/ss/ff) vs five
  supply-fed ≤49.1 mV [M]; REG cuts F5/candB's 0.7–1.4 V ~3×
  without closing [E]; ramp-rate collapse at typ/ss (≤3.4 mV
  @100 µs) plus persistent ff residue (36.6 mV @100 µs, 29.0 mV
  @10 ms) and steady deviation −33…+58 mV [M] ⇒ at least two
  mechanisms [E]: H1 bandgap-servo transient feed (primary),
  H3 static tempco mismatch (ff/steady), H2 loading asymmetry,
  H4 extraction check, H5 startup-escape. Finals in-window, no
  latch [M]; reported defect, startup signoff blocked.
- **ADC cal for B:** energy row already absorbed — mandatory RTL
  HPF (always active [M]) gives P-error sd 0.0003 % at offset
  σ 2 mV precedent [M], vs cold systematic −0.662 mV / σ 0.954 mV
  to absorb [M]. Post-ADC digital cal absorbs mean+random at cal
  conditions (quantisation σ ≤7.9 µV @8-bit [E]) but single-temp
  cal leaves tt→cold drift −0.602 mV [M] and cannot touch in-loop
  pattern-lock/SNDR, headroom, creep, flicker, Int2/comparator
  rows. Cold spec must state its purpose (energy vs DC) and take
  residual+drift form [P]; Y ≪602 µV drift row fails single-temp
  cal honestly. FW cost not the blocker [E]: 0 B HPF-only,
  180–420 B resident FW subtract, 300–700 B overlay factory cal,
  250–600 B temp-comp (blocked on undesigned temp sensor [M] +
  drift-σ [U]) vs 1,666 B reserve / 212 B stack margin [M];
  RTL subtract is freeze-visible. All byte sizes [E] until a
  bounded build measurement; no firmware code changed.

## Exact proposal budgets (all NOT approved, owner-gated, caps not
targets, unspent expires, no carry-over, none consumes B151/A2-207)
- **D31-1: max 22 ngspice decks** = 15 AC (3 corners × 5 path
  configurations, 10 Hz–2 MHz) + 3 transient scenario + 4
  contingency. Stop: divider path alone exceeds [P] allocation
  under 1 mVrms scenario at any alias frequency ⇒ buffered-Vcm
  owner decision. PASS = paths characterised, never D-31 closed
  while S3–S6 remain [U].
- **CHV-1: max 66 decks** = Phase 0 offline audit 0 + Phase 1
  diagnosis 24 tran (3 corners × 2 ramps × 4 configurations,
  baseline reproduction ±20 mV gate) + Phase 2 fix screen 18
  (≤3 fixes × 3 × 2, chV ≤50 mV [P, same limit as five]) +
  Phase 3 verification 18 (9 startup all-ramp + 6 afe3 OP + 3 SC,
  limits unchanged) + 6 contingency. 4 h wall stop/phase [P].
  PASS ⇒ eligible for A1 adoption decision, not adopted.
- **Cal build measurement (if owner picks FW cal): max 4 target
  builds**, 0 RTL change, sizes/stack vs 1,666 B / 212 B [M]
  anchors (cf. S1). HPF-only option needs 0.

## Verdict
PASS (offline): register, hypotheses, feasibility and bounded
proposals documented with [M/E/P/U] labelling.
FAIL retained: REG MC composed + tt σ rows, fnoicor=1, 20 mV,
chV overshoot (reported, ungated), D-31 unquantified, DRT
convergence (259 @iter4).
BLOCKED: adoption (HOLD), B151/A2-207 approval, freeze signing/A0
routing, PSU/LDO/package data [U], licensed standards limits
(D-06), temp-sensor/drift data, headline CPA.
Owner decisions queued: D31-1 budget + supply allocation S9;
CHV-1 budget + chV ≤50 mV limit ratification; B amendment + cold
spec purpose/value + cal option (i)–(v).
