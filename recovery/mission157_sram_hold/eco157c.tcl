set PDK /home/hatch/workspace/pdk/gf180mcuD
read_liberty $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__ss_125C_3v00.lib
read_liberty $PDK/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__ss_125C_2v97.lib
read_liberty $PDK/libs.ref/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__ss_125C_3v00.lib
read_lef $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_lef $PDK/libs.ref/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_db ../mission156_drt0_antenna_rcx/drt156o/chip_pads_routed.odb
read_sdc ../mission155_pdn_m2/candidate/chip_pads.sdc
set_propagated_clock [all_clocks]
define_process_corner -ext_model_index 0 CURRENT_CORNER
extract_parasitics -ext_model_file $PDK/libs.tech/librelane/rules.openrcx.gf180mcuD.max -lef_res
puts "ECO157C before setup WNS [sta::worst_slack -max] hold WNS [sta::worst_slack -min] hold TNS [sta::total_negative_slack -min]"
set_thread_count 4
foreach pat {*dlybuff_2 *dlybuff_4 *buff_2 *buff_4 *buff_8} {
  puts "ECO157C before cells $pat [llength [get_cells -hier -filter "ref_name =~ $pat"]]"
}
set block [ord::get_db_block]
array set orig_status {}
foreach inst [$block getInsts] {
  set orig_status([$inst getName]) [$inst getPlacementStatus]
  $inst setPlacementStatus LOCKED
}
puts "ECO157C locked [llength [$block getInsts]] existing insts"
repair_timing -hold -hold_margin 0.15 -setup_margin 0.0 -max_buffer_percent 50 -verbose
puts "ECO157C after-repair (pre-reroute, stale RCX) setup WNS [sta::worst_slack -max] hold WNS [sta::worst_slack -min] hold TNS [sta::total_negative_slack -min]"
foreach pat {*dlybuff_2 *dlybuff_4 *buff_2 *buff_4 *buff_8} {
  puts "ECO157C cells $pat [llength [get_cells -hier -filter "ref_name =~ $pat"]]"
}
detailed_placement -incremental
if {[catch {check_placement -verbose} err]} { puts "ECO157C check_placement failed: $err" }
foreach inst [$block getInsts] {
  if {[info exists orig_status([$inst getName])]} { $inst setPlacementStatus $orig_status([$inst getName]) }
}
write_db eco157c/chip_pads_eco.odb
write_def eco157c/chip_pads_eco.def
puts "ECO157C wrote eco odb/def, antenna before reroute:"
check_antennas
detailed_route -droute_end_iter 12 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc eco157c/chip_pads.drc
puts "ECO157C detailed_route done, antenna after:"
check_antennas -report_file eco157c/antenna_after.rpt
write_db eco157c/chip_pads_routed.odb
write_def eco157c/chip_pads_routed.def
puts "ECO157C wrote routed odb/def"
