source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission155_pdn_m2/candidate/runs/RUN155B/15-openroad-repairantennas/1-openroad-diodeinsertion/chip_pads.odb
set ::env(_PNR_EXCLUDED_CELLS) ""
read_current_odb
set_thread_count 4
set outdir $::env(M155_DIR)
file mkdir $outdir
puts "M155 checkpoint loaded: $::env(CURRENT_ODB)"
detailed_route -droute_end_iter 9 -or_seed 42 -verbose 1 -drc_report_iter_step 1 -output_drc $outdir/chip_pads.drc
puts "M155 detailed_route done"
check_antennas
write_db $outdir/chip_pads_routed.odb
write_def $outdir/chip_pads_routed.def
puts "M155 wrote routed odb/def"
