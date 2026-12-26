# Mission 095-B — LDO MC / noise / current-limit / startup-short

GF180MCU 3.3 V, schematic only, no layout, no AFE PVT/MC, nothing pushed,
production HOLD, ≤105 °C. Baseline = Mission 093 final LDO: Rz100k,
bleed 100 µA (24.93 kΩ), Rpre 5 Ω, Cpre 100 nF eff, Cout 150 nF eff,
ESR 0.05 Ω, Cc2p/Cfb2p/Cff10p, kscale2, ibuf200u, bufm32, passm200,
vout 2.493 V, Iq 551 µA. ngspice-42 (`~/workspace/tools/ngspice42`).
Labels: **[M]** measured deck, **[E]** arithmetic / assumed-sigma scenario,
**[U]** unqualified / fixture-dependent.

Fixtures retained from 091/093 **[U]**: vref = 1.216 V ideal source,
bias049 master currents are ideal current-source fixtures, divider
R1/R2 (1.05 MΩ/1 MΩ), Rz, bleeder, Rpre and Cc/Cfb/Cff are ideal R/C
elements — the deck has **no PDK passive mismatch/global models**, so
passive spread below is an assumed-σ scenario, not foundry MC. Real
bandgap noise/PSRR/startup, bias-source noise/PSRR, board ESL/impedance,
thermal and PEX remain owed. No owner LDO spec exists; gates below are
provisional **[E]**: PSRRmin ≥20 dB (100 Hz–10 MHz), peaking ≤3 dB,
PM(inj) ≥45° at light load, vout MC 3σ ≤ ±25 mV (±1 %), short-circuit
≤20 mA steady, startup settle10mV ≤100 µs at 10 µs supply ramp,
onoise ≤100 µVrms (10 Hz–100 kHz).

## 1. Mismatch / global MC [M] + passive scenario [E/U]

DC OP MC, fresh seeds 950001+ (`results095_mc_dc.json`, 603 decks):

| group | corner/load | n | vout mean | vout σ | min–max | Iq σ |
|---|---|---:|---:|---:|---|---:|
| mismatch | tt27, 0.1 mA | 150 | 2.49319 V | **1.55 mV** | 2.4886–2.4971 | 0.5 µA |
| mismatch | ss105 (3.0 V), 5 mA | 80 | 2.49246 V | **1.76 mV** | 2.4879–2.4976 | 0.5 µA |
| mismatch | ffm40 (3.6 V), 0.05 mA | 80 | 2.49303 V | **1.82 mV** | 2.4895–2.4974 | 0.7 µA |
| global+mismatch | tt27, 0.1 mA | 80 | 2.49319 V | **1.83 mV** | 2.4887–2.4977 | 0.6 µA |
| global only | tt27, 0.1 mA | 50 | 2.49309 V | **0.000 mV** | — | 0 |
| mis + passive, σ_Rdiv=0.2 %/R | tt27, 0.1 mA | 80 | 2.49281 V | 3.72 mV | 2.4802–2.5017 | 16.6 µA |
| mis + passive, σ_Rdiv=0.5 %/R | tt27, 0.1 mA | 80 | 2.49216 V | 10.64 mV | 2.4662–2.5164 | 17.9 µA |

- Transistor mismatch alone: vout 3σ ≈ 4.7–5.5 mV (0.19–0.22 %) — passes
  provisional ±1 % with large margin. Global variation adds ≈0.96 mV in
  quadrature [E]. **Global-only σ=0 is a null control: in this PDK deck
  `sw_stat_global` is inert unless `sw_stat_mismatch=1`** — global MC must
  always be run with mismatch on.
- Passive scenario [E/U] (independent draws: divider R σ as labelled,
  Rz/bleed 15 %, Rpre 20 %, Cc/Cfb/Cff 5 %, Cout/Cpre eff 20 %,
  ESR lognormal σ_ln=0.5): divider matching dominates vout σ
  (0.2 %/R → 3.72 mV, 3σ=11.2 mV PASS; 0.5 %/R → 10.64 mV, 3σ=31.9 mV
  **FAIL vs ±1 %**). Bleeder spread dominates Iq σ (≈17 µA). Divider
  resistor type/area/matching is therefore a first-order layout/trim
  decision [U — no PDK resistor MC in deck to confirm σ].

AC MC (`results095_mc_ac.json`, 200 items × PSRR/peak/loop):

| group | n | PSRRmin min/med | peaking max/med | PM(inj) min/med |
|---|---:|---|---|---|
| mismatch only, tt27 0.05 mA | 30 | 45.1 / 46.6 dB | 1.18 / 1.17 dB | 86.1 / 86.4° |
| mis+passive, tt27 0.05 mA | 50 | 40.8 / 45.6 dB | 2.88 / 1.15 dB | 63.0 / 85.8° |
| global+mis+passive, tt27 0.05 mA | 30 | 41.5 / 45.9 dB | 2.24 / 0.89 dB | 68.1 / 90.4° |
| mis+passive, ss105 5 mA | 50 | **27.3** / 30.7 dB | ~0 dB | no crossing [E artifact, as 093] |
| mis+passive, tt105 0 mA | 40 | 39.8 / 46.6 dB | **4.11** / 2.57 dB | **43.1** / 58.7° |

PSRR passes provisional 20 dB in every MC sample (worst 27.3 dB).
**Retained tail failure: tt105 zero-load peaking up to 4.11 dB / PM down
to 43.1° under passive spread** (nominal tt105/0: 2.61 dB / 58.6°) —
passive spread, not transistor mismatch, drives it. Mitigation owed
(Rz/Cc/Cfb tolerance control, bleeder floor already 100 µA, or accept
peaking at zero load if the load never disconnects — owner/system call).

## 2. Output noise [M, vref-fixture caveat]

`.noise v(out) Vref`, dec 20, 0.1 Hz–10 MHz, fnoicor=0 unless noted
(`results095_noise.json`, `results095_noise2.json`):

| corner/load | 0.1–10 Hz | 10 Hz–100 kHz | 0.1 Hz–100 kHz | 100 kHz–1 MHz | 0.1 Hz–10 MHz |
|---|---:|---:|---:|---:|---:|
| tt27, 0.1 mA | 11.4 | **54.3** | 55.5 | 56.9 | 79.6 µVrms |
| tt27, 5 mA | 11.4 | 52.7 | 53.9 | 49.5 | 77.1 µVrms |
| ss105, 0.1 mA | 13.0 | 61.7 | 63.0 | 53.5 | 82.7 µVrms |
| ffm40, 0.1 mA | 10.0 | 47.2 | 48.3 | 47.6 | 68.0 µVrms |
| tt105, 0 mA | 12.0 | **64.7** | 65.8 | 67.8 | 94.5 µVrms |
| tt27, 0.1 mA, fnoicor=1 | 37.9 | 70.1 | 79.7 | 59.7 | 99.6 µVrms |

PSD tt27/0.1 mA: 5263 / 1575 / 511 / 241 / 195 / 132 / 4.3 nV/√Hz at
1 / 10 / 100 Hz / 1 k / 10 k / 100 k / 1 MHz. 100–500 Hz (metrology
band): 6.8 µVrms tt27, 7.6 µVrms ss105. Passes provisional
≤100 µVrms (10 Hz–100 kHz) at all corners/loads, both fnoicor settings.
**Caveat [U]: vref fixture is noiseless** — real bandgap noise transfers
to output at LF gain ×2.05 [M cl_gain] (e.g. 10 µVrms at vref → ≈20 µVrms
at out, added in quadrature [E]); bias master-current fixtures are also
noiseless. Divider-resistor thermal noise (≈92 nV/√Hz at fb for
R1‖R2=512 kΩ [E]) and EA flicker are included in the deck numbers.
Limit candidate noise = base within 0.1 µVrms (tt27/ss105/tt105 re-checked).

## 3. Current-limit / soft-start candidate [M]

Topology (`src/ldo095.spice:ldo095_lim`): replica sense PMOS m=2/200
(gate = pass gate, source = vpre) → Rsense to gnd → NMOS inverter
(invm8, Rgc pull-up to vpre) → PMOS clamp (clampm8) pulling pass gate up.
Gate resistor rg between buffer and pass gate is essential — without it
the clamp fights the m=32 source-follower buffer and only limits short
to 31.9 mA (Rsense 5 kΩ). Screened 18+6+9+5 variants
(`results095_screen*.json`); falsified/retained: rg500 short deck and
clamp-on-EA-output (`limga`, base-like AC) short decks **timed out**
(clamp-loop convergence/oscillation — do not retry as-is); rg5k costs
PSRR (ss105/5 mA 30.5→25.2 dB) and peaking (tt105/0 2.61→3.99 dB);
Rsense ≥6.5 kΩ over-limits (short ≤7.7 mA, recovery ≥60 µs);
soft-start-only vref RC (470 kΩ·100 pF) gives startup peak 46.4 mA but
settle10mV 262 µs, Css area ≈50k µm² [E], and no short protection.

**Frozen candidate: sensem2, Rsense 4 kΩ, invm8, clampm8, Rgc 20 kΩ,
Cgc 0.01 pF, rg 1 kΩ** (`results/lim_choice.json`):

| metric [M] | base (093) | lim candidate |
|---|---|---|
| Iq, 0 load / 5 mA (6 corners) | 550–551 / 5550–5551 µA | 551–552 / 5606 µA |
| AC qual 6 corners × 0–5 mA | PSRRmin ≥30.2 dB, peak ≤2.61 dB | **PSRRmin ≥28.96 dB, peak ≤2.87 dB, PM(inj) ≥57.0° light** |
| load step 0.05↔5 mA dip/ov | −10.3 / +7.6 mV worst | −10.6 / +7.9 mV worst, settle1mV ≤9.2 µs |
| dropout 50 mV-droop Vdd @5 mA | 2.50–2.56 V | 2.52–2.56 V |
| DC load ceiling | regulated ≥15 mA | regulated ≥15 mA (limit onset >15 mA in regulation — see below) |
| short 0.1 Ω steady tt27/ss105/ffm40/tt105 | 80.8 / 41.8 / 135.8 / 80.2 mA | **11.35 / 19.27 / 9.86 / 11.98 mA** |
| short pass dissipation [E] tt27 | ≈233 mW | ≈37 mW (ss105 ≈56 mW) |
| short recovery to 10 mV tt27 | 11.4 µs | 43.2 µs (charge-limited, no overshoot) |
| startup peak, 10 µs ramp, 0.1 mA tt/ss/ff | 93.3 / 57.8 / 142.9 mA | **53.9 / 50.8 / 55.8 mA**, settle10mV ≤30.5 µs |
| startup peak, 100 µs ramp | 27.8–30.6 mA | 21.6–23.6 mA |
| startup peak, 1 µs ramp | 259.9–313.3 mA | 259.8–312.9 mA (**Cpre-dominated, see below**) |
| startup peak, 1 ms ramp | 5.8–7.4 mA | 5.8–7.5 mA |

Short MC (mismatch): tt27 11.33±0.07 mA (n=29, 1 seed timeout retained),
ss105 19.33±0.20 mA (n=15) — ss105 is the worst corner, still ≤20 mA
provisional but with little margin. Short peak current (190 mA tt27,
287 mA ss105) is Cout/Cpre dump into the short before the clamp reacts;
time above 20 mA falls 25.9 µs → 0.55 µs (tt27) and excess charge
20–40 µs falls 1.59 → 0.22 µC. Rshort 1/10/100 Ω tt27 lim: 11.35/11.33/
11.15 mA steady, peak ≤12.8 mA.
**Honest limit semantics:** this is a short/startup (large-Vsd) limiter,
not a precision DC current limit — in normal regulation (Vsd≈0.8 V) sense
ratio is lower and the LDO still regulates at 15 mA load. That is
arguably desirable (no foldback into legitimate load), but a sustained
overload between 5–15 mA is **not** limited; thermal/owner spec owed.
**Cpre inrush is not limited by this circuit:** at 1 µs supply ramp the
286 mA peak (tt27) is Cpre 100 nF charging through Rpre 5 Ω. Rpre 22/47 Ω
cuts it to 120.9/63.6 mA but costs PSRR (tt27 light 46.6→34.7/33.5 dB;
ss105/5 mA 29.7→24.6/25.8 dB) — supply-ramp/board-impedance spec or a
precharge switch is the real fix [U]. Same mechanism dominates brownout
recovery inrush (below).

PPA [E]: added devices sense m2 + clamp m8 + inv m8 + Rsense 4 kΩ +
Rgc 20 kΩ + rg 1 kΩ ≈ <1k µm²; Iq cost +1.2 µA at zero load, +55 µA at
5 mA (sense replica current). No extra external components/pins.

## 4. Startup / prebiased / short / brownout [M]

Startup (vref ramped with vdd [U — real bandgap startup unknown];
093 kept vref DC and got the same tt27 peak 93.3 mA): no overshoot
(≤0.01 mV) in all 36 decks (3 corners × ramps 1 µs–1 ms × loads);
lim settle10mV 25.6–56.2 µs at 1–10 µs ramps, ≈102 µs at 100 µs ramp
(ramp-bound), ≈997 µs at 1 ms ramp. Charge from supply ≈0.94–1.08 µC
at 0.1 mA load (Cpre+Cout charge ≈0.70 µC [E] + bias/load).
Prebiased output (Cout precharged 1.0/2.493/3.3/3.6 V, 10 µs ramp):
settles to 2.493 V in 20.3–24.1 µs (lim), no overshoot above prebias,
but supply **backfeed peak −40 mA (pre 1.0 V) to −342 mA (pre 3.6 V
tt27) / −360 mA (ffm40)** through pass body diode + Rpre into the ideal
supply source [M deck, U board] — a real supply that cannot sink, or a
blocking/precharge device, must be specified if prebias is possible.
Brownout (tt27, dip 1 µs edges): 2.6 V/10 µs dip — vout min 2.490 V,
recovery immediate, both variants; 2.0 V/50 µs — vout min 1.80–2.00 V,
recovery 6.3–24.2 µs, recovery inrush 124–135 mA; 1.0 V/50 µs — vout
collapses (−0.04 V at 5 mA load, Dclamp), recovery 9.0–87.1 µs (lim
slower, charge-limited), inrush ≈202 mA, backfeed ≈−206 mA. Lim does
not worsen brownout depth; it slows deep-dip recovery at 5 mA load.
POR/bias_valid gating of the load during startup/brownout remains owed
(system level, as 093).

## 5. Verdict / owed

- **MC:** transistor mismatch+global vout σ ≤1.83 mV, PSRRmin ≥27.3 dB
  in all AC MC samples — provisional gates pass. Divider matching
  (σ_R ≤0.2 %/R needed for ±1 % 3σ) and tt105 zero-load peaking tail
  (4.11 dB / PM 43.1° under passive scenario) are the retained risks.
- **Noise:** 46–65 µVrms (10 Hz–100 kHz) corners/loads, 70 µVrms
  fnoicor=1 tt27 — passes provisional gate, **excluding real bandgap/
  bias noise (×2.05 vref transfer)**.
- **Current limit candidate adopted for schematic:** rg1k/Rsense4k
  replica clamp — short 9.9–19.3 mA corners (was 41.8–135.8 mA),
  startup peak @10 µs ramp 50.8–55.8 mA (was 57.8–142.9 mA), AC cost
  PSRRmin −1.2 dB worst, peak +0.26 dB worst, Iq +1.2 µA idle.
  Not a DC overload limit (>15 mA regulates); Cpre/prebias/brownout
  inrush and backfeed are board/supply-spec items, not fixed on-chip.
- Failures retired: 3 (MC unknown, noise unknown, unlimited short/
  inrush). Retained: passive-spread peaking tail, divider-matching
  requirement, ss105 short margin (19.3 vs 20 mA provisional), Cpre
  fast-ramp inrush, prebias backfeed, limga/rg500 clamp timeouts,
  1 short-MC seed timeout.
- Owed [U]: owner LDO spec (PSRR/PM/Iq/noise/load range/limit),
  real vref+bias noise/PSRR/startup integration, divider resistor
  PDK MC + layout matching, thermal (short ≈37–56 mW pass [E]),
  board supply ramp/impedance/sink capability, ESL, PEX, load
  spectrum >5 mA, POR gating. Production HOLD, layout gated,
  nothing pushed.

Artifacts: `src/ldo095.spice`, `scripts/run095.py` (phases probe/mc_dc/
mc_ac/noise/screen/screen2/screen3/screen4/qual/tran/noise2),
`scripts/analyze095.py`, `decks/` (all decks), `results/results095_*.json`
+ console logs + `summary095.json` + `lim_choice.json`.
`MANIFEST.sha256` covers REPORT/decks/scripts/src/results (excl. raw/logs).
