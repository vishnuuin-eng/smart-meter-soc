source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission157_sram_hold/drt157o/chip_pads_routed.odb
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M157_DIR)
file mkdir $outdir
set block [ord::get_db_block]
set db [ord::get_db]
set master [$db findMaster gf180mcu_as_sc_mcu7t3v3__dlybuff_2]
set net [$block findNet {u_core.u_soc.u_cpu.pc\[10\]}]
set load_inst [$block findInst _38241_]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 2372160 5135200

$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4576 as [$binst getName] before _38241_ loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[21\]}]
set load_inst [$block findInst hold4403]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 1899520 4664800

$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4577 as [$binst getName] before hold4403 loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[20\]}]
set load_inst [$block findInst hold4401]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 1869280 4664800

$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4578 as [$binst getName] before hold4401 loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[17\]}]
set load_inst [$block findInst hold4389]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 1811040 4672640
catch {$binst setOrient MX}
$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4580 as [$binst getName] before hold4389 loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[16\]}]
set load_inst [$block findInst hold4383]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 1806560 4664800

$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4581 as [$binst getName] before hold4383 loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[26\]}]
set load_inst [$block findInst hold4415]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 1977920 4664800

$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4582 as [$binst getName] before hold4415 loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[30\]}]
set load_inst [$block findInst hold4404]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 2629760 4672640
catch {$binst setOrient MX}
$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4583 as [$binst getName] before hold4404 loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[29\]}]
set load_inst [$block findInst hold4405]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 2616320 4672640
catch {$binst setOrient MX}
$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4584 as [$binst getName] before hold4405 loc [$binst getLocation]"
set net [$block findNet {u_core.u_soc.boot_wr_data\[27\]}]
set load_inst [$block findInst hold4398]
set load_iterm ""
foreach iterm [$net getITerms] { if {[$iterm getInst] == $load_inst && [[$iterm getMTerm] getName] eq "A"} { set load_iterm $iterm } }
set binst [$net insertBufferBeforeLoad $load_iterm $master]
$binst setLocation 2532320 4649120

$binst setPlacementStatus PLACED
puts "DRT157X inserted hold4585 as [$binst getName] before hold4398 loc [$binst getLocation]"
write_db $outdir/chip_pads_eco.odb
puts "DRT157X wrote eco, antenna before reroute:"
check_antennas
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "DRT157X route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "DRT157X wrote routed, antenna after:"
check_antennas -report_file $outdir/antenna_after.rpt
puts "DRT157X done"
