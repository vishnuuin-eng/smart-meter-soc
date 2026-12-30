# Mission148 slice C — BG candidate feasibility (no adoption, no push)
Sources: mission112_dynshift (bg111_r2s15 + bg109 DACs + ref_buf104, dyn decks),
mission109_dac_flicker, mission111_curv_trim_fold, mission105_x4bg,
mission101/102 (DEM/notch), mission119_bg_blocks, mission136/140 (layout/info140_bg.json).
Labels: [M] measured here/prior, [E] estimate/analytic, [U] unmeasured.

## 1. Architecture as built (x2, 713,763 um2 envelope 881x810, Idd 257uA tt27 [M140])
Per core A and B (fully duplicated, DEM rotation offset B=231 vs A=123,
servo-chop opposite phase):
- CORE (BG115_CORE, 409.8x238.6=97,778 um2): 3-branch PMOS cascode mirror
  (unit W18L6 m4 + casc W18L3 m4) DEM-rotated among nt1(Q1 1x PNP),
  nt2(R1+Q2 8x PNP), vref(R2 curv: 85% ppolyf_u + 15% pplus_u, +Q3);
  Icore~5.5uA; nn/ibn/icn2/ibp/icp1 bias output branches; NMOS mirror;
  vbc/nb cascode-bias diode stacks; folded-cascode servo amp
  (sin14: input W14L5.6 m16/side, fold W10L16 m8, ncasc W14L16 m4,
  PMOS cascode mirror load) forcing nt1=nt2; DEM 3x3 PMOS matrix (ph1-3,
  25.6kHz=Fs/32).
- AUX (BG119_AUX, 266x202.4=53,838): servo chop TG switches (sch/schb
  25.6kHz, input+drain swap), startup detector+seed resistors/switches
  (bg092/093 lineage, masked by stb), pg clamp, Rseed2 vref->nt1,
  caps: Cnt1/Cnt2 20pF ea (100x100 plates=20k um2 ea, dominant),
  Cvref 7pF, Cpg 3pF, Cnb 1pF, Cst 0.25pF.
- CONST DAC (BG119_DAC_CONST, 241.13x309.3=74,583): 8b offset-binary
  segmented PMOS array (unit 24nA, always-on, NMOS-steered to att diode
  or dump diode), servo amp A1 forcing vr=vref across Rref (ppolyf_u,
  Iref 768nA, ratio-metric), 8:1 attenuation NMOS mirror (att+stand
  WL3 per mission109), standing source ~mid-code, output sink into vref.
  LSB ~0.59mV, range ~151mV [M109]. Codes sA0-7/sB0-7 independent.
- PTAT DAC (BG119_DAC_PTAT, 146.68x221.74=32,525): 6b segmented PMOS
  array gate=core pg (PTAT reference, no own amp), long-L (L20) units,
  8:1 att mirror (att WL3/stand WL2, standk6.405 in 112 stack),
  standing source, sink into vref. Slope LSB ~2uV/K. Codes tA0-5/tB0-5.
Shared once:
- NOTCHBUF (BG119_NOTCHBUF, 386.48x296.72=114,676): SC notch
  CsA1-3+CsB1-3 5pF ea sampling vrefA/B at DEM phase middles -> share
  Chold 20pF once/period (vnotch); chop2 buffer (buf104_chop2, input
  240/4 ABBA, bch/bchb) + bias_gen_buf + Riso 3k + Cdec 20pF;
  post-notch Cq1/Cq2 10pF -> Chold2 20pF -> vout. Buffer/notch noise
  is NOT averaged (common path).
- Clocks (ph/sch/cks/cksh/bch/ckq, clockgen external to BG bbox),
  trim registers (external), supplies.
Block sum 632,125; envelope/block=1.129 (88.6% fill) [M140].
Per-core duplicated set = 97,778+53,838+74,583+32,525 = 258,724 um2.
Trim: const+PTAT per core, frozen static target 1.21555V, dynamic
shift x2 +0.262..+0.510mV, trim MC static+dynamic 128/128 [M112].
Noise: static x1 84.8uV tt27 (109 stack) / eff x1 36.4uV after
DEM+chop+notch retention; x2 SNDR20 85.76/85.91dB, x1 85.06/85.32
thin, gate 85, BG ceiling 68.4uV/target 34.2uV [M109/103].
DAC att sink+diode+standing dominated pre-fix (51+25+19uV of 60.3uV
DAC group); servo amp 0.24uV, chop/amp-enlarge falsified [M109].

## 2. Bounded sim run here [M148]
OP from dyn112 decks (tran stripped): x1 vrefA 1.21600V Idd 135.3uA;
x2 vrefA 1.21600V Idd 257.1uA tt27. Static noise (clocks frozen DEM
identity/chop straight, Ravg 100k/core to vavg, 0.1-500Hz, fnoicor=1,
112 curvature stack): x1 88.64uVrms, x2 62.68uVrms, ratio 0.707 =
ideal 1/sqrt2 averaging, cores independent. Static != eff (dynamic
DEM/chop/notch removal not in .noise; no PNoise in ngspice [U]).
Decks/logs in /tmp/m148sim/. No tran/MC/PVT run (not needed for
feasibility ranking; prior 109/112 numbers cover those).

## 3. Candidates
### A. x1, DAC current scaling
Drop one core set: -258,724 block, envelope ~0.40-0.43mm2 [E, same
fill + small NOTCH shrink removing CsB/TG], Idd 135uA [M148],
-41% area / -47% power vs x2. But eff noise x1 ~36-38uV [E from
109/148], SNDR margin +0.06/+0.32dB only [M109] — thin vs fnoicor,
buffer [E], PEX, ADC dump uncertainties; offset sigma un-averaged
(core 3.26mV vs avg 2.17mV [M105], trim range ample but slope/box
yield per-core). Pure DAC current scaling does NOT fix this: output
sink/standing flicker voltage = i_n x R_eff(core); raising DAC
currents at fixed WL raises i_n; at WL proportional to I, i_n still
rises ~sqrt(I) [E]. Lever is WL at fixed current (already WL3;
WL4 gave 87.2->86.2uV static pre-PTAT [M109], diminishing).
Higher att ratio (16:1) only shrinks diode-side share, not the
dominant output sink. Verdict: feasible PPA, NOT feasible margin
without another noise lever; highest-risk candidate.
### B. x1 enlarged devices/current
Spend part of saved 259k on WL: att/stand WL4-6, mirror/servo WLx1.5-2.
To match x2 static (62.7uV) need PSD halved across ALL contributors
incl. PNP/R/buffer-shared path — MOS WL alone cannot reach it [E];
realistic +20-50k um2 buys maybe 88.6->70-78uV static [E/U, needs
contributor-ranked quiet-clone sim at 112 stack first]. Raising
Icore x2 (R1/R2 halved, W x2 same Vov): mirror i_n PSD x2 but
R_eff^2 /4 => referred PSD /2 for mirror/DAC-sink terms, at +~60uA
and PNP/R noise re-balance, headroom/startup/DEM ripple requal [E].
That is the only x1 variant with a mechanism to approach x2 noise,
still ~0.45mm2/195uA [E] vs x2 0.714mm2/257uA. Verdict: B-current
worth one bounded contributor+OP/noise sim slice; B-WL-only weak.
### C. x2 sharing AUX/DAC/notch/buffer/trim
Already shared: NOTCHBUF whole (notch caps per-core CsA/CsB must stay
— simultaneous sampling of independent vrefs at offset DEM phases;
Chold/buffer/post-notch/bias/Riso/Cdec shared), clocks, trim regs.
Truly shareable, small: const-DAC servo amp+Rref+pref generating one
gp for both segment arrays (saves amp+bias+Cgp+Rref ~15-25k of one
74.6k block [E]); segments/att/dump/standing/output must stay
per-core (independent injection + codes). Costs: gp noise common-mode
(small group 2.8uV [M109], averaging loss negligible), servo senses
only vrefA (or averaged vref) => B ratio-metric error when codes/
offsets differ, gp routing across cores, startup/single-point
failure, full trim MC requal. AUX sharing: essentially none — Cnt/
Cvref/Cpg sit on per-core nt/vref/pg nodes, startup/chop per core;
sharing vbc/clamp bias ties cores together, defeats independence,
saves <5k [E]. PTAT DAC: reference is per-core pg/vbc by construction;
tying pgA=pgB makes cores fight and kills DEM independence — no.
Trim sharing: codes must stay independent (per-core offset/slope);
only register/clock already external. Verdict: max ~20-30k envelope
(3-4%) for disproportionate coupling/requal risk. Reject except
possibly const-DAC gp if a redraw happens anyway.
### D. x2 smaller cores
Levers ranked by area: Cnt 20p->10p saves ~20k/core plates (40k
total) but nt DEM ripple (2.2-2.3mVpp [M101]) / settling / charge
injection rise, notch cancellation assumption stressed [U];
Cvref/Cpg shrink similar smaller; const DAC Rref/Cgp/segment array
and PTAT long-L segments are matching/flicker-sized, shrink trades
directly against the 109 lever; mirror/servo WL 0.7x => their PSD
x1.43 [E]. NOTCHBUF caps (Cs/Chold/Cq/Cdec plates ~45k) shrink =>
kT/C, injection, ripple up; buffer shrink bad (shared, un-averaged
6.1-8.8uV eff [E109]). x2 SNDR margin is only +0.76dB, so D spends
real margin. Verdict: Cnt/Cvref cap shrink is the only sizable,
testable lever (one tran+noise slice); expect 30-50k envelope [E],
not transformational.
### E. DEM/chop/notch improvements
fdem 25.6->51.2/102.4kHz: DEM flicker residual falls (9.1uV@25.6k
->2.6uV@102.4k base sizing [E101]) but breaks Fs/32 notch sync,
raises clock coupling (140 shield residual already 269uVpp, NOTCH-
internal bch->vout 1.087fF), clock power, settling in 6us windows.
DEM/rotation of DAC att mirror units: could relax att/stand WL3,
but gate-area saving only ~4.6k/core [M109] — layout saving modest,
new clocks into quiet DAC. DAC servo chop falsified [M109].
6-sample notch: +caps/TG area, ripple down, flicker unchanged.
Buffer AZ: buffer already chop2; eff [E] unmeasured — measuring it
(tran-noise/PNoise-equivalent) may matter more than changing it.
Verdict: no area win; fdem raise is a noise-margin lever only if
x1 (A/B) is pursued, with coupling requal.
### F. Wide-short
Envelope 881x810 AR1.09 already near-square; wide-short (e.g.
~1200x595) is same BG area, redraw+DRC/LVS/PEX+shield requal, vref/
clock routes lengthen. Value is floorplan/routing only (mission144
credited BG wide-short +0.106mm2 logic-equivalent [E144]), not PPA.
Shelf rearrangement (AUX/PTAT beside COREs) risks Cnt/vref adjacency
and the 140 VSS-shield geometry. Verdict: do only if floorplan/DRT
evidence demands it; zero BG PPA gain.

## 4. Ranking / recommendation (feasibility only, no adoption)
1. Keep x2 as baseline; C sharing and F wide-short do not pay.
2. If area must fall: B-current (x1, Icore x2, WL x2) is the only
   candidate with a noise mechanism; gate it on contributor-ranked
   static noise + tran ripple + trim-range sim at 112 stack, and
   accept SNDR margin will still be < x2.
3. D-Cnt shrink is the cheapest x2 area test (30-50k [E]).
4. A plain x1 fails margin prudence (+0.06dB) despite best PPA.
Retained all prior: fnoicor query, buffer eff [E], dynamic MC,
PEX/signoff, ADC dump, clockgen, 0 fully qualified, production HOLD.
