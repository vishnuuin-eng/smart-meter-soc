# Mission172: M4/M5 routing obstructions over analog hard rects +
# north/east stub bands, strip signal wires, fresh GRT+DRT.
# Placement/PDN/CTS/hold buffers from Mission157 drt157x preserved.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission157_sram_hold/drt157x/chip_pads_routed.odb
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M172_DIR)
file mkdir $outdir
set block [ord::get_db_block]
set tech [ord::get_db_tech]
set units [$block getDefUnits]
puts "DRT172A loaded units=$units obstructions=[llength [$block getObstructions]]"
# die-um rects: analog hard placement rects + eFuse keepout
set rects {
 {380 380 654.5 721.1} {380 721.1 1810 943.6} {380 943.6 1417.1 1000}
 {654.5 380 716.3 721.1} {716.3 380 991.2 721.1} {991.2 380 1053 721.1}
 {1053 380 1327.9 721.1} {1327.9 380 1401.1 721.1} {1401.1 380 1810 721.1}
 {1810 380 2726.1 1190} {1780 2530 2244.46 2895.82}
}
# stub bands: north interface stubs, east AVSS stub
set bands {
 {380 1190 2726.1 1225.2} {2726.1 364.4 2828.5 500}
}
set added 0
foreach layer_name {Metal4 Metal5} {
  set layer [$tech findLayer $layer_name]
  foreach r [concat $rects $bands] {
    lassign $r x1 y1 x2 y2
    odb::dbObstruction_create $block $layer \
      [expr {int($x1*$units)}] [expr {int($y1*$units)}] \
      [expr {int($x2*$units)}] [expr {int($y2*$units)}]
    incr added
  }
}
# Metal3 over stub bands only (hard rects already M2/M3-blocked)
set layer [$tech findLayer Metal3]
foreach r $bands {
  lassign $r x1 y1 x2 y2
  odb::dbObstruction_create $block $layer \
    [expr {int($x1*$units)}] [expr {int($y1*$units)}] \
    [expr {int($x2*$units)}] [expr {int($y2*$units)}]
  incr added
}
puts "DRT172A added $added obstructions, total [llength [$block getObstructions]]"
set stripped 0
foreach net [$block getNets] {
  if {![$net isSpecial]} {
    set w [$net getWire]
    if {$w ne "NULL"} { odb::dbWire_destroy $w; incr stripped }
    $net clearGuides
  }
}
puts "DRT172A stripped $stripped signal wires, special nets retained"
source $::env(SCRIPTS_DIR)/openroad/common/grt.tcl
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "DRT172A route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "DRT172A wrote routed odb/def, antenna after:"
check_antennas -report_file $outdir/antenna_after.rpt
puts "DRT172A done"
