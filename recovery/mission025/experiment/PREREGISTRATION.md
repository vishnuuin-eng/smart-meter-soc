# Mission 025 — Gate 0/1/2 pre-registration: per-die fixed-code trim actuator

**Status: PRE-REGISTERED DESIGN ONLY. 0 simulations run in Mission 025 part 1,
nothing pushed, no launch authorised by this document.** Production HOLD,
12 blockers open / 0 retired, chopper MC hot FAIL retained. Execution of
Gate 1 + Gate 2 needs its own explicit owner approval naming exactly the
8 launches below; no earlier budget (autonomy016 23/24, mission018/019/024
proposals) carries over. Gate unchanged: |mean|+3σ ≤ 500 µV and max|D| ≤ 500 µV
per corner for any future qualification claim — Gate 2 is **not** such a claim.

## Question

Mission 025 analysis (`../analysis/REPORT.md`): per-die fixed code
(sign+5-bit magnitude, LSB target 25 µV, operating codes −2…+14, clip
[−50,+350] µV) closes the ff gate arithmetically on seeds 101–111
(LOO screens 338.95/352.02 µV, worst |D| 331.82 µV) **iff** a real actuator
delivers ≈code×25 µV with the assumed sign, at both temperatures, without
loading the OTA. Global trim cannot close it (interval gap 196.72 µV);
temperature compensation is not required by this mechanism and span shrink
is **not** predicted — a fixed code is a uniform shift per die, and the
≈630 µV span is centred, not shrunk. (This supersedes the mission024
H_TRACK framing for Candidate A: interaction ≈ 0 is the *desired* outcome
here, not a falsifier.)

Gate 2 therefore tests exactly four actuator properties at nominal:
sign, gain (LSB), temperature stability of the delivered shift
(interaction), and zero-code / max-operating-code loading.

## Gate 0 — isolation proof (0 sims, prerequisite)

No launch of any kind until Gate 0 passes. Frozen decks write raw output to
absolute paths inside the frozen autonomy015/016 trees; those trees must
never be overwritten (mission023/024 isolation plan).

Pass requires all of, with evidence preserved:
1. Private per-attempt view of the output directory (directory-level
   mapping; no placeholder files in the frozen tree).
2. Byte-identical read-only deck inputs, sha256 verified before/after
   (Gate 1 hashes in the table below; Gate 2 parent nominal decks
   `autonomy015/circuit/decks/core125_ff125_nom.spice`
   `ed01827779091faf6f94ae9b79235fcabaf09cb1615cf73b72c54f988ef7d2b1` and
   `core125_ffm40_nom.spice`
   `7a719a1e7d87645f977c52a1a309faa1bb37362b46d0e7dab53f66004a3a1b9a`).
3. Synthetic marker written only in the isolated output, landing at the
   deck's absolute raw path as seen inside the private view.
4. Original-tree hashes identical before/after; writes outside the private
   view fail.
5. PDK resolution identical to frozen deck includes (symlink target +
   readable input hashes recorded; proprietary contents not published).
6. Gate 2 actuator deck diff frozen and hashed **before** any launch:
   the only differences vs the parent nominal deck are (a) the trim
   subcircuit/instances at nd1c/nd2c + shared reference, (b) the single
   code parameter/steering selects. Code 0 vs code +14 decks differ only
   in (b). Any other byte diff voids Gate 2.
7. Cleanup of the private view. Any mismatch = isolation NOT proven,
   baselines stay HOLD, report and stop. No deck output-line change, no
   silent fallback.

Gate 0 approval authorises no simulation, no adoption, no push, no foundry
send, no POR42/Phase B/screen14, no spec/gate relaxation.

## Gate 1 — 4 frozen baselines (diagnostic only)

Byte-identical autonomy016 decks, one attempt each, in this order.
Stored D = mean of stored `pair_avg_uv` (acceptance target; producer-rounded
`D_pair_mean_uv` differs in last digit for s109).

| # | Deck (relative to `recovery/`) | Corner | Seed | Stored D µV | sha256 |
|---|---|---|---:|---:|---|
| 1 | `autonomy016/circuit/decks/pair_core125_s105_ff125.spice` | ff 125 °C | 105 | −572.86 | `00d018712c1eba50bf5558950d325e31f6840fde4307d022fda99b165c743444` |
| 2 | `autonomy016/circuit/decks/pair_core125_s109_ff125.spice` | ff 125 °C | 109 | −548.0125 | `dcca34dd23d0be243756edaf2647539fcb4f3c649a95ec2fdec11140bb6840b3` |
| 3 | `autonomy016/circuit/decks/pair_core125_s105_ffm40.spice` | ff −40 °C | 105 | +38.09 | `cd21457aeef34b8366a2c400896383420dabb818b73cf2646734fc28c6746f15` |
| 4 | `autonomy016/circuit/decks/pair_core125_s109_ffm40.spice` | ff −40 °C | 109 | +86.835 | `470dc05f57a113701ffd263f44f16547b8bda1d86cdfea7c89b9135eb0030ae6` |

Screens (all must hold; seen, selection-biased seeds — never a
qualification sample):
- Extracted D within **±5 µV** of stored D, extractor status OK, 4-pair
  sign pattern consistent with stored `pair_avg_uv`.
- **Both hot extractions |D| > 500 µV** (the FAIL must reproduce; a hot
  "pass" is a failed baseline).
- Deck/log/raw sha256 + ngspice version + extractor hash recorded;
  extractor frozen before launch, no tuning after seeing raw data beyond
  the documented parity flip, disclosed and re-validated on all 4 preserved
  raws — never a 5th launch.

## Gate 2 — 4 nominal actuator launches (only if Gate 0 + Gate 1 pass)

Nominal (mismatch OFF, no seed), FF, Vdd 3.6 V, all else byte-frozen vs
parent nominal deck except the Gate-0-frozen trim diff. Nonzero code is
**+14**, the top of the operating clip: largest delivered shift
(≈+350 µV nominal), hence best gain/drift/loading sensitivity per launch,
and it exercises the clip endpoint actually credited in the analysis.
One nonzero code cannot prove monotonicity/linearity — that is a later,
separate sweep; no such claim will be made from Gate 2.

| # | Corner | Code | Role | Predicted D µV (nominal prior + code×25) |
|---|---|---:|---|---:|
| 5 | ff 125 °C | 0 | hot zero-code loading anchor | −424.40 + L0 |
| 6 | ff −40 °C | 0 | cold zero-code loading anchor | +207.78 + L0 |
| 7 | ff 125 °C | +14 | hot actuator effect | ≈ −74.40 |
| 8 | ff −40 °C | +14 | cold actuator effect | ≈ +557.78 |

Nominal priors: autonomy015 `core125_ff125_nom` D=−424.40 µV,
ripple_pk 0.0156 mV, fold excursion 1.4224 V, power 0.9774 mW,
nb_mean 1.2854 V; `core125_ffm40_nom` D=+207.78 µV, ripple 0.0014 mV,
excursion 1.8204 V, power 0.9778 mW, nb_mean 1.3534 V.
**Pre-registered:** cold code+14 D > 500 µV is predicted and is **not** a
failure — a nominal die would receive code ≈+5, not +14. The 500 µV gate
is not applied to any single Gate 2 row; the screens below are.

Primary estimands (only these decide Gate 2):
- E_hot = D7 − D5, E_cold = D8 − D6 (delivered shift at code +14)
- LSB_hot = E_hot/14, LSB_cold = E_cold/14
- Interaction I = E_hot − E_cold (temperature stability of delivered shift)
- Zero-code loading L0_hot = D5 − (−424.40), L0_cold = D6 − (+207.78)

Screens (fixed now, no post-hoc re-thresholding):
1. **Sign:** E_hot > 0 and E_cold > 0. Either ≤ 0 = FAIL as wired
   (clean inversion is reported as sign-flipped actuator, not passed by
   relabelling; firmware sign handling would need re-registration).
2. **Gain:** 15 ≤ LSB ≤ 35 µV/code at both corners (±40% of 25 µV target;
   analysis §5.1 shows the arithmetic screen survives ±40% slope-calibrated
   and ±20% open-loop). Target band 20–30 µV: outside it but inside
   15–35 = mechanism PASS with mandatory Iu/clip re-derivation before any
   MC spend; outside 15–35 = FAIL for this code map (resize Iu).
3. **Interaction/drift:** |I| ≤ 50 µV (2 LSB; ≈14% of delivered shift).
   |I| ≤ 30 µV meets the Candidate A drift budget; 30 < |I| ≤ 50 = PASS
   with drift budget consumed, stated as such. |I| > 50 = FAIL:
   fixed-code temperature stability not shown.
4. **Zero-code loading:** |L0| ≤ 25 µV (1 LSB) at both corners.
   Larger = FAIL for the as-drawn output devices (leakage/cap redesign),
   regardless of E.
5. **Loading/settling proxies, code+14 vs code 0 same corner:**
   ripple_pk increase ≤ max(10%, +0.5 mV); fold excursion increase ≤ 10%
   and ≤ 1.87 V provisional screen (rating still UNKNOWN — screen only);
   fold plateau present (no collapse); nb_mean shift ≤ 10 mV;
   power increase ≤ 100 µW (estimate at code+14 ≈ +16 µW ref-side [E]).
   Any breach = FAIL/stop, evidence preserved.
6. **Validity:** rc=0, extractor OK, 4 pair averages present with retained
   sign pattern, no clipped/missing cycles. Invalid = FAIL/stop, not a retry.

Gate 2 PASS = screens 1–6 all hold. It proves only: nominal ff actuator
sign/gain/drift/loading at codes 0/+14. It does not prove monotonicity,
per-die σ after trim, ss/tt behaviour, calibration measurement
repeatability (σ_meas ≤ 15 µV requirement, analysis §5.3), 27 °C cal
invariance, noise/SNDR, layout/DRC/LVS/PEX, or qualification. Next step
after PASS would be a separately approved multi-code sweep + fresh-seed
paired MC (unseen seeds, n≥30, criteria unchanged); after FAIL, redesign
under a new pre-registration. Tuning on seeds 101–111 and re-passing them
proves nothing.

## Cap, stop, no retries (hard)

- **Total cap 8 launches** (Gate 1: 4, Gate 2: 4). Gate 0: 0 sims.
  Every launch counts — anchor, failure, interruption, invalid trace.
- **No retries, no contingency, no substitution** into unused slots, no
  seed/corner/code/sizing/timing change mid-sequence, no carryover of any
  earlier budget. A failed attempt is preserved evidence and stops the
  sequence; it does not create a replacement launch.
- Stop at the **first** of: Gate 0 mismatch; deck hash mismatch; absolute
  PDK/raw path not resolvable as frozen; Gate 1 screen breach; launch
  failure/interruption/invalid trace; Gate 2 screen breach; any diff
  beyond the frozen trim diff (Gate 2) or any byte diff (Gate 1).
  On stop: preserve all evidence, report, run nothing further under this
  registration, do not adjust gates/screens/extractor to make it pass.
- Order is fixed: Gate 0 → Gate 1 (#1–4) → Gate 2 (#5–8). Gate 2 launches
  are not spent on an unreproduced baseline or unproven isolation.
- Reserved gates unchanged: POR42, Phase B, screen14, foundry send,
  AFE keepout, sensor freeze, production adoption, freeze signing,
  tapeout. No push is authorised by this document.
