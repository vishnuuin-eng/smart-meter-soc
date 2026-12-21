# Defect register (RECOVERY-001)
| ID | Sev | Defect | Root cause / hypothesis | Evidence | Correction | Verify criterion | Blocking |
|---|---|---|---|---|---|---|---|
| D-01 | Critical | SNDR>=85dB/500Hz pass 4.9% | OTA offset idle-tone locking, existence not magnitude | 5av/5aw/5ax | Option A+ study; chopping candidate B/C bounded | MC spec rate + energy dual report | Blocks ADC freeze/full AFE layout |
| D-02 | Critical | DRT not converged | east congestion/PDN/density; runs die on VM restart | 259@iter4 preserved; 231 UNVERIFIED | M2 controlled experiments after env restore | 0 viol, DRC/LVS/STA | Blocks digital signoff |
| D-03 | Major | Firmware reserve 202B (1.2%) vs 10% target | feature growth in 16KB imem; gcc +736B overflow | 5bf | M3 audit, overlay moves, LTO | >=1,638B reserve, regressions pass | Blocks feature adds |
| D-04 | Major | Analog LVS/PEX unqualified | no ports/routing on cap array; magic broken (libGLU) | 5ax, env_check | M4 primitive qualification pos/neg tests | DRC/LVS/PEX on primitives+cap array | Blocks analog signoff |
| D-05 | Major | EDA apt layer wiped on VM restart | apt not persistent; workspace tools survive | env_check 2026-12-20 | install_tools.sh; env_check gate before campaigns | env_check PASS fresh init | Blocks PnR/RTL sim campaigns |
| D-06 | Major | Standard limits unconfirmed | IS16444/IEC class table not verified | 5ba/5bb | M6 traceability, obtain standard text | clause-level limits cited | Blocks spec disposition |
| D-07 | Major | Sensor phase/gain + bandgap TC dominate R-EN | 0.2deg=0.604%P@PF0.5 pre-cal; TC +-0.20% | 5bb/5bc cal firmware | factory cal + persistence (sec_store) | budget closed with real sensor data | Blocks accuracy claim |
| D-08 | Minor | MC seed provenance | ngspice seed parse-time, non-reproducible | TRANSISTOR_MC | record seeds/params per trial in future MC | rerun reproduces distribution | Nonblocking |
| D-09 | Major | Key provisioning/OTP undecided | no OTP/eFuse evaluation in PDK | queue | M6.2 security architecture | owner-approved provisioning | Blocks production |
| D-10 | Minor | tb_soc_fw not rerun 5be/5bf | iverilog broken on VM | SUCCESS_PLAN | restore iverilog, rerun | tb_soc_fw PASS current hex | Nonblocking (RTL unchanged) |
| D-11 | Major | PSM flags abstract-internal shapes | SRAM abstract shapes below cap | 5az | investigate with final netlist | PSM pass or waived w/ evidence | Blocks PDN signoff claim |
| D-12 | Minor | FLUSH overlay 1024B zero margin | pf_append exactly slot size | 5bf | M3 overlay audit | margin or documented freeze | Nonblocking |

## CP002 update 2026-12-20
D-03 CLOSED (14,462B, reserve 1,922B). D-05 CLOSED (env 11/11, fresh-init PASS; apt layer still non-persistent across VM restart—restore script gated). D-10 CLOSED (tb_soc_fw PASS).
| D-13 | Critical | energy_add int64 overflow ~1.28kWh (also Q) | whole units never subtracted | cp002/spec code inspection | fix accumulator, long-duration test | no overflow lifetime energy | Blocks metering correctness |
| D-14 | Major | creep threshold disabled (0), 0.013W registers | main.c registers 0 | cp002/spec | set threshold, no-load test | creep spec | Blocks no-load |
| D-15 | Major | gain=1.0 hardcoded, phase cal not persisted | sec_store no cal fields | cp002/spec | cal persistence design+impl | cal survives reset | Blocks accuracy |
| D-16 | Major | R-EN margin 0.046%, supply/phase sensitivities | budget 0.454 vs proposed 0.5 | cp002/spec | PSU ±11mV, sensor spec, licensed limits | budget vs confirmed limit | Blocks spec disposition |
| D-17 | Major | ADC estimator/measurement-point/spec-amp/pass-rate undefined | ADC_SPEC gaps | cp002/adc | owner freeze definitions | frozen spec rev | Blocks ADC gate |
| D-18 | Major | layout port promotion fails, LVS/PEX blocked | zero/floating extracted ports | cp002/eda | via-stack straps+label semantics | netgen LVS+PEX primitives | Blocks analog signoff |
| D-19 | Minor | BLK_LAST4 6B margin, FLUSH zero margin | overlay slot fit | cp002/fw | split before growing | margin documented | Nonblocking |
| D-20 | Major | CRC32-only privileged overlay prototype-grade | no authenticity | cp002/fw design plan | authenticated overlay impl | security verification | Blocks production |

## CP003 update 2026-12-20
D-13 CLOSED (remainder-only accumulator, 36M-window exact, sanitizer clean). D-15 CLOSED (gain/phase/creep/energy flash records, cal_valid defaults; factory tooling + holdup trigger follow-up D-24). D-18 CLOSED (port promotion solved, primitives+cap array LVS/PEX PASS). D-01 REFRAMED: raw-FFT estimator leakage, processed SNDR 91.0dB med 64/64 @201mV; residual = spec amplitude/dynamic-range freeze (85dB crossing ~102mV, 20mV 70.85dB FAIL). Multibit 96.9% RETIRED (feedback not digital measurement; dig 67.202dB 1/32 @0.5% DAC).
| D-21 | Major | worst-case stack+IRQ 784B vs 732B space | save chain depth, pre-existing class | cp003/fw evidence_stack | RAM/call-depth decision | stack margin proven | Blocks fw robustness claim |
| D-22 | Major | metrology_v4 26-bit step-wrap candidate | flagged cp003/fw qualify | cp003/fw | investigate+fix/test | wrap test pass | Blocks metrology claim |
| D-23 | Minor | HPF +15-code positive-DC deadband asymmetry | fixed-point HPF | cp003/fw | qualify vs creep/no-load | documented bound | Nonblocking |
| D-24 | Major | power-fail save trigger + NOR endurance | save ≤120s dirty only | cp003/fw | holdup trigger design | loss bound proven | Blocks persistence claim |
| D-25 | Major | routing netlist stale (pre overlay mux + CIC fix) | PnR 2026-12-19 | cp003/analog ODB | RTL freeze+resynth+campaign | current-netlist DRT | Blocks D-02 progress |

## CP004 update 2026-12-20
D-15 REOPENED (FW-01 false cal validity) then CLOSED record-v2/provision-only activation; crypto auth limit D-20 remains. D-21 stack CLOSED (true worst was 1,216B; now space 1,012B worst 800B margin 212B). D-22/D-23 addressed HPF 28-bit saturating+ceil leak (DC=0, FS sign correct; standalone GF180 STA pending). D-05 REOPENED apt EDA wiped (Magic libGLU/KLayout absent, env FULL FAIL core 9/9). D-01 residual: provisional qual 201mV PASS MC256, 20mV FAIL, amplitude/pass-rate freeze owner.
| D-26 | Major | OTA white-noise equivalence + flicker corner unresolved | 218uVrms/sample proxy ->85.58dB 21/32; flicker no corner evidence | cp004_adc | transistor SC-loop noise+flicker sim | margin quantified | Blocks ADC margin claim |
| D-27 | Major | sampling switches + level shifters NOT_STARTED | all sims ideal ron=20ohm | cp004_analog_pd matrix | design+PVT+layout | block qual | Blocks AFE integration |
| D-28 | Minor | creep-Q accumulation open | cp004_fw metrology | cp004_fw | qualify vs threshold (unconfirmed) | documented bound | Nonblocking |
| D-29 | Major | overlay provisioning rewrite 13 images base 0x4B80; Ed25519 3-6KB > reserve margin | CP004 fw/security | cp004_fw, cp004_analog_pd | provisioning + relocation/imem decision | authenticated overlay fit | Blocks production security |

## CP005 update 2026-12-20
D-22/D-23 CLOSED (tb_hpf PASS, chip_top synth/STA post-HPF-fix 37,030 cells 1.037mm2). D-05 NARROWED: workspace Magic 8.3.715 qualified via qualify_env.sh restart gate; KLayout DRC BLOCKED (0.28.16 deck crash, apt restore approval-gated). D-26 SPLIT: white-noise equivalence CLOSED PASS (77.9uV/sample in-band, category error in CP004 proxy); flicker FAIL -> D-30. D-28 characterized fw-policy, patch proposed not applied.
| D-30 | Critical | OTA flicker ND13.36uVrms -> predicted SNDR 80.15dB 0/32 @201mV | corner 62.8kHz tt PDK model | cp005_adc measured spectrum | owner disposition re-spec/mitigation/model-validation | SNDR>=85 incl flicker | Blocks ADC qual |
| D-31 | Major | supply-noise sensitivity unquantified | DAC divider on VDD ~1.0x input-referred, no spectrum | cp005_adc | supply spectrum + PSRR sim | in-band bound | Blocks ADC margin |
| D-32 | Major | RTL freeze unconfirmed, routing not launched | owner gate CP004 H.4 | cp005_digital candidate 7ed375ae | owner freeze (ROM/eFuse scope first) | A0-A4 campaign | Blocks D-02/D-25 |

## CP007 update 2026-12-20
D-30 flicker: fold W&Lx4 experimental candidate qualified transistor-level (cand ND4.979uV 87.54dB 32/32 tt fnoicor0; candB 4.761uV 87.80 32/32, power -0.3%); FAILS fnoicor1 (78.47/78.86dB 0/32) — corner policy/foundry-silicon correlation blocks freeze. Offset sigma 1.150->0.585mV. 20mV FAIL retained. D-32 freeze verified 33/33, form unsigned, dispositions prepared; A0 not launched. D-05 KLayout 0.30.9 review PASS, install BLOCKED approval. D-06 standards matrix 28 rows, numeric limits BLOCKED P1 licensed texts. D-02/D-25/D-27/D-28/D-29/D-31 unchanged open.

## CP008 pilot update 2026-12-20
D-30 unchanged (fnoicor1 FAIL all candidates incl AEIC Candidate C 78.83dB; corner policy owner). New: Candidate C ff SC settling dx err 596uV >500uV acceptance (tt/ss pass) — blocks C adoption as-is; equation-model gain optimistic (77.4 vs 69.6dB measured) and router SLSQP plateau on un-smoothed evaluator recorded in cp008-integration/CP008_PILOT_REPORT.md. Headline CPA BLOCKED (unknown costs), G0/Python3.13/OP-47 unchanged.


## Mission update 2026-12-21
Carried forward unchanged from recovery/DEFECT_REGISTER.md (CP001-CP008). No defect closed or claim upgraded by mission-record creation. D-30 (fnoicor=1 FAIL), D-02/D-25 (routing), D-32 (freeze unsigned), D-05 (KLayout), D-06 (standards numeric), D-27/D-31 open. Candidate C ff settling FAIL retained. See mission/flicker/ and mission/verification-backlog.md.
