# Mission167 sub-task A — PGA nb_cascn electrical recheck (global NB_CASCN tie)

Date: 2027-01-01. Scope: electrical recheck only. No GDS edited, no push.
Candidate only — production HOLD, 0 blocks fully qualified.
Labels: [M] measured ngspice (GF180MCU models, ngspice-42), [E] estimate,
[U] unproven/owed. Scripts/decks/results: `pga_nb167/` (`dc167.py`,
`tran167.py`, `dc167_results.json`, `tran167_results.json`, decks/, logs/).

## Plain verdict

**The PGA-to-global tie itself is benign; the CLK nb tie to the same net is
the damage.** Paralleling the 3 PGA + 1 BIAS cascode-bias generators moves
V(nb_cascn) by only +6…+9 mV [M]. But CLK134's `nb` pin is not a cascode
gate — it is the clockgen093 current-starved delay bias, a diode-connected
nfet 0.92/1 intended to carry iref = 18 µA. Tied to NB_CASCN it sinks
10.0–12.9 µA from the bias generators and pulls V(nb_cascn) down
**261–424 mV** [M]. PGA gain centre shifts −0.13…−1.23 pp (diode load only)
and **−1.42…−2.30 pp with the true CLK tie** (chop delays also shift),
ripple rises +25…+36%, ss105 gain error reaches **−1.479%** — inside the
±2% gate at the 3 corners run, but with only 0.52 pp margin before
MC/PVT spread. **Not acceptable as-is; do not close on this mapping.**
Recommended fix: disconnect CLK `nb` from NB_CASCN and give CLK its own
18 µA bias as clockgen093 intended; keep PGA/BIAS/INT/LDO on global
NB_CASCN (measured benign, §3 globB). INT/LDO cascode shift under the
pulled-down Vnb is unmeasured and owed either way if the tie stays.

## 1. What the circuits actually are [M, from analog166_augmented.spice]

PGA150 `nb_cascn` was never a bare gate node. Each PGA channel contains a
complete generator: `Msrcnb` pfet 10/2 (gate `pb_bias`, drain `nb_cascn`,
source `vdd`=AVDD_AFE) → `RRnbA+B` 2×42.7 kΩ ppolyf_u (122 µm/1 µm each,
85.4 kΩ total) → `Mdnb` diode nfet 10/8 to vss; `CCnb0` 2 pF MIM to vss;
loads `Mmnc1/2` cascode gates 120/3. The booster replica (`bnb_cascn`,
60/3 cascodes, identical generator) stays internal per channel — so the
global tie also creates a main-vs-booster cascode-bias split (§3).

BIAS150 contains the identical generator (`Msrcnb` 10/2, `RRnb` 90 kΩ
257.14 µm/1 µm, `Mdnb` 10/8, `CCnb` 5 pF total). Other NB_CASCN loads in
the 166 top: INT1/INT2 ×6 cascode gates 40/4 (DC-open), LDO150 cascode
gates 60/3 (DC-open), and CLK134 `nb`: `Mbn` diode nfet 0.92/1 to vss
(**DC load**) + 10 delay-unit footer gates 4/1. In clockgen093
(mission111 `src/clockgen093.spice`) that diode is fed by ideal
`Irefn = iref = 18 µA` in the PGA decks; CLK `pb` similarly has a 2.2/1
diode at 18 µA and is mapped to PB_BIAS (adjacent issue, not rechecked
here). `PB_BIAS/PB_TAIL/PB_FOLD/NB_CASCN` are top-level ports in 166 —
the external/per-diode bias current architecture is undefined in the
schematic; decks drive `pb_bias` diode (10/2) with 6 µA.

Deck-vs-drawn discrepancy found en route: mission150 decks use plain
`Rnb 90k` fixed; the drawn ppolyf_u resistor measures 72.6 kΩ (ff−40) /
90.1 kΩ (tt27) / 108 kΩ (ss105) effective [M, ΔV/I], so drawn Vnb differs
from deck Vnb by −104 mV (ff−40) … +107 mV (ss105). Anchors below are
deck values; glob variants use drawn resistors.

## 2. DC generator recheck [M]

Variants: A90 = single PGA gen, deck values; A = single, drawn R;
B = global 3×PGA + BIAS, no CLK; C = B + CLK diode; C6 = C but PB_BIAS
total current 6 µA instead of 7 diodes × 6 µA; D = C with PGA srcnb
supplies at AVDD_AFE = 2.493 V, BIAS at 3.3 V, pb_bias held at the
3.3 V-referenced A value (labelled sensitivity bound); E = CLK diode
alone at 18 µA (intended). Per-diode pb_bias current preserved at 6 µA
except C6/D. srcnb current ≈ 6.04 µA each in A/B/C all corners.

| corner | A90 Vnb | A Vnb | B Vnb | C Vnb | C−A | C6 Vnb | D Vnb | E Vnb@18µA | CLK diode I in C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tt27 | 1.458 | 1.458 | 1.465 | 1.124 | **−334 mV** | 0.760 | 0.829 | 1.253 | 11.41 µA |
| ss105 | 1.551 | 1.658 | 1.666 | 1.252 | **−406 mV** | 0.810 | 0.892 | 1.412 | 11.48 µA |
| ff−40 | 1.365 | 1.261 | 1.267 | 1.001 | **−261 mV** | 0.703 | 0.761 | 1.108 | 11.13 µA |
| ss−40 | 1.595 | 1.709 | 1.718 | 1.285 | **−424 mV** | 0.942 | 1.008 | 1.372 | 12.86 µA |
| ff105 | 1.312 | 1.203 | 1.208 | 0.946 | **−257 mV** | 0.568 | 0.639 | 1.127 | 10.01 µA |

- B−A = +6…+9 mV: paralleling identical replicas is benign; the small
  rise is the BIAS 90 kΩ branch vs PGA 85.4 kΩ.
- C: CLK diode sinks ~11 µA of the 24.2 µA total generator current;
  R-branch currents fall from 6.04 µA to ~3.4 µA each. CLK delay bias
  current is 11.1–11.5 µA vs 18 µA intended (−38%) at tt/ss/ff corners
  run in tran — delay/guard timing shifts (seen in globC2, §3).
- C6: if PB_BIAS drive is not scaled per paralleled diode (7 diodes:
  3 PGA main + 3 booster + BIAS), Vnb collapses to 0.57–0.94 V. The
  bias-current architecture must be defined; this is a top-level owed
  item independent of the CLK issue.
- D: if AVDD_AFE = 2.493 V (rail B) while pb_bias stays 3.3 V-referenced
  (Vpb 2.16–2.43 V), PGA srcnb Vsg ≈ 0.06–0.34 V → PGA generators off,
  only BIAS supplies NB_CASCN, Vnb = 0.64–1.01 V. Bound, not prediction:
  real pb_bias equilibrium with diodes split across AVDD/AVDD_AFE is
  undefined until the rail + bias architecture are frozen. Either way,
  rail B requires the bias generators to be re-referenced/requalified,
  not just the AFE signal path.
- AC impedance at nb [M, 1 µA injection]: A 91–138 kΩ LF, 60–68 kΩ
  @1 MHz; C 10.3–15.9 kΩ LF, 8.4–10.6 kΩ @1 MHz. Global node is ~9×
  stiffer (4 generators ∥, 11 pF vs 2 pF) — bias-noise voltage PSD from
  the generators drops roughly with Re(Z) [E], but CLK footer-gate
  switching feedthrough and cross-channel coupling via the shared node
  are new injection paths, unmeasured [U]. PSS/PNoise fold recheck owed
  if the tie stays in any form.

## 3. PGA tran recheck [M]

Base = mission150 `pvt150_c20n2` staircase decks verbatim (Cfb 20 pF,
Cnb/Cbnb 2 pF, lumped PEX139 caps, clockgen093, 3.3 V, −20/0/+20 mV
levels, mean of last 2 chop periods per level — same parser as sim150).
globB/globC/globC2 as in §2 (drawn resistors, 11 pF total, pb_bias
42 µA/7 diodes; booster bnb internal; INT/LDO gate cap ~1–2 pF [E] not
added). globC = CLK diode as DC load only, clock timing ideal;
globC2 = clockgen093 `nb` exposed and tied to nb_cascn, Irefn removed —
the true layout tie. Idd in glob decks includes the extra generators +
42 µA pb_bias drive (+~48 µA vs base), not per-channel PGA current.

| deck | gain err % | asym % | ripple mVpp (−20/0/+20) | Vnb mean / pp | Vbnb |
|---|---:|---:|---|---:|---:|
| base tt27 | +0.743 | 0.035 | 23.85/4.29/23.00 | 1.458 / 29.6 mV | 1.458 |
| base ss105 | +0.822 | 0.114 | 21.84/5.03/20.93 | 1.551 / 32.4 mV | 1.551 |
| base ff−40 | +0.184 | 0.009 | 26.35/4.01/26.14 | 1.365 / 28.5 mV | 1.365 |
| globB ss105 | +0.997 | 0.048 | 21.90/4.97/20.71 | 1.666 / 9.2 mV | 1.551 |
| globC tt27 | +0.183 | 0.097 | 23.67/5.73/23.30 | 1.124 / 6.7 mV | 1.458 |
| globC ss105 | −0.412 | 0.245 | 21.33/6.04/20.98 | 1.252 / 6.8 mV | 1.551 |
| globC ff−40 | +0.058 | 0.014 | 26.11/4.82/26.28 | 1.001 / 5.9 mV | 1.365 |
| globC2 tt27 | **−0.674** | 0.137 | **29.87/5.86/31.29** | 1.124 / 6.3 mV | 1.458 |
| globC2 ss105 | **−1.479** | 0.238 | **28.35/6.61/28.08** | 1.252 / 6.7 mV | 1.551 |

Base reproduces mission150 PVT anchors exactly (tt27 +0.743/0.035,
ss105 +0.822/0.114, ff−40 +0.184/0.009) — deck/method validated.
Anchors for context: mission107 PGA096 PVT gain −0.505…+0.601%,
asym ≤0.199%, ripple ≤29.75 mVpp; mission150 PVT gain +0.184…+1.042%,
asym ≤0.114%, ripple ≤28.05 mVpp; gates gain ±2%, asym ≤0.5%, ripple
no frozen gate.

Reading:
- globB (global, no CLK): gain +0.997% ss105 — the +0.175 pp vs base is
  mostly the drawn-resistor Vnb rise (1.551→1.666 V), not paralleling
  (B−A DC is +8 mV). Asym improves, ripple unchanged. **Global tie
  without CLK is acceptable at this corner**; ss105-only tran, other
  corners DC-only.
- globC (diode load, ideal clock): gain centre −0.13…−1.23 pp vs base,
  asym up to 0.245% (ss105, vs 0.114 base; still <0.5% gate and above
  the 107 anchor max 0.199%), ±20 mV ripple ~unchanged, 0-level ripple
  +20…+34%. Main/booster cascode split = 0.26–0.41 V.
- globC2 (true tie): gain −0.674% tt27 / −1.479% ss105 (−1.42/−2.30 pp
  vs base), ripple +25…+36% (31.29 mVpp tt27 exceeds both anchor maxima
  28.05/29.75, no gate), asym 0.137/0.238%. The extra shift vs globC is
  chop-timing (CLK bias 11.4 vs 18 µA). ss105 margin to −2% gate:
  0.52 pp, before MC (150 MC gain spread +0.834…+1.010% at ss105,
  i.e. ~±0.09 pp around centre [M150]) and unrun PVT corners
  (ss27 was the 150 gain max +1.042%; cold corners unrun here).
- Vnb chop ripple collapses 28–32 mVpp → ~6–7 mVpp on the stiff global
  node [M] — the one genuine benefit, retained in globB (9.2 mVpp)
  without the DC pull-down.
- Offset in-ref stays ≤9.1 µV all variants (no gate).

## 4. Fix options (for owner/parent decision; none applied)

1. **Disconnect CLK nb from NB_CASCN; dedicated 18 µA CLK bias** (as
   clockgen093 designed; also resolve CLK pb vs PB_BIAS similarly).
   Keep PGA×3/BIAS/INT/LDO global NB_CASCN. Evidence: globB PASS
   ss105, DC B−A +6…+9 mV all corners. Cost: one bias branch + routing
   change in assembly (geometry task), INT/LDO Vnb then = drawn-A value
   (deck-vs-drawn Δ up to ±0.11 V still to absorb in their requal).
2. Keep CLK on NB_CASCN and resize: CLK diode W and/or generator
   currents must satisfy both Vnb ≈ cascode target and CLK 18 µA at
   that voltage — at Vnb 1.458 V tt27 the 0.92/1 diode draws ≫18 µA
   [E from E/C points], so diode shrink + extra generator current
   (~+18 µA sink compensation) + full PGA/INT/LDO/CLK requal. More
   invasive, couples clock timing to cascode bias PVT. Not recommended.
3. Revert PGA nb_cascn to internal-only (disconnect PGA pins from
   global): restores deck anchors exactly, but INT/LDO still need a
   cascode bias source and CLK diode still loads BIAS generator alone
   (worse pull-down than C [E]). Only sensible combined with option 1's
   CLK separation, and then global (option 1) is strictly stiffer.

## 5. Limits / owed

- 3 tran corners (tt27/ss105/ff−40) + ss105 globB; no MC, no noise/fold
  (PSS/PNoise), no THD/settling/startup, no supply sweep. Ripple/gain
  at ss27/ss−40/ff105 tran unrun.
- INT1/INT2/LDO cascode-bias shift under C/C2 Vnb unmeasured — their
  gain/headroom/PSRR recheck owed if CLK tie remains; under option 1
  only the deck-vs-drawn resistor Δ applies, still owed.
- pb_bias architecture assumed per-diode 6 µA preserved (42 µA total);
  C6 shows collapse if not. PB_TAIL/PB_FOLD paralleling (incl. booster
  bpb_* = PB_* mapping) not rechecked.
- Rail B (AVDD_AFE 2.493 V) only as DC sensitivity bound D; no tran at
  2.493 V, pb_bias equilibrium across split supplies undefined.
- Lumped PEX139 caps, ideal bias/clock fixtures as in mission150;
  assembly routing parasitics on NB_CASCN, INT/LDO gate cap, and
  cross-channel coupling not modelled. MIM/R mismatch not in MC (as 150).
- No GDS/routing change made or assessed; option 1 routing cost is for
  the geometry task. Production HOLD unchanged, nothing pushed.
