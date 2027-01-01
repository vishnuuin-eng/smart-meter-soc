source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission157_sram_hold/drt157i/chip_pads_routed.odb
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M157_DIR)
file mkdir $outdir
puts "DRT157J loaded, antenna before:"
check_antennas
repair_antennas gf180mcu_as_sc_mcu7t3v3__diode_2 -iterations 5 -ratio_margin 10 -diode_only
puts "DRT157J antenna after repair pre-reroute:"
check_antennas
write_db $outdir/chip_pads_diode.odb
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "DRT157J route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "DRT157J wrote routed, antenna after:"
check_antennas -report_file $outdir/antenna_after.rpt
puts "DRT157J done"
