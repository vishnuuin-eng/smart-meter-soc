# Claim register (M0.1) — classification per RECOVERY-001
Classes: REPRODUCED (this checkpoint) / VERIFIED-EVIDENCE (existing docs+logs) /
REPORTED-UNVERIFIED / FAILED / BLOCKED / NOT-STARTED

| # | Claim | Class | Evidence |
|---|---|---|---|
| C1 | Metrology reference exact PF1/0.8/0.5 | REPRODUCED | smoke_test 2026-12-20, 0.0000% |
| C2 | Firmware 16,182 B, 202 spare, overlay SET/block | REPRODUCED size; VERIFIED-EVIDENCE func | wc soc_fw.bin; fw/BLOCK_RESULTS, host regressions reported PASS |
| C3 | Overlay loader CRC/validation 10 checks | REPRODUCED | overlay_test PASS this checkpoint |
| C4 | ADC SNDR>=85dB/500Hz pass 4.9%, median 68.8dB | VERIFIED-EVIDENCE (behavioural+transistor MC) | 5av/5aw/5ax docs; M1 reproduction pending child |
| C5 | OTA offset sigma 1.23mV tt (par=m corrected) | VERIFIED-EVIDENCE | TRANSISTOR_MC N=400; PDK Pelgrom unvalidated vs silicon |
| C6 | 10uV offset collapses SNDR (existence not magnitude) | VERIFIED-EVIDENCE | 5ax deterministic sweep |
| C7 | Dither/AZ/trim/pair/feedforward fix SNDR | FAILED (rejected) | 5ax M=512 ~5% |
| C8 | Chopping recovers SNDR | REPORTED-UNVERIFIED transistor; behavioural ~55% spec | gate register UNKNOWN |
| C9 | R-EN worst ~0.40% vs proposed 0.5% | VERIFIED-EVIDENCE behavioural | 5ba/5bb/5bc; standard limits UNKNOWN |
| C10 | Energy P err sd 0.0003% with HPF | VERIFIED-EVIDENCE | 5av/5aw |
| C11 | AFE 3ch 4.77mW tt, blocks meet specs | VERIFIED-EVIDENCE schematic | 5ap/5aw ngspice tt/ss/ff |
| C12 | Cap array DRC-clean | VERIFIED-EVIDENCE | 5ax, adc/layout/cap_array.gds |
| C13 | Analog LVS/PEX/post-layout | BLOCKED | no ports/routing; magic broken now |
| C14 | SRAM PDN + core-to-pad tie | VERIFIED-EVIDENCE | 5ay/5az checker PASS; PSM abstract shapes not pass |
| C15 | DRT convergence zero violations | FAILED/UNKNOWN | 259@iter4 preserved log; 231@iter5 UNVERIFIED (no file), CP002 |
| C16 | Post-route STA ss/ff, DRC/LVS, EM/IR, DFM | NOT-STARTED (blocked by C15) | queue |
| C17 | DLMS GET/SET/block/security suite0/HLS-GMAC | VERIFIED-EVIDENCE host+RTL | fw/*_RESULTS; tb_soc_fw not rerun 5be/5bf (no iverilog) |
| C18 | Verilator regression 24 benches | VERIFIED-EVIDENCE historical | tb/VERILATOR_RESULTS; verilator now absent |
| C19 | IS16444/IS15959 compliance | NOT-STARTED / UNKNOWN limits | no invented limits; M6 skeleton |
| C20 | Key provisioning/OTP, secure boot | NOT-STARTED decision | TRNG/AES exist; provisioning open |
| C21 | Tapeout/manufacturing entitlement GF180 open PDK | NOT-STARTED | M7 gated, owner approval |
| C22 | Silicon yield / manufactured accuracy | NOT-STARTED | simulated only, never claim |
| C23 | Persistent EDA env | CONDITIONAL | workspace tools+PDK survive; apt layer broken, restore script proven |

## CP002 update 2026-12-20
| C24 | Residual chop table 53.1/45.3/40.6/23.4/6.2% | REPRODUCED once exact | cp002/adc |
| C25 | Standalone chopping complete fix | FAILED/rejected | CP001+CP002 |
| C26 | SNDR<75 = limit-cycle locking | FAILED as proof; broadband low class | cp002/adc diagnostics |
| C27 | 90% pass-rate requirement | REPORTED-UNVERIFIED, unapproved provisional | only m1_repro.py assert |
| C28 | Multibit 4b 96.9% spec M=32 | REPRODUCED behavioural screening only | DEM/R-EN not verified |
| C29 | Firmware 14,462B reserve 1,922B | REPRODUCED, regressions PASS | cp002/fw |
| C30 | EDA env full readiness | REPRODUCED 11/11 + smoke FULL | cp002/eda |
| C31 | True DRT checkpoint restore | FAILED/not supported OpenROAD e1af4a192d | bounded phases instead |
| C32 | Standard numeric limits IS/IEC | BLOCKED paywalled | cp002/spec, none invented |
| C33 | Primitive DRC/harness | REPRODUCED Stage A; layout LVS/PEX BLOCKED ports | cp002/eda |

## CP003 update 2026-12-20
| C28 | Multibit 4b 96.9% | RETIRED/FAILED as ADC output (feedback measurement; digital 67.202dB 1/32) | cp003/adc exact reproduction |
| C34 | 1-bit processed SNDR ~91dB med, 64/64 @201mV | REPRODUCED behavioural + RTL sample-exact CIC/droop | cp003/adc; spec amplitude freeze pending, 20mV FAIL |
| C35 | Raw-FFT SNDR failure = circuit locking | FAILED (estimator leakage of shaped OOB noise) | cp003/adc synthetic proof |
| C36 | Accumulator overflow / CIC neg-FS sign flip | REPRODUCED then FIXED, regressions pass | cp003/fw |
| C37 | Primitive+cap-array layout LVS/PEX | REPRODUCED PASS, ratio 1.99911 +PEX | cp003/analog |
| C38 | Firmware 14,736B reserve 1,648B | REPRODUCED, 8+2 suites + tb_soc_fw PASS | cp003/fw; stack D-21 open |

## CP004 update 2026-12-20
VERIFIED CP004: ADC MC256/freq @201mV 256/256 medians ~91.0dB min87.91 (behavioural, CP lower 98.57%); 20mV 70.93dB FAIL; FW-01/FW-02 failing-first fixed, fault injection 37 checks; stack margin 212B; fw 14,718B reserve 1,666B; current-RTL synth 36,848 cells logic1.029mm2 STA tt/ss/ff +60.81/+57.09/+60.91ns; cap CC geometry self-check.
SUPERSEDED: CP003 stack 784B (true 1,216B), CP003 env FULL PASS carryover (D-05 reopened), offset-locking/multibit96.9/chopping-only (marked CP003/CP004).
BLOCKED: Magic/KLayout DRC/LVS/PEX, flicker corner, OTA noise equivalence, standard limits, crypto auth (D-20), EM/IR.

## CP007 claims 2026-12-20
- Fold x4 candidate SNDR 87.54dB tt fnoicor0: ESTIMATED (behavioural SNDR from measured ngspice ND), not transistor FFT, not silicon.
- fnoicor1 FAIL 78.47dB: ESTIMATED same method, pessimistic corner retained, percentile unstated.
- Offset sigma improvement, settling, PVT gain/GBW, power: MEASURED ngspice (PDK models).
- Freeze hash integrity, KLayout package/simulate, Magic qualify: MEASURED.
- Standards applicability/clause map: VERIFIED-FROM-EVIDENCE (authoritative accessible sources); numeric limits BLOCKED licensed.

## CP008 pilot claims 2026-12-20
- AEIC methods pilot executed: 17 FC equations committed locally (research 0c0cdd7, not pushed), GF180 LUT PASS bounded, solver-router generated Candidate C, identical ngspice A/B/C + independent verifier. Smart-meter-side only, NOT AEIC qualification/G0.
- Candidate C (130/1.8, fold 110/7.9, msrc 20/2, mcasc 190/4): SNDR 88.00/87.52/88.39dB tt/ss/ff fnoicor0 ESTIMATED (behavioural from measured ND), PM 32.4deg, area 4994um2 total (-20% vs candB 6240), power 0.5134mW MEASURED ngspice. ff SC settling 596uV FAIL vs 500uV acceptance; fnoicor1 78.83dB FAIL and 20mV 67.95dB FAIL retained. Adoption OWNER_APPROVAL_REQUIRED, D-30 unchanged.


## Mission update 2026-12-21
Carried forward unchanged from recovery/CLAIM_REGISTER.md (CP001-CP008). No defect closed or claim upgraded by mission-record creation. D-30 (fnoicor=1 FAIL), D-02/D-25 (routing), D-32 (freeze unsigned), D-05 (KLayout), D-06 (standards numeric), D-27/D-31 open. Candidate C ff settling FAIL retained. See mission/flicker/ and mission/verification-backlog.md.
