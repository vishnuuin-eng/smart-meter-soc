# Mission139 — POR + BIAS + CLOCKGEN post-layout PVT/MC/noise (Mission134 layouts)

2026-12-29, GF180MCU. NO PUSH. Production HOLD, AFE not closed,
0 fully qualified. Gates ≤105 °C, cold −40 °C. POR42 NOT executed
(owner-reserved). bias_valid FSM094 is RTL, excluded from layout.

## Method / honesty labels
- [M] Mission134 as-laid augmented netlists (exact devices/dummies,
  DRC geom 0 + LVS match per Mission134C) simulated in ngspice-42;
  PVT = tt/ss/ff × −40/27/105 (resistor corner matched to process).
- [E] Routing parasitics = lumped caps scaled from Mission132
  (POR/BIAS ×0.93, CLK ×0.96, linear bbox shrink). True GDS PEX
  attempted via Magic and BLOCKED: system magic 8.3 cannot parse
  the gf180mcuD tech file (defaultsidewall/layer errors, after
  fixing the stale PDK_ROOT path). No signoff RC claim.
- [U] True clock jitter (tran-noise), EM/IR, density fill, nt1
  export, assembly routing/shielded placement verification.
- Anchors reproduced first: POR tt27 assert 309.0 / deassert
  281.2 / hyst 27.8 mV, BO 3.003/2.9154 V, Idd 3.593 µA — exact
  vs Mission132. CLK tt27 no-PEX divA 20.18 / cmdB 46.87 /
  chbr 60.33 / divB 66.72 ns — exact vs Mission132 anchor.
  BIAS pb_tail/pb_fold/pb_bias exact vs Mission132; nb_cascn
  differs (below, resistor-model form).
- MC: sw_stat_mismatch=1, global=0, n=16, tt27. Found+fixed:
  M-form MOS instances bypass the GF180 mismatch subckt (MC was
  bit-identical); X-form used throughout. CLK Idd is
  time-weighted (first-pass sample mean was timestep-biased,
  kept in results.json as Idd_samplemean_uA_biased).

## PPA
Areas [M, Mission134C]: POR 31,919 + BIAS 15,001 + CLK 36,343
= 83,263 µm². Power tt27: POR 3.59 µA (11.9 µW), BIAS fixtures
k1 ≈32.5 µA core (41.6 incl. replica fixtures [E]), CLK
26.6 µA avg at iref12.5 (87.8 µW), 12.5 µA en=0. No speed spec
exists for these blocks; delays/trips below vs intent/prior.

## POR134 — CONDITIONAL PASS (DC/tran, [E] parasitics)
PVT assert Δ (vref−nt1): 223 (ss−40) … 431 mV (ff105);
tt27 309, ss105 343, ff−40 285 mV. Inside Mission091 range
239–458 mV except ss−40 223 mV (16 mV below range floor —
retained flag, cold-ss corner not in 091 set). Deassert Δ
195–405 mV; hysteresis 23.8–33.7 mV all PVT (091: 25–30,
ff corners 23.8 slightly low). Brownout up 3.003 V all PVT
(ratio-exact under this TB, definition diff vs 093 noted in
132, not tuned); dn 2.895–2.933 V; BO hyst 69.7–107.7 mV
(below 093's 102–155 except ss). Idd 2.37–5.74 µA.
Tran ramp tt27 assert Δ 325 mV, ss105 362 mV ([E] caps add
~+16/+19 mV vs DC at this ramp rate).
MC n=16 tt27: assert Δ mean 310.2, sd 4.2, 302.5–318.5 mV;
BO dn mean 2.9159, sd 7.4 mV, 2.9067–2.9317 V. No MC failure
vs 091 range. POR42, FSM integration, nt1 export retained.

## BIAS134 — CONDITIONAL, nb_cascn flag WORSENS with real R model
Fixtures k1/k2 as Mission132 (9k/6k/11.5k µA). pb nodes PVT:
pb_tail 2.16–2.61, pb_fold 0.71–1.10, pb_bias 1.96–2.43 V
(k1/k2 combined). Replica output currents [E fixtures] stable:
tail-unit 3.03–3.10 µA (k1, expect 3.0), fold-unit 5.74–5.80
(expect 5.75), bias-unit 6.02–6.07 µA (expect 6.0) — mirror
ratios hold PVT. Startup (10 µs vdd+fixture ramp): nb_cascn
t90 8.9–9.8 µs, no overshoot, settles to OP value.
**Flag:** with the GF180 ppolyf_u subckt for drawn Rnb (vs
Mission132 plain 90 kΩ), i_srcnb = 6.37 µA tt27k1 (not 6.0)
and nb_cascn = 1.487 V tt27k1 (132: 1.458); ss k1 1.69–1.74 V;
**k2 nb_cascn 1.82 (ff) … 2.52 V (ss)** vs 132's 2.0–2.24 V.
System acceptance of nb_cascn headroom still owed; k2/ss is
the worst case and must be checked against the cascode load
it feeds before any k2 use. This is a model-form correction,
not a layout change.
MC n=16 tt27: k1 nb_cascn sd 5.4 mV, pb sd ≤1.4 mV, replica
currents sd 0.8–2.2%; k2 nb_cascn mean 2.172 sd 7.2 mV.
Noise (.noise, Vdd input): nb_cascn tt27k1 6.51 µV/√Hz @10 Hz,
513 nV/√Hz @1 kHz, 82.9 µVrms 1 Hz–1 MHz at fnoicor=0;
**fnoicor=1: 22.2 µV/√Hz @10 Hz, 212 µVrms integrated** —
flicker-dominated, Cnb 10 pF does not filter <1 kHz. pb_tail
23.8 µVrms (fnoicor=1). Whether this meets the AFE bias-noise
budget is [U] — no frozen bias-noise spec; do not claim pass.

## CLK134 — CONDITIONAL PASS at iref12.5; iref18 INCOMPATIBLE with intent
iref12.5 PVT rise delays rel cmdA: divA 21.5–25.5, cmdB
49.4–57.7, chbr 63.8–75.2, divB 70.2–81.8 ns (tt27:
23.4/53.4/69.3/75.8 vs intent 25.5/59.5/79.5/85 — still
faster than intent, ss105 closest). Fall delays ~+2 ns vs
rise. Skew: divA_b−divA +0.2 ns rise / +2.4 ns fall (tt27);
cmdA_b +2.1 ns fall. Non-overlap: both-high time 0.0 ns for
divA/divA_b, divB/divB_b, cmdA/cmdB, chbr/chbr_b at all PVT
(1.65 V / 0.8 V thresholds) — no overlap, dead time is the
~23 ns phase spacing itself. en=0: all outputs 0.000 V
(tt27+ss105), Idd 12.5 µA (bias diodes only).
**iref compatibility:** iref15 tt27 divB 64.6 ns, iref18
55.3 ns (ss105 60.3, ff−40 51.0) — 27% faster than iref12.5,
farther from intent. If PGA's iref18 candidate shares this
clockgen reference, phase timing breaks intent; clockgen
needs its own iref ≈10–12.5 µA (DLL/centring decision owed
since 132) or a separate reference. Do not share iref18.
MC n=16 tt27 rise: divA sd 0.43, cmdB sd 1.06, chbr sd 1.37,
divB sd 1.53 ns (mean 76.1, 72.8–78.8). Sensitivity [E jitter
proxy]: divB +17 ps/mV supply (3.0→3.6 V, fixed 1.65 V
threshold — sign is threshold-definition dependent), −0.68
ns per +10% iref. True jitter [U]: tran-noise not run
(bounded runtime); use sensitivities for budgeting only.

## Failures retired / retained
Retired: none of the 132 flags (BO hyst spread, nb_cascn,
clock faster-than-intent all persist, quantified PVT+MC now).
New: ss−40 POR assert below 091 floor; BIAS noise quantified
(flicker, no spec); iref18 incompatibility quantified.
Retained: density fill (POR 9 / BIAS 9 / CLK 12), signoff RC
PEX (Magic blocked), EM/IR, nt1 export, bias_valid FSM RTL
integration, POR42 owner gate, clockgen shielded far-east
placement + ~2.3 mm distribution skew, DLL/iref centring,
v16 source, nb_cascn system acceptance, owner craft verdict.
AFE not closed, 0 fully qualified, production HOLD.

## Files / rerun
run139.py (por|bias|clk|clk_mc), probe139.py (PASS),
results.json, sim/ curated decks+logs (large CSVs pruned,
anchors kept). Rerun: python3 run139.py por (MC_ONLY=1 for
MC only) / bias / clk / clk_mc; python3 probe139.py.
