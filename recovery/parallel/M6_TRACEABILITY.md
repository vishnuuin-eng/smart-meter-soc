# M6.1 Traceability skeleton — IS 16444 / IS 15959 / IEC 62053 / DLMS-COSEM

Skeleton only (2026-12-20). **No regulatory limits are stated here.**
Every limit/threshold cell is `TBD-verify-from-standard`: fill from the
licensed standard text (edition + clause) before any compliance claim.
Status = evidence state in this repo today, not compliance.

Verification methods: A=analysis, S=simulation, T=test (host/RTL),
I=inspection, D=demonstration, X=external lab/type test.
Evidence paths are relative to `project/meter/`.

| ID | Requirement area (source) | Subsystem | Limit | Method | Evidence today | Gap / next |
|---|---|---|---|---|---|---|
| TR-01 | Active energy accuracy, load range (IS 16444 / IEC 62053-21 class TBD) | AFE+metrology+FW cal | TBD-verify-from-standard | A,S,T,X | adc/OPTION_A_ENERGY_STUDY.md, OPTION_A_PART2.md (behavioural ≤0.013% ADC contribution; budget ~0.40% vs proposed 0.5% internal target — not a standard limit) | Sensor selection + phase cal; transistor-level + post-layout; type test |
| TR-02 | Reactive/apparent energy, Q/Vrms/Irms/S (IS 16444) | metrology+FW | TBD-verify-from-standard | A,S,T | adc/OPTION_A_PART2.md (Q freq-corrected ≤0.007% behavioural) | Same as TR-01; harmonics conditions TBD |
| TR-03 | Starting current / creep / no-load (IEC 62053-21) | metrology+FW | TBD-verify-from-standard | S,T,X | OPTION_A studies (creep ~700× below starting, behavioural) | Confirm definitions/limits from standard; silicon test |
| TR-04 | Influence quantities: voltage/frequency variation, harmonics, temperature (IEC 62053-21) | AFE+bandgap+FW | TBD-verify-from-standard | A,S,X | adc/OPTION_A_PART2.md (temp ±0.203% P behavioural; bandgap ±29 ppm/K) | Full influence matrix; chamber tests |
| TR-05 | ADC SNDR internal spec ≥85 dB/500 Hz (internal, not regulatory) | AFE | 85 dB internal — FAIL as-built (4.9% trials, adc/TRANSISTOR_MC_RESULTS.md) | S | Dual reporting R-EN/R-SNDR in fw/*_RESULTS.md | Option A study vs Option C chopping decision; do not relax silently |
| TR-06 | Anti-tamper: neutral current, magnetic/cover/other tamper events (IS 16444) | metrology+FW+event log | TBD-verify-from-standard | T,X | Neutral-current in metrology (SOC_PLAN.md); event log NOT built (queued) | Event log overlay; tamper input hardware definition |
| TR-07 | Load profile / billing profile capture & storage (IS 15959 / DLMS) | FW+SPI flash | TBD-verify-from-standard | T | fw/PROFILE_RESULTS.md, PROFILE_FLASH_RESULTS.md (~453 days est.), BLOCK_RESULTS.md | Retention/power-fail at scale; conformance test |
| TR-08 | DLMS/COSEM object model, OBIS, GET/SET/block/selective access (IS 15959, IEC 62056) | FW | TBD-verify-from-standard | T | fw/DLMS_RESULTS.md, SELECTIVE/SET/BLOCK_RESULTS.md (host tests) | glo-SET, SET-with-list missing; CTT/conformance TBD |
| TR-09 | Association, authentication, DLMS security suite 0, AES-GCM (IS 15959) | FW+AES HW+TRNG+sec_store | TBD-verify-from-standard | T,I | fw/ASSOC/CRYPTO/AES_HW/SEC_STORE/TRNG_RESULTS.md | Key provisioning/rotation process; suite applicability TBD |
| TR-10 | Clock/RTC accuracy, calendar, capture alignment (IS 16444/15959) | RTC+FW | TBD-verify-from-standard | T,X | fw/SET_RESULTS.md (clock SET validation), RTC in PnR netlist | RTC drift vs limit TBD; backup supply definition |
| TR-11 | Display / LCD readout (IS 16444) | LCD driver+FW overlay | TBD-verify-from-standard | T,D | LCD pads in pnr/config.yaml; draw code in DLMS overlay slot | Display content/sequence spec TBD |
| TR-12 | Relay / load control, disconnect (IS 16444 if applicable) | relay driver+FW | TBD-verify-from-standard | T,X | relay pads + zero-cross/feedback in design | Applicability + safety requirements TBD |
| TR-13 | Communication interfaces: optical/UART, wired/wireless (IS 15959) | UART/SPI+external | TBD-verify-from-standard | T,X | UART DLMS over HDLC host-tested; SPI flash | Physical layer (optical port, modem) not in SoC scope yet |
| TR-14 | Power consumption / burden, supply variation, power-fail behaviour (IEC 62053-21) | SoC+AFE+FW | TBD-verify-from-standard | A,S,X | AFE 4.77 mW tt measured sim; digital power default-activity placeholder only (pnr/PNR_RESULTS.md) | Activity-based power; meter-level burden incl. PSU/sensors |
| TR-15 | Insulation, impulse, EMC, ESD (IEC 62053-21 / IS 16444) | Pads/package/PCB | TBD-verify-from-standard | X,I | Pad ring + ESD cells in PnR; no test evidence | Package/PCB/test-lab plan entirely open |
| TR-16 | Mechanical/environmental, IP, temperature range (IS 16444) | Product | TBD-verify-from-standard | X | None (SoC only) | Product definition needed |
| TR-17 | Firmware integrity: boot, overlay, update (IS 15959 security) | boot loader+overlay | TBD-verify-from-standard | T,I | fw/BOOT_RESULTS.md, OVERLAY_RESULTS.md (CRC32 only — no signature) | Signature/secure-boot decision (production gate) |
| TR-18 | Calibration: gain/phase persistence (internal + type approval) | FW+sec_store | TBD-verify-from-standard | T | fw/CAL_RESULTS.md; phase-cal persistence deferred (SET_RESULTS.md) | Manufacturer object / sec_store extension decision |
| TR-19 | Manufacturing test, yield, BIS type testing process | DFT/ATE | TBD-verify-from-standard | I,X | None documented | Test strategy (scan/BIST/analog test) not defined |
| TR-20 | Physical design signoff: DRT/STA/DRC/LVS/PEX/EM/IR/DFM (internal gate) | PnR+analog layout | 0 violations internal | S,T,I | recovery/parallel/M2_ROUTING_BASELINE.md (259 iter4 verified), M4_LVS_PEX_QUALIFICATION.md (LVS blocked) | Convergence + post-route STA ss/ff + LVS/PEX + EM/IR |

## Rules for filling this in

1. Each row gets: standard edition, clause number, exact limit quoted
   from licensed text, test conditions, and pass/fail criterion —
   added by whoever holds the standard; never from memory or web
   summaries.
2. Internal targets (0.5% energy budget, 85 dB SNDR, 10% firmware
   reserve) stay labelled internal; they are not standard limits.
3. Evidence links must point to preserved logs/reports, not chat
   claims (see M2: the unverified 231). A row is "verified" only with
   method + evidence + limit all present.
4. Biggest structural gaps today: event log (TR-06), conformance
   testing (TR-08), physical layer (TR-13), insulation/EMC (TR-15),
   manufacturing test (TR-19), and all type-test rows pending silicon.
