# AUTONOMY-013 Research Matrix — AEIC reusable platform

Context unchanged: SMIC180 two-stage op-amp MVP, 18-sprint roadmap,
Sprint 12 active, Sprint 13 not started; GF180 smart-meter SoC is the
validation platform. URLs below are only those returned verbatim by
web search in this task; everything else is marked NOT_VERIFIED and
carries no URL. Internal evidence paths are relative to
`project/meter/recovery/`.

## Qualification levels (honest)

- **Level 1 — analytic/screening:** equations, LUT lookup, constraint
  propagation, claim audit. This delivery. Catches infeasibility and
  bookkeeping defects; proves nothing about a transistor circuit.
- **Level 2 — simulated:** ngspice corners/MC/noise on the real deck.
  Existing mission work (chopper/PGA/OTA) sits here, with retained
  FAILs (fnoicor=1 flicker, 20 mV, excursion rating).
- **Level 3 — physical:** layout + DRC/LVS/PEX + post-layout sim.
  Reached only for small mirror/reference cells (Missions 003–007);
  KLayout foundry DRC BLOCKED, AFE fit unproven. Nothing in
  AUTONOMY-013 raises any block's level.

## Matrix

| Topic | Source | License | Applicability to AEIC/GF180 | Limits | Implementation here | Verification |
|---|---|---|---|---|---|---|
| GF180MCU open PDK | https://github.com/fossi-foundation/open-pdks ; http://opensource.googleblog.com/2022/08/GlobalFoundries-joins-Googles-open-source-silicon-initiative.html | Apache-2.0 (per search results) | gf180mcuD is the smart-meter target; LUT + all decks use it | Open PDK ≠ foundry sign-off PDK; rating/flicker model questions (fnoicor, excursion) unresolved with foundry — send not authorized | Agent 3 reads CP008 LUT (`cp008-integration/lut/`, 40,986 pts, gf180mcuD rev in `lut_meta.json`) | LUT query test asserts 40,986 rows; no-extrapolation abstention test |
| ALIGN analog layout | https://github.com/ALIGN-analoglayout/ALIGN-public ; https://arxiv.org/pdf/2008.10682 | NOT_VERIFIED (not shown in search results) | Netlist→GDS analog P&R; candidate for AFE layout feasibility (P0) | No GF180 PDK abstraction verified here; sky130 support claimed by third parties, GF180 NOT_VERIFIED; heavy C++/ILP deps | Not integrated; Agent 6 only checks area/matching of a proposed ledger | None — spike required before any claim: one mirror cell, Magic DRC + netgen LVS vs hand cell |
| OpenFASoC / Glayout | https://github.com/idea-fasoc/OpenFASOC ; https://openfasoc.readthedocs.io/en/latest/notebooks/glayout/glayout_opamp.html ; https://pypi.org/project/glayout/0.0.4/ | OpenFASoC Apache-2.0 (per search); Glayout package license NOT_VERIFIED separately | Glayout lists sky130 + gf180 generators (diff pair, mirror, two-stage op-amp) — directly relevant to SMIC180 MVP topology and GF180 cells | Generator DRC-clean claims are upstream claims, not verified on our GF180 deck; MappedPDK rules may differ from open_pdks gf180mcuD | Not integrated; sizing Agent 4 output is the input such a generator would need | None — spike: generate diff pair on gf180, run our Magic DRC/LVS, compare area vs hand layout |
| ngspice | NOT_VERIFIED (no URL fetched this task; local binary used throughout missions, version in LUT meta) | NOT_VERIFIED | Level-2 evidence engine for every analog claim | Convergence/timestep failures seen (T19/U18/UG19); no PSS/Pnoise qualification for chopped noise (CHOPPED_NOISE_BLOCKED) | Not invoked by these agents; Agent 5 audits its outputs | Existing mission decks/logs; Agent 5 recomputation tests |
| Magic (DRC/PEX) | NOT_VERIFIED | NOT_VERIFIED | Level-3 DRC/extract for mirror/reference/chop cells | Magic DRC ≠ foundry DRC; cap/R PEX fidelity limited | Not invoked; Agent 9 treats "Magic clean" and "foundry clean" as different claims | Mission 003–007 cell evidence; seeded DRC claim controls |
| KLayout (foundry DRC) | NOT_VERIFIED | NOT_VERIFIED | Intended foundry-deck DRC | Deck crashes / privileged install blocked — BLOCKED, never PASS | Agent 9 seeded control: deck_completed=False ⇒ DEFECT | Negative-control test |
| netgen (LVS) | NOT_VERIFIED | NOT_VERIFIED | LVS for physical cells | Unique-match LVS on small cells only so far | Not invoked | Mission cell evidence |
| gm/ID methodology | Internal: CP008 LUT + equation registry (36 eqns after CP008); external text NOT_VERIFIED | n/a (method) | Agent 3/4 sizing screen for OTA/PGA input pairs | LUT is W=10 µm, Vsb=0, 27 °C, 3 corners; linear W scaling is a screen; flicker/mismatch not in LUT | Agents 3+4; abstain outside grid | LUT tests; sizing equation tests |
| Chopper / auto-zero | Internal: `mission013/aeic_physical/` KB-CHOP-001..004, Missions 012–016 | n/a | Flicker/offset path for 20 mV SNDR | Ideal-switch PASS invalidated by MOS switches; delayed-branch-chop D PASS with 3.44–3.49 V excursion undispositioned; MC not run | Diagnosis Agent 7 signatures; Qualification excursion control | Seeded sign-flip diagnosis + excursion defect tests |
| PGA (gain ×8, packet servo) | Internal: KB-PGA-001..005, Missions 012–015 | n/a | Raises 20 mV signal ahead of ADC noise | Flicker fnoicor=1 SNDR20 est. FAIL retained; chopped noise blocked | Spec Agent 1 chain; Architecture Agent 2 ranking with hard-fail exclusion | Ranking + noise-chain tests (0.795 µVrms @20 mV/85 dB reproduced) |
| Sigma-delta ADC / SNDR measurement | Internal: CP002–CP004, SM-RECOVERY-008 (rect-FFT estimator defect lesson) | n/a | System spec → noise budget propagation | Provisional 85 dB @201 mVpk, not a customer/regulatory spec; 20 mV FAIL retained | Constraint engine propagation; Verification Agent 5 recomputes SNDR from powers, flags non-coherent FFT | Known-point tests (20 mV→0.795 µV, 201 mV→7.99 µV); inflated-SNDR seeded defect |
| Layout matching / common centroid / Pelgrom | Internal: Mission 003–007 cells; Avt value NOT_VERIFIED for GF180 devices | n/a | Input-pair/mirror matching, area ledger vs AFE keepout | No Avt assumed — Agent 6 abstains on matching claim without it; AFE nominal 0.396 mm² vs 0.33 keepout, fit unproven | Agent 6 pattern symmetry + Pelgrom (only with supplied Avt) + unproven-geometry flag | ABBA pass / AABB fail tests; >25% unproven defect |
| Constraint propagation / infeasibility | This delivery (`constraint_engine.py`) | n/a | SNDR→noise→flicker→geometry→area; nb-window type conflicts | Interval arithmetic only; no nonlinear solver; flicker WL scaling valid only if flicker-dominated (caller asserts) | Versioned schema v1.0, UNKNOWN propagation, quantitative gaps | 22 constraint/propagation tests incl. NaN, cycle, soft vs hard conflict |
| Claim gates R1–R10 / typed auth | Internal: `mission014/mc_aeic/code/r8_gate.py`, `mission015/.../r9_gate.py`, `mission016/.../r10_gate.py`, Mission 002 typed auth | n/a | Independent qualification; deny-by-default reserved gates | Gates audit claims, not circuits; executors not connected to auth | Agent 9 re-implements claim kinds with seeded negative/positive controls run every call; adapter names reserved gates NOT_AUTHORIZED | Controls: 6/6 defect claims caught, 3/3 clean pass (test-asserted) |
| Knowledge registry / CPA | Internal: `mission013/aeic_physical/code/knowledge_registry.json` (14 entries) | n/a | Reuse with applicability limits + invalidation | CPA UNKNOWN — no cost baseline; activity ≠ outcome | Agent 10 validates entries, flags invalidated-cited-as-current, CPA UNKNOWN unless baseline supplied | Registry defect + CPA tests |

## Reuse map (inspected, not duplicated blindly)

- `mission013/aeic_physical/code/agents013.py` — diagnosis/verification
  contracts and seeded 012 cases: patterns extended (Agents 5/7/9),
  code not copied; AFE-fit function superseded by Agent 6 ledger check.
- `mission014–016 mc_aeic*/code/r{8,9,10}_gate.py` — gate style
  (PASS/DEFECT/ABSTAIN, honestly-scoped claims pass) adopted in Agent 9.
- `cp008-integration/lut/` — Agent 3 reads the real 40,986-point LUT.
- Knowledge registry (14 entries, ~17 claimed incl. later additions —
  count verified here as 14 in the mission013 file) — Agent 10 schema
  matches its fields.

## Next spikes (not done here, no claim)

1. Glayout gf180 diff-pair spike → our Magic DRC/netgen LVS (Level 3
   evidence or a recorded negative).
2. ALIGN GF180 PDK-abstraction feasibility check before any install.
3. Flicker coefficient / Avt from PDK models or MC — until then
   Agents 1/6 abstain on those quantities rather than assume them.
