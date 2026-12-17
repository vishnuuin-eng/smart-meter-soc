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
5a. [x] v4 robustness fixes + SoC integration start (2026-12-17):
       metrology_v4 adds DC-blocking HPF x3 (alpha=4095/4096, no
       multiplier) and Q warm-up gating with q_count output;
       meter_post_serial replaces the 64x16 combinational multiplier
       with a 16-cycle bit-serial FSM. Robustness suite v4: RTL exact
       vs fixed-point model, all 7 scenarios pass (robustness_v4.py);
       DC-offset P bias eliminated (was +0.92W); Q @PF0.1 error
       -0.27% -> +0.02%. Known limit: fixed 32-sample Q delay gives
       +0.35% Q error at 49.8 Hz (quarter-cycle only at 50.0 Hz).
       PPA (yosys generic): metrology_v4 11,349 cells (v3 9,335),
       meter_post_serial 3,088 cells (v1 8,276, -63%).
       SOC_PLAN.md + fw/ skeleton (meter_regs.h, dlms_model, main.c)
       written; firmware compiles -fsyntax-only clean.
5b. [x] GF180MCU PDK synthesis of metrology core (2026-12-17, scheduled
       step 3): yosys synth + dfflibmap + abc -liberty on
       gf180mcu_fd_sc_mcu7t5v0 (tt 1.80V). metrology_v4 9,602 cells /
       0.275 mm2, meter_post_serial 2,939 / 0.077 mm2, cic_decimator
       919 / 0.027 mm2; chain total 13,460 cells / 0.379 mm2 cell
       area (~0.6 mm2 at 55-65% utilisation, est). No STA/PnR yet —
       required metrology clock is only 38.4 kHz (6.4k x 6 phases);
       power numbers pending post-PnR analysis. Details:
       project/meter/synth/PPA_GF180MCU.md. Next: PnR, then RV32IMC top.
5c. [x] SoC top RTL (2026-12-17, scheduled step 4): rtl/soc_top.v wraps
       metrology_v4 + meter_post_serial behind the meter_regs.h MMIO
       map (zero-wait-state bus, STATUS.first/done, FLAGS latch,
       irq_window/irq_result, DSP clock gating, optional 3x CIC for
       bitstreams). tb_soc_top PASS (20 checks: first-window
       Q_COUNT=225 warm-up gating, P_CAL==P_SUM @gain1.0, steady
       Q_COUNT=256, bus-programmed creep zeroing); tb_soc_cic PASS.
       GF180MCU: 13,440 cells / 0.385 mm2 (glue ~0.006 mm2 over chain);
       synth/PPA_SOC.md. Next: RV32IMC core + bus bridge, PnR.
5d. [x] CPU SoC integration (2026-12-17, scheduled step 5): rtl/soc_full.v
       = cpu_rv32i (proven RV32I multicycle core from the TT project) +
       bus bridge + soc_top MMIO + 4KB imem ROM + 4KB dmem SRAM @0x1000.
       tb_soc_full PASS: hand-assembled firmware (fw/soc_test_prog.py)
       enables CTRL via MMIO, polls STATUS.done, reads P_SUM over MMIO
       (460,867,252,858 @PF0.8, matches analytic), stores to SRAM.
       GF180MCU: 19,885 cells / 0.573 mm2 logic (CPU+bridge delta
       ~6,445 cells / 0.188 mm2; memories blackbox macros).
       synth/PPA_SOC_FULL.md. Limits: RV32I only (no M/C/IRQ/WFI yet —
       polling at 2 s window rate), SRAM macros + STA/PnR pending.
       Next: M-extension + IRQ/WFI, then PnR.
5e. [x] M-extension + IRQ/WFI (2026-12-17, scheduled step 6): new
       rtl/cpu_rv32im.v — full M (iterative 32-cycle shift-add mul +
       restoring divider; PPA-cheap vs combinational at DLMS rates),
       machine-mode CSRs (mstatus/mie/mtvec/mscratch/mepc/mcause/mip),
       mip[16]=window-done / mip[17]=result-valid, MRET/ECALL, WFI with
       cpu_sleeping output for clock gating. tb_cpu_m PASS (24 cases:
       signed/unsigned mul/div/rem, div0, INT_MIN/-1); tb_soc_irq PASS
       (WFI wake -> handler reads P_SUM, mul/div/rem exact, MRET);
       tb_soc_full polling regression bit-identical (460,867,252,858).
       GF180MCU: 26,544 cells / 0.721 mm2 (+6,659 cells / +0.148 mm2
       over 5d; cpu_rv32im alone 12,958 cells, FF register file is the
       next area lever). synth/PPA_SOC_FULL_IM.md. Limits: no C decoder
       yet (RV32IM), no STA/PnR. Next: PnR of soc_full, then C decoder
       or NEORV32-class core swap evaluated on PPA.
5f. [x] C (compressed) decoder — RV32IMC complete (2026-12-17,
       scheduled step 7): new rtl/cpu_rv32imc.v = cpu_rv32im + fetch
       expansion front-end (all quadrants; 32-bit instr at pc[1]=1
       spans two ROM words via S_FETCH2; reserved/FP -> illegal).
       soc_full now instantiates cpu_rv32imc. tb_cpu_c PASS (21 cases
       from GAS-assembled fw/cpu_c_prog.S -march=rv32imc: shifts,
       prime-reg ops incl. hand-encoded Q0 c.sub, addi16sp/swsp/lwsp,
       addi4spn, sw/lw, bnez loop, jal/jalr calls, spanning fetch,
       mul, c.ebreak); tb_soc_full + tb_soc_irq regressions PASS
       (P_SUM bit-identical 460,867,252,858). Also fixed a latent
       inherited bug: SRAI `>>>` in a signed/unsigned ternary made
       iverilog shift logically (cpu_rv32i lineage, never tested) —
       fixed in cpu_rv32im.v + cpu_rv32imc.v. GF180MCU: 27,025 cells
       / 0.730 mm2 (+481 cells / +0.009 mm2 over 5e — C decode is
       ~1.3% area for ~25-30% denser firmware). synth/PPA_SOC_FULL_IMC.md.
       Limits: no STA/PnR yet (no OpenROAD in VM), gcc DLMS firmware
       not yet booted on the core. Next: PnR, then gcc rv32imc
       firmware boot, OTA design + ngspice, SC integrator/bandgap,
       RTC/UART/SPI/LCD/relay peripherals.
5g. [x] gcc rv32imc firmware boot (2026-12-17, scheduled step 8):
       fw/boot.S + fw/soc_fw.ld + fw/main.c + fw/lib.c build with
       riscv64-unknown-elf-gcc (-march=rv32imc_zicsr -Os -nostdlib):
       2,572 B text in the 4 KB ROM (62.5%), 153 B bss. tb_soc_fw
       PASS: _start -> main enables metrology, WFI sleeps, window
       IRQ (mip16) -> ISR drops window 1 (HPF settling), processes
       window 2 (P_CAL=23,044,588,601,665 @PF0.8, Q_COUNT=12800),
       mirrors DLMS state to SRAM mailbox @0x1000, CPU back in WFI.
       dlms_model energy converted double -> fixed point
       ((sum>>8)*57960 in 1e-2 kWh*2^56, remainder carried; also
       fixed a missing 1/N normalisation) — no soft-float in ROM,
       only libgcc __divdi3. soc_top fix: STATUS write clears
       done/first only, FLAGS.valid cleared by next window_done.
       Regressions PASS (soc_top/soc_full/soc_irq/cpu_c/cpu_m).
       GF180MCU logic unchanged: 27,085 cells / 0.730 mm2.
       synth/PPA_SOC_FULL_FW.md. Next: OTA + ngspice, SC
       integrator/bandgap, RTC/UART/SPI/LCD/relay, PnR.
5h. [x] OTA design + ngspice AC sim (2026-12-17, scheduled step 9):
       folded-cascode OTA (ota_fc.spice), PMOS input, GF180MCU 3.3V,
       ngspice-42 sm141064 tt: gain 95.4dB single-ended (spec >60dB),
       GBW 27.6MHz (spec >10MHz), phase@GBW -131deg, supply 128.9uA /
       0.43mW @3.3V, ~0.002mm2 active (est ~0.006mm2 laid out).
       Follower (100mV step, CL=1pF): 0.1% settle 62ns PASS;
       100ppm tail 918ns FAIL vs 610ns SC half-period — next iter:
       raise GBW + PM (target <300ns). ss/ff collapse with fixed
       tt voltage biases (expected) — corners re-verify with the
       mirrored bias generator. PDK quirks found: BSIM4 bins cap
       single-device W (~100um) -> use w*m fingers; nf does not
       scale width. adc/OTA_RESULTS.md.
5i. [x] SC integrator + mirrored bias generator (2026-12-17,
       scheduled step 10): bias_gen.spice (diode refs at Ibias=12uA,
       resistor-anchored cascode replicas) + ota_fc_v2 re-ratioed
       for common PMOS gate. All corners tt/ss/ff: gain ~65dB
       (spec >60), GBW 29-31MHz (spec >10), follower 100ppm settle
       63-85ns (v1 was 918ns + corner collapse), supply 154uA /
       0.51mW incl. generator. SC integrator (Cs 0.5p/Cf 1p,
       bottom-plate, fs 819.2kHz): step +97.1mV vs 100mV ideal
       (-2.9% coefficient error from OTA systematic offset;
       realised 0.486 vs 0.5, absorbed by SD loop), settling
       residual <=60ppm at phi2 end all corners. Known items:
       PM ~38deg at beta=1 (~14% follower overshoot; beta~0.4
       integrator operation fine), OTA offset 6-10mV systematic.
       adc/SC_RESULTS.md. Next: comparator + non-overlap clocks,
       bandgap Ibias, modulator top sim.
5j. [x] Comparator + non-overlap clocks (2026-12-17, scheduled
       step 11): double-tail dynamic latch comparator
       (comp_latch.spice; PMOS-input preamp + NMOS/PMOS latch,
       clk2 delayed 20ns after clk1n) + NOR-based two-phase
       non-overlap clock gen with RC-delayed feedback
       (clkgen_no.spice). Comparator: polarity correct tt/ss/ff
       at Vid +/-200mV/+/-20mV/+/-5mV and CM 1.2-2.1V; rails
       3.29-3.30/0.00-0.13V; decision 75-111ns tt, 148-226ns ss,
       50-69ns ff (from clk1n); systematic offset <1mV (tt sweep);
       eval ~27uA tt (~22pJ/decision at 250ns pulse). Clock gen:
       phi widths 567-573ns, dead time 39-41ns all corners, zero
       overlap, 11.6-23.1uA. Five measured comparator iterations
       documented in adc/COMP_RESULTS.md (single-tail clamp,
       reset-state hold, 5.1mA reset fight, 561uA bypass path,
       buffer crowbar). PPA: comp ~0.002mm2 (est), clkgen
       ~0.006-0.008mm2 (est, poly R dominates); AFE running total
       ~0.62mW. Next: bandgap Ibias, modulator top sim.
5k. [x] Bandgap + bias distribution (2026-12-17, scheduled
       step 12): opamp-servoed Brokaw bandgap (bandgap.spice;
       ota_fc_v2 servo forces nt1=nt2, Q1x1 vs Q2x8 parallel —
       par= does not scale Is in this PDK). Vref 1.143V tt,
       TC within +-76 ppm/K over -40..85C all corners (125C
       servo degrades tt/ss — outside -10..60C meter range);
       line -48mV/V. Outputs: 12uA sinks/sources to bias_gen
       pb_tail/pb_fold + 24uA/18uA comparator tail refs.
       Integration: bias points match step-10 ideal-source
       values (tt pb_tail 2.115 vs 2.122); bandgap-fed SC
       integrator +102.1mV/cycle tt (ideal 100mV). Servo OTA
       systematic offset (+9.5mV) inflates Icore +16% — R1
       trimmed for it. Startup: 2M seed resistor, locks <30us.
       PPA: 256uA/0.84mW tt (servo OTA at full bias dominates;
       scale-down is the next iteration), ~0.075mm2 est.
       adc/BANDGAP_RESULTS.md. Next: 1st-order modulator top.
5l. [x] 1st-order modulator top, closed loop (2026-12-17/18,
       scheduled step 13): sd_mod1.spice — bandgap-biased
       ota_fc_v2 SC integrator (Cs=Cd=0.5p, Cf=1p) + double-tail
       comparator + SR NOR hold latch + delayed-feedback DAC
       (+/-400mV from a 10uA divider), clkgen_no clocks at
       819.2kHz. DC density exact at 0/+100/+200/-200/+320mV tt
       (0.496/0.366/0.229/0.740/0.099 vs 0.500/0.375/0.250/0.750/
       0.100, n=131) and locks at ss/ff (0.244/0.237 @+200mV);
       2kHz sine droop-corrected amplitude -1.2% (sinc1 x0.846
       accounted), resid 4.0mV rms, offset +9mV input-referred
       (OTA systematic). Integrator excursions inside swing
       (worst 2.79V @+320mV). PPA: full modulator 590-633uA /
       1.95-2.09mW tt (ss 1.51, ff 2.54mW), ~0.10mm2 est.
       Five measured bring-up bugs fixed (en AND inversion, DAC
       polarity, TG-latch charge injection + ngspice gate-current
       clamp 1.6mA -> SR latch, floating bandgap comp-bias ties).
       Known: enable RC chain crowbar ~100uA (digital counter
       enable next), ideal switches, servo scaling pending.
       adc/MOD1_RESULTS.md. Next: 2nd-order modulator.
5. [ ] RV32IMC SoC RTL top + full DLMS/COSEM firmware, RTC/LCD/UART/relay
6. [ ] Sigma-delta ADC AFE (GF180MCU analog) — OTA + SC integrator
       + bias generator + comparator + clocks + bandgap +
       1st-order modulator top done (5h-5l); 2nd-order next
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
- GF180MCU synthesis (tt 25C 3.3V, mcu7t5v0): metrology_v4 0.275 mm2,
  meter_post_serial 0.077 mm2, cic_decimator 0.027 mm2; chain 0.379 mm2.
- USER DIRECTIVE 2026-12-17: fix OTA follower offset (-62mV) in next analog
  step: fully-differential OTA or offset trim/chopping, target <5mV.
