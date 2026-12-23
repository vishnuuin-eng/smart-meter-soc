# MISSION013-A chopper — mechanism diagnosis + redesign

**Verdict: FAIL retained, but mechanism identified and a redesign direction
proven at tt/ff125. Best candidate C13 (merged-fold NMOS-only level-shifted
branch chop + charge-balanced slow-edge input TG) D tt +319 µV PASS,
ff125 +350 µV PASS, ff−40 +1,445 µV FAIL, ss−40 +3,050 µV FAIL (gate
|D|≤500 µV). 012 base was tt −12,435 / ff−40 −21,297 / ss−40 +132,381 µV,
so C13 is a 39× tt improvement but cold corners still fail and the tt pass
is a sign-flip crossing (C12 −831 → C13 +319), i.e. not yet robust.
24/24 ngspice decks, all counted incl. failures (`ledger.json`,
`results.json`). Base 011 inI2 diode-nb deck/D-extraction, heads
smart4495f2f / AEICcd2b23a per task. No push.**

## 1. Mechanism (controlled ablation, tt)

| deck | change vs 012 all-TG (w20/40, gap18, edge2) | D µV |
|---|---|---:|
| abl_inMOS | MOS input only, ideal branch | **+157,514** (g1 dragged to −0.47 V) |
| abl_brMOS | MOS branch only, ideal input | −2,572 |
| abl_ron1k | ideal switches ron=1 kΩ (≫ TG Ron) | **+80 PASS** |
| abl_overlap | make-before-break gap −20 ns | +54,629 |
| abl_slowedge | edge 20 ns all switches | −11,020 |
| abl_brswing18 | branch gate swing 0–1.8 V only | −1,820 |

Diagnosis, in order of importance:

1. **Floating input-gate node × railing fold node (dominant).** During the
   18 ns nonoverlap both input switches to g1/g2 are off; g is a ~pF node
   (mp w130/l1.8) coupled via mp Cgd to nd1a, which rails (0.26→3.33 V)
   because the separate a/b branch switches disconnect mp (≈96 µA) and mnf
   (≈114 µA) currents individually. On reconnect the disturbed gate charge
   dumps into the integrator input node. Input-only MOS is catastrophic
   (+158 mV) yet all-MOS is −12.4 mV — strong interaction, because MOS
   branch switches limit nd1a excursion (max 1.77 V) vs ideal. Ron alone
   is *not* the mechanism (1 kΩ ideal PASSes at +80 µV, better than
   ron100's +187 µV).
2. **Branch TG at the low cascode-source node (~0.45 V): PMOS half never
   turns on, NMOS channel charge is maximal** (Vov≈2.2 V at 3.3 V swing),
   no n/p charge cancellation. Cutting branch swing to 1.8 V alone:
   −12.4 mV → −1.82 mV.
3. **Input TG charge imbalance:** at the 1.65 V midrail n/p Vov are equal,
   so the Ron-balanced wp=2·wn sizing injects 2:1 unbalanced channel
   charge. Charge-balanced wn=wp helps (C9 vs C7: −1,841→−1,280 µV).
4. Overlap (make-before-break) and branch-first staggering are harmful
   (+54.6 mV / +37.0 mV): shorting inp–inn / nd1c–nd2c, or demodulating
   before the input swap, dumps integrator/branch charge. Slow edges help
   only on the input switches (injection partition/feedthrough), not
   globally.

## 2. Redesign candidates (tt screen)

Key structural change: **merged fold node** — wire nd1a=nd1b, nd2a=nd2b
permanently and chop with a single 4-switch cross to nd1c/nd2c. The merged
switch carries only the net cascode current (~18 µA, not 96/114 µA), the
fold node slews at net current during nonoverlap (nd1a max 3.23 V
non-merged C4 → 1.40 V merged C1), switch count 12→8, and Ron becomes
nearly free (18 µA × Ron drop), so tiny NMOS-only level-shifted branch
switches are viable. Input switches carry no DC, so small/slow is viable
until settling bites (C8 tiny level-shifted input tg1/2 @0.6–2.7 V:
+41 mV, Ron/settling collapse — lower bound found).

| cand | architecture | D µV tt |
|---|---|---:|
| C1 | merged NMOS w3 full swing, in tg3/6, gap5 | −2,960 |
| C2 | merged NMOS w5 swing0–1.8, in tg3/6 | −2,299 |
| C3 | merged NMOS w6 + half-size dummy comp | −4,737 (dummy hurts) |
| C4 | non-merged NMOS w2 (8 sw), in tg2/4 | +29,183 |
| C5 | a-only swap, mnf wired direct, NMOS w3 | +16,090 |
| C6 | C1 + overlap gap−10 | +6,044 |
| diag | C2 branch-only / input-only | −728 / −2,480 |
| C7 | merged NMOS w1.5 swing0–1.6, in tg3/6 | −1,841 |
| C8 | C7 + input tg1/2 swing0.6–2.7 | +41,222 |
| C9 | C7 + charge-balanced in tg4/4 | −1,280 |
| C10 | C7 + slow input edge 20 ns | −983 |
| C11 | C7 + branch-first stagger −35 ns | +37,025 |
| C12 | tg4/4 + edge20 + C7 branch | −831 |
| **C13** | **tg3/3 + input edge30/gap2 + merged NMOS w1.5 swing0–1.6, branch gap5** | **+319 PASS** |

Dummy compensation (branch, half-size, s=d=nd_c) made D worse, not
better — dummy injection/cap at nd_c overshoots; not pursued. Bottom-plate
style sequencing (C11) fails as drawn. Input-only chop was not run as a
standalone candidate: without branch demodulation it does not cancel OTA
offset (architecture-invalid for this gate), and a-only swap (C5) shows
partial demodulation still leaves the fold node railing.

## 3. C13 PVT (honest per corner)

| corner | D µV | gate | power mW | note |
|---|---:|---|---:|---|
| tt27 | +319 | PASS | 0.888 | sign-flip crossing vs C12 |
| ff125 | +350 | PASS | 0.970 | |
| ff−40 | +1,445 | **FAIL 2.9×** | 0.970 | |
| ss−40 | +3,050 | **FAIL 6.1×** | 0.737 | fold node 0.09–0.17 V: mnf out of saturation |
| ss125 | not run | — | — | budget spent |

Cold failure mechanism: fixed 1.6 V branch swing (assumed regulated
level-shift rail, corner-independent — optimistic) leaves NMOS w1.5 with
Vov≈0.2–0.3 V at ss/cold; Ron drop at 18 µA pulls the fold node to
~0.1 V, mnf leaves saturation. Input TG Ron also rises cold. C13 is
therefore a *direction*, not a qualified candidate: tt/ff125 pass by
cancellation, cold fails by headroom.

## 4. Limits / not modeled

Level-shifted branch rail (1.6 V) and slow-edge (30 ns) input clock
drivers are ideal PWL sources — driver power, area, rail generation and
its PVT are not counted; a real 1.6 V rail tracking Vth/temperature would
change cold results. SC integrator switches remain ideal ron20 (as 012).
No mismatch MC, no ss125, no layout parasitics. asym metric is
contaminated by the 30 ns input edge overlapping its sample instant —
do not cite C13 asym. Power is OTA-only tran mean, unchanged ≈0.89 mW tt.

## 5. Next experiment (bounded, in order)

1. Cold-corner branch fix at ss−40/ff−40: branch swing {1.6, 1.9, 2.2 V}
   × NMOS w {1.5, 3} (≤6 decks), keep C13 input; target fold node
   ≥0.30 V at ss−40 with D inside gate, then re-check tt for crossing
   shift (swing increase re-adds injection — expect tt D to move
   negative; re-balance with input tg size/edge if needed).
2. ss125 completion + tt/ff125 re-verify of the cold-fixed point (3).
3. Only if all 5 corners PASS: mismatch MC n≥12 at worst corner,
   then clock-driver/level-shifter design + power accounting, and
   MOS SC-switch integration. Production not approved; FAILs preserved.
