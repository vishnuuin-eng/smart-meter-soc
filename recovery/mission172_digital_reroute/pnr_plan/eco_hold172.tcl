# Mission172 hold-ECO fallback ONLY if RCX ss hold fails after reroute.
# Pattern: mission157 eco157c.tcl (lock all existing, ss repair_timing
# -hold, DPL legalizes new buffers only) + 157h strip/GRT/DRT.
# Env: M172_IN_ODB (routed, antenna-clean), M172_OUT, M172_HOLD_MARGIN
#      (default 0.15 ns as eco157c; use 0.05 for margin round as 157x),
#      plus M172_VARIANT etc. (obstructions already in ODB; re-added
#      duplicates are skipped by common172.tcl).
# WARNING: new buffers change placement count; antenna + STA redo after.
# Buffers must not land in analog hard rects (placement blockages) or
# east soft strip; verify with m172_counts + DEF diff vs input.
set M /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter
set PDK /home/hatch/workspace/pdk/gf180mcuD
read_liberty $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__ss_125C_3v00.lib
read_liberty $PDK/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__ss_125C_2v97.lib
read_liberty $PDK/libs.ref/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__ss_125C_3v00.lib
read_lef $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_lef $PDK/libs.ref/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_db $::env(M172_IN_ODB)
read_sdc $M/recovery/mission155_pdn_m2/candidate/chip_pads.sdc
set_propagated_clock [all_clocks]
define_process_corner -ext_model_index 0 CURRENT_CORNER
extract_parasitics -ext_model_file $PDK/libs.tech/librelane/rules.openrcx.gf180mcuD.max -lef_res
puts "ECO172 before setup WNS [sta::worst_slack -max] hold WNS [sta::worst_slack -min] hold TNS [sta::total_negative_slack -min]"
set_thread_count 4
set block [ord::get_db_block]
array set orig_status {}
foreach inst [$block getInsts] {
  set orig_status([$inst getName]) [$inst getPlacementStatus]
  $inst setPlacementStatus LOCKED
}
set margin [expr {[info exists ::env(M172_HOLD_MARGIN)] ? $::env(M172_HOLD_MARGIN) : 0.15}]
repair_timing -hold -hold_margin $margin -setup_margin 0.0 -max_buffer_percent 50 -verbose
puts "ECO172 after-repair (stale RCX) setup WNS [sta::worst_slack -max] hold WNS [sta::worst_slack -min] hold TNS [sta::total_negative_slack -min]"
detailed_placement -incremental
if {[catch {check_placement -verbose} err]} { puts "ECO172 check_placement failed: $err" }
foreach inst [$block getInsts] {
  if {[info exists orig_status([$inst getName])]} { $inst setPlacementStatus $orig_status([$inst getName]) }
}
file mkdir $::env(M172_OUT)
write_db $::env(M172_OUT)/chip_pads_eco.odb
write_def $::env(M172_OUT)/chip_pads_eco.def
puts "ECO172 wrote eco odb/def - now rerun route stage with M172_IN_ODB=$::env(M172_OUT)/chip_pads_eco.odb (strip+GRT+DRT), then antenna, then STA"
