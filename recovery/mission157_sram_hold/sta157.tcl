# Mission156 RCX + post-route STA, one corner per invocation.
# env: M157_ODB, M157_CORNER (tt|ss|ff)
set PDK /home/hatch/workspace/pdk/gf180mcuD
set corner $::env(M157_CORNER)
if {$corner eq "tt"} {
  set sc tt_025C_3v30; set io tt_025C_3v30; set sram tt_025C_3v30; set rules nom
} elseif {$corner eq "ss"} {
  set sc ss_125C_3v00; set io ss_125C_2v97; set sram ss_125C_3v00; set rules max
} else {
  set sc ff_n40C_3v60; set io ff_n40C_3v63; set sram ff_n40C_3v60; set rules min
}
read_liberty $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__$sc.lib
read_liberty $PDK/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__$io.lib
read_liberty $PDK/libs.ref/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__$sram.lib
read_lef $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDK/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_lef $PDK/libs.ref/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_db $::env(M157_ODB)
read_sdc /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission155_pdn_m2/candidate/chip_pads.sdc
set_propagated_clock [all_clocks]
define_process_corner -ext_model_index 0 CURRENT_CORNER
extract_parasitics -ext_model_file $PDK/libs.tech/librelane/rules.openrcx.gf180mcuD.$rules -lef_res
puts "STA157 $corner RCX rules=$rules setup WNS [sta::worst_slack -max] TNS [sta::total_negative_slack -max] hold WNS [sta::worst_slack -min] TNS [sta::total_negative_slack -min]"
report_checks -path_delay min -slack_max 0 -group_path_count 10000 -format summary -no_line_splits
report_checks -path_delay min -format summary -no_line_splits
report_wns
report_tns
