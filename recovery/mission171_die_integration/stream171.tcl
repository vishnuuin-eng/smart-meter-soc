# Mission171: stream digital157 DEF to GDS merging stdcell/SRAM/IO GDS
set PDK /home/hatch/workspace/pdk/gf180mcuD/libs.ref
set M171 /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission171_die_integration
read_lef $PDK/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDK/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_lef $PDK/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_db /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission157_sram_hold/drt157x/chip_pads_routed.odb
puts "STREAM171 loaded"
write_gds $M171/digital157_streamed.gds -merge [list \
  $PDK/gf180mcu_as_sc_mcu7t3v3/gds/gf180mcu_as_sc_mcu7t3v3.gds \
  $PDK/gf180mcu_ocd_io/gds/gf180mcu_ocd_io.gds \
  $PDK/gf180mcu_ocd_ip_sram/gds/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.gds]
puts "STREAM171 done"
