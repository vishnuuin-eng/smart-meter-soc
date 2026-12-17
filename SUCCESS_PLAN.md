# Success Story Plan — India Smart Meter SoC (GF180MCU)

## Story in one line
An Indian-designed, open-flow smart meter chip: prove metrology in RTL,
tape out on GF180MCU via wafer.space, certify IS 16444 with a meter
partner, sell into RDSS volumes, port to TSMC 180 at crore scale.

## Milestones
1. [x] Reference metrology model (0.0000% synthetic error) — 2026-12-17
2. [x] Metrology RTL engine verified: 0.00011% error @ PF 0.8;
       mux-multiplier PPA version 5,242 cells (-56%) — 2026-12-17
3. [ ] TT prototype hardening pass + submission (flow proof)
4. [x] Reactive power (Q err -0.046% first window, delay-buffer fill), frequency 50.0Hz exact, neutral-current anti-tamper sums; v3 = 9,335 cells — 2026-12-17
4b. [x] Calibration gain, creep suppression, tamper flag (meter_post, verified) — 2026-12-17
4c. [x] Robustness tests: harmonics (3rd/5th/7th), DC offset, PF 0.1 lag/lead,
       49.8 Hz — RTL exact (0.00000%) vs quantised model, all 7 scenarios
       pass (project/meter/robustness.py + tb/tb_robust.v) — 2026-12-17.
       Findings: (a) Q zero-fill of the 32-sample delay buffer biases Q by
       -0.05% @PF0.8 to -0.27% @PF0.1 — fix in firmware/SoC step;
       (b) DC offset adds DCv*DCi bias (+0.92 W, +0.05% in test) — needs
       DC-blocking HPF ahead of the sums; (c) meter_post synthesises to
       8,276 generic cells (wide combinational gain multiplier) — serialise
       it at window rate in the SoC step. PPA: metrology_v3 9,335 cells,
       meter_post 8,276 cells; ~38.4 MHz internal FSM clock at 6.4 kHz
       sampling; est. 0.15-0.30 mm2 in GF180MCU, few mW dynamic (estimate).
5. [ ] RV32IMC SoC + DLMS/COSEM firmware, RTC/LCD/UART/relay
6. [ ] Sigma-delta ADC AFE (GF180MCU analog)
7. [ ] wafer.space tapeout, eval board, accuracy bench
8. [ ] BIS IS 16444 type testing with meter-manufacturer partner
9. [ ] Pilot orders -> production (GF180 / TSMC 180 port)

## PPA discipline
Report MHz / cells / mm2 / power estimate at every milestone.
Time-multiplex slow datapaths, clock-gate idle blocks, keep die small.

## 10-day sprint (started 2026-12-17, user direction)
Days 1-2 metrology completion; 3-5 SoC integration; 6-7 DLMS firmware;
8-9 GF180 PnR/PPA; 10 docs + tapeout checklist. Analog ADC in parallel:
2nd-order sigma-delta behavioral model verified <0.07% amplitude error
(amp 0.01-0.8), sinc3 CIC decimator RTL 1,092 cells.
