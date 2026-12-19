# OTA offset root cause (5ax audit, 2026-12-19/20)
Evidence: TRANSISTOR_MC_RESULTS.md (5aw), run_offset_audit.c / offset_audit_5ax.log (5ax).
## Mechanism
1. Systematic offset: fixed in 5m (ota_fc_v3 diode cascode mirror); nominal
   follower offset ~0.00/-0.18/0.00 mV tt/ss/ff. PASS.
2. Random mismatch: GF180 Pelgrom (pfet par_vth 6.66, nfet 7.148 mV.um),
   par=m corrected: OTA input offset sigma 1.23 mV tt (N=400), 1.29 ss, 1.21 ff.
   This is normal for the input-pair area, not a design defect.
3. Why SNDR collapses: deterministic sweep (M=256/pt, amp 201 mV, all other
   non-idealities as-built) is NON-MONOTONIC in offset: 0 mV lock 35%/spec 61%;
   +-0.02 mV lock ~78%/spec 0%; +-0.05 mV lock 35%/spec 35%; +-0.25 mV lock 95%;
   +-0.5 mV lock 100%; +-1 mV lock 44%/spec 15%; +-5 mV lock ~78%/spec ~6%.
   A static DC offset shifts the loop operating point onto rational pattern
   (idle-tone) limit cycles; magnitude matters far less than existence.
   Hence static offset REDUCTION (auto-zero residual, trim, bigger pair)
   does not recover SNDR (see ADC_MONTE_CARLO_EVIDENCE.md), while dynamic
   offset modulation (chopping) restores zero-offset statistics.
4. DC accuracy is separate: offset transfers 1:1 to mean output
   (audit D: +1 mV offset -> +0.995 mV mean at DCin 0; gain err -0.14% @200mV
   from finite-gain leak). Metrology HPF removes it; energy P err sd 0.0003%
   (5av/5aw). DC/metering: PASS with HPF. SNDR>=85dB/500Hz: FAIL as-built.
No silicon mismatch-qualification claim: Pelgrom model is PDK-supplied,
unvalidated against GF180 silicon by us; agauss parse-time, distributions only.
