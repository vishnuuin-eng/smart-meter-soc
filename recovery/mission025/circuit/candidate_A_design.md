# Mission025 Candidate A — corrected polarity trim DAC (offline design, 0 sims)

Labels [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
Nothing simulated, nothing adopted, production NOT approved. Gate |D| ≤ 500 µV unchanged.
Files: `candidate_A_trim_dac.spice` (standalone subcircuits), `integration_wrapper_patch.spice`,
`check_trim_static.py` + `checker_output.txt` (static checker, ALL PASS).

## A1. What was wrong in mission024 and what changed

1. **Polarity/KCL (fatal).** Mission024 `candidate_A_trim.md` A2: NMOS unit sinks
   `Xtr_u[0..30]` (d=tr_ref_bus, s=vss) steered by NMOS switches into NMOS diode mirror
   inputs `Xtr_mirL_in/R_in` (d=g=tr_mir*_in, s=vss). Both sides sink to vss; **no device
   sources current into the diode bus**, so KCL at tr_mir*_in cannot be satisfied except by
   leakage — the bus collapses toward vss, the output mirror device is off, and no trim
   current reaches nd1c/nd2c. That topology is retired; do not instantiate it.
   **Correction [P]: current sources from vdd.** Shared PFET reference generates `pb_trim_p`;
   per OTA, 31 PFET unit sources (s=b=vdd) are steered to one of three NMOS diode buses
   (L/R/dummy); NMOS mirror outputs sink from nd1c/nd2c. Every bus has a source (PFET units)
   and a sink (diode input), KCL closes at every code including 0 (all units to dummy).
2. **Ratio (silent 2× error).** Mission024 output `w0.6u l12u m1` vs input `w0.6u l6u m16`
   gives (0.6/12)/(16·0.6/6) = **1/32**, i.e. 8 nA/unit and LSB_D ≈ 10 µV, range ±310 µV —
   half the claimed ±620 µV, which would not cover the ±3σ shift need [−174,+390] µV
   (mission024 A3). **Correction: input m16 l6u, output m1 l6u** (equal L, same unit
   element w0.6u l6u), ratio exactly **1/16**, unit output **16 nA** from 256 nA unit
   source. Equal L is chosen over output-only long-L because it preserves unit-element
   matching (Vth, λ, DIBL track between input elements and output) and makes the ratio a
   pure m-count. The l12 leakage concern is handled as a falsifier (A7.2): if hot off-state
   leakage at l6 fails budget, move **both** input elements and output to l12u (ratio stays
   1/16, gate area +172.8 µm²/OTA for the three inputs +10.8 outputs [E]) — never output alone.
3. **Power accounting.** Mission024 A4 counted only selected units (|c|·256 nA) while also
   specifying unselected units steered to a dummy bus. With dummy steering the supply is
   code-independent **31 × 256 nA = 7.936 µA/OTA** (A5). The lower typical-power figure is retracted.

Injection point is unchanged and still preferred: nd1c/nd2c, downstream of bridge demodulator
Xswm1n–Xswm4n [M deck], so trim is DC in the demodulated domain and is not chopped away.

## A2. Circuit (standalone `candidate_A_trim_dac.spice`)

Shared ×1 per AFE — `trim_ref_shared vdd vss pb_trim_p nb_trim_i dis_trim_b`:

| Instance | Type/size [P] | d g s b | Notes |
|---|---|---|---|
| Xref_p | pfet_03v3 w0.6u l6u m16 | pb_trim_p pb_trim_p vdd vdd | diode reference, 16 unit elements, 4.096 µA |
| Xref_sink | nfet_03v3 w2.2u l7.9u m2 | pb_trim_p nb_trim_i vss vss | draws 4.096 µA; nb_trim_i = bandgap current bias (external shared generator); geometry must be re-matched to real generator unit [U] |
| Xref_off | pfet_03v3 w2u l0.5u m1 | pb_trim_p dis_trim_b vdd vdd | dis_trim_b=0 pulls pb_trim_p→vdd, all units off; generator must pull nb_trim_i→vss simultaneously |

Reference contract [P]: 4.096 µA ±10% absolute (absorbed by calibration slope), tempco
|ΔI/I| ≤ 5% over −40…125 °C including generator/Rpoly [U verification — this is the
mission024 drift budget, unchanged]. Known systematic [E]: Xref_p diode Vsd = Vsg ≈ 1.0 V
vs unit Vsd ≈ 2.7 V (bus ≈ 0.73–0.94 V, A4), so λ makes unit current ≈ +5% high
(λ≈0.03/V assumed [E/U]); absorbed by the 2-point calibration slope, code-nonlinearity
from bus-voltage swing ≈ 0.6% of full scale (≈0.2 LSB) [E]. Cascode PFET array is the
documented fallback if supply/temp sensitivity fails falsifier A7.2 (+111.6 µm² gate/OTA
for 31 cascodes + reference cascode bias [E]); not chosen now — calibration absorbs the
systematic and headroom/area are saved.

Per OTA — `trim_dac_ota` (101 pins: vdd vss nd1c nd2c pb_trim_p clampL/R/D,
selL0..30 selR0..30 selD0..30; decoder is **external digital**, see wrapper patch):

| Instance | Type/size [P] | d g s b | Notes |
|---|---|---|---|
| Xtr_u0..30 | pfet_03v3 w0.6u l6u m1 | tru\<k\> pb_trim_p vdd vdd | unit source 256 nA nominal; Vov≈0.32 V [E], moderate inversion |
| Xtr_swL/R/D0..30 | nfet_03v3 w0.6u l0.5u m1 | tru\<k\> sel\<X\>\<k\> tr_bus\<X\> vss | 93 steering switches, active-high 3.6 V; on-drop ≈0.6 mV at 256 nA [E]; off Vgs≈−0.85 V, hard off |
| Xtr_mirL/R/D_in | nfet_03v3 w0.6u l6u m16 | tr_bus\<X\> tr_bus\<X\> vss vss | diode mirror inputs; dummy input identical to L/R |
| Xtr_mirL_out / R_out | nfet_03v3 w0.6u l6u m1 | nd1c/nd2c tr_busL/R vss vss | sink 16 nA/unit nominal from cascode-source nodes |
| Xtr_mirD_out | nfet_03v3 w0.6u l6u m1 | vss tr_busD vss vss | dummy output, Vds=0, no current; matches bus gate loading/layout symmetry |
| Xtr_clL/R/D | nfet_03v3 w0.6u l0.5u m2 | tr_bus\<X\> clamp\<X\> vss vss | pull empty bus to vss (output off, defined leakage); never on with units steered (decoder interlock) |

Body ties: all pfet b=vdd, all nfet b=vss (checker-verified). Note Xmnc1/2 in ota_chop have
b=nd1c/nd2c [M deck]; trim outputs b=vss is correct for substrate NMOS (Vbs=0, drain
junction reverse-biased at nd1c/nd2c ≈ 0.63–0.75 V plateau [M mission024 B1]).

Gate area [E, checker]: per OTA **324.9 µm²** (units 111.6 + switches 27.9 + diode inputs
172.8 + outputs 10.8 + clamps 1.8); shared reference 93.4 µm². At mission024's layout
factor ≈2.75 this is ≈0.89k µm²/OTA layout vs 0.55k booked in mission024 ledger
(gate was under-booked at ≈0.20k because dummy input/switches were not counted):
×3 OTAs + shared ≈ **2.94k µm² vs 1.65k booked, +1.29k worse** against the Option-C
deficit (mission024 residual −10.267k becomes ≈−11.6k on this item alone [E arithmetic]).
No fit claim. Area fallback [P, not chosen]: w0.3u unit elements halve unit/input/output
gate area (≈−160 µm²/OTA) at √2 worse σVth and double current density — only if area
forces it, with mismatch falsifier re-run.

## A3. Zero / positive / negative paths and pin/current table (nominal [P], checker-verified)

Code c ∈ [−31,+31] (sign + 5-bit magnitude, thermometer): |c| units to L (c>0) or R (c<0),
31−|c| to dummy, 0 to opposite bus with its clamp on. Exactly one of selLk/selRk/selDk is
high per unit at all times; clampX high iff 0 units on bus X.

| c | nL | nR | nD | busL µA | busR µA | busD µA | sink nd1c nA | sink nd2c nA | supply µA/OTA |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| −31 | 0 | 31 | 0 | 0 | 7.936 | 0 | 0 | 496 | 7.936 |
| −16 | 0 | 16 | 15 | 0 | 4.096 | 3.840 | 0 | 256 | 7.936 |
| −8 | 0 | 8 | 23 | 0 | 2.048 | 5.888 | 0 | 128 | 7.936 |
| −1 | 0 | 1 | 30 | 0 | 0.256 | 7.680 | 0 | 16 | 7.936 |
| 0 | 0 | 0 | 31 | 0 | 0 | 7.936 | 0 | 0 | 7.936 |
| +1 | 1 | 0 | 30 | 0.256 | 0 | 7.680 | 16 | 0 | 7.936 |
| +8 | 8 | 0 | 23 | 2.048 | 0 | 5.888 | 128 | 0 | 7.936 |
| +16 | 16 | 0 | 15 | 4.096 | 0 | 3.840 | 256 | 0 | 7.936 |
| +31 | 31 | 0 | 0 | 7.936 | 0 | 0 | 496 | 0 | 7.936 |

Zero path: all current to dummy diode, L/R buses clamped to vss, both outputs off
(leakage only, budget differential ≤2 nA at ff125 [P/U], A7.2). Disabled path
(en_trim=0): dis_trim_b=0, all clamps on, nb_trim_i→vss; supply ≈ leakage only [E],
untrimmed behaviour = current FAIL state, no new hazard.

## A4. D transfer: sign derivation and gain bounds

KCL at the merged fold/cascode nodes (bridge on, first order, mp/mnf currents fixed by
bias/gates): I_mnc1 = I_mnf1 − I_mp1 + I_trimL, I_mnc2 = I_mnf2 − I_mp2 + I_trimR.
Trim sink at nd1c therefore **increases** Xmnc1 current 1:1; that current flows into diode
Xmpc1 (na) and is mirrored by Xmpc2 (m24=m24 [M deck]) into `out`, pushing `out` **up**.
Trim sink at nd2c increases Xmnc2 sink from `out`, pulling `out` **down**. Bridge-switch
current is unchanged to first order (I_bridge = I_mnf − I_mp), so trim adds no bridge
Ron drop or injection asymmetry first-order. Second order [E]: nd1c falls by
ΔI/gm_mnc ≈ 496 nA / (0.3–0.8 mS) ≈ 0.6–1.7 mV at full code — negligible vs fold
plateau margins, adds to the existing nd1c−nd2c asymmetry −10 mV [M].

Input-referred: raising g1 (mp1 gate) decreases I_mp1 and raises I_mnc1/`out` identically,
with dI_mnc1/dVg1 = +gm_in. Hence ΔVeq(g1−g2) = +(I_trimL − I_trimR)/gm_in, and

**ΔD = s · c · Iu_out / gm_in, Iu_out = 16 nA nominal, s = ±1** where s is the SC
D-extraction sign convention [U — not assumed]. Calibration measures s (A6); hardware is
symmetric so either sign is reachable. Predicted `out` direction above is the falsifiable
part (A7.1).

Gain bounds (gm_in 0.6–1.0 mS [E mission024 A3, extraction still required]):

| gm_in mS | \|LSB_D\| µV | range ±31 LSB µV |
|---:|---:|---:|
| 0.6 | 26.7 | ±827 |
| 0.8 | 20.0 | ±620 |
| 1.0 | 16.0 | ±496 |

Range covers the ±3σ calibration shift need [−174,+390] µV [E mission024 A3] at all gm
bounds, margin ≥106 µV worst case (gm=1.0). Bus voltages [E]: diode input Vgs ≈0.73 V
(1 unit) to ≈0.94 V (31 units); output Vds = nd1c/nd2c plateau 0.63–0.75 V [M] ≫ output
Vov (≈0.04 V at 1 unit to ≈0.24 V at 31, equal current density in/out by construction),
so outputs stay saturated at all codes/corners first-order. Mismatch [E/U]: output device
σVth≈2.6 mV (Pelgrom Avt≈5 mV·µm assumed, area 3.6 µm²) at gm/I≈10–15/V (moderate
inversion) gives ≈3% static ratio error — absorbed by calibration slope; code-dependence
of gm/I makes it a few-% INL term (≈0.5–1 LSB at full code [E]), inside residual budget
only if falsifier A7.1 monotonicity/INL passes. PFET unit σI/I≈1.6% [E] ⇒ DNL≈0.02 LSB, negligible.

Noise/ripple/loading: unchanged from mission024 A4 reasoning [E] — static DC, no switching
in normal operation, output drain cap few fF symmetric on nd1c/nd2c, referred noise
≈0.25 nV/√Hz negligible; CHOPPED_NOISE_BLOCKED unchanged, no SNDR claim.

## A5. Power (corrected, includes dummy)

Per OTA **7.936 µA × 3.6 V = 28.57 µW**, code-independent (+2.9% of 0.977 mW OTA [M]).
Shared reference 4.096 µA = 14.75 µW once. Totals: ×3 OTAs + ref = 27.904 µA =
**100.5 µW**; ×6 + ref = 51.712 µA = **186.2 µW** [E nominal; +≈5% λ systematic, A2].
Incremental output sink current (≤496 nA/OTA) is drawn through the OTA supply via
Xmpc/Xmnc, ≤1.79 µW/OTA additional [E]. Constant-current dummy steering is chosen for
code-independent pb_trim_p loading, unit Vsd, and settling; a gated-units low-power variant
(unselected units off, drain floats toward vdd) would save up to ≈28 µW/OTA typical but
reintroduces charge-dump on code change, code-dependent reference loading, and Vsd
mismatch — documented fallback only if AFE power budget [U] rejects 100–186 µW.
A 1/4-ratio variant (64 nA units, input m4) would quarter unit-array current/area with
identical mirror density, but bus currents fall to where ff125 switch/diode leakage [U]
is relatively 4× larger; not chosen, 256 nA/1:16 retained per bounded design point.

## A6. Calibration / tester procedure [P]

Storage: 6 bits/OTA (sign+5 mag) + valid + parity/CRC; invalid ⇒ code 0. NVM/flash
register loaded at boot preferred (re-calibration possible), OTP fallback (mission024 A5).

Foreground calibration (tester or on-chip ADC + firmware; conversions/relay halted,
inputs shorted to vcm, SC integrator in D-extraction configuration Cs=Cd=2 pF, Cf=4 pF
or on-chip equivalent [M deck values]):

1. en_trim=1, code 0, wait settle (≥100 µs tester placeholder [P/U — measure bus settling;
   code changes use make-before-break via dummy switch so tru\<k\> never floats).
2. Measure D0: average enough chop pairs for repeatability ≤15 µV [P requirement, U —
   averaging count is a test-cost falsifier].
3. Apply code +8 (L side), settle, measure D8. Slope m = (D8−D0)/8.
   Acceptance window [P]: 12 ≤ |m| ≤ 35 µV/LSB (covers gm bounds + λ/mismatch margin);
   outside ⇒ flag die/actuator fault, do not store code. Sign of m is s (A4), stored implicitly via code sign.
4. Compute c = round((D_tgt − D0)/m), D_tgt = −193 µV [E mission024, recompute if
   Candidate B′ adopted — do not calibrate against pre-B nominals]. Clamp to ±31;
   saturation ⇒ flag (range fault), store clamped code only with flag.
5. Apply c, settle, verify |D − D_tgt| ≤ 40 µV [P]; fail ⇒ one retry with c±1 toward
   target, else flag. Store code + valid + parity.
6. Power-cycle, reload from NVM, re-measure D at stored code, verify within 40 µV of
   step-5 value (storage/decoder path test). Decoder one-hot/clamp interlock verified
   by design checker (static, `check_trim_static.py`) plus scan/functional test [P].
7. Characterisation only (not production): repeat D measurement at −40/125 °C at stored
   code to verify drift budget ≤±30 µV and hot leakage; optional periodic re-cal on
   ΔT>40 K remains insurance, not the mechanism (paired-diff σ 7.5 µV [M]).

Test cost: 3–4 D measurements/OTA + power-cycle verify. Residual budget unchanged from
mission024 A3 [E]: quantisation ±10, measurement ±15, drift ≤±30, systematic ±316 µV
⇒ worst-case |D| ≲371 µV **iff budgets hold**; each budget is a falsifier.

## A7. Falsifiers (future bounded sims, none run here)

1. Nominal tt27/ff125/ff−40, codes {−16,0,+16}: `out` direction as A4 (or cleanly
   inverted D sign s), |LSB_D| 16–27 µV, monotonic, INL ≤1 LSB; else resize Iu/reject.
2. Code ±31 and 0 at ff125 vs tt27: drift+leakage ≤30 µV equivalent, differential
   off-leakage ≤2 nA; else l12-both-sides variant, cascode variant, or mandatory re-cal.
3. Ripple pk / fold excursion at max code ≤ base +10%; else loading redesign.
4. Paired MC n≥11 seeds 101–111 ff125+ff−40, per-seed optimal code from tt27
   measurement: |mean|+3σ ≤ 500 µV both corners is the qualification gate.
5. Integration: ota_chop pin exposure (wrapper patch) must not change base D/ripple
   at code 0 vs autonomy016 core125 nominals beyond measurement repeatability.
