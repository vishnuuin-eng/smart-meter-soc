# Mission169 support sims — CLK nb/pb mirror generator iref18 verification (no layout)

Date: 2027-01-01. Rail A AFE 3.3 V frozen (M168). Candidate only,
production HOLD, staged local, not pushed, no BG change.
[M] measured, [E] estimate, [U] unmeasured.
Script: sim169.py (stages clk|mc_mirror|pga|mc_pga), decks/ logs/
results_*.json in this dir. ngspice-42, GF180MCU PDK, AVDD 3.3 V
except MC PGA (below).

## Plain verdict

**PASS. The mirror generator (pfet30/2 gate PB_BIAS into CLK nb,
nfet31.3/6 gate PB_FOLD sinking CLK pb) reproduces ideal-iref18
clock timing within 0.35 ns at tt27/ss105/ff-40, non-overlap 0.0 ns,
chbr swing full 0-1.65 V, and its gate-only loading moves PGA
gain/asym by <=0.02 pp at tt27 and ss105 vs globB anchors. The old
global tie it replaces is far worse than the rise-edge numbers
suggested: fall-edge divB delay 338-342 ns vs 54-63 ns mirror
(~6x), because CLK pb is starved at ~2.55 uA equivalent. One sizing
note: in the PGA deck PB_FOLD reference is 11.75 uA/diode (not the
11.5 uA BIAS fixture), so i_pb measures 18.51-18.55 uA nominal —
still inside the M168 freeze band 18+-1 uA, but if 11.75 is the
true global reference the nfet width for exactly ~18.1 uA is
~30.6 u, not 31.3 u [E]. Decide at ECO draw; not changed here.**

## 1. CLK transient: mirror vs ideal18 vs old global tie [M]

CLK134 extracted from mission168 analog168_augmented.spice
(M->X form, MIM caps ideal), M139 lumped routing caps [E] + 50 fF
loads, m pulse as M139. Variants: ideal18 (Iref 18 uA both diodes);
mirror (PB_BIAS 7x pfet10/2 sink 42 uA, PB_FOLD nfet20/6 diode
11.5 uA, mirror pair as above); glob (CLK nb tied NB_CASCN from
4x global generators 244/244/244/257.14 u drawn R + 11 pF, CLK pb
tied PB_BIAS 7 diodes/42 uA — INT/LDO cascode gate loads omitted,
DC-open, same limit as M167).
Anchor check: ideal18 reproduces M139 i18 rise delays exactly
(divB 55.32/60.29/50.99 ns tt27/ss105/ff-40) — deck validated.

Rise-phase delays rel cmdA, ns (divA / cmdB / chbr / divB):

| corner | ideal18 | mirror | glob (old tie) |
|---|---|---|---|
| tt27 | 17.32/39.06/50.84/55.32 | 17.24/38.85/50.56/55.02 | 27.44/62.49/80.84/88.68 |
| ss105 | 19.18/42.69/55.90/60.29 | 19.11/42.53/55.68/60.05 | 29.62/66.98/87.02/94.90 |
| ff-40 | 15.79/35.94/46.53/50.99 | 15.69/35.69/46.21/50.64 | 25.82/59.13/76.23/84.01 |

Fall-phase divB rel cmdA fall, ns: ideal 58.14/63.47/54.26,
mirror 57.78/63.24/53.72, **glob 337.85/342.20/339.67** (tt27/
ss105/ff-40). Mirror-ideal delta <=0.35 ns every tap, both edges.
Non-overlap both-high = 0.0 ns all pairs (divA/divA_b, divB/divB_b,
cmdA/cmdB, chbr/chbr_b @0.8 V), all variants, all corners.
chbr swing 0 to 1.648-1.656 V (1.6 V rail + transition overshoot),
divB full 0-3.3 V, mirror and ideal; glob chbr high 1.631-1.643 V.

Bias nodes pre-edge [M]: mirror i_nb 18.09-18.15 uA, i_pb
18.09-18.22 uA (freeze 18+-1 PASS), Vnb 1.110-1.414 V, Vpb
1.579-1.940 V, PB_BIAS/PB_FOLD unshifted vs fixture (2.157-2.347 /
0.785-0.951 V). Switching ripple on CLK nb <=1.5 mVpp, pb
35-43 mVpp (same class as ideal 36-44 mVpp — diode-node coupling
intrinsic, not mirror-added). Glob: CLK nb diode sinks only
10.28-10.62 uA, NB_CASCN pulled to 0.986-1.228 V; CLK pb diode
passes 2.52-2.57 uA into PB_BIAS net, Vpb=PB_BIAS 2.168-2.354 V.
Deck Idd avg: ideal 29.8-32.6 uA; mirror deck 101.5-104.4 uA
incl. 42+11.5 uA fixtures, so CLK+mirror ~48-51 uA [E, ideal +
18.1 uA nb branch]; glob deck 85.3-104.7 uA incl. fixtures.

## 2. PGA transient: globB + mirror clockgen gate load [M]

M150 pvt decks transformed to M167 globB exactly (drawn R, 42 uA
PB_BIAS, global NB_CASCN generators, CLK disconnected, clockgen093
ideal iref18 timing), plus mirror pair + CLK bias diodes loading
PB_BIAS/PB_FOLD gate-only. Staircase gain/asym as M150/167.

| case | gain err % | asym % | ripple mVpp | Vnb_cascn |
|---|---|---|---|---|
| globB tt27 (new anchor) | +0.762 | 0.040 | 23.7/4.0/23.2 | 1.4653 |
| globB+mirror tt27 | +0.758 | 0.019 | 24.0/3.9/22.8 | 1.4653 |
| globB ss105 (M167 anchor) | +0.997 | 0.048 | 21.9/5.0/20.7 | 1.6662 |
| globB+mirror ss105 | +0.980 | 0.055 | 21.7/4.7/20.9 | 1.6661 |

Delta from mirror load: gain -0.004 pp tt27, -0.017 pp ss105;
asym -0.021/+0.007 pp. PB_BIAS/PB_FOLD means unchanged to 0.1 mV.
CLK diode currents in-deck: i_nb 18.09-18.12 uA, i_pb
18.51-18.55 uA (PB_FOLD reference 11.75 uA in this deck, see
verdict note). Gain inside +-2% (gate inferred from M167 margin
statement) with ~1.0 pp margin ss105; no asym gate on record,
values <=0.055% nominal vs 0.559% falsified at iref10 (M096/168).

## 3. Monte Carlo (mismatch, sw_stat_mismatch=1, global=0) [M]

Mirror current DC, fixtures as section 1: ss105 n=32 i_nb mean
18.091 sd 0.076 range 17.927-18.263 uA, i_pb mean 18.093 sd 0.047
range 18.000-18.214 uA; tt27 n=16 i_nb 18.131+-0.073
(17.998-18.228), i_pb 18.159+-0.056 (18.056-18.239). All inside
18+-1 uA freeze. PB_BIAS/PB_FOLD sd <=0.4 mV (gate load only).

PGA globB+mirror ss105 n=16 (M150 MC seeds 15001-16, deck Vdd
3.0 V kept for seed-paired comparison — labelled limit vs 3.3 V
nominal; no globB-only MC control run): gain err mean +1.063%
sd 0.030 range +1.022..+1.123%, asym mean 0.106% sd 0.017 range
0.070-0.134%, i_nb 18.060+-0.064, i_pb 18.462+-0.067 uA.
Seed-paired vs M150 base MC anchors (gain +0.921+-0.046, asym
0.134+-0.016): gain +0.142+-0.034 pp, asym -0.028+-0.020 pp —
this delta is globB+mirror combined; nominal section 2 isolates
mirror-only at <=0.02 pp, so the MC shift is the globB global-
generator effect already accepted at M167, not mirror loading.

## Limits / owed

- Lumped routing caps [E], no signoff RC/PEX, no fill, mirror pair
  not drawn — ECO layout + DRC/LVS/polygon/antenna still owed (M168).
- PB_FOLD reference definition 11.5 vs 11.75 uA/diode to freeze
  before ECO draw (width 31.3 vs ~30.6 u for exact 18.1 uA [E]);
  either value passes 18+-1 uA and timing/PGA evidence above.
- CLK corners tt27/ss105/ff-40 only (task minimum); 9-corner CLK
  tran, supply sweep, en=0, startup, jitter/tran-noise, decap
  decision still owed per M168. v16 source still open [U].
- PGA MC at Vdd 3.0 V, no globB-only MC control; INT/LDO cascode
  gate cap on NB_CASCN omitted (M167 limit retained).
- Production HOLD, 0 blocks fully qualified, nothing pushed.
