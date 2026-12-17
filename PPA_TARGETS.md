# Edge-AI Sensor Chip — PPA Targets (draft for approval)

Date: 2026-12-17. Status: proposal, tied to your directive that
industry-standard PPA is the top priority. Numbers below are
*targets to approve or adjust*, not measurements — except the
baseline from the Tiny Tapeout chip, which is measured.

## Baseline: current TT chip (measured, run #3, 2026-12-17)

- 22,212 devices, 61.2% placement utilisation, 46.9% effective
- DRC clean, LVS clean, antenna clean
- Setup timing failed only because the template constrained
  CLOCK_PERIOD = 20 ns (50 MHz); design clock is 20 MHz.
  ECO fix (50 ns) pushed in commit 70f5d1b, re-run in progress.
- Lesson: PPA starts with correct constraints — a wrong clock
  period cost a 2.5-hour run.

## Proposed PPA targets for the SG13G2 own-die chip (v1)

Performance
- Inference latency: < 10 ms per 1024-sample vibration window
  (16-lane MAC array, 100 MHz target clock)
- STA sign-off: setup + hold clean on all three corners
  (typ 1.20 V/25 C, slow 1.08 V/125 C, fast 1.32 V/-40 C)
  with >= 10% frequency margin at the slow corner
- Wake latency from sensor interrupt: < 1 ms

Power
- Sleep (sensor listening, CPU/accelerator clock-gated): < 1 mW
- Active inference: report mW and energy/inference on every
  hardening run (post-PnR power estimation, not just STA)
- Energy per inference: primary figure of merit, target < 100 uJ
  for a 1024-sample window (to be validated in Phase 1 RTL)

Area
- Die budget: 2 mm2 class for first own-die MPW
  (~EUR 5,600 at Open-Silicon SG13G2 list ~EUR 2,800/mm2)
- SRAM banking sized to model weights + one data window,
  no oversized generic memory
- Report mm2 per function (CPU / accelerator / SRAM / interfaces)

## PPA techniques locked in from v1

- Per-block clock gating; accelerator operand isolation
- SRAM sleep/retention modes; DMA-fed accelerator to cut traffic
- Event-driven wake: sensor interrupt wakes the SoC, anomaly
  detection runs locally, host woken only on anomaly
- Every milestone reports: MHz (worst-corner slack), power
  estimate, die area, TOPS/W or energy/inference

## Recommended first sensor: vibration (SPI accelerometer)

Why: predictive maintenance is the target market, accelerometers
are digital SPI parts (no on-chip ADC needed in v1), and
vibration data gives a clean DSP-features-first model path
(FFT/RMS/kurtosis + threshold) before any CNN. Temperature and
current sensing can follow on the same interfaces.

## Decisions needed from you

1. First sensor: vibration (recommended) vs current vs temperature
2. Die budget: 2 mm2 class (~EUR 5,600 MPW) vs 1 mm2 vs 4 mm2
3. Open-source Apache-2.0 (cheaper MPW) vs private (commercial MPW)
