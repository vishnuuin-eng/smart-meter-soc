# Mission086 controlled M2-relief experiment. Env: VARIANT, MODE(grt|drt), OUTDIR
set variant $::env(VARIANT)
set mode $::env(MODE)
set outdir $::env(OUTDIR)
set_thread_count 4
read_db /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission069_floorplan_gates/trial/pnr/runs/RUN_2026-12-25_08-08-32/40-openroad-repairantennas/1-openroad-diodeinsertion/chip_pads.odb
# baseline adjustments: GRT_ADJUSTMENT 0.3, GRT_LAYER_ADJUSTMENTS [0 0.5 0.5 0 0] (Metal1..5)
set_global_routing_layer_adjustment * 0.3
set_global_routing_layer_adjustment Metal1 0
set_global_routing_layer_adjustment Metal2 0.5
set_global_routing_layer_adjustment Metal3 0.5
set_global_routing_layer_adjustment Metal4 0
set_global_routing_layer_adjustment Metal5 0
set_macro_extension 0
set bottom Metal2
if {$variant eq "A"} {
    set_global_routing_layer_adjustment Metal2 0.9
} elseif {$variant eq "A75"} {
    set_global_routing_layer_adjustment Metal2 0.75
} elseif {$variant eq "B"} {
    set_global_routing_layer_adjustment Metal2 0.9
    set_global_routing_layer_adjustment Metal3 0.9
} elseif {$variant eq "C"} {
    set_global_routing_layer_adjustment Metal1 0.5
    set bottom Metal1
} elseif {$variant ne "baseline"} {
    error "unknown variant $variant"
}
set_routing_layers -signal $bottom-Metal5 -clock Metal2-Metal5
puts "MISSION087 variant=$variant mode=$mode bottom=$bottom"
global_route -congestion_iterations 50 -verbose -allow_congestion
write_guide $outdir/after_grt.guide
if {$mode eq "drt"} {
    if {$variant eq "C"} {
        detailed_route -droute_end_iter 2 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -bottom_routing_layer Metal1 -top_routing_layer Metal5 -output_drc $outdir/chip_pads.drc
    } else {
        detailed_route -droute_end_iter 2 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
    }
}
puts "MISSION087 DONE variant=$variant mode=$mode"
