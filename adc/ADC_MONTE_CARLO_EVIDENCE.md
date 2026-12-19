# ADC Monte Carlo evidence (5ax audit)
Sources preserved: run_transistor_mc.py, transistor_mc_5aw.log,
run_mc_measured.c, mc_measured_5aw.log, mc_energy_measured_5aw.log,
ota_noise_5aw.log, run_monte_carlo.c, monte_carlo_*_5av.log,
run_offset_audit.c, offset_audit_5ax.log. Raw ngspice .raw for modulator/
afe3 corners in adc/; per-trial MC waveforms NOT preserved (agauss is
parse-time, trials are fresh processes, seeds do not reproduce a trial --
distribution evidence only, sigma SE ~1/sqrt(2N)).
## Matched behavioural vs transistor (5aw)
OTA sigma 1.23 mV (assumed 2), comp sigma 0.72 mV (assumed 5), OTA noise
218 uV rms integrated (assumed 100 uV/sample). Behavioural injection:
lock 79.3%, SNDR500>=85 dB 4.9% @201 mV (1.0% with 218 uV noise), median
68.8 dB -- 5av verdict confirmed, not an artefact of assumed sigmas.
Modulator/afe3 transistor mismatch: density spread <=1 count/ch, Idd
499+-3 uA (1ch), 1384+-5 uA (3ch, dither on).
## Corrective architectures (5ax, M=512, amp 201 mV, matched)
| architecture | lock | spec>=85 | med SNDR500 | DC mean sd | PPA est |
|---|---|---|---|---|---|
| as-built sigma1.23mV | 78.3% | 4.7% | 69.2 | 1.24 mV | AFE 4.77mW tt |
| chop fs/2 | 39.5% | 54.5% | 86.5 | 0.015 mV | +switches/clk, ~+0.05mW, ripple risk |
| chop fs/64 (6.4kHz) | 37.1% | 56.8% | 87.0 | 0.015 mV | same, ripple in-band edge |
| auto-zero resid 50uV | 77.5% | 5.5% | 69.0 | 0.051 mV | +caps/switches, noise x1.41 |
| factory trim +-100uV | 76.4% | 7.4% | 69.6 | 0.058 mV | test time, DAC area |
| input pair x4 (sigma/2) | 76.4% | 5.3% | 69.5 | 0.60 mV | OTA area x~2, GBW re-verify |
| feedforward c=0.75 | 78.3% | 5.9% | 69.3 | 1.24 mV | ~zero |
Verdict: only chopping recovers SNDR statistics, and only to the
zero-offset bimodal baseline (spec ~55%, lock ~38%) -- SNDR>=85dB/500Hz
still NOT guaranteed. AZ/trim/pair improve DC only; rejected as SNDR
fixes (they do not violate metering, they just do not fix tones).
Chopping does not violate metering accuracy in model (DC sd 15 uV);
transistor-level chop ripple/charge-injection/stability UNVERIFIED.
Next decision (Vishnuu): re-spec to energy-accuracy criteria (recommended,
5av/5aw) vs chop + loop redesign (3rd order/OSR256) for guaranteed SNDR.
