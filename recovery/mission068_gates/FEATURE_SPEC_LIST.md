# Final feature / spec list as built — Mission 068R slice 3

Date: 2026-12-25. Provisional product point (owner target, **not
verified**): single-phase direct-connected, 230 V / 50 Hz / 10(60) A to
evaluate, Class 1 intended (not a claim), active billing, reactive
informational, DLMS/COSEM, internal load-switch interface, GF180MCU,
die 3.3×3.3 mm, 16 KB imem + external SPI NOR overlay/XIP for rare paths.

Status key: **Implemented** = RTL/FW exists + simulation/host evidence
cited. **Partial** = exists with documented limits, stubs, or unproven
production behaviour. **Missing** = no design evidence. Implemented ≠
compliant: every standards limit is still `TBD-licensed-text`
(CP007 R1–R28). Evidence paths relative to `project/meter/`.

## A. Metrology / analog front end

| # | Feature | Status | Evidence path | Limit / note |
|---|---|---|---|---|
| A1 | 3-channel sensing V, I-phase, I-neutral (neutral anti-tamper compare) | Partial | `SOC_PLAN.md`; `rtl/metrology_v4.v`; `recovery/cp003/spec/CP003_PRODUCT_DEFINITION.md` §0 | Mux single-chain AFE adopted Mission 066 supersedes parallel 3-ch; drawn fit unproven |
| A2 | Sigma-delta ADC + CIC decimation + droop comp + dither | Partial | `rtl/cic_decimator.v`, `rtl/droop_comp.v`, `rtl/adc_dither.v`, `adc/ADC_SPEC.md`, `adc/CIC_RESULTS.md` | Internal SNDR ≥85 dB/500 Hz provisional, FAIL retained at low level / fnoicor=1; not a standard claim |
| A3 | OTA (FC-mid, chopped, trim) / PGA×8 / CGA / bandgap / Vcm / LDO screens | Partial | `adc/SMART_METER_ANALOG_GATE_REGISTER.md`; Missions 036–067 summaries under `recovery/mission0*/` | CGA FAIL, BG MC FAIL, flicker FAIL retained; no AFE closure |
| A4 | P/Q/Vrms/Irms/freq computation, HPF, Q warm-up gating | Implemented (sim) | `rtl/metrology_v4.v`, `rtl/meter_post_serial.v`, `tb/VERILATOR_RESULTS.md` | Accuracy vs licensed tables BLOCKED |
| A5 | Creep / no-load zeroing, starting-current detection | Partial | `rtl/meter_post_serial.v`; CP007 R11; CP003 D4 | Threshold/policy unconfirmed vs licensed text; creep-Q asymmetry noted CP005 |
| A6 | Gain + phase calibration (factory coefficients) | Partial | `fw/CAL_RESULTS.md` | Persistence/cal-store wiring incomplete per CP003 D6; re-verify on frozen build |
| A7 | Energy accumulation A+/A−, R+/R− informational, apparent | Partial | `fw/DLMS_RESULTS.md` (objects 1.0.1/2/3/4.8.0.255) | Reactive billing NOT claimed; Q gain-scaling/claim basis TBD |
| A8 | Tamper detection (neutral vs phase compare, counters) | Partial | `SOC_PLAN.md`; CP007 R15 | Event set vs licensed/tender list TBD; magnetic/other tamper = meter-level, missing |
| A9 | Sensor (shunt vs CT), divider, isolation architecture | Missing (decision) | CP003 D5 | Gates safety, EMC, accuracy budget |
| A10 | Meter PSU, supply-rail regulation, comms power budget | Missing | CP003 D6; CP007 R8 | Chip-level AFE power only; no meter-level consumption |

## B. SoC / digital platform

| # | Feature | Status | Evidence path | Limit / note |
|---|---|---|---|---|
| B1 | RV32IMC CPU + MMIO SoC, IRQ | Implemented (sim) | `rtl/cpu_rv32imc.v`, `rtl/soc_full.v`, `rtl/soc_top.v`, `tb/VERILATOR_RESULTS.md` | RTL freeze unsigned (Gate G7) |
| B2 | 16 KB imem + SPI overlay execution (rare DLMS paths) | Implemented (sim) | `fw/OVERLAY_RESULTS.md`, `rtl/boot_loader.v` | Overlay authentication FAIL — CRC32 only |
| B3 | SPI boot loader A/B slots, CRC32 verify, fallback | Partial | `fw/BOOT_RESULTS.md`, `rtl/boot_loader.v` | Integrity only, not authentication |
| B4 | RTC 32.768 kHz + clock object, calendar validation on SET | Implemented (sim) | `rtl/rtc.v`, `fw/SET_RESULTS.md` | RTC accuracy limit TBD-licensed; crystal/TCXO part unselected |
| B5 | LCD peripheral | Implemented (RTL) | `rtl/lcd.v` | Display parameter list vs licensed text TBD |
| B6 | Relay / load-switch interface RTL | Partial | `rtl/relay.v`; CP007 R12 | Utilisation category UC1/2/3 + switch component + functional rules TBD |
| B7 | UART (optical/comms), SPI, GPIO/tamper inputs | Implemented (RTL) | `rtl/uart.v`, `rtl/spi.v`, `rtl/chip_pads.v` | Comms physical layer/module undecided |
| B8 | Watchdog, reset sync | Partial | `SOC_PLAN.md`; `tb/tb_reset_sync.v` | POR/bias_valid gating missing (Gate G5) |
| B9 | Pads/ESD ring (chip level) | Partial | `rtl/chip_pads.v`; CP007 R4/R9 | Board clearance/creepage/insulation missing |
| B10 | DFT / scan / test interlock for production lock | Missing | — (register T36) | Must interlock with security lock state |
| B11 | Place-and-route, STA, DRC/LVS signoff | Partial | `pnr/`; MEMORY routing state | Routing not converged; freeze unsigned |

## C. DLMS/COSEM firmware

| # | Feature | Status | Evidence path | Limit / note |
|---|---|---|---|---|
| C1 | HDLC transport (IEC 62056-46 shape), SNRM/DISC, LLC | Implemented (host/sim) | `fw/DLMS_RESULTS.md`, `fw/dlms_hdlc.c` | Conformance vs licensed profile TBD |
| C2 | GET normal + with-list, selective access, data-access errors | Implemented | `fw/DLMS_RESULTS.md`, `fw/SELECTIVE_RESULTS.md` | Object/attribute completeness TBD-licensed |
| C3 | SET (clock etc.) via overlay payload | Partial | `fw/SET_RESULTS.md` | glo-SET and SET-with-list dropped — documented limits |
| C4 | Association AARQ/AARE, mechanisms 0/1 (LLS)/5 (HLS-GMAC) | Implemented | `fw/ASSOC_RESULTS.md` | Profile/roles vs licensed text TBD |
| C5 | Security suite 0 AES-GCM crypto + key wrap | Implemented | `fw/CRYPTO_RESULTS.md`, `fw/dlms_crypto.c` | Advanced security profile claim TBD-licensed |
| C6 | Hardware AES-128 accelerator, write-only key, zeroize | Implemented (sim) | `fw/AES_HW_RESULTS.md`, `rtl/aes128.v` | Side-channel/fault review not done |
| C7 | TRNG (RO entropy + health tests + DRBG reseed) | Partial | `fw/TRNG_RESULTS.md`, `rtl/trng.v`, `rtl/ro_entropy.v` | Not SP 800-90B validated; silicon characterisation owed |
| C8 | Security store: provisioning, invocation counters, fail-closed unprovisioned | Partial | `fw/SEC_STORE_RESULTS.md` | Keys plaintext in external NOR — FAIL for production |
| C9 | Load profile (class 7, capture period, SPI-flash storage, block transfer) | Implemented | `fw/PROFILE_RESULTS.md`, `fw/PROFILE_FLASH_RESULTS.md`, `fw/BLOCK_RESULTS.md` | Capture objects/period/depth vs licensed/tender TBD |
| C10 | Block transfer GET for profile buffer | Implemented | `fw/BLOCK_RESULTS.md` | glo path not separately host-tested at that milestone |
| C11 | Clock object + time sync via SET | Implemented | `fw/DLMS_RESULTS.md`, `fw/SET_RESULTS.md` | Broadcast/time-sync profile TBD |
| C12 | Event log / event & status tables | Partial | CP007 R18; `fw/BLOCK_RESULTS.md` (queued) | Full event set vs IS 15959 Pt2 TBD |
| C13 | ToU / tariff registers, multi-rate | Partial / stub | `SOC_PLAN.md` (stubs); CP003 D7 | Tariff calendar/activation vs licensed/tender TBD |
| C14 | Connect/disconnect (load control) DLMS objects + logic | Partial | `rtl/relay.v`; CP007 R12/R18 | Functional rules TBD-licensed |
| C15 | Push setup / data push | Missing | CP007 R18(c) | Required-to-support list in IS 15959 Pt2 scope; no evidence |
| C16 | In-home display (IHD) support | Missing | CP007 R18(b) | No evidence; tender may define interface |
| C17 | Firmware upgrade / image transfer (authenticated) | Missing (production grade) | CP007 R18(f); CP005 §3 Ed25519 BLOCKED | A/B slots exist; authenticity FAIL |
| C18 | Parameter list / nameplate objects completeness | Partial | `fw/DLMS_RESULTS.md` | Vs licensed parameter list TBD |
| C19 | Prepaid (in-meter credit/token) | Missing / undecided | CP007 R15/R20/R26; CP003 | Prepaid-in-meter vs HES/MDM decision open |
| C20 | Comms profile: WAN IPv6 / NAN RF-PLC / CPCM plug-in module | Missing (decision) | CP007 R14/R16 | Drives antenna, power, EMC, cost, certification |
| C21 | Optical/local port profile conformance | Partial | `fw/DLMS_RESULTS.md` (UART) | Vs licensed local-interface clauses TBD |
| C22 | Authorization roles + audit log (production) | Missing / does not fit | SUMMARY G4; host-build records | FW size/reserve FAIL as measured |

## D. Meter-level product features (outside SoC, required for production)

| # | Feature | Status | Evidence path | Limit / note |
|---|---|---|---|---|
| D1 | Enclosure, terminals, sealing, marking/nameplate | Missing | CP007 R4/R5/R7 | BIS licence scope fields define declarations |
| D2 | Insulation, impulse, earth-fault, safety design | Missing | CP007 R9/R23 | Sensor/isolation decision gates |
| D3 | EMC immunity/emission design + test | Missing | CP007 R10 | Board + RF module dependent |
| D4 | Climatic/mechanical (heat/fire, shock, IP) | Missing | CP007 R5 | Type-test items, TBD-licensed |
| D5 | Display content/sequence, output/test device | Partial | `rtl/lcd.v`; CP007 R6 | Parameter list TBD |
| D6 | Manufacturing test, calibration fixture, provisioning process | Partial | CP003 D6; `fw/CAL_RESULTS.md` | Fixture uncertainty, key-injection process undefined |
| D7 | BIS Scheme-I licence + QCO 2023 compliance route | Missing | CP007 R25 | Manufacturer/importer obligation, not chip alone |
| D8 | HES/MDM interoperability, AMI system integration | Missing | CP007 R26–R28 | Tender/AMISP dependent |

## Reading rule

Any feature above marked Implemented/Partial still requires the
traceability check in `TRACEABILITY_GAP_REGISTER.md` against licensed
text + tender before it may be claimed in a datasheet, tender response,
or BIS application.
