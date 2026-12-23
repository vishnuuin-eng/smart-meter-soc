# Mission026 — nb_trim_i generator trace (offline, 0 sims)

**Verdict: the real nb_trim_i generator is MISSING from both parent decks.
The integrated decks drive nb_trim_i only from a separate, labelled IDEAL
FIXTURE that is INELIGIBLE for qualification. Nothing here qualifies the
reference current, its tempco, startup, or disable behaviour.**

Labels: [M] file/measured · [E] estimate · [P] proposal · [U] unknown.

## 1. What the candidate requires [M mission025]

`trim_ref_shared vdd vss pb_trim_p nb_trim_i dis_trim_b`:

- `Xref_p pb_trim_p pb_trim_p vdd vdd pfet_03v3 w=0.6u l=6u m=16` — diode
  reference, 16 unit elements.
- `Xref_sink pb_trim_p nb_trim_i vss vss nfet_03v3 w=2.2u l=7.9u m=2` —
  must draw **4.096 µA** (= 16 × 256 nA unit) under gate bias `nb_trim_i`
  from a bandgap-derived shared generator; tempco |ΔI/I| ≤ 5% over
  −40…125 °C including generator [P requirement, U verification];
  Xref_sink geometry must be re-matched to the real generator unit [U].
- `Xref_off pb_trim_p dis_trim_b vdd vdd pfet_03v3 w=2u l=0.5u m=1` —
  `dis_trim_b=0` pulls pb_trim_p to vdd (units off); the generator must
  **simultaneously pull nb_trim_i to vss** so Xref_sink does not fight
  Xref_off.

## 2. What the parents actually contain [M]

Neither `core125_ff125_nom.spice` nor `core125_ffm40_nom.spice` contains
`nb_trim_i`, `pb_trim_p`, or `dis_trim_b` (grep: no matches). There is no
bandgap subcircuit in either deck. The complete top-level bias inventory
(identical in both, ff125 line numbers):

| Line | Element | Role |
|---:|---|---|
| 70 | `Vdd vdd 0 3.6` | ideal supply |
| 71–72 | `Ipb pb_tail 0 12u`, `Inb 0 pb_fold 12u` | ideal sources into bias_x diodes |
| 73 | `Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x` | bias_x; its nb pin tied to `nb_dummy`, **not** used by OTA |
| 74–77 | `Xsrcnb/Rnb 45k/Xdnb/Cnb 10p` | nb_cascn network for Xmnc1/2 gates |
| 86–87 | `Ipb_t pb_tail_in 0 24u` + diode `Xmbpr2` | OTA pb_tail (ideal source) |
| 88–89 | `Inb_f 0 pb_fold_in 20.73u` + diode `Xmbnr2 w=11u l=7.9u m=2` | OTA pb_fold (ideal source) |

So every parent bias is itself ideal-source-driven in these decks; there
is no transistor generator to tap for a qualified nb_trim_i.

**Rejected tap [E/U]:** tying `nb_trim_i = pb_fold_in` was considered and
NOT used. Xref_sink (w2.2u l7.9u m2) vs Xmbnr2 (w11u l7.9u m2) scales
20.73 µA × 2.2/11 ≈ 4.15 µA [E, λ/Vds ignored] — numerically close to
4.096 µA, but pb_fold_in comes from ideal source Inb_f, has no disable
pull-down, unknown tempco vs the ≤5% requirement, and reusing it would be
an unqualified bias change coupling trim reference to fold bias. It is
recorded here only as a future design option requiring its own
qualification, not as the generator.

## 3. Ideal fixture in the 4 integrated decks (separate, ineligible)

```spice
* --- IDEAL FIXTURE ONLY / INELIGIBLE FOR QUALIFICATION ---
Inb_trim_fixture vdd nb_trim_i 4.096u
Xnb_trim_fixture_diode nb_trim_i nb_trim_i 0 0 nfet_03v3 w=2.2u l=7.9u m=2 par=2
* --- END IDEAL FIXTURE ---
```

- Purpose: only so a future bounded simulation could exercise
  Xref_sink/Xref_p/unit array near nominal 4.096 µA (replica diode has
  Xref_sink geometry, 1:1 nominal mirror, λ/Vds mismatch [E/U]).
- It is **not** shared-generator evidence: ideal current source, no
  bandgap, no tempco/process/startup/POR behaviour, no disable
  pull-down. In DISABLED/RESET (dis_trim_b=0) this fixture would keep
  Xref_sink on and fight Xref_off — **the disabled state must not be
  simulated or claimed with this fixture as-is**.
- The extended checker requires these two lines plus the ineligible
  label in each deck (mutation m5 removes them and is rejected as
  "missing bias driver"), and prints an INELIGIBLE warning on every run.
  That requirement is a deck-completeness guard, not a qualification.

## 4. Replacement requirements before any qualification claim [P]

1. Real shared bandgap-derived generator driving nb_trim_i, Xref_sink
   geometry re-matched to its unit element; 4.096 µA ±10% absolute,
   |ΔI/I| ≤ 5% over −40…125 °C including generator (mission025 contract).
2. Disable/reset: generator pulls nb_trim_i to vss when dis_trim_b=0;
   defined startup/POR state (pb_trim_p, buses, clamps) with conversions
   and relay halted until valid code load + settle.
3. Sharing plan for ×3/×6 OTAs: one trim_ref_shared, pb_trim_p analogue
   trunk routing/shielding, per-OTA decoder/register — layout [U].
4. Re-run static checker with fixture removed and generator present
   (checker fixture expectation must be revised in that mission, not
   silently weakened), then bounded sims under separate authorization.
