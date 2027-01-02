# Mission172 stage wrapper, pattern copied from mission157 run157x.tcl.
# Env: M172_STAGE probe|grt|route|continue|antenna|eco_hold
#      M172_IN_ODB (default Mission157 final drt157x routed ODB)
#      M172_OUT    (default .../mission172_digital_reroute/<variant>_<stage>)
#      M172_VARIANT / M172_LAYERS / M172_GUARD_UM / M172_OBS_API (common172.tcl)
#      M172_GRT_ADJ optional override of GRT_LAYER_ADJUSTMENTS
#                   (baseline from _env: "0.0 0.85 0.65 0.0 0.0")
set M /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter
set ::env(_TCL_ENV_IN) $M/recovery/mission155_pdn_m2/candidate/runs/RUN155B/17-openroad-detailedrouting/_env.tcl
source $::env(_TCL_ENV_IN)
set ::env(SCRIPTS_DIR) /home/hatch/workspace/tools/pnr-venv/lib/python3.12/site-packages/librelane/scripts
if {![info exists ::env(M172_IN_ODB)]} {
    set ::env(M172_IN_ODB) $M/recovery/mission157_sram_hold/drt157x/chip_pads_routed.odb
}
if {![info exists ::env(M172_VARIANT)]} { set ::env(M172_VARIANT) stepped }
if {![info exists ::env(M172_OUT)]} {
    set ::env(M172_OUT) $M/recovery/mission172_digital_reroute/$::env(M172_VARIANT)_$::env(M172_STAGE)
}
set ::env(STEP_DIR) $::env(M172_OUT)
file mkdir $::env(M172_OUT)
set PDK /home/hatch/workspace/pdk/gf180mcuD/libs.ref
set ::env(_LIB_CORNER_0) "nom_tt_025C_3v30 $PDK/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib $PDK/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__tt_025C_3v30.lib $PDK/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__tt_025C_3v30.lib"
if {[info exists ::env(M172_GRT_ADJ)]} {
    set ::env(GRT_LAYER_ADJUSTMENTS) $::env(M172_GRT_ADJ)
    puts "M172 GRT_LAYER_ADJUSTMENTS overridden to $::env(GRT_LAYER_ADJUSTMENTS)"
}
puts "M172 stage=$::env(M172_STAGE) variant=$::env(M172_VARIANT) in=$::env(M172_IN_ODB) out=$::env(M172_OUT)"
source $M/recovery/mission172_digital_reroute/pnr_plan/stage172.tcl
