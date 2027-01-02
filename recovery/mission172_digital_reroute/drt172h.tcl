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
puts "DRT172H loaded units=$units obstructions=[llength [$block getObstructions]]"
# Variant C: tile obstructions from actual analog M4/M5 metal
# expanded 0.4/0.6um (gen_tiles172.py), plus full BG rect M4/M5
# (quiet reference region, owner shield rule).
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
  # BG full rect
  odb::dbObstruction_create $block $layer \
    [expr {int(1810*$units)}] [expr {int(380*$units)}] \
    [expr {int(2726.1*$units)}] [expr {int(1190*$units)}]
  incr added
}
puts "DRT172H added $added obstructions, total [llength [$block getObstructions]]"
# Variant H placement relief: move movable cells out of analog
# envelope north by 500um, legalize. Tap/diode/filler stay.
set moved 0
foreach inst [$block getInsts] {
  set master [$inst getMaster]
  set mname [$master getName]
  if {[string match "*tap*" $mname] || [string match "*diode*" $mname] ||
      [string match "*fill*" $mname] || [string match "*sram*" $mname] ||
      [string match "*io__*" $mname]} {
    catch {$inst setPlacementStatus "FIRM"}
    continue
  }
  set bbox [$inst getBBox]
  set cx [expr {([$bbox xMin]+[$bbox xMax])/2.0/$units}]
  set cy [expr {([$bbox yMin]+[$bbox yMax])/2.0/$units}]
  if {$cx>=380 && $cx<=2726.1 && $cy>=380 && $cy<=1190} {
    set ny [expr {[$bbox yMin] + int(500*$units)}]
    if {$ny > int(2850*$units)} { set ny [expr {int(2850*$units)}] }
    $inst setPlacementStatus "PLACED"
    $inst setLocation [$bbox xMin] $ny
    incr moved
  } else {
    catch {$inst setPlacementStatus "PLACED"}
  }
}
puts "DRT172H moved $moved movable cells north 500um"
detailed_placement
catch {check_placement -verbose}
puts "DRT172H legalized"
set stripped 0
foreach net [$block getNets] {
  if {![$net isSpecial]} {
    set w [$net getWire]
    if {$w ne "NULL"} { odb::dbWire_destroy $w; incr stripped }
    $net clearGuides
  }
}
puts "DRT172H stripped $stripped signal wires, special nets retained"
# M4/M5 now obstructed over analog: undo most M2/M3 derating
set ::env(GRT_LAYER_ADJUSTMENTS) "0.0 0.0 0.0 0.0 0.0"
source $::env(SCRIPTS_DIR)/openroad/common/grt.tcl
if {[info exists ::env(M172_GRT_ONLY)]} { puts "DRT172H GRT only, done"; return }
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "DRT172H route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "DRT172H wrote routed odb/def, antenna after:"
check_antennas -report_file $outdir/antenna_after.rpt
puts "DRT172H done"
