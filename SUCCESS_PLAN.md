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
5m. [x] OTA systematic offset fix (2026-12-18, scheduled step 14):
       ota_fc_v3 — true diode-connected cascode current-mirror
       load. Root cause (measured in v2): left cascode-drain node
       na floats between two current sources; .op settles it in a
       triode branch (na=0.21V, nd1=0.21V vs nd2=1.21V) ->
       follower offset -5.8mV tt @CM1.65, -93mV ss @CM2.1, plus
       startup ambiguity. v3 defines na by the mirror diode stack
       at the branch current; no floating node. Follower offset:
       0.00 / -0.18 / 0.00 mV tt/ss/ff @CM1.65 (target <5mV PASS),
       worst -0.53mV over CM 1.2-2.0V all corners. Gain 69dB,
       GBW 24-25MHz, 100ppm follower settle 93-96ns; SC integrator
       coefficient error <=0.25% (v2 -2.9%). Modulator re-run with
       v3: sine fitted offset -0.2mV (v2 -9.1mV), resid 3.0mV rms,
       DC density locks tt/ss; supply unchanged 0.51mW OTA+bias
       (155-157uA). Two failed iterations measured (cascode-only
       diode: na still floats, GBW 11MHz; m2/m8 sizing: ss margin
       38mV -> final m3/m12). Known: ss na-nd1 margin 63mV;
       random mismatch needs MC/layout; bandgap servo still v2
       (R1/R2 re-trim later). adc/OTA_V3_RESULTS.md.
5n. [x] 2nd-order modulator top, first transistor sims
       (2026-12-18, scheduled step 15): sd_mod2.spice — two
       cascaded ota_fc_v3 SC integrators (Int1 a1=b1=0.5 step-10
       network; Int2 a2=b2=0.25, Cs2=Cd2=0.25pF) + comparator +
       SR latch + delayed DAC to both integrators. Coefficients
       re-derived behaviourally for SC-realizable timing
       (simultaneous phi2, 1-cycle DAC delay): a2=b2=0.5 is
       large-signal unstable; a2=b2=0.25 stable everywhere
       (amp err <0.06% @50Hz, |x2|<=450mV worst DC).
       Transistor DC +200mV tt: density 0.237 (expect 0.250,
       n=131) — loop locks; BUT large limit cycle remains
       (out1 phi2-end 0.95-2.91V): root cause measured as OTA
       large-step settling (phi2 spread median 174mV at
       +800-1100ns, out1 overshoot >3.0V, out2 decision-time
       sign disagrees 3/40 cycles) — step-10 only verified
       100mV steps. PPA tt: 775uA / 2.56mW (mod1 v3: ~2.0mW),
       ~0.11mm2 est. NOT yet run: other DC offsets, ss/ff,
       sine — after OTA settling fix. adc/MOD2_RESULTS.md.
       Next: OTA 300-500mV-step settling fix, re-run suite.
5o. [x] Modulator limit-cycle root cause + fix (2026-12-18,
       scheduled step 16): step-15 OTA-settling hypothesis
       REFUTED — stiff-Vcm TBs: ota_fc_v3 settles to 1 mV in
       85-105 ns on 500 mV follower steps, SC phi2-end
       residual <=0.05 mV (run_ota_large_sims.py). Real cause:
       un-decoupled Vcm/DAC divider (10 uA, no node cap)
       bounced 1.15-2.16 V every phi2 (~650 fC/cycle dump),
       ringing into both OTA refs + comparator ref. Fix in
       sd_mod2.spice + sd_mod1.spice: divider 50 uA
       (25k/8k/8k/25k) + Cvcm=20pF, Cvdac=10pF x2. Full mod2
       suite PASS: DC density 0.099-0.504 vs 0.100-0.500
       (0/+100/+200/-200/+320 mV tt), 0.252 ss/ff @+200 mV;
       sine 2 kHz 198.3 mV droop-corrected (-0.9%), offset
       -0.1 mV, resid 3.2 mV rms, no clipping. vcm decision-
       time error 174 mV max -> 8 mV max. Mod1 regression
       clean. PPA tt: mod2 799-804 uA / 2.65 mW (ss 2.20,
       ff 3.24 mW), ~0.11 mm2 + ~0.008 mm2 decap est.
       adc/MOD2_RESULTS.md. Next: buffered-Vcm/differential
       option, counter enable, decimator integration, PnR.
5p. [x] CIC decimator integration + scaling bug fix (2026-12-18,
       scheduled step 17): behavioural + transistor mod2
       bitstreams fed through rtl/cic_decimator.v (new
       adc/run_cic_integration.py + tb/tb_cic_bits.v). BUG FOUND:
       old >>>3 scaling put FS at 262144 counts in signed 18 bits —
       inputs beyond half scale wrapped (DC +320mV read back with
       wrong sign; -200mV railed at -131072). Old tb_soc_cic only
       counted pulses, never values. FIX: >>>4 (FS=131072 counts =
       +/-400mV, 1 LSB=3.05uV) + clamp of the single reachable
       overflow (scaled==+131072, sustained all-ones overrange)
       using only comb bits [21:4]. RTL bit-exact vs Python model
       on all streams: DC 0..+/-320mV recovered exact (0.00mV
       err), behavioural 50Hz sine 200.00mV (-0.000%), transistor
       2kHz sine 198.3mV (-0.83% sinc3-droop-corrected, matches
       step-16 MA result). tb_soc_cic regression PASS. GF180MCU:
       1,129 cells / 0.0320 mm2 (was 919 / 0.0270 buggy; clamp
       forms measured: comparators 1,793, sign-ext 1,682,
       no-clamp 957 — kept clamp at +172 cells/channel).
       adc/CIC_RESULTS.md. Next: peripherals, counter-enable,
       buffered Vcm, PnR.
5q. [x] RTC peripheral (2026-12-18, scheduled step 18): rtl/rtc.v —
       calendar RTC (sec/min/hour/date/month/year, leap years, year =
       since 2024), subsec counter 0..32767, alarm (h:m:s match),
       1 Hz sec-tick interrupt, crystal TRIM calibration (phase
       accumulator, ±127 steps × 30.5 ppm = ±3877 ppm). Tick source:
       external 32.768 kHz pin (2-flop sync + edge detect) or internal
       sysclk prescaler. MMIO @0x4000_0100; irqs to cpu mip[18] (alarm)
       / mip[19] (1 Hz) — cpu_rv32im + cpu_rv32imc irq_ext widened
       2->4 bits, priority 16>17>18>19. tb_rtc PASS (18 checks: leap/
       non-leap/year rollovers, alarm at exact second, W1C pendings,
       TRIM +32 -> 32736-tick second, ext-crystal mode ~200/200).
       tb_soc_rtc PASS: gcc firmware sets 2026-02-28 23:59:58, alarm
       ISR snapshots 2026-03-01 00:00:01 to SRAM mailbox. fw/rtc_regs.h
       + rtc_init() in main.c (alarm @+60 s, mip[18] enabled; window
       flow unchanged). Regressions PASS: soc_fw (P_CAL bit-identical),
       soc_full, soc_irq, cpu_c, cpu_m, soc_top, soc_cic. Firmware
       text 2,760 B. GF180MCU: soc_full 27,894 cells / 0.751 mm2
       (+809 cells / +0.021 mm2 over 5g; rtc alone 792 / 0.0221 mm2).
       synth/PPA_SOC_FULL_RTC.md. Bug found+fixed en route: trim
       injection coinciding with a raw tick counted once — now tick
       count 0/1/2 per cycle. Next: UART, SPI, LCD, relay peripherals,
       digital counter enable for modulator, buffered Vcm, PnR.
5r. [x] UART peripheral (2026-12-18, scheduled step 19): rtl/uart.v —
       one UART, two meter roles: optical port IEC 62056-21 mode C
       (300 baud wake-up, 7E1) and comms-module port (8N1 to 115200,
       DLMS HDLC). Fractional-N baud generator (16-bit phase acc, 16x
       tick; exact average baud any sysclk — measured 9600 start bit
       10410 ns vs 10413 ideal @10 MHz; plain divider would err +3.5%
       at 115200/10 MHz), 8-byte TX/RX FIFOs, RX majority-of-3 mid-bit
       sampling + false-start rejection, sticky overrun/parity/
       framing/break (W1C), loopback self-test. MMIO @0x4000_0200,
       irq mip[20] (cpu irq_ext 4->5 bits both CPU files). Bus fix:
       CPU exports true bus_req strobe (S_MEM only) — old bus_be!=0
       gate was always true, fatal for RX FIFO pop. tb_uart PASS
       (23 checks); tb_soc_uart PASS (gcc ISR echoes "DLMS"->"dlms",
       mailbox count 4). fw/uart_regs.h; main.c uart_init() optical
       300 7E1 default, RX ISR drains to mailbox. Regressions PASS
       (soc_fw/full/irq/rtc, cpu_c/m, soc_top/cic, rtc); old firmware
       on new RTL reproduces P_CAL=23,044,588,601,665 exactly (new fw
       +1.1e-7 from codegen enable-phase shift). Firmware 2,900 B.
       GF180MCU: soc_full 29,002 cells / 0.788 mm2 (+1,108 / +0.037
       over 5q; uart alone 1,017 / 0.0334 mm2).
       synth/PPA_SOC_FULL_UART.md. Next: SPI, LCD, relay peripherals,
       digital counter enable for modulator, buffered Vcm, PnR.
5s. [x] SPI master peripheral (2026-12-18, scheduled step 20):
       rtl/spi.v — external NOR flash/FRAM for load-profile/event/
       billing storage (IS 15959). All 4 modes (CPOL/CPHA), MSB/LSB
       first (bit-reverse wiring, MSB engine), 8-bit frames,
       SCK=fclk/(2*(DIV+1)) 5 MHz max @10 MHz, 4 firmware-asserted
       chip selects (CS held across cmd+addr+256 B page bursts),
       8-byte TX/RX FIFOs, sticky RX/TX overrun W1C, loopback.
       MMIO @0x4000_0300, irq mip[21] (cpu irq_ext 5->6 bits).
       tb_spi PASS (loopback 4 modes, slave JEDEC exchange, mode3+
       LSB capture, SCK DIV=4 period 100 ns measured, burst order,
       overruns+W1C, IRQ sources); tb_soc_spi PASS (gcc firmware:
       JEDEC EF4018, burst write MOSI exact, burst read sum 1400,
       loopback 0x5A via mip[21]+WFI). fw/spi_regs.h (xfer/write/
       read bursts, jedec_id); main.c spi_init() 1 MHz mode 0
       polled, firmware 2,944 B. Regressions PASS (soc_fw P_CAL
       identical to 5r, soc_full/irq/rtc/uart, cpu_c/m, soc_top/cic).
       GF180MCU: soc_full 30,179 cells / 0.818 mm2 (+1,177 / +0.030
       over 5r; spi alone 755 / 0.0253 mm2).
       synth/PPA_SOC_FULL_SPI.md. Next: LCD, relay peripherals,
       digital counter enable for modulator, buffered Vcm, PnR.
5t. [x] LCD segment driver (2026-12-18, scheduled step 21):
       rtl/lcd.v — 4 COM x 32 SEG = 128 segments (16 digits in the
       fw glass map, or 8 digits + annunciators), 1/4 duty, AC
       polarity flip each half frame (seg=pixel^pol, zero net DC),
       bias levels left to pad ring (PPA), programmable frame rate
       (64 Hz default), all-on glass test, blink, frame IRQ mip[22].
       MMIO @0x4000_0400 (decode widened to bus_addr[10:8], cpu
       irq_ext 6->7 bits). tb_lcd PASS; tb_soc_lcd PASS (gcc fw:
       2 frame IRQs via WFI, lcd_show_u32 123456. decoded back off
       the pins, pol1=~pol0). Two measured bugs: (a) Harvard
       .rodata trap — const pattern tables read 0xDEADBEEF from the
       non-data-readable ROM (display 989010 not 123456); gcc also
       table-ised an if-chain back into .rodata; fixed with packed
       immediates. Rule: no const tables in firmware. (b) DIV=9
       frame (80 clk) re-pended before ISR return, starving main.
       fw/lcd_regs.h; main.c lcd_init + 8-digit readout, firmware
       3,248 B. Regressions PASS (soc_fw P_CAL +2.1e-7 enable-phase
       shift, soc_full/irq/rtc/uart/spi, cpu_c/m, soc_top/cic).
       GF180MCU: soc_full 30,994 cells / 0.847 mm2 (+815 / +0.029
       over 5s; lcd alone 795 / 0.0272 mm2).
       synth/PPA_SOC_FULL_LCD.md. Next: relay peripheral, digital
       counter enable, buffered Vcm, PnR.
5u. [x] Relay peripheral (2026-12-18, scheduled step 22):
       rtl/relay.v — latching load-disconnect relay driver (zero
       holding power): timed coil_set/coil_reset pulses (never both),
       zero-cross-synchronised switching for contact life (zc timeout
       fires anyway + zc_missed pend — a disconnect must not silently
       not happen), 0xA55A arm-window interlock (stray MMIO writes
       cannot disconnect a consumer; rejects pend), 200 ms cooldown
       anti-chatter, aux-contact feedback check at cooldown end
       (welded/failed relay fault), op counter for relay-life logging,
       one shared 1 kHz tick for all ms timing (PPA). MMIO
       @0x4000_0500, irq mip[23] (cpu irq_ext 7->8 bits). tb_relay
       PASS (25 checks); tb_soc_relay PASS (gcc fw: un-armed reject
       IRQ, armed disconnect+connect via WFI, pendings reject|done,
       no fault). Measured bug: tick-phase quantisation made the
       coil pulse up to 1 ms short of PULSE_MS (1.5 ms for 2 ms) —
       pulse end condition changed so width is PULSE_MS..PULSE_MS+1.
       fw/relay_regs.h; main.c relay_init + mip[23] ISR mailbox,
       firmware 3,348 B. Regressions PASS (soc_fw P_CAL
       23,044,591,173,767, +1.1e-7 enable-phase shift; soc_full
       P_SUM bit-identical, soc_irq, soc_lcd, cpu_c/m). GF180MCU:
       soc_full 31,511 cells / 0.860 mm2 (+517 / +0.013 over 5t;
       relay alone 516 / 0.0145 mm2). synth/PPA_SOC_FULL_RELAY.md.
       Peripherals complete: RTC/UART/SPI/LCD/relay. Next: digital
       counter enable, buffered Vcm, DLMS hardening, PnR.
5v. [x] Digital ADC timing / counter enable (2026-12-18,
       scheduled step 23): rtl/adc_timing.v — 4-bit counter +
       registered decode at mclk=16*fs (13.1072 MHz), replacing
       clkgen_no RC dead-time + clk2 RC delay + 4-stage RC latch-
       enable chain (~120 uA crowbar, top power item since 5l).
       Phase map: phi1 slots 0-6, phi2 8-14 (534 ns, 76 ns dead),
       clk2 9-13 (+76 ns), latch_en slot 13 (+381 ns, 155 ns after
       worst-case ss decision, falls a slot before phi2 — first
       cut with simultaneous en/clk2/phi2 falls collapsed ngspice
       timestep; staggered is also skew-safe), bit_valid slot 15
       (CIC strobe). Park/restart deterministic on enable/reset.
       tb_adc_timing PASS (353 checks). sd_mod1/sd_mod2 tops now
       take phi1/phi2/clk2/en pins; run scripts drive the exact
       phase map. Transistor mod2: DC +200 mV density tt 0.252 /
       ss 0.260 / ff 0.252, Idd tt 664 uA / 2.19 mW (was 799-804 uA
       / 2.65 mW, -17%), ss 609 uA / 2.01 mW (was 2.20), ff 773 uA
       / 2.55 mW (was 3.24); sine 2 kHz 197.7 mV droop-corrected
       (-1.1%), offset +0.2 mV, resid 3.0 mV rms, 684 uA.
       GF180MCU: adc_timing 33 cells / 0.0011 mm2 (replaces
       ~0.010 mm2 RC); digital+level-shift power est. order 10 uW
       (not in the spice currents — ideal timing sources).
       adc/TIMING_RESULTS.md. Limits: 1.8->3.3 V level shifters /
       phi drivers and mclk source (13.1072 MHz xtal or PLL x400)
       not yet designed; mod1 + full DC suite not re-run.
       Next: buffered Vcm, bandgap servo scaling, DLMS, PnR.
5w. [x] Bandgap servo scaling + v3 servo (2026-12-18, scheduled
       step 24): servo bias 12uA -> 3uA (new adc/bias_gen_lp.spice:
       nb_cascn replica 444k, pb_cascp replica deleted) and servo
       amp ota_fc_v2 -> ota_fc_v3; feed resistors ~716k/816k
       ppolyf_u_1k (area-neutral). R1/R2 re-trimmed 128u/893u ->
       114u/1072u (ratio 6.98 -> 9.40): measured that the old trim
       only zeroed TC because the v2 +9.5mV offset is itself PTAT;
       with zero-offset servo the old ratio gives -444 ppm/K.
       Results: bandgap supply tt 130.5uA / 0.431mW (was 256uA /
       0.84mW, -49%), ss 107.7, ff 164.9uA; Vref 1.2162V tt, TC
       within +/-29 ppm/K -40..85C all corners (was +/-76), 125C
       ss +7.3mV (was +143mV collapse); line +17mV/V (was -48);
       ibp/ibn/icp1/icn2 = 11.95/11.59/23.81/17.38uA tt (now
       sensed directly); startup <30us; SC-integrator steps
       unchanged. Mod2 regression: DC density identical tt/ss/ff
       (0.252/0.260/0.252), Idd tt 533uA / 1.76mW (was 664 /
       2.19mW, -20%), ss 499 / 1.65, ff 603 / 1.99mW.
       adc/BANDGAP_LP_RESULTS.md. Next: buffered Vcm, DLMS
       hardening, PnR. Synced locally to repo/smart-meter-soc/
       only -- NO push (awaiting morning approval).
5x. [x] Buffered Vcm investigated + rejected; divider re-traded
       (2026-12-18, scheduled step 25): 3x scaled folded-cascode
       followers (adc/ref_buf.spice, Ibias=1uA, output branch x4)
       + 5uA tap divider = 49.3uA tt supply (current-neutral vs
       50uA divider), DC offsets common-mode (span 0.8008V,
       vcm-midpoint -0.2mV) BUT follower rings into decap:
       charge-dump TB +56mV peak / -35mV at phi2 end (divider
       <1mV); Miller/ESR/Riso/gm variants all worse. Class-A
       buffer stiff enough costs >>13uA/buffer; class-AB is the
       only winning buffer topology (deferred). Instead divider
       50->35uA (35.7k/11.4k/11.4k/35.7k) + decap 40->60pF in
       sd_mod1/sd_mod2. Verified tt: DC +200mV density 0.244
       (n=131 pattern noise), Idd 518uA/1.71mW (was 533/1.76,
       -15uA exact), vcm decision error -2.5..+8.7mV (no
       regression); sine 198.2mV droop-corrected (-0.9%),
       offset -0.2mV, resid 2.6mV. adc/REF_BUF_RESULTS.md.
       Limits: ss/ff DC not re-run (host restart mid-suite).
       Next: DLMS hardening, PnR, class-AB ref buffer option.
       Synced locally to repo/smart-meter-soc/ only -- NO push
       (awaiting morning approval).
5y. [x] DLMS hardening: HDLC + GET service (2026-12-18,
       scheduled step 26): fw/dlms_hdlc.c/h -- IEC 62056-46 HDLC
       (CRC-16/X-25 HCS/FCS, SNRM/DISC->UA, I-frames, LLC E6E600),
       xDLMS GET normal + with-list -> A-XDR responses for energy
       A+/A-/R+/R- (1.0.1/2/3/4.8.0.255), Vrms 12.7.0 (alias 32.7.0),
       Irms 11.7.0 (alias 31.7.0), freq 14.7.0, clock 0.0.1.0.0.255
       class 8; scaler_unit attr 3; errors 4/9/3/250. Vrms/Irms/
       freq objects now computed per window (integer sqrt).
       Main fw: UART RX ring -> parser in main loop, comms port
       9600 8N1 default (optical mode-E negotiation still open).
       Bug fixes measured: (1) energy scale -29% (V code scale
       RMS-vs-peak; ENERGY_K 57960->81843, 1840W window now
       0.1022 x1e-2kWh); (2) v2/i2 sums truncated to uint32;
       (3) mailbox idx16-20 aliased g_dlms in .bss (64B reservation
       overrun) -- now 128B; (4) CPU C.ADDI16SP imm field order
       scrambled (addi sp,-64 = -288, +64 = +32; every trap leaked
       256B stack) + mstatus readback MIE/MPIE bits 4/8->3/7;
       (5) libgcc __divdi3/__udivdi3 (~2.4KB ROM + ROM table the
       data bus cannot see) replaced by shift-subtract divider.
       ROM 4KB->8KB (fw text 4,364B; DLMS stack 1,508B), SRAM to
       0x2000 (0x1000 alias kept), mailbox @0x2000. Verify:
       dlms_host_test 18 checks PASS (byte-exact Python CRC
       vectors); tb_soc_dlms PASS (real fw over UART pins,
       UA + GET Vrms byte-checked); tb_soc_fw PASS (Vrms 230,020mV
       Irms 10,000mA freq 5,000cHz, WFI); regressions PASS
       (cpu_c +-64, cpu_m, soc_full/irq/top/cic, rtc/uart/spi/
       lcd/relay unit+SoC, adc_timing). GF180MCU logic 31,469
       cells / 0.862 mm2 (5u: 31,511 / 0.860; ROM macro ~+0.03-
       0.06 mm2 est). fw/DLMS_RESULTS.md, synth/PPA_SOC_FULL_DLMS.md.
       Next: PnR per files/PNR_PLAN.md (no OpenROAD/Docker/Nix in VM —
       GitHub Actions + wafer.space gf180mcu template route; first
       chip_top 53-pin wrapper + memory macros + clock constraint),
       SRAM macros, pad ring/ESD,
       DLMS association/security/load-profile (product decisions).
5z. [x] Local PnR bring-up + chip_top + SRAM macros (2026-12-18):
       LOCAL route per user decision (GitHub Actions rejected).
       LibreLane 3.0.17/OpenROAD/Magic 8.3.715/KLayout 0.30.9
       installed on VM (pnr/install_tools.sh reproduces after VM
       replacement), full GF180 PDK via Ciel. Flow proven clean
       (DRC/XOR/LVS) on adc_timing. chip_top wrapper: soc_full +
       adc_timing (mclk 13.1072 MHz) + 3x CIC + toggle CDC, 63
       signal pins; cic_decimator clock-enable fix. SRAM macros:
       gf180mcu_ocd_ip_sram 1024x8 x12 = 1.865 mm2 (GF 512x8
       tiling 5.03 mm2 rejected); CPU fetch/dmem wait states.
       Synthesis (as_sc_mcu7t3v3 3.3V): 29,496 cells / 0.992 mm2
       logic. Die 2.6x2.6 mm, core 2.4x2.4 mm. Gated-clock glitch
       bug found by STA, fixed latch-based. Mid-PnR STA tt: setup
       slack +59.96 ns @100 ns; power est. 70.1 mW default-activity
       (macro 65%, clock 24% — placeholder). OPEN: SRAM macro
       power hookup unproven (PSM unconnected), DRT violations
       ~3k/macro-row under investigation, imem boot-load path,
       pad ring/ESD. pnr/PNR_RESULTS.md. Regressions PASS
       (chip_top/soc_cic/adc_timing/soc_full/cpu_c/soc_irq/
       soc_fw/soc_dlms).
5aa. [x] SPI boot loader (2026-12-18, scheduled step 28): closes
       the 5z imem-SRAM tapeout blocker. rtl/boot_loader.v hardware
       FSM reads firmware from SPI NOR flash CS0 (mode 0, SCK=clk/2),
       A/B slots (0x000000/0x020000) with 16B header (magic SMET,
       length, 16-bit seq, CRC-32), higher valid seq wins, CRC
       failure falls back to other slot, 3 retries then boot_fail
       (cpu_fault pin) with CPU held in reset. imem_rom write port
       (macro GWEN/WEN mux); soc_full BOOT_ENABLE param (chip_top=1,
       TBs unchanged); boot owns SPI pins until boot_done.
       fw/pack_boot_image.py packs slot/flash images (verified vs
       4,364B soc_fw.bin). tb_boot_loader PASS (5 scenarios incl.
       corrupt-B fallback, both-erased fail-safe); regressions
       PASS (chip_top/soc_full/soc_fw/cpu_c). PPA as_sc_mcu7t3v3:
       boot_loader 0.0380 mm2 (slimmed from 0.0658 first cut,
       -42%); chip_top logic ~1.032 mm2 vs 0.992 at 5z (+4%, no
       ROM macro); boot ~8 ms for current firmware, then idle.
       fw/BOOT_RESULTS.md. Limits: CRC is integrity not signature
       (production auth = product decision); flash write path for
       field update still firmware/DLMS work; next PnR must
       re-synthesise with loader (resumed DRT is pre-5aa netlist).
       PnR: full rerun with loader+obstructions+PDN strap fix;
       GRT clean, mid-PnR STA +59.98/+0.35 ns, macro PDN vias now
       land on edge tabs; but DRT iter0 still 15,441 violations
       (M2 shorts 6,542) -- edge-strip hypothesis refuted, DRC
       report locations needed next. Next: DRT report analysis +
       fix, post-route STA/DRC/LVS, pad ring/ESD.
5ab. [x] DRT failure diagnosis + fix rerun (2026-12-18, user asked
       why DRT failed again): macro-interior/edge-strip refuted
       (guides/PDN clean over macros). Measured causes: PL density
       55 packed logic at 55-62% local density (east strip M2/M3
       guide demand 60-80% of track length) while macro tiles sat
       empty; repair_design 20% slew/cap margins + fanout 9 added
       5,478 buffers (71,104 comps / 42,609 nets vs 36,102 synth
       cells); CTS NDR half doubled clock spacing; GRT layer
       adjustments all zero. Fix bundle in pnr/config.yaml:
       density 40, repair margins 0, fanout 20, CTS NDR root_only,
       GRT adjustments [0,0.5,0.5,0.3,0.1], DRT cap 12 iters +
       per-iter DRC report. Rerun: GRT clean, STA tt +59.96/+0.29
       ns, 68.9 mW default-activity, DRT iter0 9,477 violations
       (was 15,441, -39%; M2 short 3,449 was 6,542; M3 short 463
       was 1,762). Repair iterations running. PPA note: async-
       reset dfsrtp_2 x5,064 + tieh x5,064 vs dfxtp -- sync-reset
       conversion worth ~0.15 mm2. pnr/PNR_RESULTS.md. Next: DRT
       convergence or density 35 / floorplan rebalance / sync-
       reset, then post-route STA/DRC/LVS, pad ring/ESD.
5ac. [x] Synchronous-reset conversion + DRT rerun (2026-12-18):
       clk-domain flops sync-reset (relay + mclk ADC domain keep
       async assert for coil/phi safety), 2-flop reset
       synchronisers both domains (previously none), soc_top DSP
       clock gate passes clk during reset (else gated DSP chain
       never resets). Logic 1.035 -> 0.835 mm2 (-19.4%), dfsrtp
       5,069 -> 639, tieh ties gone. tb_reset_sync PASS (11
       checks), full regression PASS (P_SUM/P_CAL phase shifts
       ~5e-7 from 2-cycle reset release; tb_soc_rtc wait margin
       fixed). PnR density 35 rerun: GRT clean, STA tt
       +59.94/+0.27 ns, DRT iter0 8,338 violations (5ab 9,477;
       M2 short 3,796 still structural), repair iters running.
       RESET_RESULTS.md. Next: DRT convergence / floorplan
       rebalance, post-route STA/DRC/LVS, pad ring/ESD.
5ad. [x] DLMS load profile + DRT resume (2026-12-18): Profile
       Generic class 7, 1.0.99.1.0.255, 30-min aligned capture of
       clock/energy/Vrms/Irms/freq into a 64x16 B SRAM ring (1 KB,
       32 h staging; flash flush pending), GET buffer (newest <=4
       entries/frame)/capture_objects/capture_period/entries.
       Host test 35 checks PASS; response-cap bug found+fixed.
       clang rv32 proxy text 5,880 B / bss 1,464 B (gcc+iverilog
       wiped by VM restart, gcc rebuild + RTL regression pending).
       fw/PROFILE_RESULTS.md. 5ac DRT resume had died at iter0 10%
       (VM restart); resumed again detached, replaying from iter0
       (8,338 -> 2,374 -> ~2.1k trend). Next: DRT convergence,
       selective access / flash profile storage, association.
5ae. [x] Load-profile flash storage + DRT resume (2026-12-19):
       power-fail-safe append-only circular log on CS0 NOR
       @0x040000, 128x4 KB sectors, 170x24 B records/sector
       (seq+entry+CRC16+commit byte programmed last; torn slots
       burned/skipped), 21,760 entries ~453 days @30 min.
       Partition: boot A/B below, event/billing above 0x0C0000.
       JEDEC+capacity gate before format; ISR captures to SRAM
       ring, main loop flushes (erase never in ISR). Host test
       vs simulated NOR 19 checks PASS (torn write, CRC corrupt,
       wrap wear, recovery); dlms_host_test PASS. clang -Oz
       proxy text 7,396 B fits 8 KB imem (796 B spare; imem
       growth +1.24 mm2 SRAM rejected on PPA). gcc/RTL
       regression still pending (tools wiped). fw/
       PROFILE_FLASH_RESULTS.md. 5ad DRT resume died iter0 30%;
       resumed detached 00:29 IST replaying iter0. Next: DRT
       convergence, selective access from flash, association/
       security, NOR-model TB, post-route STA/DRC/LVS, EM/IR.
5af. [x] DLMS selective access + firmware-size blocker
       (2026-12-19): range_descriptor (clock restricting object,
       from/to date-time, selected_values column subset) and
       entry_descriptor (from/to entry + column span) on profile
       buffer, scanned over flash log via new pf_iter cursor
       (one pass) else SRAM ring; with-list walks variable-length
       descriptors; entries_in_use/profile_entries report flash
       totals. Host tests PASS (dlms + profile_flash, incl.
       post-reboot flash scan with SRAM empty). BUT firmware
       text now 9,359 B clang / 9,848 B gcc vs 8 KB imem
       (5ae 7,396 B clang): overflow ~1.2-1.7 KB after slimming,
       association/AES still to come. Options quantified in
       fw/SELECTIVE_RESULTS.md: 16 KB imem (+1.243 mm2 macros,
       die ~2.9x2.9, eases DRT), unified 12 KB fetch (~1.1 KB
       headroom only), SPI XIP+cache, flash overlays. DECISION
       NEEDED from Vishnuu before association/security.
       soc_fw.hex not regenerated (does not link). 5ae DRT
       resume died again iter0 20%; not resumed (cannot finish
       in one run window). Next: imem decision, association/
       security, DRT convergence, post-route STA/DRC/LVS.
5ag. [x] Pad ring / ESD design (2026-12-19): gf180mcu_ocd_io
       (fd_io has no analog supply/3.3V asig pads); pad control
       semantics measured by ngspice on extracted subcircuits
       (CS=1 Schmitt 425 mV hyst / CS=0 CMOS Vth 1.09 V; PDRV
       1x/2x/3x/4x = 3.2/6.4/9.6/12.9 mA source; PU/PD ~12.5 uA).
       pnr/pad_plan.py generates rtl/chip_pads.v (80 slots + 4
       corners: 52 out, 11 in, 6 asig sense, 4+4 DVDD/DVSS,
       AVDD/AVSS, brk5 analog/digital rail break; yosys
       elaboration clean). KEY PPA FINDING: pads are 75x350 um,
       ring 350 um deep -- the 2.6x2.6 mm die cannot take the
       ring (E side 26 > 25 cap, core occupancy 84% with AFE).
       2.9 mm die = 63% occ (8 KB imem), 3.1 mm = 53% (today's
       2.4 mm core, +42% silicon), 16 KB imem pairs with 3.3 mm
       (63%). Die-size + imem decision needed from Vishnuu,
       superseding the 5af framing. pnr/PAD_RESULTS.md. Next:
       that decision, pad-ring PnR, DRT convergence, post-route
       STA/DRC/LVS, EM/IR+DFM, DLMS association/security.
5ah. [x] DLMS security suite 0 crypto (2026-12-19): tableless
       AES-128 enc/dec (ROM not data-readable) + AES-GCM-128
       (bitwise GHASH, 12 B tag) + suite-0 wrapper (IV = system
       title || invocation counter, AAD = SC || auth key;
       SC 0x30 auth+enc, 0x10 HLS-GMAC; enc-only rejected) +
       RFC 3394 key wrap. Host test 27 checks PASS vs FIPS-197 /
       SP 800-38D / RFC 3394 vectors (openssl + Python oracle),
       tamper cases rejected; dlms/profile host regressions
       PASS. SIZE: clang rv32imc -Oz text 4,064 B -- software
       security takes firmware 9,359 -> ~13.4 KB before AARQ/
       AARE, so 16 KB imem fits tight, 8 KB impossible; HW AES
       accelerator (~0.02-0.05 mm2 est. vs +1.243 mm2 SRAM)
       flagged for a synthesis pricing step. Not yet linked
       into main firmware. fw/CRYPTO_RESULTS.md. Next: die +
       imem decision, AARQ/AARE + glo-GET, DRT convergence.
5ai. [x] Hardware AES-128 accelerator (2026-12-19): byte-serial
       enc+dec, 1 S-box + 1 inv-S-box, on-the-fly key schedule both
       directions (reverse expansion in place, no 176 B round-key
       store), 576/776 cycles per block, MMIO 0x4000_0600, irq
       mip[24] (cpu irq_ext 8->9), KEY/DATA write-only, zeroize.
       Verified: tb/aes_model.py + RTL via yosys CXXRTL vs FIPS-197
       (3 vectors enc+dec, zeroize/busy/irq); tb/tb_aes128.v for
       iverilog; host crypto/dlms/profile regressions PASS.
       PPA GF180 as_sc_mcu7t3v3: aes128 3,600 cells / 0.0983 mm2
       (first cut 0.1220, -19.5% after removing duplicate key/data
       regs); chip_top logic 33,160 / 0.934 mm2 (5ac 0.835).
       Firmware: dlms_crypto HW build (fw/aes_regs.h,
       -DDLMS_CRYPTO_HW_AES) 2,662 B vs 4,064 B software -- saving
       only 1,402 B, GHASH/GCM dominates; total ~12.0 KB before
       AARQ/AARE, so HW AES does NOT save 8 KB imem, it buys 16 KB
       headroom at 0.098 vs +1.243 mm2 SRAM (12.6x). fw/
       AES_HW_RESULTS.md. Next: die + imem decision, AARQ/AARE +
       glo-GET, DRT convergence, post-route STA/DRC/LVS, EM/IR.
5aj. [x] DLMS association + glo-GET (2026-12-19): AARQ/AARE +
       RLRQ/RLRE, mechanisms 0/1 (LLS)/5 (HLS-GMAC suite 0),
       contexts LN + LN-with-ciphering, HLS ACTION
       reply_to_hls_authentication (StoC 16 B via RNG callback,
       f(CtoS) return), glo-GET 0xC8->0xCC in-place decipher
       (no extra frame buffer), persistent invocation counters
       via caller storage pointers (replay dropped, tag failure
       does not consume IC), plain GET gated when assoc
       configured (NULL = legacy public). dlms_assoc_test
       28 checks PASS; dlms/crypto/profile regressions PASS.
       SIZE: whole firmware clang -Oz -flto HW-AES text
       14,667 B / bss 1,580 B -- association +~2.6 KB, fits
       16 KB imem with ~1.7 KB headroom, 8 KB definitively
       dead. main.c not wired (key provisioning / RNG source /
       IC persistence are product decisions; no dummy keys).
       fw/ASSOC_RESULTS.md. Next: die + imem decision,
       pad-ring PnR, DRT convergence, post-route STA/DRC/LVS,
       EM/IR+DFM, RNG + provisioning design.
5ak. [x] Security store + main.c association wiring (2026-12-19):
       fw/sec_store.c in flash 0x0C0000..0x0C4000 -- provisioning
       record (titles/keys/DRBG seed/LLS, ping-pong + anti-rollback
       erase of superseded record), invocation counters TX
       reserve-ahead (+1024/boot, persisted before assoc enabled)
       and RX persist-before-reply (response dropped on failure),
       AES-CTR DRBG for StoC keyed by provisioned seed + persisted
       boot_count (never repeats across reboots). main.c wired:
       provisioned -> HLS/LLS per flags; flash present but
       unprovisioned -> fail CLOSED (no mechanism, plain GET
       gated); no flash (sim) -> legacy public. pack_sec_image.py
       factory tool (JSON in, keys never on argv), cross-checked
       vs C parser. sec_store_test 30 checks PASS (simulated NOR:
       torn records, wrap, rekey reset, corrupt-newest fail
       closed); assoc/host/crypto/profile regressions PASS.
       SIZE: text 15,997 B / bss 1,944 B clang -Oz LTO HW-AES --
       fits 16 KB imem with 387 B spare (first cut overflowed by
       307 B; outlined byte helpers + shared pf_crc16 recovered
       it). LIMITS: keys in external NOR readable with board
       access (needs on-chip OTP/secure element decision); DRBG
       is not a TRNG; 16 KB imem overlaps dmem 0x2000 so memory
       map must move with the die decision. fw/SEC_STORE_RESULTS.md.
       Next: die + imem decision, pad-ring PnR, DRT convergence,
       post-route STA/DRC/LVS, EM/IR+DFM, TRNG design.
5al. [x] TRNG (2026-12-19): 3 enable-gated ROs (13/17/19, XOR,
       kept-module stages -- bare assigns collapse in yosys) +
       rtl/trng.v MMIO 0x4000_0700 irq mip[25]: decimation /16,
       RCT-32 + APT/transition windows [112,400]/512, 1024-sample
       startup discard, von Neumann, 4-word FIFO, health regs;
       fail = sticky + zeroize + RO stop. Boot DRBG reseed via
       sec_rng_reseed, fallback to provisioned seed on health
       failure. CXXRTL PASS (stuck @32, biased/alternating window
       fails, recovery); host regressions PASS. PPA: trng 1,070
       cells / 0.0312 mm2, RO 50 / 0.0005 mm2, logic ~0.966 mm2;
       firmware 16,011 B text (373 B spare in 16 KB). Entropy
       per sample = silicon characterisation, no 90B claim yet;
       RO dont_touch/placement queued with pad-ring PnR.
       fw/TRNG_RESULTS.md. Next: die + imem decision, pad-ring
       PnR, DRT convergence, post-route STA/DRC/LVS, EM/IR+DFM.
5am. [x] Verilator simulation regression (2026-12-19, user
       directive 2026-12-18): tb/run_verilator.sh -- lint -Wall
       chip_top (WIDTHTRUNC fatal, waivers justified) + --binary
       --timing sim of all 33 benches: 24 PASS, 9 print-only/
       plusarg legacy. Bugs caught: tb_trng could never pass
       under a timing simulator (feed/rd duplicated every raw
       sample -> von Neumann discarded all; check() cond 1-bit
       truncated st&4 to 0) -- fixed background feeder + 32-bit
       cond, PASS Verilator+Icarus, RTL was correct; tb_soc_top
       `bit` SV-keyword arg renamed; CTRL padding slips rtc/spi/
       uart, meter_post_serial explicit slice, dptr 6->5b,
       dmem sim array 2048->1024. No functional RTL change:
       logic ~0.966 mm2, firmware 16,011 B. tb/VERILATOR_RESULTS.md.
       Next: die + imem decision, pad-ring PnR, DRT convergence,
       post-route STA/DRC/LVS, EM/IR+DFM.
5an. [x] 3.3 mm pad-ring PnR + 16 KB imem (2026-12-19, decision
       implemented): imem 16 KB (16 macros, SRAM total 20 macros /
       3.109 mm2), dmem moved 0x4000, boot-loader lengths 15-bit,
       firmware rebuilt clang/lld 16,059 B bin (325 B spare),
       Icarus regression 13 benches PASS incl soc_fw/soc_dlms on
       the new map, host DLMS tests PASS. LibreLane Chip flow,
       chip_pads, die 3.3x3.3 core 2.6x2.6, pad ring placed
       (683 pad cells), post-CTS STA tt +53.9/+0.15 ns, power
       86.4 mW default-activity placeholder, PSM macro PDN still
       unproven. GRT congestion 15.5k diagnosed to zero-capacity
       core-edge tiles (all 4,319 bboxes at edges, interior
       clean; invariant to macro pitch + layer adjustments, both
       hypotheses refuted) -> GRT_ALLOW_CONGESTION, GRT completed
       (6.05M um, 18.6% usage), DRT launched detached.
       pnr/PNR_RESULTS.md 5an. Next: DRT convergence, post-route
       STA ss/ff + DRC/LVS, EM/IR+DFM, SPI overlay + SET/block/
       event, analog closure (3ch sim/SNDR/MC/layout, south
       keepout), spec verification.
5. [ ] RV32IMC SoC RTL top + full DLMS/COSEM firmware, RTC/UART/SPI/LCD/relay done; DLMS HDLC/GET done (5y), load profile done (5ad), association/security done (5ah-5aj), main.c wiring done (5ak)
6. [ ] Sigma-delta ADC AFE (GF180MCU analog) — OTA (v3 offset
       fixed) + SC integrator + bias generator + comparator +
       clocks + bandgap + 1st/2nd-order modulator tops done
       (5h-5o); limit cycle fixed (Vcm decap); CIC decimator
       integrated + scaling bug fixed (5p); buffered Vcm rejected (5x),
       transistor switches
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
  DONE 2026-12-18 (milestone 5m): ota_fc_v3 cascode-mirror load,
  follower offset 0.00/-0.18/0.00 mV tt/ss/ff, modulator sine
  offset -0.2mV. (Single-ended fix chosen over fully-differential:
  root cause was the floating cascode node, not single-endedness;
  differential integrator remains a later option.)

- USER DIRECTIVE 2026-12-18 22:28 IST: add Verilator simulation
  to RTL regression (lint already runs as LibreLane step 1; sim
  does not) to catch critical issues Icarus may miss. Also EM/IR
  and DFM checks queued: IR drop via OpenROAD PSM once PDN incl.
  SRAM macro tabs is connected (PSM currently flags macro power
  unconnected, so IR numbers would be meaningless before that);
  EM current-density on PDN straps/vias at same stage; DFM =
  antenna (in flow), metal density/fill, Magic/KLayout DRC decks
  after DRT convergence. Order: DRT convergence -> post-route
  STA/DRC/LVS -> EM/IR + DFM; Verilator sim can run in parallel
  with PnR (CPU permitting).
5ao. [x] South AFE keepout in 3.3 mm pad-ring PnR (2026-12-19,
       analog closure inserted, user approved): FP_OBSTRUCTIONS
       [380,380]-[2030,580] = 0.33 mm2 hard keepout under south
       analog pads + Metal2/3 routing obstruction; macros shifted
       y=580+560r; pad-reach trap measured (pads to x/y=376, PAD-0001
       if keepout starts at 350). Run RUN_2026-12-19_06-06-18:
       keepout verified empty (0/42,494 origins inside), density
       auto-raised 35->42% (min feasible, DRT risk), post-CTS STA
       tt +53.69/+0.29 ns, power 107.7 mW default-activity
       placeholder, GRT wirelength 6.150M um usage 19.46%
       congestion 17,533 (5an ~15.2k). DRT launched detached
       (run_5ao_drt.log; 5an DRT had died pre-routing). AFE power
       reporting = 3ch ~4.0-4.3 mW tt. pnr/PNR_RESULTS.md 5ao.
       Next: DRT convergence, analog 3ch sim + ss/ff, SNDR/ENOB,
       Monte Carlo, post-route STA/DRC/LVS, EM/IR+DFM, SPI overlay.
5ap. [x] Analog 3-channel replication sim + ss/ff (2026-12-19):
       afe3.spice V/I-phase/I-neutral sharing one bandgap, one
       Vcm/DAC divider, shared comp bias; inputs +200/-200/+100mV.
       div35 (1ch divider current, decap x3): ~3% gain error from
       DAC-span droop under 3x sampling load. div105 (105uA,
       decap 90p/45p) + comp bias diodes W x3: densities within
       1 count (6.06mV) tt/ss/ff, vcm@decision err <=5mV.
       PPA CORRECTION: measured AFE 1444uA/4.77mW tt (ss 4.73,
       ff 5.03mW), not 4.0-4.3mW estimate. adc/AFE3_RESULTS.md.
       DRT: resume --from DetailedRouting AND --from
       RepairAntennas both hard-fail DRT-0218 guide-not-connected
       on 5 nets (i2_acc[46], v2_acc[38], regs[7][13], 2 anon) --
       GRT guides disconnected, needs GRT rerun/diagnosis, not
       another DRT resume. Next: SNDR/ENOB FFT vs 85dB, Monte
       Carlo, DRT guide diagnosis, post-route STA/DRC/LVS,
       EM/IR+DFM, SPI overlay + SET/block/event.
5aq. [x] DRT-0218 diagnosed + fixed (2026-12-19): 5 disconnected-
       guide nets all had pins within ~20um of a core edge; guides
       extended into zero-capacity pad-ring boundary tiles.
       CORE_AREA inset to [380,380]-[2920,2920] (core 2.54mm sq,
       density 47%). Rerun RUN_2026-12-19_07-40-00: GRT congestion
       ZERO (was 17,533), wirelength 5.529M um (-10%), DRT entered
       iteration 0. Pushed 21c2b2a. pnr/PNR_RESULTS.md 5aq.
5ar. [x] SNDR/ENOB FFT + DRT resume (2026-12-19): DRT had died
       again after iter0 10% (VM restart); resumed detached from
       RUN_2026-12-19_07-40-00 step 44, iter0 30% = 6,134
       violations at report, alive. SNDR behavioural FFT
       (adc/run_sndr.py, adc/SNDR_RESULTS.md): spec 85dB/16-bit
       in 3.2kHz FAILS -- ideal good-state ceiling 84.2-84.9dB
       (ENOB 13.7-13.8) at 201-317mV, and idle-tone locking makes
       results bimodal (tone state 48-63dB, large seed fraction).
       kT/C 0.5pF caps good state at med 79.3dB @201mV; Cs/Cd=2pF
       -> 82.8dB. Metrology band 500Hz: med 88.1dB @201mV.
       Fixes ranked in SNDR_RESULTS.md; decision needed: 2pF caps
       + re-spec, or 3rd order/OSR256 if 85dB@3.2kHz mandatory.
       AFE power unchanged 4.77mW tt. Next: DRT convergence,
       Monte Carlo + tone-risk retirement, analog layout+LVS/PEX,
       post-route STA ss/ff + DRC/LVS, EM/IR+DFM, SPI overlay.
5as. [x] ADC 2pF caps + HP PRBS dither implemented (2026-12-19,
       user decision): Cs1=Cd1=2p Cf1=4p in sd_mod2/afe3, 15fF
       dither cap pair, rtl/adc_dither.v LFSR x3 decorrelated
       seeds wired in chip_top/chip_pads (37 cells/0.0019mm2
       each, tb PASS). ADC_SPEC re-specified SNDR>=85dB in
       500Hz metrology band. Transistor DC +200mV tt/ss/ff
       density 0.243 vs 0.250 expect, Idd 519uA/1.71mW tt 1ch
       unchanged; vcm decap doubled (60p/30p) after +30.6mV
       decision error measured, now +16.4mV max. BEHAVIOURAL
       VERDICT: dither does NOT reliably break pattern locking
       (lock 8/16 -> 8/16 at 201mV; good state SNDR500 ~93dB,
       locked ~62dB) -- 85dB/500Hz NOT guaranteed, Monte Carlo
       with OTA noise/hysteresis is the tone-risk retirement.
       Harmonic energy to 2.45kHz: P err -0.366% sinc3-droop
       dominated, dither-neutral; droop compensation FIR
       required (queued). adc/DITHER_RESULTS.md. DRT: 5ar
       resume died iter0 40%, 5as resume reached iter0 60%
       11,910 violations then VM restart killed it; relaunched
       detached (run_5as_drt2.log). Next: DRT convergence,
       Monte Carlo, droop FIR, analog layout+LVS/PEX,
       post-route STA/DRC/LVS, EM/IR+DFM, SPI overlay.
5at. [x] DRT 11,910-violation / 47%-density diagnosis + fix
       (2026-12-19, user directive): east-strip M2/M3 saturation
       (850-950 cells + 220-270k um guide per 254 um tile, M4/M5
       ~10% used) + SDC set_max_fanout 9 overriding the 5ab
       fanout-20 bundle (6,350 repair + 949 clock buffers, ~52%
       post-repair density). Fix in pnr/make_config.py: macro
       pitch 430x560 -> 497x588 (channels 196x72, east strip
       251 um), SDC fanout 20, GRT M2/M3 derate 0.5, adc_dither
       in netlist; die/core/keepout unchanged. Rerun
       RUN_2026-12-19_10-58-05: repair buffers -43%, GRT clean,
       wirelength -7.1%, M2 demand -35%, STA tt +53.54 ns,
       DRT iter0 30% 1,804 (was 6,134) / 60% 3,959 (was 11,910)
       / 100% 7,956; iter1 running detached (run_5at.log),
       convergence unproven, SRAM PDN unproven. Old 5as DRT
       stopped. pnr/PNR_RESULTS.md 5at. Next: DRT iter1/2 trend,
       post-route STA ss/ff + DRC/LVS, EM/IR+DFM, Monte Carlo,
       droop FIR, analog layout, SPI overlay.
5au. [x] Sinc3 droop compensation FIR/IIR (2026-12-19, queued
       at 5as): rtl/droop_comp.v 2nd-order IIR inverse droop
       to 2.5 kHz, identical V/I/N, Q12 coeff exact DC gain,
       bit-serial shared MAC (195 mclk cycles/sample triple),
       in chip_top between CICs and CDC, in pnr/make_config.py
       for next PnR rerun (not in running DRT netlist).
       Combined magnitude err <=0.031% to 500 Hz, <=0.14% to
       1.5 kHz, <=1.6% to 2.45 kHz. Behavioural harmonic P
       err -0.366% -> -0.285%; decomposition: droop was only
       -0.083% (now -0.001% residual), rest is flat modulator
       gain for factory calibration -- 5as "droop dominated"
       corrected. PPA gf180 as_sc tt: 0.060 mm2 (4th-order
       parallel-MAC 0.143/0.115 and 2nd-order parallel 0.091
       measured and rejected); logic ~1.03 mm2 total, die/
       SRAM/keepout/AFE 4.77 mW unchanged. tb_droop_comp
       PASS bit-exact 256 vectors + DC exact, tb_chip_top
       PASS. adc/DROOP_RESULTS.md. DRT: 5at run died iter1
       40% 8,820 violations (VM restart), resumed detached
       twice (run_5au_drt2.log), iter0 running at report.
       Next: DRT convergence, Monte Carlo, analog layout+
       LVS/PEX, post-route STA ss/ff + DRC/LVS, EM/IR+DFM,
       SPI overlay + SET/block/event.
5av. [x] Monte Carlo tone-risk retirement (2026-12-19):
       adc/run_monte_carlo.c M=512-1024/config, cap mismatch +
       gain/offset/hysteresis/OTA-noise draws, randomised ICs.
       As-built SNDR500>=85dB in only ~5% of trials @201mV
       (lock 79%, median 69.1dB; 99mV lock 90%). Decomposition:
       OTA input offset alone (sigma 2mV) reproduces collapse
       (lock 79%); mismatch/gain/hysteresis/comp offset benign;
       exact-zero-offset good state is measure-zero. Levers all
       fail: dither to 96mV, hysteresis, quantiser dither,
       CDS-class offset to 20uV. BUT energy accuracy unaffected:
       run_mc_energy.c P err with HPF identical offset vs none
       (-0.3436% gain-cal mean, sd 0.0003%). SNDR500 spec not
       met / not PPA-fixable in behavioural model; re-spec to
       energy-accuracy criteria recommended, decision needed.
       adc/MONTE_CARLO_RESULTS.md. PPA unchanged (die 3.3x3.3,
       logic ~1.03, SRAM 3.109, AFE 4.77mW tt). DRT: 5au resume
       died iter1 60% 6,905; relaunched run_5av_drt.log iter0
       80% 5,668 at report. Next: DRT convergence, analog
       layout+LVS/PEX, post-route STA/DRC/LVS, EM/IR+DFM,
       SPI overlay + SET/block/event, SNDR re-spec decision.
5aw. [x] Hierarchical transistor-level Monte Carlo (2026-12-19,
       user option B): GF180 Pelgrom mismatch exists
       (sw_stat_mismatch, default off) but model trap measured --
       Pelgrom area from ONE finger, m= ignored; naive OTA offset
       sigma 3.09 mV vs par=m corrected 1.23 mV (tt N=400, ss 1.29,
       ff 1.21; nominal identical). Design files par=m updated
       (ota/comp/bias/bandgap). Integrator offset step sigma
       0.553 mV/cycle (1.11 mV in-ref), coeff sigma ~0.23%.
       Comparator total offset probit sigma 0.72 mV (assumed 5).
       OTA noise 218 uV rms integrated (assumed 100/sample).
       Modulator mismatch DC density 0.243@+200mV all 6 trials,
       Idd 499+/-3 uA; afe3 first 2pF+dither sim: mismatch spread
       <=1 count/ch, Idd 1384+/-5 uA time-weighted, mean density
       pattern/window-limited (nominal controls prove not
       mismatch). Behavioural SNDR500 with measured sigmas:
       lock 79%, spec>=85dB 4.9% @201mV -- 5av verdict confirmed
       at transistor level; energy P err with HPF identical to
       zero-offset (sd 0.0003%). adc/TRANSISTOR_MC_RESULTS.md.
       PPA unchanged (die 3.3x3.3, logic ~1.03, SRAM 3.109,
       keepout 0.33, AFE 4.77mW tt). DRT 5av resume died iter0
       90% 5,668; relaunched run_5aw_drt.log. Next: SNDR re-spec
       decision (energy criteria vs loop redesign), DRT
       convergence, analog layout+LVS/PEX, post-route STA/DRC/LVS,
       EM/IR+DFM, SPI overlay + SET/block/event.
5ax. [x] Analog closure audit A-D (2026-12-19/20): deterministic OTA
       offset sweep non-monotonic (0mV spec61%, +-0.02mV spec0%, +-0.5mV
       lock100%) -- static offset triggers pattern locking by existence,
       not magnitude. FFT audit PASS (coherent 225Hz, rect, bins1-20).
       Corrective arch M=512: chop fs/2 spec54.5%/med86.5, chop fs/64
       56.8%/87.0 (zero-offset baseline, still bimodal); auto-zero/
       trim/pair-x4/feedforward all ~5% spec -- REJECTED as SNDR fixes.
       DC accuracy separate: offset 1:1, HPF removes, energy PASS.
       First layout block: Int1 cap array Cs/Cd 2.02pF Cf 4.02pF Magic
       PCell, DRC 0, extraction correct; LVS/PEX BLOCKED (no ports).
       Five gate docs in adc/. PPA unchanged. DRT relaunched detached
       (run_5ax_drt.log). Decision: re-spec energy criteria vs chop+
       loop redesign.
5ay. [x] SRAM PDN proof + core-to-pad tie diagnosis (2026-12-20):
       pnr/check_sram_pdn.py on PDN-step DEF/PSM/LEF: all 20 macros
       146 VDD + 144 VSS M3-M4 vias on edge tabs, 40/40 power
       iterms on VDD/VSS -- SRAM hookup proven (5aa fix works).
       Real defect: core grid extent [380,2920] island, never tied
       to DVDD/DVSS pads; pdn_cfg.tcl core-ring block never called
       add_pdn_ring (template bug, enabling ring was a no-op).
       Fixed call + PDN_CORE_RING/CONNECT_TO_PADS/offset20, fresh
       run RUN_2026-12-19_19-33-23 to GeneratePDN (first droop_comp
       netlist): extent reaches 355um but ring trimmed to 94.6um
       SW stub, connect_to_pads found no pads -- pad tie still
       unproven, checker gates ring length >=4000um. Resume-from-
       GeneratePDN fails PDN-0179 (grid exists); fresh front-end
       needed per PDN iteration. Next: ring -power_pads/-ground_
       pads + Metal5 pad layers, then full PnR rerun + DRT (old
       DRT netlist obsolete). PPA unchanged die 3.3x3.3, logic
       ~1.03, SRAM 3.109, keepout 0.33, AFE 4.77mW tt.
5az. [x] Core-to-pad PDN tie proven (2026-12-20): 5ay ring offset
       +20 sat inside pad footprint (inner edge 376) -> trimmed
       stub; ring now inside core offset -10 width4/spacing2,
       length 15,056.8um. Supply architecture fixed: dvdd/dvss =
       IO supply only (VDD noconn), core VDD/VSS exits __vdd/__vss
       Metal2 fingers; added core vdd/vss pair per side + brk_s0
       (89 pads, die unchanged, analog VDD segment isolated).
       Explicit finger straps in pdn_cfg.tcl (48, via stacks;
       west on Metal5 over SRAM column to stripe x703.76/707.06,
       lower metals truncated x380 or PDN-0179). Full flow to
       GeneratePDN RUN_2026-12-19_20-10-49, check_sram_pdn PASS
       (straps 24/net, extent 368..2932, SRAM vias min122/144).
       PSM still flags abstract-internal shapes pre-placement
       (5,364/7,204, below 10k cap) -- not a PSM pass. Full PnR
       rerun detached run_5az_full.log for DRT. PPA unchanged.
5ba. [x] Option A energy-accuracy study part 1 (2026-12-20, user
       decision: SNDR>=85dB NOT relaxed, Option C fallback kept):
       adc/OPTION_A_ENERGY_STUDY.md + run_option_a_energy.c/log.
       Behavioural chain (modulator+CIC+droop+HPF, offset MC
       sigma1.23mV M=48/pt, Imax=6Ib->320mV so Ib=53mV, one-point
       gain cal removes -0.264% flat gain): P err max <=0.013%
       over 0.05Ib..Imax, PF 0.1..1 lag/lead, 0.8-1.15Un,
       47.5-52.5Hz, harmonic profile; 0.004Ib starting p95 0.065%
       per 1s window; creep residual 0.013W, ~700x below starting
       power. R-SNDR still FAIL (4.9% spec, dual reporting).
       Dominant R-EN budget items are NOT the ADC: bandgap TC
       +-29ppm/K -> up to +-0.20% energy drift -10..60C (shared
       ref), sensor phase (0.030%/0.01deg at PF0.5) needs phase
       cal decision. Proposed R-EN budget <=0.5% (0.05Ib..Imax,
       PF>=0.5) pending exact IS 16444/IEC 62053-21 table check.
       PPA unchanged die 3.3x3.3, logic ~1.03, SRAM 3.109,
       keepout 0.33, AFE 4.77mW tt. DRT 5az rerun in detailed
       routing iter0 (40%, 1,933 violations) at report.
       Next: study part 2 (standard limits table, sensor budget,
       temp corners, Q/Vrms/Irms), then DRT convergence etc.
5bb. [x] Option A study part 2 (2026-12-20): adc/OPTION_A_PART2.md
       + run_option_a_part2.c/log. Q/Vrms/Irms/S at Ib: Vrms/Irms/S
       <=0.0012%, Q systematic bias +0.17..+0.41% at 50Hz and
       ~1.8%/Hz off-frequency (fixed 32-sample delay; +4.05% at
       47.5Hz, -4.99% at 52.5Hz) -- firmware freq correction using
       period_samples queued, PPA-free. Temp: bandgap TC confirms
       P +-0.203% -10..60C (largest budget item). Sensor phase:
       0.2deg = +0.604% P at PF0.5, phase cal MANDATORY. DC-in-AC
       0.5Ipk rejected by HPF (P max 0.0004%). 0.004Ib 10s-mean
       sd 0.015%. Closed R-EN budget: worst-case sum 0.387%,
       RSS 0.235% vs proposed 0.5% (two assumed sensor rows open).
       R-SNDR still FAIL 4.9% (dual reporting). Recommendation
       documented for Vishnuu spec decision; no spec changed.
       PPA unchanged. DRT 5az died iter1 (iter0 10,355 viol),
       relaunched detached run_5bb_drt.log.
       Next: phase-cal + Q-freq-correction firmware, DRT
       convergence, post-route STA/DRC/LVS, EM/IR+DFM, SPI overlay.
5bc. [x] Phase cal + Q frequency correction firmware (2026-12-20):
       fw/CAL_RESULTS.md, meter_cal_test.c. One inverse (P,Q)
       rotation in dlms_on_window: factory phase_cal_urad
       (default 3100 urad intrinsic Q bias) + eps_freq from
       EMA-averaged period_samples. Q err 47.5-52.5Hz PF0.5:
       +4.05/-4.99% -> <=0.007%; sensor 0.2deg P err +0.604% ->
       -0.0005% cal'd; P off-freq residual <=0.020% (R-EN budget
       worst-case ~0.40% vs proposed 0.5%). R-SNDR still FAIL
       4.9% (dual reporting, no spec change). Firmware clang
       16,373 B, 11 B spare in 16 KB imem (gcc overflows ~770 B;
       SPI overlay now required before more firmware). tb_soc_fw
       PASS (+0.2315% rotation measured). PPA unchanged die
       3.3x3.3, logic ~1.03, SRAM 3.109, keepout 0.33, AFE
       4.77mW tt. DRT 5bb resume reached iter5 231 violations
       then died; relaunched detached run_5bc_drt.log iter0.
       Next: DRT convergence, post-route STA/DRC/LVS, EM/IR+DFM,
       SPI overlay, sec_store phase_cal persistence.
- [x] 5bd SPI overlay execution path (2026-12-20): soc_full
      fetches pc 0x4000-0x4FFF from dmem (bus/fetch port
      arbitration, registered select for sync SRAM, 52 cells /
      0.0014 mm2 GF180); overlay window 0x4C00-0x4FFF, stack
      top moved to 0x4C00 (992 B stack, linker ASSERT);
      fw/overlay.c loader (flash 0x0C4000, OVL1 header, CRC32,
      340-360 B) + pack_overlay.py. tb_overlay PASS (call into
      dmem, store/load/ret, result 43), overlay_test host PASS
      (10 checks), tb_soc_fw PASS, firmware 16,373 B unchanged
      (loader gc-sectioned out until SET payload step frees
      imem). R-EN ~0.40% / R-SNDR FAIL dual reporting unchanged.
      DRT 5bc resume died iter0 40% 1,933 violations; relaunched
      detached run_5bd_drt.log (netlist predates overlay mux).
      Next: DLMS SET as first overlay payload, block transfer,
      DRT convergence, post-route STA/DRC/LVS, EM/IR+DFM.
      fw/OVERLAY_RESULTS.md.
- [x] 5be DLMS SET as first overlay payload (2026-12-20):
      SET-normal (C1 01) via dlms_hdlc set_hook with plain-GET
      association gating; handler in DLMS overlay slot
      @0x0C4000 (984 B, with TRNG reseed + LCD readout kinds):
      clock class8 attr2 validated date-time -> RTC,
      capture_period class7 attr4 (whole minutes dividing a
      day); errors 3/4/9/12/250; overlay absent -> temporary-
      failure. Funding: pf_init moved to BOOT overlay slot
      @0x0C4800 (990 B, single source via profile_flash.c
      include + PF_INIT_IN_OVERLAY), loader compacted
      360->186 B. Firmware 16,373 -> 16,351 B clang (33 spare;
      gcc still overflows, decision open). overlay_dlms_test
      PASS 27 checks + all host regressions PASS; tb_soc_fw
      not rerun (iverilog broken on VM, RTL unchanged, sim
      boot never enters overlay). R-EN ~0.40% / R-SNDR FAIL
      dual reporting unchanged, PPA unchanged. DRT relaunched
      detached run_5be_drt.log iter0 50% 1,933 viol at report.
      Next: block transfer, event log, DRT convergence,
      post-route STA/DRC/LVS, EM/IR+DFM, phase-cal persistence
      + clang/gcc decisions. fw/SET_RESULTS.md.
- [x] 5bf DLMS block transfer GET (2026-12-20): GET-normal on
      profile buffer (plain = whole buffer chronological from
      flash log if ready else SRAM; selective range/entry)
      answers normal if it fits one APDU else datablock
      (C4 02) block 1 + GET-request-next (C0 02) streaming,
      raw-data = A-XDR array split at entry boundaries,
      4 all-column entries/block. Errors 16 no-long-get /
      19 block-number-invalid (transfer survives wrong
      number); new GET/SNRM/DISC/RLRQ abandons. With-list
      keeps one-frame truncation. Conformance advertises
      block-transfer-with-get. Exact count via first scan
      pass (pf_count torn-slot overstatement not used);
      streaming state ~56 B bss, no result buffering.
      Funding: pf_append -> FLUSH overlay @0x0C5000 (1024 B,
      zero margin), build_aare -> AARE overlay @0x0C5800
      (648 B, fw/dlms_aare.c via aare_hook; absent = AARQ
      dropped fail-closed); sec_init overlay measured
      1,620 B and rejected. Firmware 16,351 -> 16,182 B
      clang (202 spare; gcc overflows 736 B, decision open),
      bss 2,092 B. dlms_host_test block checks PASS (64
      entries/16 blocks in order, 19/16/abandon, flash plain
      100..104) + all host regressions PASS; tb_soc_fw not
      rerun (no simulator on VM, RTL unchanged). R-EN ~0.40%
      / R-SNDR FAIL dual reporting, PPA unchanged. DRT 5be
      died iter1 start (iter0 10,355 viol); relaunched
      detached run_5bf_drt.log iter0 10% at report.
      Next: event log, DRT convergence, post-route STA/DRC/
      LVS, EM/IR+DFM. fw/BLOCK_RESULTS.md.
