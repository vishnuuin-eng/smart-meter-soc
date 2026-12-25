# Mission047-A research registry — LPF→SC-ADC interface (2026-12-24)

Failure searched: PGA×8 chopped → RC LPF fc50k (R400k/C7.95p, ripple
0.31 mVpp, SNDR20 est. 86.9 dB ss105, Mission046 REPORTED) cannot drive
SC ADC (+61.4 mV mean shift, 21.4 mVpp ss105, Mission046 REPORTED).
No circuit copied; concepts/equations only. License = reuse terms as
stated/unknown; all sources used as reference reading only.

## ADC input topology — VERIFIED from repo
`adc/sd_mod2.spice`, `adc/ADC_SPEC.md`: 2nd-order 1-bit SC ΣΔ, Fs=819.2 kHz,
Int1 Cs1=Cd1=2 pF, Cf1=4 pF (a1=b1=0.5), bottom-plate sampling: phi1
(534 ns) Cs top←Vin, bottom←Vcm; phi2 top←Vcm, bottom←OTA virtual gnd.
Charge taken from driver per cycle Q=Cs·(Vin−Vcm); at PGA out −160 mV
rel. Vcm, Q=0.32 pC, Iavg=262 nA. Equivalent input resistance
Req=1/(Fs·Cs)=610 kΩ to Vcm. Divider with LPF R: gain factor
Req/(R+Req)=0.604 (R400k) / 0.859 (R100k) → shift 63.3 / 22.5 mV at
160 mV — matches Mission046 transistor decks (61.4 / 22.3 mV) and
Mission047-A behavioral decks (64.5 / 23.0 mV sampled err). Root cause
closed analytically: it is average-charge loading, not a transient
that a bigger bucket alone fixes. ADC input type is NOT open: it is SC.

## Sources
1. **Ask the Applications Engineer—15: Using Sigma-Delta Converters,
   Part 1** (Analog Devices AN-388). URL (mirror found):
   https://www.fmuser.net/content/?10771.html ; also
   https://pdf.datasheet.live/cd3424f1/analog.com/AN388.txt
   Equations: Req=1/(Fsw·C) for unbuffered SC ΣΔ input (full charge
   assumption); alias bands k·Fms±fb must be filtered before sampling;
   simple RC AAF suffices if noise in alias bands budgeted.
   Assumptions: complete settling in phi1. License: vendor app note,
   reference only. Applicability: DIRECT — predicts our +61 mV.
   Evidence: vendor guidance + our deck agreement (above).
2. **SBAA256 Driving a SAR ADC Directly Without a Front-End Buffer**
   (TI). https://www.ti.com/document-viewer/lit/html/SBAA256B/GUID-200B3CBD-8D15-4585-815F-1D93FCEC0B1C.html
   Equation: tACQ ≥ k·τFLT, τFLT=RTH·CFLT, k≈11 for 14-bit.
   Applicability: acquisition-settling criterion; our τ=3.18 µs vs
   phi1=0.534 µs fails by ~65× for 14-bit-class settling. License:
   vendor doc, reference only.
3. **ADS127L01 datasheet, Application and Implementation** (TI).
   https://www.ti.com/document-viewer/ADS127L01/datasheet/application_and_implementation
   Concepts: ΣΔ sampling network transient load; charge-reservoir cap
   CDIFF transfers charge to CSAMPLE, driver must restore charge before
   S1 opens; higher driver GBP lowers Rout(f) and distortion; series
   RFLT improves cap-load phase margin but raises distortion via
   nonlinear ADC input impedance — balance required. Applicability:
   DIRECT to LPF+driver+bucket sizing. License: vendor datasheet.
4. **Maximize the Performance of Your Sigma-Delta ADC Driver**
   (Analog Devices). https://www.analog.com/en/resources/analog-dialogue/articles/maximize-the-performance-of-your-sigma-delta-adc-driver.html
   Concepts: DT ΣΔ input = switch+cap, input BW ≫ Fs; driver noise
   above Nyquist aliases in-band; limit driver/filter BW to just
   enough for settling. Applicability: DIRECT — motivates bandlimited
   (fc≈1 MHz) not wideband driver. License: vendor article.
5. **CTSD Precision ADCs Part 4: Ease of ADC Input and Reference Drive**
   (Analog Devices, Analog Dialogue 55-2).
   https://www.analog.com/media/en/analog-dialogue/volume-55/number-2/ctsd-precision-adcs-part-4.pdf
   Concepts: DTSD/SAR SC input kickback current each edge; buffer must
   absorb kickback and settle within one sample period; CTSD resistive
   input avoids kickback. Applicability: driver spec + CT alternative.
6. **Understanding Continuous-Time, Discrete-Time Sigma-Delta ADCs**
   (Electronic Design). https://www.electronicdesign.com/technologies/analog/article/21778569/understanding-continuous-time-discrete-time-sigma-delta-adcs-and-nyquist-adcs
   Concepts: DT needs AAF + driver isolating SC input; CT loop filter =
   inherent AAF (STF nulls at k·Fs), no driver; CT coefficients ∝RC/Ts
   need tuning banks. Applicability: CT-first-integrator candidate
   cost (RC PVT, jitter, excess delay). License: trade article.
7. **AD7768/AD7768-4 datasheet excerpt — analog input precharge
   buffers** (Analog Devices, via mirror).
   https://www.alldatasheet.in/html-pdf/1951560/AD/EVAL-AD7768-4FMCZ/2457/56/EVAL-AD7768-4FMCZ.html
   Concepts: per-channel precharge buffer on ~15–116 ns/cycle roughly
   charges SC network, bypass switch then closes for fine settling from
   source; average input current ÷8, more signal-independent.
   Applicability: precharge candidate; our phi1=534 ns allows a split
   phase, but buffer offset/noise is sampled onto Cs. License: vendor
   datasheet, concept only (no circuit details disclosed/copied).
8. **Dynamic Offset Cancellation Techniques for Operational
   Amplifiers** (Wu et al., Springer 2013, ch.2; excerpt).
   https://www.scribd.com/document/258682931/Dynamic-Offset-Cancellation-Techniques
   Concepts: SC sample-and-hold notch filter samples ripple at
   zero-crossings, sinc notches at multiples of fchop; SC notch adds
   sampling noise at DC. Applicability: SC canceller / 4-phase sinc
   candidate noise caution. License: book excerpt, reference only.
9. **Pertijs & Kindt, ping-pong AZ+chopping CFIA, JSSC 45(10) 2010**
   (already used Mission046). https://docenti.ing.unipi.it/~a008309/mat_stud/MIXED/archive/2018/optional/Pertijs_chopper_az_ping_pong_in_the_same_inamp_JSCC_2010.pdf
   Concepts: ripple sampled by ADC = error unless synchronised;
   AZ noise aliasing. Applicability: background, rejected again here
   (area, second pair). License: paper PDF, reference only.
10. **Charge-bucket settling calculator citing TI SBAA286** (secondary).
    https://100nf.com/tools/adc-charge-bucket/
    Equations: Vkick=Vstep·CSH/(CSH+CFILT); τshare=Ron·CSH·CFILT/(CSH+CFILT);
    τrefill=RFILT·(CFILT+CSH); tsettle≈5τshare+τrefill·ln(Vkick/(½LSB))≤tacq.
    Caveat stated by source: ideal driver behind RFILT; final values
    need SPICE with real amplifier. Applicability: bucket sizing
    arithmetic; evidence level LOW (secondary), used only for formulas
    cross-checked against sources 2–3.

## Synthesis equations used (Mission047-A)
- Req=1/(Fs·Cs)=610 kΩ; LPF-direct gain=Req/(R+Req) → FAIL (above).
- Bucket droop ΔV=(Vin−Vcm)·Cs/(Cb+Cs); sampled residual after phi1
  from behavioral decks (gm-follower driver, pole fc=gm/2π(Cb+Cs)).
- Driver noise alias: PSDalias(fb)=en²·Σk 1/(1+((fb+kFs)/fc)²),
  in-ref rms = en·sqrt(alias_factor·490 Hz)/8; added RSS to Mission046
  base 0.641 µV ss105 (REPORTED estimate, not tran-noise).
- SC held droop: Vsampled−Vcm=(Vheld−Vcm)·Ch/(Ch+Cs) per ADC sample;
  Ch=8 pF refreshed at fchop, sampled 2×/refresh → alternating
  0.80/0.64 gain (behavioral deck: err 32.0/57.6 mV at 160 mV).
