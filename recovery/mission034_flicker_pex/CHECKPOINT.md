# Mission 034 loop C — flicker/sampled-noise + parasitic (PEX-prep) OTA only
ngspice-42, temp ≤105C, base = mission033 biasmatch (true SC bias) + Cl=3p PM fix, core125.
No push/ZIP. Labels: MEASURED = ngspice deck output; COMPUTED = deterministic math on
measured spectra; MODEL = synthesized-noise simulation; ESTIMATE = analytic bound.

## 1. Chopped flicker: aliasing dominates (033 estimate was continuous-only)
ngspice-42 has no transient noise (`trnoise` on .tran rejected, tested). Three evidences:
(a) COMPUTED PSD folding (noise_fold034.py, results_noise_fold.json): measured inoise PSD
    + measured A(f) Cl3, H=A/(1+0.5A), chop demod Σodd 4/(π²n²)S(|f−n·409.6k|),
    sampling fold at Fs=819.2kHz. OTA-input-referred (033 convention), 10–500Hz:
| case | unchop cont | unchop sampled | chop cont (033) | chop sampled instant | chop sampled aperture534ns |
|---|---|---|---|---|---|
| ss105 fnoicor1 true bias | 10.73µV | 11.23µV | 0.526µV | **3.09µV** | 0.79µV |
| ss105 fnoicor0 true bias | 3.24 | 4.44 | 0.507 | 3.06 | 0.77 |
| tt27 f1 half-bias PSD | 8.78 | 9.61 | 0.404 | 3.81 | 0.64 |
| ff105 f1 half-bias PSD | 8.75 | 9.68 | 0.442 | 4.02 | 0.71 |
    Alias penalty chopped ×5.9 (ss105) to ×9.4 (tt27) vs continuous; unchopped only ×1.05–1.37
    (flicker already in-band). Wideband continuous OTA noise ≈91µVrms OTA-ref (ss105) folds
    into baseband. SNDR ss105 f1 chopped-sampled-instant: 93.3dB @201mVpk, 73.2dB @20mVpk
    (OTA-ref); aperture model 105.1/85.0dB. Unchopped sampled 82.0/62.0dB.
    REFERRAL WARNING: SC-pin-referred = ×4 voltage (noise gain 2 / signal gain Cs/Cf=0.5),
    i.e. −12.0dB SNDR vs OTA-ref numbers above and vs 033 convention. Which referral the
    85dB gate uses must be frozen by parent/owner — not decided here.
(b) MODEL multi-seed (multiseed034.py, results_multiseed.json): 8 seeds, 105ms, dt25ns,
    synthesized noise w/ measured ss105 f1 PSD, demod+H(f)+819.2k sampling.
    Chopped instant 25–500Hz mean 2.69µV sd0.21 (folding predicts ~3.0 in that band);
    aperture 0.761±0.062µV (folding 0.79); unchopped instant 25–500Hz 9.34±0.81µV.
    Sampled-sequence std 78.9µV OTA-ref both chop/unchop (modulation preserves variance).
(c) MEASURED injected-noise tran (gen034_injnoise.py, results_injnoise.json): equivalent
    OTA noise source (PSD = measured, HF capped at fit+15nV/rtHz) in series with input-pair
    gate inside chop loop, real SC+chop transistor deck ss105 Cl3, Vin const, rst periodic
    disabled, 100 cycles, 3 seeds chop + 3 paired unchop, linear detrend (offset integration).
    Sampled (phi2-end, detrended) std: chop 174.7µV out / unchop 179.9µV out
    (=87/90µV OTA-ref), vs MODEL instant-sample 78.9µV and aperture-average 27.3µV OTA-ref:
    real SC deck samples instant-like, aperture model ruled out for the sampled value.
    Sampled PSD OTA-ref: 25–100kHz 210nV/√Hz both modes; 100–300kHz 94 (chop) / 91 (unchop)
    nV/√Hz → implied flat-floor 10–500Hz 4.66µV (from 25–100k) or 2.08µV (from 100–300k),
    bracketing COMPUTED instant-fold 3.09µV, far above aperture 0.79µV / continuous 0.53µV.
    Chop vs unchop indistinguishable in sampled wideband (expected: flicker difference is
    <10kHz, unresolved in 80 samples/deck); drift chop −187 vs unchop −45µV/cycle (offset
    integration, detrended out).
    Caveats: injected source is equivalent-input, not device flicker; switch kT/C, charge
    injection, chop ripple demod not included. kT/C alone ESTIMATE: Cs=2pF @105C 51µV/sample
    → 1.77µV in 10–500Hz if white over Fs/2 (before any CDS/shaping disposition).
Verdict flicker: ideal chopping removes flicker PSD (0.53µV cont) but sampled aliasing of
wideband thermal noise puts chopped in-band at ~2.1–4.7µV OTA-ref (central COMPUTED 3.09µV,
injected-tran bracket) — 033's 0.30–0.57µV is NOT the sampled number. ≥85dB @201mVpk holds
OTA-ref even instant-sample (93dB); @20mVpk fails instant (73dB);
SC-pin referral fails both. Flicker closure NOT proven; referral freeze + kT/C/CDS disposition are the deciding items.

## 2. Parasitic cap sensitivity (MEASURED, results_pex.json)
AC: biasmatch Cl3, Cpar to vss on nd1c / nd2c / both / out, 10f–1pF, tt27/ss105/ff105 (63 decks).
Base PM/UGB: tt 35.9°/11.28MHz, ss105 42.4/8.75, ff105 37.4/10.07; gain unchanged by Cpar (≤0.3dB @out1p).
| both nd1c+nd2c | 10f | 30f | 100f | 300f | 1pF |
|---|---|---|---|---|---|
| tt27 PM | 35.6 | 34.9 | 32.8 | **27.1 FAIL<28** | 12.8 |
| ss105 PM | 42.2 | 41.8 | 40.5 | 36.7 | 23.5 |
| ff105 PM | 37.1 | 36.5 | 34.3 | 28.7 | 14.9 |
Asymmetry: nd2c (output-side cascode source) is the PM killer (tt 300f→24.4°, 1p→5.4°);
nd1c alone IMPROVES PM (tt 300f→38.8°, 1p→46.2°, UGB −9%). Out cap improves PM, costs UGB
(1p extra: PM +2.7° tt, UGB 11.28→9.45MHz). PM=28° crossing (log-interp): both ≈252fF tt /
319fF ff105 / 664fF ss105; nd2c alone ≈176/217/486fF.
Layout budget: nd2c ≤~100fF for PM≥32° all corners; both ≤100fF safe, 300fF fails tt.
D tran (SC+chop Cl3, 14 decks): base ss105 −195µV / tt27 −365µV (matches 033).
both100f ΔD −4/−6µV; both300f −12/−12µV; both1pF −43/+107µV (tt PM-collapse regime);
out300f −2/+8µV; out1pF −4/+18µV; nd1c300f +1/+13µV. IDD unchanged 0.267/0.270mA.
D is insensitive ≤300fF; PM (nd2c) is the binding parasitic constraint, not D/gain.
Post-layout prep: extract nd1c/nd2c/out caps first; if nd2c >~175fF, PM fix must grow
(Cl>3p or in11+Cl2 variant re-check) — do not sign off on schematic PM alone.

## Files
gen034_pex.py, analyze034_pex.py, results_pex.json (63 AC + 14 D decks in decks/, logs/, raw/)
noise_fold034.py, results_noise_fold.json; multiseed034.py, results_multiseed.json
gen034_injnoise.py, analyze034_inj.py, results_injnoise.json (6 inj decks)
Production HOLD unchanged. No push/ZIP per task.
