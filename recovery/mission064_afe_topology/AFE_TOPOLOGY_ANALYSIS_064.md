# Mission 064 — AFE topology area-reduction analysis (GF180 smart meter)

2026-12-25. Analysis only, production HOLD. **Every area/power number for a
proposed topology is an ESTIMATE, not measured and not laid out.** Only the
Mission 062 drawn geometry and Mission 063 arithmetic are repo evidence.
Gates unchanged: SNDR ≥85 dB at 20 mVpk preserved, −40…105 °C, CM ≤1.70 V
freeze, OTA I_merge_GH baseline, Fs 819.2 kHz/ch, 500 Hz metrology band.

## 1. Baseline evidence (repo, not estimate)

Mission 062 (`mission062_layout_pex/CHECKPOINT.md`): GF180MCU variant D,
5LM, **MIM-B 2 fF/µm²**; 1 pF unit FuseTop 25×20 = 500 µm², drawn pitch
31×30 µm; compact pitch proposed 28.5×27 = 769.5 µm²/pF-unit. Sparse drawn
banks: PGA caps 118,015 µm² (75 pF incl. Cnb 10 pF; Cfb 47 pF alone =
23,500 µm² FuseTop floor), integrator caps 36,340 µm² (9.5 pF), resistor
bank 50,832 µm² (71 units). DRC geometry-clean (density-only violations),
LVS PASS vs as-laid schematic; matching/dummies/bottom-plate parasitic
NOT_QUALIFIED.

Mission 063 (`mission063_batch34/passive_compaction063.json/.py`): compact-
passive ESTIMATE per channel = PGA caps 57,712 + int caps 8,464 = 66,176 µm²;
drawn MOS per channel = OTA core 17,915 + aux chop/trim 86,087 + PGA MOS
58,346 + driver×2 130,113 + int switches 15,052 + comparator 10,329 =
317,842 µm²; shared MOS = bias 4,039 + ref hybrid 21,835 + LDO 48,654 +
BG footprint 22,398 [E] = 96,926 µm²; resistor bank compact [E] 24,619 µm²
counted once. **3-ch total 1,273,599 µm² vs 330,000 keepout (+943,599).**
Missing passives (LPF cap, bucket, Vcm decap, BG Cvref, LDO caps) make this
a lower bound.

Two facts drive everything below:

1. **Passives are not the whole problem.** Even with compact passives,
   drawn MOS is 318k µm²/ch — aux (86k) and driver×2 (130k) sparse layout
   dominate. Any topology estimate that keeps drawn MOS cannot fit; any
   estimate that fits assumes a compact MOS redesign that is unproven.
2. **Shared blocks alone are ~119k µm² ESTIMATE** (96,926 shared MOS +
   ~22k shared resistors: LDO divider/Rnb portion of the resbank). That is
   36% of the keepout before any channel exists. If the 330k keepout is
   meant to exclude LDO/BG, say so explicitly — the verdicts shift by
   ~71k µm², but no parallel 3-ch option below fits either way.

## 2. Noise budget that sizes the passives (arithmetic)

SNDR 85 dB at 20 mVpk in 500 Hz ⇒ total input-referred noise
≤ 20 mV/√2 / 10^(85/20) = **0.795 µVrms**, i.e. ≤35.6 nV/√Hz flat.
(At 201 mVpk the budget is 7.99 µVrms — the 20 mV case is 10× tighter and
is the sizing case.) Allocations used below: kT/C ≤~0.45 µVrms,
OTA+resistor density ≤~25 nV/√Hz, remainder for flicker/ripple/quantization.

kT/C sampled noise, differential pair, averaged over OSR = 819.2k/(2·500)
= 819, at 105 °C: Cs 2 pF → 2.52 µVrms; 8 pF → 1.26; 16 pF → 0.89;
**32 pF → 0.63 µVrms**. So a charge-domain gain stage needs Cs ≈32 pF
(differential) to leave any budget for the OTA — Cs 16 pF already exceeds
the whole budget on kT/C alone at 105 °C. Single-ended/pseudo-differential
sampling relaxes this by √2 (Cs 16 pF → 0.63 µVrms) at CMRR cost.
Resistor noise at 105 °C: 2 kΩ → 6.5 nV/√Hz (0.14 µV/500 Hz);
16 kΩ → 18.3 nV/√Hz; 20 kΩ → 20.4 (0.46 µV); 30 kΩ → 25.0 (0.56 µV).
A CT input resistor must be ≤~20 kΩ to stay inside allocation.

## 3. Area model (explicit assumptions, ESTIMATE)

Compact-MOS redesign allowances per channel, used for every option so the
comparison is topology-only: OTA core 17,915 (drawn, evidence); aux
chop/trim 25,000 [E] (vs 86,087 drawn sparse); PGA/CCIA MOS 20,000–30,000
[E]; one driver 20,000 [E] (vs 65,057 drawn each); int switches 8,000 [E];
comparator 10,329 (drawn); caps at 769.5 µm²/pF (063 compact pitch);
shared 118,926 [E] as §1. Sensitivity: if compact MOS only reaches
0.6× drawn instead of these allowances, add ~60–90k µm²/ch to parallel
options (~20–30k to a single multiplexed chain). **No option's fit claim
survives without the MOS compaction; multiplexing is the only option whose
fit survives a 2× MOS-compaction miss.**

| Option (ESTIMATE) | µm²/ch or chain | 3-ch total µm² | vs 330k |
|---|---:|---:|---:|
| 0 Baseline, drawn MOS + compact passives (063) | 384,018/ch | 1,273,599 | +943,599 |
| 0b Baseline + compact MOS redesign | 189,500/ch | 687,426 | +357,426 |
| 1 CCIA T-cap PGA×8, parallel | 131,500/ch | 513,426 | +183,426 |
| 2 CT ΣΔ, parallel (optimistic, see §4.2) | 107,000/ch | 439,926 | +109,926 |
| 3 Multiplexed single chain (current PGA+DSM) | 1 chain | 323,426 | −6,574 |
| 4 FIA integrator adjunct on baseline | 170,000/ch | 628,926 | +298,926 |
| 5 Cap-sharing SC gain, Cs 32 pF, parallel | 96,000/ch | 406,926 | +76,926 |
| 6 **Mux + cap-sharing Cs 32 pF (recommended)** | 1 chain | **249,926** | **−80,074** |
| 7 Mux + CCIA chain | 1 chain | 265,426 | −64,574 |

Full table with power/noise/risk: `AFE_TOPOLOGY_COMPARISON_064.csv`.

## 4. Option-by-option

### 4.1 CCIA with T-network capacitive PGA×8
Gain = Cin/Cf,eff. Cin 8–16 pF/side (attenuation vs OTA input parasitic
and chop-switch kT/C), T-network makes Cf,eff = Cin/8 ≈1–2 pF from
physical caps ~2+2+0.5 pF/side, total ~21–37 pF/ch vs current PGA caps
65 pF/ch excl. Cnb — saves ~28–44 pF/ch ≈ 22–34k µm²/ch compact, deletes
R1/Rf/Rser noise and one driver. Pham et al. (Electronics 2022,
DOI 10.3390/electronics11071149, open): 0.18 µm CCIA, gain 40 dB, T-network
feedback, 0.09 mm² total, 1.2 µW, IRN 1.8 µVrms/200 Hz, 121 nV/√Hz —
**that noise density is 3.4× over our 35.6 nV/√Hz budget**; it proves the
T-network area trick at gain 100, not our noise point. Our OTA at ~0.5 mW
must deliver ≤25 nV/√Hz after Cin attenuation (Cin/(Cin+Cp+Cf) ≈0.8 at
Cin 8 pF). ADI's capacitive-PGA article (EDN/Analog Dialogue 50-07/08)
supports the qualitative claims: cap-ratio gain, no resistor noise,
better matching/tempco, input CM decoupled (helps CM ≤1.70 V freeze),
chopping moves offset/flicker to fchop. Risks: chop ripple + offset-loop
area/power, input bias current through Cin (leakage at 105 °C sets
low-frequency gain/CM drift), sensor source must drive Cin at fchop.
Power ESTIMATE 0.8–1.2 mW/ch. **Parallel CCIA still misses keepout by
183k µm² — it is a chain improvement, not a fit.**

### 4.2 Continuous-time ΣΔ (delete PGA, gain in loop)
Input resistor sets full scale; noise forces Rin ≤20 kΩ (§2), then
C1 = 1/(a1·Rin·Fs): a1=1 ⇒ 61 pF, a1=2 ⇒ 30.5 pF (swing/stability risk
at a1=2). Plus C2, DAC elements, RC tuning. So CT passives (40–75 pF/ch)
are **not smaller** than the PGA caps they replace at Fs 819.2 kHz and
20 mV full scale — the low Fs and small signal are exactly the corner
where CT caps blow up. Literature confirms scale: Gonen et al. CT zoom
(JSSC 2020, DOI 10.1109/JSSC.2019.2959480, TU Delft PDF): 160 nm,
0.27 mm², 618 µW, 106.4 dB SNDR/20 kHz — one channel is 82% of our whole
3-ch keepout, at 40× our bandwidth. IITM CT ΣΔ 0.18 µm (Pavan et al.
JSSC 2008): 93.5 dB DR/24 kHz, 90 µW, die ~0.72 mm². CT benefits are real
(resistive input, inherent anti-alias, no SC kickback, driver relaxed)
but they buy power/robustness, not area here. Added risks: clock-jitter
noise (NRZ DAC), excess loop delay, RC coefficient drift −40…105 °C
needs tuning loop, DAC mismatch/DEM. Requalification: full ADC.
**Ranked last for area; revisit only if input-driving/kickback becomes
the binding failure.**

### 4.3 Multiplexed single ADC with phase compensation
One PGA+DSM chain, 3 inputs time-multiplexed sample-by-sample, total
clock 2.4576 MHz to preserve Fs/ch and OSR. Commercial precedent is
direct: Maxim 71M6541 (datasheet): single 22-bit ΣΔ, 3–4 muxed inputs,
0.1% typ. over 2000:1, phase compensation ±10° with per-channel PHADJ /
shunt-delay DLYADJ registers; Silergy SY7T609/SY7T6xx: up to six
time-multiplexed inputs into one ΣΔ, −40…105 °C E-versions. Phase math:
one total-clock slot = 0.407 µs ⇒ 0.0073° at 50 Hz; even a full
per-channel sample offset 1.22 µs = 0.022°, uncompensated power error at
PF 0.5 = tan60°·Δφ = 0.066%, at PF 0.1 = 0.38% — and the delay is known
and stable, so a digital fractional-delay filter removes the fundamental
and harmonic phase error to interpolation accuracy (Maxim/Silergy do
exactly this in production metering). The real risks are analog:
(1) integrator state memory — a single loop filter cannot hold 3
channels' state; duplicate the integrator caps per channel (8.5k µm²
compact each, cheap) and switch caps, share OTAs/comparator/PGA;
(2) settling at 3× clock — OTA post-RC ss105 UGB is 7.84 MHz (062,
already <8 MHz pref at 819.2 kHz); 2.46 MHz operation needs OTA
re-sizing/power, budgeted +20k µm² in option 6;
(3) mux charge injection/crosstalk between channels at very different
amplitudes (V vs I), settling of PGA input after mux step;
(4) decimation demux + phase-comp firmware/RTL.
Power ESTIMATE 1.8–2.5 mW total (static chain once, dynamic ×3) vs
4.77 mW measured 3-ch tt. **Only option family that fits the keepout.**

### 4.4 FIA / dynamic integrator
Zhao et al. (JSSC 2022, DOI 10.1109/JSSC.2021.3123261, TU Delft):
180 nm fully-dynamic SC ΣΔ, SEFIA, 89.3 dB SNDR / 94.1 dB DR at
Fs 200 kHz, 4 µW total. Huang et al. (Sensors 2024, open,
DOI 10.3390/s24051449): FIA-assisted cascode OTA, 80 dB gain, −30% power
vs cascode, 0.18 µm DSM 90.9 dB SNDR/24 kHz at 221 µW. FIA deletes static
bias/aux (our aux is 86k drawn — the fattest MOS block) and OTA core
shrinks to inverter pair + reservoir caps (2–5 pF). ESTIMATE saving
~15–25k µm²/ch compact and large power saving, **but passives unchanged,
so parallel FIA still misses by ~299k µm²**. Risks at our corner:
dynamic gain vs temperature/supply (105 °C leakage discharges reservoir),
output swing vs CM ≤1.70 V freeze, offset/flicker behaviour unproven in
GF180, gain accuracy for integrator coefficient (finite-gain error).
**Adjunct for power/aux, not an area fix. Trial only inside the
multiplexed chain, where one FIA qualification serves all channels.**

### 4.5 Cap-sharing / SC PGA merged into first integrator
Delete resistive PGA + drivers; gain×8 in charge domain: Cs 32 pF
(§2 noise), Cd 2 pF DAC, Cf 4 pF, second stage 1.5 pF ⇒ 39.5 pF/ch vs
74.5 pF/ch today (PGA 65 + int 9.5), and PGA MOS + driver×2 deleted.
Per-channel ESTIMATE 96k µm², 3-ch 406,926 — closest parallel option,
still +76,926 over keepout (fits only if LDO/BG leave the keepout
accounting, §1). Accuracy: cap-ratio gain, same matching class as
current Cs/Cd/Cf. Costs: dynamic input impedance 1/(Fs·Cs) = 38 kΩ at
Cs 32 pF loads the sensor divider (gain error vs source resistance and
its tempco — sensor scaling freeze interacts); kickback into source;
source must settle Cs within a phase (τ = Rsrc·32 pF; Rsrc 1 kΩ ⇒
32 ns, fine; 10 kΩ ⇒ 320 ns, marginal at 819.2 kHz); OTA flicker/offset
now input-referred without PGA gain ahead of it — chopping the integrator
OTA becomes mandatory, which is the existing aux block. Power ESTIMATE
0.85–1.15 mW/ch.

### 4.6 ISSCC 2019 energy frontend (DOI 10.1109/ISSCC.2019.8662542)
Not accessible; owner asked to obtain the PDF. **No contents claimed
beyond the title.** Do not cite it in the decision until read.

## 5. Ranked recommendation

1. **Option 6 — multiplexed single chain + cap-sharing SC gain
   (Cs 32 pF), per-channel integrator state caps, digital phase
   compensation. ESTIMATE 249,926 µm² total, 80k margin to keepout,
   1.2–2.0 mW.** The margin is the point: it absorbs the +20k OTA
   upsize for 3× clock, Cs growth, mux/AA caps, and MOS-compaction miss.
   Precedent: Maxim 71M6541 / Silergy SY7T609 single-converter metering.
2. Option 7 — mux + CCIA chain (265,426 ESTIMATE) if sensor source
   cannot drive 38 kΩ dynamic load / kickback fails §6 sim 2.
3. Option 5 — parallel cap-sharing (406,926 ESTIMATE) only with an
   owner keepout repartition (≥410k, or LDO/BG excluded).
4. Option 1 — parallel CCIA; 5. FIA as adjunct inside 6/7;
   6. CT ΣΔ — not an area solution at this Fs/signal level.

Owner-level decisions embedded in rank 1 (flag, do not assume):
multiplexing changes simultaneous-sampling semantics (phase comp in
digital, harmonic phase accuracy), sensor source impedance spec, and
whether LDO/BG count inside the 330k keepout.

## 6. Decisive next simulations (pass/fail pre-registered)

1. **Mux state-switching transient** (transistor, ss105/ff−40): 3-ch
   interleaved at 2.4576 MHz, per-ch state caps, V=201 mVpk / I=20 mVpk
   adjacent slots. Pass: crosstalk/memory error <0.4 µVrms referred to
   20 mV ch; settling to <0.1% in half total-clock.
2. **Cap-share input loading**: Cs 32 pF, Rsrc sweep 0.1–10 kΩ, sensor
   divider model. Pass: gain error + tempco drift <0.1% −40…105 °C
   after one-point cal; kickback settling <0.05% at sample instant.
3. **Noise closure at 20 mV**: tran-noise / PSS+PNOISE of chopped
   integrator OTA + Cs 32 pF kT/C + DAC, fnoicor=1. Pass: total
   ≤0.795 µVrms in 500 Hz at ss105 with ≥1 dB margin. This is the
   retained flicker FAIL — topology does not waive it.
4. **OTA at 3× clock**: I_merge_GH upsized, post-RC PEX (062 recipe).
   Pass: settling error <0.05% in 203 ns half-phase, PM ≥35°, ss105;
   record power/area delta vs +20k allowance.
5. **Phase-comp accuracy** (behavioral + RTL/FW): fractional-delay
   filter, 45–65 Hz + harmonics to 500 Hz, PF 0.1–1. Pass: power error
   <0.05% all PF after comp, incl. mux delay tempco.
6. **CCIA fallback screen** (only if sim 2 fails): Cin 8/16 pF, T-cap,
   chop ripple + offset loop, 105 °C leakage. Pass: IRN ≤0.6 µVrms/500 Hz,
   ripple referred <0.2 µVrms, gain error <0.1%.
7. **Compact MOS floorplan proof**: aux + switches + comparator compact
   redraw with fill DRC/LVS. Pass: aux ≤25k, switches ≤8k µm² as
   assumed in §3 — without this, every fit number above is void.

## 7. Sources
Repo: mission062 CHECKPOINT + *_info.json; mission063
passive_compaction063.json/.py + CHECKPOINT. Web (accessed 2026-12-25):
Pham et al. Electronics 2022 DOI 10.3390/electronics11071149 (MDPI open);
ADI capacitive PGA, EDN / Analog Dialogue 50-07/08; Gonen et al. JSSC 2020
DOI 10.1109/JSSC.2019.2959480 (TU Delft repository); Pavan et al. JSSC 2008
IITM CT ADC (ee.iitm.ac.in PDF); Maxim 71M6541 datasheet (ADI product
page / datasheet Rev. 3–6); Silergy SY7T6xx/SY7T609E datasheet;
Zhao et al. JSSC 2022 DOI 10.1109/JSSC.2021.3123261 (TU Delft repository);
Huang et al. Sensors 2024 DOI 10.3390/s24051449 (MDPI open).
ISSCC 2019 DOI 10.1109/ISSCC.2019.8662542: not accessible, not used.
