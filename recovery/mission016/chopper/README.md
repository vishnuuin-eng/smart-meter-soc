# MISSION016 chopper (workstream A) — fold excursion mitigation + rating disposition

**Verdict: RECOMMENDED candidate = Mission015 candidate with branch-chop
offset reduced +300→+50 ns PLUS diode-stack fold clamp (2× nfet_03v3
w10µ/l0.5µ in series, fold nd1a/nd2a → GND, per side). D PASS at all tested
corners (ff−40 +275.5 µV, ss−40 −91.1 µV, tt27 −246.5 µV; gate ≤500 µV),
fold excursion capped at 1.84/0.61/1.87 V, every measured gate-terminal
pair ≤1.865 V and every terminal pair ≤2.76 V — below the 3.3 V device
class. Offset reduction alone is NOT sufficient at ff (2.714 V at 50 ns,
saturating 3.49 V by 100 ns); clamp alone at 300 ns caps the fold
(2.015 V) but leaves input-pair gate stress 3.62 V and +92 µW — both
measures together are required. 16/18 ngspice decks used (10 offset sweep
+ 6 mitigation, all rc=0, counted in `ledger.json`/`results.json`,
decks/ + logs/). No push, no zip, reserved gates untouched. NOT
production-qualified: rating abs-max UNKNOWN locally, ff125/ss125 clamp
untested, no MC/layout/noise/SNDR yet.**

Candidate base (Mission015): Rnb45k, branch merged NMOS w3 swing 0–1.6 V
gap5, input TG2/2 edge30/gap2, mpc1/2 m24, mpref/mpout m6, branch chop
delayed +offset vs input chop. Extraction identical D/ripple/power to
015, plus excursion max, ns/cycle above thresholds, and max
|Vg−Va|/|Vg−Vb|/|Va−Vb| over settled cycles (4T–11T) for branch
switches, mnf, mp1/2, mnc, mpc, mpref/mpout, mtail (`scripts/run016.py`).
Settled fold plateau below is the pre-input-transition sample
(CTR−80 ns); the mid-settled sample still lands in the slow fold-recovery
tail at large offsets (e.g. ff100 mean 1.54 V) and is in results.json
only as a recovery diagnostic.

## 1. Offset sweep {50,100,150,200,300} ns, unclamped (measured)

| corner | offset ns | D µV | fold exc. max V | branch max \|Vgd\|/\|Vds\| V | all-dev max \|Vg−term\| V | fold plateau V | ripple mV | power mW |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ff−40 (Vdd3.6) | 50 | +275.1 PASS | 2.714 | 2.714/2.205 | 2.714 (swm) | 0.626 | 0.0023 | 0.973 |
| ff−40 | 100 | +277.3 PASS | 3.490 | 3.490/3.090 | 3.490 (swm) | 0.626 | 0.0018 | 0.973 |
| ff−40 | 150 | +281.0 PASS | 3.499 | 3.499/3.098 | 3.499 (swm) | 0.626 | 0.0024 | 0.973 |
| ff−40 | 200 | +284.5 PASS | 3.494 | 3.494/3.090 | 3.634 (mp2) | 0.626 | 0.0027 | 0.974 |
| ff−40 | 300 | +291.2 PASS | 3.491 | 3.491/3.086 | 3.676 (mp2) | 0.626 | 0.0046 | 0.974 |
| ss−40 (Vdd3.0) | 50 | −91.4 PASS | 0.617 | 1.466/0.691 | 1.613 (mp1) | 0.320 | 0.0264 | 0.804 |
| ss−40 | 100 | −89.6 PASS | 2.766 | 2.766/2.290 | 2.766 (swm) | 0.320 | 0.0247 | 0.804 |
| ss−40 | 150 | −88.8 PASS | 2.786 | 2.786/2.667 | 2.786 (swm) | 0.320 | 0.0264 | 0.803 |
| ss−40 | 200 | −90.1 PASS | 2.773 | 2.773/2.695 | 2.773 (swm) | 0.320 | 0.0262 | 0.799 |
| ss−40 | 300 | −91.7 PASS | 2.772 | 2.772/2.702 | 2.772 (swm) | 0.320 | 0.0260 | 0.786 |

Findings:
- **D is offset-insensitive over 50–300 ns** (ff +275…+291 µV, ss
  −89…−92 µV): the +300 ns of Mission015 is not needed for D; +50 ns
  (smallest tested — no claim below 50 ns) keeps the full benefit.
- **Excursion saturates fast**: between 50 and 100 ns it jumps to the
  rail-limited plateau (ff 3.49 V, ss 2.77 V) and stays; only duration
  grows (ff fold >3 V: 0 ns/cyc at 50 ns → 47–60 at 100 → 175–231 at
  300, per node). At 50 ns ss is clean (0.617 V) but ff already flies to
  2.714 V (>2 V for 24–77 ns/cyc/node) — offset-only mitigation is
  knife-edge at ff and rejected.
- Stress is not only the branch switch: at ff300 mnf |Vgd| 2.628 V,
  |Vds| 3.491 V; mp1/2 |Vg−Vd| up to 3.676 V (gates g1/g2 themselves fly
  to 3.52/3.70 V); mnc2 |Vds| 3.290 V; mp drain−body max −0.020 V (no
  forward bias, but only 20 mV from it). Asym retained: ff −11.36 mV,
  ss −32.8 mV (nd1c−nd2c).

## 2. Mitigation: diode-stack clamp (6 decks, analytically screened)

Screening: fold plateau 0.32–0.63 V, excursion upward ⇒ clamp must be
off at plateau, on above ~1.5 V, sink to GND (no rail-sink requirement).
2 diode-connected NMOS in series: off at plateau (each Vgs ≈0.16–0.31 V,
subthreshold), analytic clamp ≈2·(Vth+Vov) ≈1.7–1.9 V at w10/l0.5 for
50–150 µA excess. Rejected analytically: fold cap (Q=I·t needs ≫1 pF,
hurts settling), single diode to 1.6 V rail (rail must sink), always-on
keeper NMOS (steals fold current, shifts plateau), both-branch-on
overlap keeper (differential short during phi1, sequencer complexity).
Clamp cost: 4 devices w10/l0.5 (20 µm² gate area + spacing), gate cap on
fold nodes (gain/noise impact unmeasured).

| deck | D µV | fold exc. V | branch \|Vgd\|/\|Vds\| V | all-dev \|Vg−term\| / \|Va−Vb\| V | fold plateau V | ripple mV | power mW |
|---|---:|---:|---:|---:|---:|---:|---:|
| clamp off50 ff−40 | +275.5 PASS | 1.838 | 1.838/1.368 | 1.838 / 2.602 | 0.627 | 0.0008 | 0.977 |
| clamp off50 ss−40 | −91.1 PASS | 0.613 | 1.467/0.691 | 1.612 / 2.760 | 0.320 | 0.0255 | 0.804 |
| clamp off50 tt27 | −246.5 PASS | 1.865 | 1.865/1.347 | 1.865 / 2.627 | 0.588 | 0.0007 | 0.893 |
| clamp off100 ff−40 | +279.1 PASS | 2.028 | 2.028/1.609 | 2.909 (mp2) / 2.732 | 0.627 | 0.0007 | 0.997 |
| clamp off100 ss−40 | −88.8 PASS | 2.493 | 2.493/2.046 | 2.493 / 2.743 | 0.320 | 0.0232 | 0.807 |
| clamp off300 ff−40 | +289.7 PASS | 2.015 | 2.015/1.585 | 3.619 (mp2) / 3.286 | 0.627 | 0.0005 | 1.067 |

- Clamp at off50: D moves ≤0.4 µV vs unclamped at ff/ss (275.1→275.5,
  −91.4→−91.1), plateau unchanged (0.626→0.627 ff, 0.320 ss), ripple
  improves (ff 0.0023→0.0008 mV), power +3.6 µW ff / +0 µW ss (clamp
  idle at ss), mp drain−body −0.768 V ff/tt (safe margin restored).
  Casc plateau: ff 0.682, ss 0.531, tt 0.706 V. nb_cascn ff 1.353,
  ss 1.580, tt 1.441 V.
- Skew robustness: even if the sequencer delivers 100 ns instead of
  50 ns, clamp holds fold ≤2.03 V ff / 2.49 V ss (ss clamp weaker:
  higher Vth, lower mobility) and D still PASS, but mp gate stress
  rises to 2.909 V ff — margin erodes, sequencer should target 50 ns.
- Clamp alone at 300 ns caps fold (2.015 V) yet FAILS disposition:
  mp |Vg−Vd| 3.619 V (gate fly-up is not fold-driven), mnc2 |Vds|
  3.286 V, power 1.067 mW (+92 µW clamp conduction). Retained FAIL.

## 3. Rating disposition

Searched local GF180 PDK (`~/workspace/pdk/gf180mcuD`: ngspice models,
docs, liberty) and project meter docs: the only rating evidence is the
model header in `sm141064.ngspice` — "nfet_03v3 / pfet_03v3: Subcircuit
model for 3.3V NMOS/PMOS" (0.18 µm 3.3V/6V MCU process). **No
absolute-maximum or max Vgs/Vgd/Vds found locally — abs-max is UNKNOWN,
not invented.** Therefore the unclamped ≥100 ns stress (up to 3.68 V
gate-terminal at Vdd 3.6 V) cannot be claimed within rating, and
"excursion ≤3.6 V" is not a sufficient criterion. Disposition of the
recommended candidate rests on keeping every measured terminal pair
below the 3.3 V device class with margin: gate-terminal ≤1.865 V,
terminal pairs ≤2.76 V (mp Vsd at ss, normal bias), at ff−40/ss−40/tt27.
Foundry rating confirmation remains an owner/foundry item (screen14/
foundry gates untouched).

## 4. Recommendation, MC safety, honest limits

- **Adopt for next step: offset +50 ns + clamp2w10** (both measures).
  Worst D 275.5 µV (ff−40) — MC precondition nominal |D|≤350 µV met at
  tested corners, excursion/rating blocker removed at those corners.
  **MC is safe to run** (schematic mismatch at ss−40/ff−40, ideally with
  offset-skew as a variable and ff125/ss125 clamp corners added first);
  that is not a prediction MC passes — asym ss −32.8 mV retained and D
  still relies on timing cancellation of a large systematic
  (Mission015: +4.65 mV unshifted).
- Preserved FAILs/limits: unclamped excursion ≥100 ns (3.49 V ff) and
  ff50 unclamped 2.714 V; clamp300 gate stress 3.619 V + power;
  abs-max UNKNOWN; clamp untested at ff125/ss125 (hot leakage at plateau
  ~0.63 V is the risk) and under mismatch/layout parasitics; clamp gate
  cap effect on gain/noise/SNDR unmeasured, CHOPPED_NOISE_BLOCKED
  retained; 1.6 V branch rail + chop sequencer (50 ns offset generator)
  still ideal PWL, driver power/area uncounted; single D extraction as
  012–015. Production not approved.
- Budget: 16/18 decks, 2 spare unspent (not carried over).
