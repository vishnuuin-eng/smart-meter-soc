# Mission091-C — comparator CMFB/offset/kick + LDO light-load PM
2026-12-26. Schematic only, no push, no layout, production HOLD, gates
≤105 °C, none relaxed. Labels [M] measured in deck, [E] arithmetic/proxy/
fixture, [P] proposal, [U] unqualified. Baseline mission090: preamp+b1p
kick CM 0.17 mV/diff 0.10 mV but output CM = Vdd−(Itail/2)·Rload with no
CMFB (R ±20% → CM ∓330 mV [E]), offset MC not run; LDO gb+RC PSRR min
28.9–42.9 dB all corners/loads, Iq 451 µA, light-load PM ~17–24° [E approx]
retained. Decks `scripts/run091.py` (PHASE=comp_op/comp_kick/comp_mc/
ldo_screen/ldo_screen2/comp_extra/ldo_full), blocks `src/blocks091.spice`,
results `results/results091_*.json`. ngspice-42, GF180MCU.

## Paper basis (owner-supplied, not republished)
Chen et al., ISCIT2005, low-kickback latched comparator: separate the
analog preamplifier from the positive-feedback dynamic latch; keep the
preamplifier continuously biased through the conversion so no large
instantaneous current exists in it; clock controls only the latch;
couple preamp→latch by current mirror (current coupling) rather than
direct voltage connection so latch regeneration transients are absorbed
by the cascode mirror and do not reach the inputs through Cgd/Cgs; small
latch devices. Our 090/091 implementation follows the separation,
continuous-bias and clock-only-on-latch principles; coupling differs —
preamp output drives the comparator input-pair gates (voltage coupling
into a high-Z gate, stage-1 drain swing isolated by the preamp output
resistance). Measured kick below (0.16 mV CM) is the evidence this
variant is sufficient here; a Chen-style current-mirror-coupled latch
redesign was not attempted (bounded scope) [P if kick budget tightens].

## 1. Comparator — dual-pair CMFB preamp (preamp091)
Topology: 090 NMOS pair (m8 L2) + 165 kΩ R loads, tail split into fixed
mirror main tail (m3, ~15 µA) + CMFB-driven auxiliary tail (m1, ~5 µA).
CMFB = dual PMOS pairs (gates outp/outb and vrefcm/vrefcm, m2 L2, 5 µA
tail each) + NMOS mirror load, output vo → 800k/200k divider (0.2) →
aux tail gate; Ccomp 10 pF at vo (15 pF option below). Standalone bias
branch 5 µA generates pb/nb [E fixture: in-system pb/nb from bias049].
Fixed main tail means a railed CMFB cannot kill the preamp (CM range
bounded ~0.4–2.1 V [E]) and startup is self-correcting.
Variant preamp091r = resistor-sense CMFB (2×300 kΩ sense + single pair),
same actuator. Variant cmfb_half = CMFB/bias currents halved
(rbias 600k, quad m1, main m6/aux m2).

### CM regulation [M] (Vid=0, bucket 1 pF)
| condition | cmfb CM V | cmfbR CM V | open (090) CM V |
|---|---:|---:|---:|
| tt27 / ss105 / ff-40 | 1.650 / 1.652 / 1.648 | 1.650 / 1.654 / 1.647 | 1.650 all (ideal fixtures) |
| Rload 132 kΩ (−20%) tt | 1.654 | 1.658 | 1.980 |
| Rload 198 kΩ (+20%) tt | 1.645 | 1.641 | 1.320 |
| R ±20% ss105 | 1.659 / 1.647 | — | — |
| R ±20% ff-40 | 1.652 / 1.644 | — | — |
| Vdd 3.0 / 3.6 V (vrefcm 1.65) | 1.650 / 1.650 | — | — |
| Vdd 3.0, vrefcm 1.50 | 1.502 | — | — |
| input Vcm 1.2 / 2.1 tt, ss | 1.650 / 1.650, 1.653 / 1.652 | — | — |
| cmfb_half tt/ss, R±20% tt/ss | 1.647/1.649, 1.654–1.641 / 1.657–1.642 | — | — |
CM error ≤±9 mV over corners + R ±20% + Vdd ±10% + input CM 1.2–2.1 V
[M], vs ±330 mV open-loop R sensitivity. Large Vid=50 mV: CM shifts to
1.683 V (+33 mV, output saturation, diff out 1.36 V) [M] — recovery after
large overdrive not simulated [U]. Gain unchanged by CMFB: 29.3/27.8/
30.7 dB tt/ss/ff [M], BW 1.0 MHz with 1 pF buckets (bucket pole;
7–8 MHz without, 090) [M]. Idd static: cmfb 35.1 µA tt (33.9 ss,
36.5 ff) = preamp 20 + CMFB 10 + bias 5 [M/E split]; cmfb_half
28.2/27.6 µA tt/ss; cmfbR 30.1 µA. ×3 ch cmfb_half ≈ 85 µA, 280 µW
if always on [E]; duty-cycle/gating still owed [P]. vrefcm source not
designed (1.65 V fixture; must track desired comp input CM, e.g.
divided bandgap — accuracy/PSRR of vrefcm transfers to CM [U]).

CMFB loop [E series injection at aux gate, parallel nb path unbroken so
T0 understated]: T0 12.4–13.0 dB, Ccomp10p+bucket UGB 0.70–1.04 MHz,
PM 50/59/44° tt/ss/ff; Ccomp15p PM 61/70/54°, UGB 0.51–0.79 MHz;
Ccomp5p PM 28–41° (reject); no bucket PM ~90–96° [M decks]. Recommend
Ccomp 15 pF (MOS cap ~3,000 µm² [E @5 fF/µm²]) for PM ≥54° all corners.
Startup [M]: Vdd ramp 0→3.3 V/10 µs (vrefcm ramp proxy), CM 1.623 V at
ramp end, 1.650 V by +4 µs, no latch/oscillation. Input CM step
1.65→2.10 V: output CM transient 1.635–1.652 V, settled 1.650 V <2 µs
[M]. Noise [M, fnoicor=0 default; worst-case flicker fnoicor=1 not run
[U]]: input-referred spot 163/56/22/14/13 nV/√Hz @0.1/1/10/100/1000 kHz,
integrated inoise 45.7 µV over 10 Hz–10 MHz (BW-dominated). Against ADC
noise budget unjudged [U]; R-load contribution dominates midband [E].

### Kick corners [M] floating 2 pF source, Vid=5 mV unless noted
| variant | CM peak mV tt/ss/ff | CM pp mV | diff peak mV | delay ns tt/ss/ff |
|---|---:|---:|---:|---:|
| base (no preamp) tt | 18.47 | 18.68 | 0.46 | 62.9 |
| open+b1p (090) tt | 0.17 | 0.27 | 0.10 | 44.1 |
| **cmfb+b1p** | **0.160/0.158/0.156** | 0.35/0.34/0.35 | 0.099/0.081/0.113 | 44.1/82.7/22.5 |
| cmfb (no bucket) | 0.68/0.65/0.71 | 1.12/1.05/1.18 | 0.33/0.27/0.38 | 45.1/83.2/23.1 |
| cmfbR+b1p | 0.172/0.167/0.172 | 0.33/0.30/0.35 | 0.068/0.054/0.078 | 47.9/89.2/24.4 |
| cmfb_half+b1p tt/ss | 0.167/0.163 | 0.36/0.34 | 0.101/0.083 | 44.1/82.7 |
Vid=1 mV cmfb+b1p: CM 0.168/0.163 mV tt/ss, diff 0.022/0.019 mV, delay
56/104 ns, correct [M]. Vid=−5 mV symmetric, correct [M]. Input Vcm
1.2/2.1 V: CM peak 0.131–0.171 mV tt/ss [M]. Rhold 100 kΩ Thevenin
proxy: CM 0.151/0.149 mV tt/ss [M/E]. CMFB does not degrade kick vs
090 open preamp (0.16 vs 0.17 mV); bucket still worth 4× CM kick.
cmfbR diff kick ~30% lower but delay +4–7 ns and 2×300 kΩ sense area
(~9,600 µm² [E]) — dual-pair preferred.

### Offset MC (bounded) [M]
Mismatch on (sw_stat_mismatch=1, .options seed), tt27.
DC method N=30, Vid=0, Vos=−Vdiff_out/29.15 (nominal gain):
cmfb Vos mean +0.08 mV, σ 0.62 mV, range −1.28…+1.15 mV; open σ 0.56 mV.
CM distribution cmfb: mean 1.6494 V, σ 1.5 mV, range 1.646–1.653 V [M]
(CMFB quad offset effect small). Ideal R-load elements carry no mismatch
in these decks [U]: poly R differential mismatch σ~0.5% [E assumed]
would add σ≈0.4 mV input-referred — real σ plausibly ~0.75 mV [E].
Tran decision bisection N=12 seeds, bracket ±4 mV, 6 iter (0.125 mV
resolution): cmfb+b1p Vos mean −0.09 mV, σ 0.58 mV, range −0.81…+0.94 mV;
base comp (no preamp) σ 0.83 mV, range −1.19…+1.31 mV [M]. DC and tran
σ agree (0.62 vs 0.58 mV); latch contribution small after preamp gain.
No offset spec exists from owner; σ~0.6–0.75 mV vs 090 estimate 0.6 mV
[E] and base comp σ0.86 mV (048) — preamp still improves net offset.
Input-referred noise not simulated [U] (090 estimate: R loads alone
~52 nV/√Hz diff [E]).

## 2. LDO — light-load PM fix
Baseline gb+RC (090 winner): PM at 0.1 mA tt 22.6° [E injection],
closed-loop vref→out peaking 7.5 dB, PSRR min 37.7 dB (screen dec10).
Screen tt27 0.1 mA (PM [E inj] / peaking dB / PSRRmin dB):
- Cc 10/20 pF: PM 19/16°, PSRR 24/20 — **falsified** (more Miller hurts
  both). Cc 2 pF: PM 30.9°, peak 6.8, PSRR 32.4. Cc 3 pF: 27.1/7.4/39.2.
- Rz 20 kΩ: PM 27.9°, peak 6.1, PSRR 38.9. Rz 1 kΩ worse.
- Cfb 5/10 pF: peaking 5.8/8.8, PSRR 32/28, injection PM >90° invalid
  (feedforward bypasses injection point — do not cite). Cfb 2 pF:
  PM 41.9°, peak 5.0, PSRR 37.5.
- ESR 2/3/5 Ω: PM 33/40/55°, peak 5.4/4.4/2.8, PSRR 41/42/43 — works
  but BOM-dependent (see §3). ESR 0.1 Ω: PM 19.7° (ceramic-like ESR
  makes baseline worse than nominal 0.5 Ω assumption [E/U]).
- Bleeder 0.2/0.35/0.5/1.0 mA: PM 38/46/54/70°, peak 5.4/4.1/3.8/2.7,
  PSRR 37/36/37/36 — works, Iq cost = bleeder current.
- ibuf400/buf64, pass100/400, rg100, cfo1p: PM 22–23° — falsified.
- Combos: **cc2+cfb2: PM 54.3°, peak 4.7 dB, PSRR 39.9 dB** (no bleeder,
  ESR 0.5 Ω nominal); cc2+rz20k+esr2: PM 57.3°, peak 2.4, PSRR 37.4;
  bleed0.2m+cc2+rz20k: PM 60.8°, peak 3.6, PSRR 32.0;
  cc2+rz20k: PM 35.2°, PSRR 33.3; cc10 combos PSRR ≤27 — reject.
Mechanism [E]: light-load output pole falls (pass gm low); reducing Cc
raises loop UGB past it / Cfb feedforward zero and ESR zero add phase;
bleeder raises pass gm directly.

### Winners corners/loads [M decks; PM E injection, peaking cross-check]
Injection PM >90°/no-crossing at ≥0.5–1 mA for cc2 variants is an
artifact (Cfb feedforward bypass) — do not cite; peaking + step decide
there. PSRR min over 100 Hz–10 MHz.
| variant | PM° @0.05m tt/ss/ff | PM° @0.1m | peak dB @0.1m | PSRRmin dB worst (load/corner) | Iq µA |
|---|---:|---:|---:|---:|---:|
| gb_rc baseline | 17/14/22 | 24/20/30 | 8.4/9.6/6.9 | 28.6 (0.05m ff) | 451 |
| **gb_cc2_cfb2** | **43/37/52** | **55/48/66** | 5.8/5.6/5.5 | **28.4 (5m ss); 33.1–39.4 @≤0.1m** | **451** |
| gb_cc2_rz20k_esr2 | 40/31/52 | 58/45/78 | 2.4/3.8/0.9 | 29.5 (5m tt) | 451 |
| gb_bleed0.2m_cc2_rz20k | 57/51/74 | 62/56/81 | 3.6/3.4/2.4 | 27.4 (5m ss) | 650 |
cc2_cfb2 at 0.5/1/5 mA: peaking ≤4.8/3.7/1.5 dB, PSRRmin 28.4–40.2 dB
all corners [M]. Honest read: cc2_cfb2 light-load PM improves
14–30°→37–66° [E inj] but peaking 5.5–5.9 dB suggests true PM nearer
~35–45° [E] — better, not proven ≥45° at ss105/0.05 mA. Bleeder variant
is the only one with PM ≥51° + peaking ≤4.0 dB at every light-load
corner, bought with +199 µA. ESR variant ss105/0.05 mA PM 31° FAILs
the provisional 45° gate despite best peaking at higher loads.
Step 0.1→5 mA dip tt/ss [M]: gb_rc −16.4/−21.6 mV settle10mV >8 µs
(window), cc2_cfb2 −10.0/−13.6 mV settle 0/0.42 µs, esr2 −10.8/−13.5,
bleed −8.5/−12.4 settle 0/0.38 µs. Step down 5→0.1 mA ringing
undershoot: gb_rc −55/−62 mV, cc2_cfb2 −30/−35 mV settle 8.7/>8 µs
(retained), esr2 −15/−26, bleed −8/−11 mV settle 0/8.5 µs.
Dropout [M]: vout 2.493 V @3.3 V all variants/corners; 50 mV-droop Vdd
2.52–2.58 V (ss worst), vout@Vdd2.6 ≥2.448 V — cc/cfb/bleed changes do
not move dropout. Iq (0 load) 451 µA gb variants, 650 µA bleeder [M];
gb Iq is 4× the 113 µA RC-only LDO (090) — PSRR margin cost retained.

## 3. BOM caps — owner decision required
Every PSRR-passing variant needs **two external caps**: Cpre 100 nF
(pass-supply RC pre-filter, Rpre 10 Ω on-chip) + Cout 100 nF. On-chip
nF caps are 0.5–50 mm² MIM [E] — impossible. Options:
A. Accept 2 ext caps (Cpre100n + Cout100n) + gb+RC+cc2/cfb2: best
   PSRR/PM, Iq 451 µA, 50 mV-droop Vdd ≤2.58 V.
B. One ext cap only: 090 fallback RC10+Cpre100n/Cout33n PSRR min
   20.2 dB tt marginal, light-load PM unqualified — not recommended.
C. ESR-dependent fix (cc2+rz20k+esr2): Cout must guarantee ESR≈2 Ω
   (tantalum or ceramic+series R, extra BOM item, step dip +~10 mV
   [E: 2 Ω×4.9 mA]); ceramic ESR ~0.01–0.1 Ω would void the fix.
D. Bleeder fix: +200–500 µA standing current forever (battery/meter
   standby budget decision).
Cap specs to freeze [P/U]: capacitance at DC bias (X7R derating),
ESR range over temp/freq, voltage rating ≥3.6 V, pin count (Cpre node
needs a pin unless Rpre/Cpre re-architected), placement/ESL.
No owner LDO spec (PSRR/PM/Iq/dropout/load range) exists; 20 dB PSRR
min and PM≥45° used here are provisional gates [E], not customer spec.

## PPA summary
- Comparator cmfb_half+b1p (recommended): kick CM 0.163–0.167 mV /
  diff 0.083–0.101 mV tt/ss [M], delay 44/83 ns tt/ss [M], Idd
  28.2/27.6 µA/ch tt/ss [M] (93 µW/ch tt [E]; ×3 ch 85 µA/280 µW),
  Vos σ 0.58 mV tran MC [M], CM 1.641–1.657 V over R±20%/corners [M].
  Area est [E]: pair+loads ~6–8k µm² (090) + quad/mirror/tails ~1k +
  divider/bias resistors (800k+200k+600k poly ~26k µm² @16 µm²/kΩ —
  divider/bias R area dominates; use high-sheet poly or MOS pseudo-R
  [P]) + Ccomp15p MOS ~3k + buckets 1k µm². Resistor area is the main
  PPA risk of this CMFB form; cmfbR sense resistors similar.
- LDO gb_cc2_cfb2: PSRRmin ≥28.4 dB all corners/loads 0.05–5 mA [M],
  light-load PM 37–66° [E inj]/peaking 5.5–5.9 dB, Iq 451 µA [M],
  dropout 50 mV-droop Vdd ≤2.58 V [M], area pass200+EA+buffer as 090
  (Cc 5p→2p, Cfb 1p→2p: net cap area ~unchanged [E]), +2 ext caps BOM.

## Failures retired / retained (honest)
- Preamp output-CM PVT risk (090 main qualification risk): **retired at
  schematic level** — CMFB holds CM within ±9 mV over corners, R ±20%,
  Vdd ±10%, input CM 1.2–2.1 V, MC σ 1.5 mV [M]. NOT_QUALIFIED for
  production until: vrefcm source designed, R-mismatch (ideal-R decks),
  fnoicor=1 noise, large-overdrive recovery, real Int2 chain deck, PEX,
  divider/bias resistor area solution.
- Comparator kick: remains retired conditional on preamp adoption
  (0.156–0.172 mV CM all variants/corners [M]); offset σ improved
  0.83→0.58 mV vs base [M MC bounded N=12 tran/30 DC, tt only].
- LDO light-load PM ~17°: **improved, not fully retired** — cc2+cfb2
  gives PM 37–66° [E inj] / peaking ~5.7 dB at 0.05–0.1 mA with no Iq
  or BOM cost and PSRRmin ≥28.4 dB everywhere [M]; ss105/0.05 mA
  margin vs provisional 45° gate unproven. Bleeder variant retires it
  (PM ≥51°, peaking ≤4 dB) at +199 µA — owner Iq/BOM decision (§3).
  Cc increase, ibuf/pass/rg/cfo changes: falsified, do not retry.
  Down-step ringing/settle tail retained in all variants (bleeder best).
- No owner specs exist for comp offset/kick or LDO PSRR/PM/Iq/dropout;
  all PASS language above is vs provisional gates [E], not customer spec.
Production HOLD unchanged; nothing pushed; layout gated.
