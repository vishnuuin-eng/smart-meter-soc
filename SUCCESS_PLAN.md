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
