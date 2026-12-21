# C3/C5/C6 continuous prep — smart meter (2026-12-21)

**OFFLINE PREPARATION ONLY.** No architecture implementation, no schematic
or RTL change, no layout drawn, no KLayout install, no freeze signing, no
A0 launch, nothing pushed. Every bounded proposal below needs its own
owner approval (live budget / architecture / spec) before execution.
Industry-standard PPA is the standing priority; product blocks first.

Labels: **[M]** measured/verified in existing files · **[E]** estimate ·
**[P]** provisional acceptance (owner to freeze) · **[U]** unknown ·
**BLOCKED** = cannot proceed without named owner/external input.
Gate area ≠ layout area throughout. SNDR ≥85 dB/500 Hz at provisional
201 mVpk retained unrelaxed [M]; fnoicor=1 FAIL and 20 mV FAIL retained
for all OTA candidates [M] — nothing here relaxes or re-specs them.

## Contents / product priority order
| # | Doc | Task | Why this order |
|---|---|---|---|
| 1 | `C3_SWITCHES_CONTRACT.md` | C3/T5, D-27 | Largest analog gap: ideal ron=20 Ω in every sim [M]; blocks AFE integration and any silicon SNDR claim |
| 2 | `C3_COMPARATOR_CONTRACT.md` | C3/T7 | Exists and passes polarity/delay [M]; noise/metastability/kickback unmeasured — qualification gap, not design gap |
| 3 | `C3_BANDGAP_CONTRACT.md` | C3/T8 | Exists, TC/line/startup pass [M]; noise/PSRR + servo MC unmeasured; feeds D-31 |
| 4 | `C5_OTA_BIAS_LAYOUT_PLAN.md` | C5/T9 | F5 gate 4,474 µm² [M] but AFE layout est. 0.31–0.42 mm² vs 0.33 keepout [E]; fit unproven |
| 5 | `C6_PSRR_CREEP_SECURITY_PLAN.md` | C6/T6 | D-31 PSRR unquantified, D-14/D-28 creep, D-09/D-20/D-29 security ROM — all prep + bounded proposals |

## Shared frame [M]
GF180MCU gf180mcuD; die 3.3×3.3 mm; south AFE keepout 1650×200 µm =
0.33 mm²; logic 1.037 mm²; SRAM 3.109 mm²; AFE 4.77 mW tt (3 ch);
F5 preferred research candidate (production HOLD): OTA+bias 0.5123 mW,
gate 4,474 µm² resistors excluded, SC err 11/11/11 µV tt/ss/ff,
SNDR est. 88.11 dB fnoicor0, PM 31°. Int1 Cs=Cd=2 pF, Cf=4 pF;
Int2 Cs=Cd=0.25 pF, Cf=1 pF. Vcm 1.650 V, Vdac 2.049/1.251 V,
Vref 1.216 V tt. phi dead time 76 ns; comparator en budget 381 ns;
SC residual sampled phi2+530 ns vs +2120 ns in Day-2 harness.
Magic 8.3.715 workspace-qualified; KLayout 0.28.16 deck BLOCKED,
0.30.9 reviewed, privileged install NOT approved. Freeze candidate
verified 33/33 hashes, form UNSIGNED, A0 not launched. 3-hourly job
paused. RD-012 HOLD. Headline CPA unknown.

## Cross-dependencies (do not sequence past these)
- Switches (D-27) gate: flicker AZ/CDS or chop execution, AFE extracted
  sim, silicon SNDR claim. Interface change (phi/comp clocks) ⇒ RTL
  change ⇒ freeze-candidate impact (owner gate).
- Bandgap/bias PSRR measurement is an input to D-31 system PSRR; do not
  close D-31 from OTA PSRR alone (DAC divider path ~1.0× input-referred
  [M register] likely dominates).
- Security ROM/eFuse scope must be decided before freeze confirmation
  or first silicon explicitly scoped integrity-only [M CP006].
- Creep numeric threshold BLOCKED on licensed standards text (D-06);
  firmware mechanism prep can proceed, limit cannot be invented.
- F5 adoption, regulated-bias live budget, flicker architecture/corner
  policy: owner-gated, unchanged by this prep.

## Regression discipline (all docs)
Identical-condition A/B vs named baseline deck; thresholds preserved,
never relaxed to pass; failing-first test before any fix claim;
measured/estimated/provisional labelled per number; negative results
retained; manifest + hashes for any future execution package; no push
without owner approval.
