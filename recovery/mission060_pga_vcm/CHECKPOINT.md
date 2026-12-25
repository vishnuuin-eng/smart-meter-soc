# Mission060 slice A checkpoint — CONDITIONAL_PASS, production HOLD, no push

PGA SAR trim + Vcm ripple. Full detail/derivations/sources: README.md.

1. CORRECTION (VERIFIED): m059 "5.4mV PGA systematic offset" is loaded
   loop-gain collapse of its simplified single-OTA non-inv 10k/70k deck
   (offset ~0 at Vin=Vcm all corners; gain 5.5-6.1 not 8 at +20mV).
   Trim cannot fix it; that topology is not the PGA of record.
2. Real m044 PGA (pga_core+buf_core in loop, R1=2k/Rf=16k/Cfb47p/
   Cmid10p) at CM=1.65V: nominal offset -1.6..+2.0uV in-ref, DC gain
   7.9997-7.9998, tt/ss/ff -40/27/105C. Existing 31-unit trim DAC at
   nd1c/nd2c: LSB 36.6(ss-40)..67.0(ff105)uV in-ref, 48.7 tt27;
   range >=+-1.13mV. Coarse x8 variant built, NOT needed/adopted.
3. SAR cal: static-phase measurement FALSIFIED (MC n=8 static resid
   sigma14.3uV but applying static code to chopped PGA creates
   -992uV in-ref seed103 / +221uV seed105). Chopped-averaged SAR
   VERIFIED on 2 MC seeds: seed103 code0 resid -2.6uV (untrim -2.6),
   seed105 code-6 resid +19.4uV (untrim -286.8), 6 sign decisions.
   Residual floor ~half-LSB 24uV tt27; digital fine cal still needed.
4. Vcm ripple: base 31.9mVpp tt27 reproduced (27.9-34.7 corners).
   Split packet x4 + Kelvin 5k clean node: dirty 9.4-9.8mVpp,
   clean 1.23-1.62mVpp all corners, clean avg err +0.33..0.36mV.
   Comp-cap (both polarities) and FF current pulse FALSIFIED.
   Strong buffer/decap50p weaker or area-costly.
5. Retained FAIL: PGA dynamic gain -1.3..-3.6% + ripple 16-64mVpp
   pre-LPF (m045), Vcm dirty 9.4-9.8mVpp (no spec exists),
   static SAR, m059 simplified PGA.
   NOT_QUALIFIED: SAR meas path/RTL, corner trim MC, layout/PEX,
   noise, PSRR, startup, real ADC packet/split-clock implementation.
