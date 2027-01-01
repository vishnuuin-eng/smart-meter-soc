source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission157_sram_hold/eco157c/chip_pads_eco.odb
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M157_DIR)
file mkdir $outdir
puts "DRT157H loaded, antenna before:"
check_antennas
set block [ord::get_db_block]
set stripped 0
foreach net [$block getNets] {
  if {![$net isSpecial]} {
    set w [$net getWire]
    if {$w ne "NULL"} { odb::dbWire_destroy $w; incr stripped }
    $net clearGuides
  }
}
puts "DRT157H stripped $stripped signal wires, special nets retained"
source $::env(SCRIPTS_DIR)/openroad/common/grt.tcl
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "DRT157H route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "DRT157H wrote routed odb/def, antenna after:"
check_antennas -report_file $outdir/antenna_after.rpt
puts "DRT157H done"
