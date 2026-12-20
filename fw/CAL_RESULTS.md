# Phase calibration + Q frequency correction (5bc, 2026-12-20)

Implements the two firmware fixes queued by OPTION_A_PART2.md
(5bb), condition (a) of its recommendation. Dual reporting:
R-SNDR still FAIL as-built (4.9% of trials, 5aw) -- unchanged;
R-EN budget rows "sensor phase after cal" and Q frequency are
now backed by implemented, tested firmware instead of an assumed
residual. No spec changed; SNDR >=85 dB/500 Hz not relaxed,
Option C (chopping + loop redesign) still the fallback.

## Method

One inverse rotation of the measured (P,Q) vector in
dlms_on_window (fw/dlms_model.c phase_correct), because both
error sources rotate it the same way:

- Sensor phase error: +0.2 deg current lead = +0.604% P at
  PF0.5 (5bb). Factory coefficient phase_cal_urad (microradians,
  +-35000 clamp = +-2 deg), set via dlms_set_phase_cal().
- Intrinsic Q-delay/HPF phase bias at 50 Hz: +3100 urad default
  (explains the 5bb Q bias +0.17..+0.41% across PF with one
  number). Factory cal at PF0.5/50 Hz overwrites the coefficient
  with the measured total, so the intrinsic term is not added
  twice. Sign is found by the cal procedure, not assumed.
- Q frequency error: fixed 32-sample delay is 90 deg only at
  50 Hz (~1.8% Q/Hz, 5bb). eps_freq = -(pi/2)(128/period - 1)
  from period_samples, EMA-averaged (alpha 1/16 windows = 32 s,
  Q12) because RTL period is last-cycle only (1 sample =
  0.39 Hz = 0.0123 rad). Zero-crossing dither makes the average
  converge below 1 sample; Q8 averaging measured a 0.03-sample
  truncation bias (0.07% P at PF0.5), Q12 keeps it <0.002.
- Creep guard: rotation cannot revive creep-zeroed P.
- Fixed point only, no int64 division (libgcc __divdi3 is
  ~2.4 KB ROM): series for eps_freq and sin/cos, sums
  pre-shifted >>12 against overflow.

## Results (fw/meter_cal_test.c, independent double oracle)

| case | before (5bb) | after |
|---|---|---|
| Q err 47.5 Hz PF0.5 | +4.05% | +0.005% |
| Q err 49 Hz PF0.5 | +1.94% | -0.005% |
| Q err 51 Hz PF0.5 | -1.70% | -0.006% |
| Q err 52.5 Hz PF0.5 | -4.99% | -0.007% |
| P err, sensor +0.2 deg PF0.5, cal'd | +0.604% | -0.0005% |
| Q err 50 Hz PF0.8 (intrinsic) | +0.41% | +0.0006% |
| P err off-frequency PF0.5 | <=0.006% | <=0.020% |

P off-frequency residual (<=0.020%) is the EMA/series
approximation cost, inside the R-EN budget frequency row
(0.006% claimed in 5bb becomes ~0.02% worst-case; budget
worst-case sum 0.387% -> ~0.40%, still inside proposed 0.5%).
Lead PF, creep guard and clamp checks pass. dlms_host_test
PASS. tb_soc_fw PASS with regenerated soc_fw.hex: p_acc
+0.2315% vs unrotated, matching cos(eps)+(Q/P)sin(eps) at
PF0.8 (predicted +0.2325%).

## Firmware size -- the binding constraint

Whole image clang rv32imc -Oz -flto HW-AES: 16,373 B, 11 B
spare in 16 KB imem (was 16,059 B / 325 B spare at 5an).
gcc build already overflowed by 318 B before this step
(16,059 B was a clang figure); gcc now overflows by ~770 B.
SPI overlay (queued) is now required before any further
firmware feature, or the build must standardise on clang.
dlms_set_phase_cal is gc-sectioned out until factory/sec_store
wiring calls it -- persisting the coefficient in the sec_store
provisioning record is the remaining cal-procedure item.

## PPA

Zero silicon PPA: firmware only. Die 3.3x3.3 mm, logic
~1.03 mm2, SRAM 3.109 mm2, AFE keepout 0.33 mm2, AFE
4.77 mW tt unchanged. DRT: 5bb resume reached iteration 5,
231 violations, then died; relaunched detached 5bc
(pnr/run_5bc_drt.log), iteration 0 running at report.
Convergence still unproven. No full-chip analog layout
started; SMIC180/AEIC untouched.

## Next

DRT convergence -> post-route STA ss/ff + DRC/LVS, EM/IR+DFM;
SPI overlay + SET/block/event (firmware headroom); sec_store
persistence of phase_cal; sensor selection + IS 16444 /
IEC 62053-21 class-1 table (Option A conditions b, c).
