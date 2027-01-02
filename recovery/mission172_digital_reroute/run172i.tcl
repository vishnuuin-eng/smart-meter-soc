set ::env(_TCL_ENV_IN) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission155_pdn_m2/candidate/runs/RUN155B/17-openroad-detailedrouting/_env.tcl
source $::env(_TCL_ENV_IN)
set ::env(SCRIPTS_DIR) /home/hatch/workspace/tools/pnr-venv/lib/python3.12/site-packages/librelane/scripts
set ::env(M172_DIR) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission172_digital_reroute/drt172i
set ::env(STEP_DIR) $::env(M172_DIR)
set PDK /home/hatch/workspace/pdk/gf180mcuD/libs.ref
set ::env(_LIB_CORNER_0) "nom_tt_025C_3v30 $PDK/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib $PDK/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__tt_025C_3v30.lib $PDK/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__tt_025C_3v30.lib"
source /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission172_digital_reroute/drt172i.tcl
