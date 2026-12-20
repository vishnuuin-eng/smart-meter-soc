# Defect register (RECOVERY-001)
| ID | Sev | Defect | Root cause / hypothesis | Evidence | Correction | Verify criterion | Blocking |
|---|---|---|---|---|---|---|---|
| D-01 | Critical | SNDR>=85dB/500Hz pass 4.9% | OTA offset idle-tone locking, existence not magnitude | 5av/5aw/5ax | Option A+ study; chopping candidate B/C bounded | MC spec rate + energy dual report | Blocks ADC freeze/full AFE layout |
| D-02 | Critical | DRT not converged | east congestion/PDN/density; runs die on VM restart | 231@iter5 best; 1,933@iter0 latest | M2 controlled experiments after env restore | 0 viol, DRC/LVS/STA | Blocks digital signoff |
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
