# Mission147 standalone: load LEFs + Mission145 drt-run-0 checkpoint odb (504 viol)
set PDK /home/hatch/workspace/pdk/gf180mcuD/libs.ref
read_lef $PDK/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDK/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_lef $PDK/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_db /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission147_drt_continue/chip_pads_routed.odb
set_thread_count 4
set outdir /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission147_drt_continue
puts "M147 checkpoint loaded"
detailed_route -droute_end_iter 10 -or_seed 123 -verbose 1 \
  -drc_report_iter_step 1 -output_drc $outdir/run2/chip_pads.drc
puts "M147 detailed_route done"
check_antennas
write_db $outdir/run2/chip_pads_routed.odb
write_def $outdir/run2/chip_pads_routed.def
puts "M147 wrote routed odb/def"
