source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission157_sram_hold/drt157j/chip_pads_routed.odb
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M157_DIR)
file mkdir $outdir
set block [ord::get_db_block]
set db [ord::get_db]
set net [$block findNet _17072_]
set load_inst [$block findInst _34468_]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst} { set load_iterm $iterm } }
set master [$db findMaster gf180mcu_as_sc_mcu7t3v3__dlybuff_2]
puts "DRT157O load_iterm $load_iterm master $master"
set binst [$net insertBufferBeforeLoad $load_iterm $master]
puts "DRT157O inserted binst $binst name [$binst getName]"
puts "DRT157O binst $binst loc [$binst getLocation] orient [$binst getOrient] status [$binst getPlacementStatus]"
$binst setLocation 2628640 5064640
if {[catch {$binst setOrient MY} e]} { puts "DRT157O orient MY failed $e, keep R0" }
$binst setPlacementStatus PLACED
puts "DRT157O placed at [$binst getLocation]"
write_db $outdir/chip_pads_eco.odb
puts "DRT157O wrote eco, antenna before reroute:"
check_antennas
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "DRT157O route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "DRT157O wrote routed, antenna after:"
check_antennas -report_file $outdir/antenna_after.rpt
puts "DRT157O done"
