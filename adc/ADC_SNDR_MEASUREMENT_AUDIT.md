# ADC SNDR measurement audit (5ax)
Method under audit (run_mc_measured.c / run_offset_audit.c): fs 819.2 kHz,
N=65536, FFT second half (32768, 25 Hz bins), coherent 225 Hz tone
(kbin 9), rectangular window, SNDR500 = signal bin / (bins 1..20 - signal).
## Validation (offset_audit_5ax.log A)
- Synthetic sine+white noise: measured vs analytic SNDR500 within
  +1.08/+1.31/-0.41 dB at sigma 0.001/0.01/0.1 (20 noise bins, chi-square
  spread ~1 dB expected; analytic form approximate). PASS.
- Off-bin tone (bin 9.5, pure sine): apparent SNDR -1.2 dB -- rectangular
  leakage artefact; coherent tone is REQUIRED and is used. PASS (guarded).
- Bin exclusion: only signal bin excluded; harmonics (450 Hz = bin 18)
  counted as distortion -- correct for SNDR. DC bin excluded; offset
  therefore does not inflate/deflate SNDR directly. PASS.
- Settling: first 32768 samples (40 ms) discarded. PASS.
- Windowing: none needed for coherent tone; Hann would widen signal
  into excluded bins and bias SNDR up. Rectangular is correct here.
Limits: behavioural FFT only; transistor loop cannot run 65k cycles in
ngspice. Tone-lock probability in silicon UNKNOWN (charge injection,
substrate coupling, real noise not fully modelled).
