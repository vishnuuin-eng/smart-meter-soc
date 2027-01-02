# Mission172 variant E: incremental rip of M4/M5-over-analog nets only.
# Tile obstructions (analog metal + margin) + BG rect, GRT incremental,
# DRT. Other nets/placement/PDN/CTS/hold buffers preserved.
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
puts "DRT172G loaded obstructions=[llength [$block getObstructions]]"
set ::env(GRT_LAYER_ADJUSTMENTS) "0.0 0.0 0.0 0.0 0.0"
source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl
# obstructions
source /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission172_digital_reroute/tiles172.tcl
set added 0
foreach layer_name {Metal4 Metal5} {
  set layer [$tech findLayer $layer_name]
  foreach r [set tiles_$layer_name] {
    lassign $r x1 y1 x2 y2
    odb::dbObstruction_create $block $layer \
      [expr {int($x1*$units)}] [expr {int($y1*$units)}] \
      [expr {int($x2*$units)}] [expr {int($y2*$units)}]
    incr added
  }
  odb::dbObstruction_create $block $layer \
    [expr {int(1810*$units)}] [expr {int(380*$units)}] \
    [expr {int(2726.1*$units)}] [expr {int(1190*$units)}]
  incr added
}
puts "DRT172G added $added obstructions"
# rip crossing nets
set fh [open /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission172_digital_reroute/crossing_nets172.txt r]
set names [split [string trim [read $fh]] "\n"]; close $fh
array set rip {}
foreach n $names { set rip($n) 1 }
set stripped 0; set missing 0
foreach net [$block getNets] {
  if {[info exists rip([$net getName])]} {
    set w [$net getWire]
    if {$w ne "NULL"} { odb::dbWire_destroy $w; incr stripped }
    $net clearGuides
  }
}
puts "DRT172G ripped $stripped of [llength $names] crossing nets"
global_route -congestion_iterations 10 -verbose -allow_congestion
write_guide $outdir/after_grt.guide
# strip remaining signal wires, keep guides (original for untouched,
# new for ripped)
set stripped2 0
foreach net [$block getNets] {
  if {![$net isSpecial]} {
    set w [$net getWire]
    if {$w ne "NULL"} { odb::dbWire_destroy $w; incr stripped2 }
  }
}
puts "DRT172G stripped $stripped2 remaining signal wires, guides kept"
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "DRT172G route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "DRT172G wrote routed, antenna after:"
check_antennas -report_file $outdir/antenna_after.rpt
puts "DRT172G done"
