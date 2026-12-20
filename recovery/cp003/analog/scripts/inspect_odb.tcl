# CP003-07 bounded read-only ODB inspection (no routing launched).
# Historical netlist RUN_2026-12-19_20-23-14 step40 (pre-overlay-mux).
set pdk $::env(PDK_ROOT)/gf180mcuD
read_lef $pdk/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $pdk/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $pdk/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_lef $pdk/libs.ref/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_db $::env(METER_ROOT)/pnr/runs/RUN_2026-12-19_20-23-14/40-openroad-repairantennas/1-openroad-diodeinsertion/chip_pads.odb
set block [ord::get_db_block]
set dbu [$block getDbUnitsPerMicron]
puts "ODB_INSPECT dbu_per_um=$dbu"
puts "ODB_INSPECT die=[$block getDieArea]"
puts "ODB_INSPECT core=[$block getCoreArea]"
puts "ODB_INSPECT insts=[llength [$block getInsts]] nets=[llength [$block getNets]] bterms=[llength [$block getBTerms]]"
set south 0; set keepout_edge 0; set macros 0
foreach inst [$block getInsts] {
    set bb [$inst getBBox]
    set y [expr {[$bb yMin] / double($dbu)}]
    if {$y < 600} { incr south }
    if {$y >= 575 && $y <= 590} { incr keepout_edge }
    if {[string match "*sram*" [[$inst getMaster] getName]]} { incr macros }
}
puts "ODB_INSPECT insts_yMin<600um=$south insts_yMin_575-590um=$keepout_edge sram_macros=$macros"
puts "ODB_INSPECT obstructions=[llength [$block getObstructions]]"
foreach netname {VDD VSS} {
    set net [$block findNet $netname]
    if {$net ne "NULL"} {
        puts "ODB_INSPECT net $netname iterms=[llength [$net getITerms]] bterms=[llength [$net getBTerms]]"
    }
}
report_design_area
puts "ODB_INSPECT_DONE"
exit
