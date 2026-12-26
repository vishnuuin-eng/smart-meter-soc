# Mission092-A — BGR ff−40 headroom + raw startup overshoot (schematic only)
2026-12-26, GF180 3.3 V smart meter, production HOLD/frozen, layout
gated, **no push, POR42 NOT executed**. Base: Mission091 bg091 +
bg091_dac const128 + bg090 PTAT32 + Bcurv [B], ≤105 °C.
Labels: [M] measured ngspice-42 deck here, [E] arithmetic/model,
[B] behavioral element in deck, [U] unqualified.
**Result: raw nb overshoot ≤50 mV goal met in-deck by candidate
bg092_cand (max +31.2 mV, 13/13 decks start); headroom is not the
ff−40 problem. BG block NOT closed** (MC/PEX/layout/POR42 owed).

## 1. Headroom / saturation margins [M, scripts/run092_op.py, results/op092.json]
OP, all 47 bg devices extracted (@m.xbg.x*.m0[id/vgs/vds/vth/vdsat],
margin = |Vds|−|Vdsat|). Base replicates 091: ff−40 vref 1.2127 V,
tt27 1.2147 V / 120.7 µA, ss105 1.2225 V.
Stack at ff−40/3.3 V: nt1 = Vbe = 0.819 V, cascode mc1 Vsd 1.577 V,
mirror mp1 Vsd 0.905 V — **core/mirror headroom is abundant at
3.3 V**; this is not a 1.8 V-style Vbe+PTAT+Vdsat squeeze.
| case | vref V | Idd µA | pg | vbc | nb | nt1 | mp1 Vov/margin mV | mc1 Vov/margin | sin1 margin | spc2 margin | mc9 margin |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ff−40 3.3 | 1.2127 | 122.9 | 2.448 | 1.590 | 1.485 | 0.819 | 130/786 | 73/1488 | 675 | **48** | 822 |
| tt27 3.3 | 1.2147 | 120.7 | 2.367 | 1.520 | 1.606 | 0.709 | 158/765 | 87/1572 | 536 | **68** | 676 |
| ss105 3.3 | 1.2225 | 122.5 | 2.292 | 1.482 | 1.717 | 0.583 | 191/715 | 105/1694 | 373 | **93** | 561 |
| ff105 3.3 | 1.2109 | 184.1 | 2.505 | 1.929 | 1.246 | 0.577 | 220/463 | 125/1912 | 403 | **102** | 1243 |
| ss−40 3.3 | 1.2188 | 81.7 | 2.223 | 1.144 | 1.969 | 0.821 | 112/1019 | 61/1276 | 636 | **44** | 129 |
| ff−40 3.0 | 1.2127 | 120.6 | 2.148 | 1.323 | 1.485 | 0.819 | 130/752 | 73/1221 | 675 | 48 | 555 |
| ss−40 3.0 | 1.2191 | 79.9 | 1.923 | 0.884 | 1.969 | 0.821 | 113/978 | 61/1017 | 699 | 44 | **−102 triode** |
- Tight device everywhere is servo output cascode **spc2**
  (margin 44–102 mV; pg sits only ~90–150 mV below sno by the
  outd diode stack), not the core. Next: mc9/snc1 at ss−40
  (129/193 mV at 3.3 V).
- Low-VDD limit is the **bias generators at ss−40**, not the core:
  at 3.0 V vbc collapses to 0.884 V (2×Vsg stack vs high ss Vth),
  mc9 triode (−102 mV), snc1/snc2 triode (−75/−60 mV), yet vref
  still 1.2191 V (+0.3 mV vs 3.3 V) because mc1 margin is ~1 V.
  At 2.7/2.5 V ss−40 vref still 1.2192 V [M] but bias margins
  worsen — do not claim VDDmin <3.0 V from vref alone [U].
  ff−40 is clean to 2.5 V (vref 1.2127 V, spc2 48 mV).
- Wider PMOS mirrors (mirw 6→12 µm, ±cascw 12) **rejected** [M]:
  pg rises 2.448→2.496 V (ff−40), spc2 margin 48→−27 mV (triode),
  vref −1.6 mV, Idd −1.6 µA; tran nb peak worsens 431→470 mV.
  Lower mirror Vov buys nothing here and breaks the servo load.
- By-design triode/off devices (not failures): mvbn (long-NMOS
  sink, Vgs=vdd), sdet (detector, Vds≈1 mV), invp (off).

## 2. Startup bleed, final state [M, scripts/run092_op_cand.py]
OP bleed, base = candidate (identical, seed path off):
seedA/B/C switches ~0 nA (≤0.003 nA), sseed/seedd ≤0.006 nA,
clamp ≤1.94 nA (ff105; 0.003 nA ff−40), inverter ≤0.04 nA.
st final 0.039–0.082 V, stb = 3.30 V — seed fully off, no
ff−40 leakage re-trigger in OP or tran (st rises after release
only as ss−40 detector chatter, §4). Standing cost is the
detector bias itself: sup/sdet 2.56 µA ff−40, 1.77 µA tt27,
1.25 µA ss105 [M] — pre-existing 091 cost, unchanged.

## 3. Raw nb overshoot: root cause [M]
Base tran (091 loads, fine step; results/tran092.json):
ff−40 r1 nb **+428 mV** @1.41 µs (091 reported +366 at 0.5 µs
step — fine step reveals a higher spike), tt27 r1 +399 mV,
ss−40 r1 +370 mV, ss−40 r50 +166 mV, ff−40/tt27 r50 ~+46 mV.
Mechanism (ff−40 r1 waveform): pg couples up with vdd (3.13 V
@1 µs, mirrors off), st rises, pg seed (sseed+seedd diode)
pulls pg down **past** its final 2.448 V to 2.15 V (Vsg 1.15 V
vs final 0.85 V) before the servo/detector can react; mirror
currents surge (Idd ~850 µA), nt2→1.19 V, nn→0.88 V, nb stack
→1.92 V. Detector releases st only at vref≈0.79 V (t≈2.3 µs),
then pg recovers. The 2-diode pg clamp cannot help: at pg=2.15 V
each clamp diode sees Vsg≈0.58 V < Vth 0.72 V — clamp is off
until pg<~1.95 V. Hence clampw 8/32 µm: 429/416 mV, rejected.

## 4. One-variable candidates, ff−40 r1 screen [M, nb peak over OP final]
Base +431 mV. Rejected (preserve): clamp8 +429, clamp32 +416,
det40 +418, det80 +421, det20/rdet1 +366 (st_final 0.009 V but
peak unchanged — release timing is not the limiter), seedr125
(stronger arm seeds) +413, seedr2000 +402, diodw2 +411,
supl30 +423, cst125 +344, cpg150 +375, cpg500 +304,
cnb200 (2 pF) +325, cnb1000 (10 pF) +329, seedl24 (long-channel
seed, model-bin limit; seedl128 invalid model) +307,
mirw12 +470. Direction that works: **throttle the pg seed path
with series R** — rseed 300 kΩ +189, 1 MΩ +125, 2 MΩ +66,
3 MΩ +45, 4 MΩ +14, 5 MΩ +6 mV; **10 MΩ rejected**: detector
releases at vref 0.72 V before core latches, vref collapses to
0.97 V (start failure). Detector threshold variants with 3 MΩ:
det10 (release 0.75 V) +28 mV; rdet30 (release 0.90 V) +45 mV
but st_final 0.207 V (seed not fully off) — rejected.
No hysteresis exists in the detector; ss−40 candidate decks show
one st re-rise/re-release chatter cycle at vref≈0.94 V,
self-retrying and benign in-deck [M]; hysteresis still owed [U].
ss−40 is the worst corner for throttled variants (3 MΩ alone:
ff−40 r1 +36 but ss−40 r1 +94, r50 +97 mV; 5 MΩ+seedr125:
ss−40 r50 +65 mV) — series R alone does not close ss−40.
Adding Cnb on nb (Miller/filter) closes it: 3 MΩ+seedr125+
cnb200/100/50 (2/1/0.5 pF) → ss−40 r1 +2.3/+3.4/+28.8 mV.

## 5. Candidate bg092_cand [M, src/bg092_cand.spice]
Changes vs bg091 only: (a) XRseedpg ppolyf_u_3k 1000u/1u
(3 MΩ nom) in series pg→seedd diode; (b) arm-seed resistors
seedrlen 500u→125u (375 kΩ, ~4× stronger Pandey arm seeds to
protect start against the throttled pg seed); (c) XCnb MIM
100u/5u = 1 pF on nb. Area [E]: ~1000+500 µm² added, arm-seed
resistors shrink ~1125 µm² — roughly area-neutral vs 091 seeds.
Verified **as the src file** (ppoly device, not ideal R;
scripts/run092_cand_src.py), ramps 1/50/200/1000 µs
(+5000 µs ff−40), extra 300 µs settle:
| deck | nb+ mV | vref fin V | vref pk over OP mV | Idd µA | st fin V |
|---|---|---|---|---|---|
| ff−40 r1/r50/r200/r1000/r5000 | 0.0/31.2/4.7/1.0/0.0 | 1.2127 | ≤0.3 | 122.8–123.7 | 0.070 |
| ss−40 r1/r50/r200/r1000 | 2.5/0.0/16.2/0.3 | 1.2188 | ≤0.5 | 78.8–82.5 | 0.082 |
| tt27 r1/r50/r200/r1000 | 0.0/0.0/1.6/9.1 | 1.2147 | ≤0.4 | 120.5–121.4 | 0.058 |
13/13 start, **raw nb max +31.2 mV ≤ 50 mV goal**, vref final
and Idd unchanged from 091 (OP identical, §2), vref peak
≤+0.5 mV over OP final (091 mid-ramp +12…+27 mV peaks at
r1000 also gone in these decks). vref 1 mV settle ~53–91 µs
at r1 (vs ~50 µs base) — slower start is the cost [M].
Cnb=0.5 pF also passes nominal (≤38 mV); 1 pF kept for margin.

## 6. Limits / owed [U]
Nominal corners only — no mismatch/global MC tran, no PEX/layout
(Cnb/poly-R parasitics, nb routing), no supply-impedance or
3.6 V tran, detector hysteresis not implemented (ss−40 chatter
observed), spc2 44 mV margin and ss−40 low-VDD bias collapse
unfixed, detector standing 1.25–2.56 µA unaddressed, chopped
variant not ported, POR42 not executed, production HOLD.
Next: MC tran (mismatch seeds, ff−40/ss−40 r1/r50) on
bg092_cand; port to chopped core; servo spc2 margin fix
(re-bias sno/pg stack) as separate candidate; then owner
decision on adopting into bg091 baseline. Nothing pushed.
Files: src/bg092.spice (parameterized, defaults=091),
src/bg092_cand.spice, scripts/{common092,run092_op,run092_tran,
run092_op_cand,run092_cand_src}.py, results/{op092,tran092,
op_cand092,summary092}.json, decks/, logs/, raw/ (candidate +
base r1 waveforms kept; screen raw pruned, regenerable).
