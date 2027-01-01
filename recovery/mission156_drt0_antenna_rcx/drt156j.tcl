source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission156_drt0_antenna_rcx/drt156a/chip_pads_routed.odb
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M156_DIR)
file mkdir $outdir
puts "M156J antenna before:"
check_antennas
create_obstruction -layer Metal2 -region {2390.9 1602.0 2391.7 1602.9}
detailed_route -droute_end_iter 12 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "M156J detailed_route done"
check_antennas -report_file $outdir/antenna_after.rpt
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "M156J wrote routed odb/def"
