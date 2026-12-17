# India Smart Meter SoC — Architecture Draft v0.1

Date: 2026-12-17. Main goal (user decision). PPA = top priority.

## Market / standards (checked 2026-12-17)

- RDSS: ~250M smart meters target; ~20.3 crore sanctioned, ~7.24 crore
  installed as of Jun 2026, scheme sunset Mar 2028 — large remaining volume.
- IS 16444 (smart meters, Class 1 single-phase / 0.5S-0.2S polyphase),
  IS 15959 (DLMS/COSEM data exchange), IS 13779, IEC 62052/62053.
- BIS certification mandatory; type tests: accuracy, EMC, climatic,
  mechanical, IP, DLMS communication.
- Comms: RF mesh, G3-PLC, 4G/NB-IoT; 15-min load profile, prepaid,
  remote connect/disconnect, tamper detection, OTA firmware.

## SoC architecture

- Metrology AFE: 3-4 channel sigma-delta ADC (V, I-phase, I-neutral
  for anti-tamper), precision reference, PGA. Target Class 0.5 or
  better over 2000:1 dynamic range (competitors: TI MSP430F67xx,
  ADI ADE/71M class parts at 0.1% over 2000:1-5000:1).
- Metrology DSP: hardware multiply-accumulate energy engine
  (active/reactive/apparent, Vrms/Irms, PF, frequency), phase
  calibration, creep/start-current handling. Reuses our vector MAC work.
- CPU: RV32IMC for DLMS/COSEM stack, tariffs (ToD), load profile,
  events, prepaid logic.
- Memory: SRAM + external SPI flash/FRAM for interval data (35-90 days).
- Peripherals: RTC with battery backup + temperature compensation,
  LCD driver, UART (optical port + comms module), SPI/I2C, tamper
  inputs, relay driver for connect/disconnect, watchdog.
- Security: secure key storage, DLMS security suite (AES-GCM),
  firmware signature check.
- Power: ultra-low-power sleep (RTC domain ~uA), mains-powered normal
  operation; PPA targets in PPA_TARGETS.md.

## Plan

1. Phase 0: TT prototype hardening/submission (flow proof) — in progress.
2. Phase 1: metrology DSP model + RTL (energy engine), verified against
   synthetic waveforms; DLMS object model in firmware.
3. Phase 2: ADC AFE design on GF180MCU (analog, xschem/ngspice open flow),
   mixed-signal simulation.
4. Phase 3: own-die MPW, evaluation board, accuracy bench vs reference meter.
5. Phase 4: BIS type testing with a meter-manufacturer partner; pilots.

## Risks

- Analog AFE accuracy/drift is the hardest block; needs careful layout.
- Certification + tender cycle 1-2 years; sell via meter manufacturers.
- Price pressure: die must be small (PPA/area discipline critical).
