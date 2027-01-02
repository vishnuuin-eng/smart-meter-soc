# Mission172 stages. Loaded via run172.tcl (env already set).
# probe   : load + counts + add obstructions in memory, NO route, NO odb write
#           (M172_WRITE_DEF=1 also exports DEF to verify BLOCKAGES export)
# grt     : add obstructions + strip signal wires + global_route only,
#           write chip_pads_grt.odb/def + after_grt.guide. DECISION GATE.
# route   : grt (unless M172_FROM_GRT=1 with M172_IN_ODB=..._grt.odb)
#           + detailed_route iter9 seed42 (Mission157h exact settings)
# continue: detailed_route again on a routed ODB (Mission156a pattern,
#           M172_SEED default 123) if route ended >0 violations
# antenna : repair_antennas -diode_only (156n/o + 157i/j exact) + DRT;
#           repeat via shell until antenna_after.rpt empty / 0 net 0 pin
# eco_hold: ONLY if RCX ss hold fails small: eco157c pattern (lock all,
#           ss repair_timing -hold, DPL incremental) then strip+GRT+DRT;
#           afterwards antenna + STA must be redone. See PLAN.md.
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) $::env(M172_IN_ODB)
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M172_OUT)
file mkdir $outdir
source /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission172_digital_reroute/pnr_plan/common172.tcl
m172_counts loaded
set stage $::env(M172_STAGE)

if {$stage eq "probe"} {
    m172_add_obstructions
    m172_counts after_obstructions
    if {[info exists ::env(M172_WRITE_DEF)] && $::env(M172_WRITE_DEF)} {
        write_def $outdir/probe.def
        puts "M172 probe wrote $outdir/probe.def (check BLOCKAGES LAYER Metal4/Metal5 rects)"
    }
    puts "M172 probe done - no routing, no ODB written"
    return
}

if {$stage eq "eco_hold"} {
    # Standalone-lib pattern from eco157c.tcl; io.tcl already loaded libs,
    # but repair_timing needs ss corner + RCX: handled in eco_hold172.tcl
    # invoked directly (not via this wrapper). Fail loudly here.
    error "M172 eco_hold: run eco_hold172.tcl directly, see PLAN.md SS6"
}

if {$stage eq "antenna"} {
    puts "M172 antenna before:"
    check_antennas
    repair_antennas gf180mcu_as_sc_mcu7t3v3__diode_2 -iterations 5 -ratio_margin 10 -diode_only
    puts "M172 antenna after repair pre-reroute:"
    check_antennas
    m172_counts after_diode_repair
    write_db $outdir/chip_pads_diode.odb
    detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 \
        -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
    write_db $outdir/chip_pads_routed.odb
    write_def $outdir/chip_pads_routed.def
    puts "M172 antenna after reroute:"
    check_antennas -report_file $outdir/antenna_after.rpt
    m172_counts final
    puts "M172 antenna stage done"
    return
}

if {$stage eq "continue"} {
    set seed [expr {[info exists ::env(M172_SEED)] ? $::env(M172_SEED) : 123}]
    detailed_route -droute_end_iter 12 -or_seed $seed -verbose 1 \
        -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
    write_db $outdir/chip_pads_routed.odb
    write_def $outdir/chip_pads_routed.def
    check_antennas -report_file $outdir/antenna_after.rpt
    m172_counts final
    puts "M172 continue done seed=$seed"
    return
}

# grt | route
set from_grt [expr {[info exists ::env(M172_FROM_GRT)] && $::env(M172_FROM_GRT)}]
if {!$from_grt} {
    m172_add_obstructions
    m172_counts after_obstructions
    m172_strip_signal_wires
    # grt.tcl: set_routing_layers Metal2-Metal5 (signal+clock),
    # layer adjustments from _env / M172_GRT_ADJ, congestion iters 10,
    # allow_congestion, writes $STEP_DIR/after_grt.guide
    source $::env(SCRIPTS_DIR)/openroad/common/grt.tcl
    write_db $outdir/chip_pads_grt.odb
    write_def $outdir/chip_pads_grt.def
    puts "M172 GRT done, wrote chip_pads_grt.odb/def - read congestion table above"
} else {
    puts "M172 route from GRT checkpoint $::env(M172_IN_ODB) (obstructions+guides in ODB)"
}
if {$stage eq "grt"} {
    puts "M172 grt stage done - DECISION GATE, no DRT started"
    return
}
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 \
    -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "M172 detailed_route done, writing odb first"
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "M172 antenna after route (expect >0, antenna stage next):"
check_antennas -report_file $outdir/antenna_after.rpt
m172_counts final
puts "M172 route stage done"
