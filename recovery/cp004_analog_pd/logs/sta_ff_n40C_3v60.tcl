read_lef /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_liberty /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__ff_n40C_3v60.lib
read_liberty /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__ff_n40C_3v60.lib
read_verilog /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/cp004_analog_pd/logs/chip_top_cp004_sta.v
link_design chip_top
read_sdc /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/pnr/chip_top.sdc
puts "STA_CORNER ff_n40C_3v60"
report_checks -path_delay max -format summary
report_checks -path_delay min -format summary
report_wns
report_tns
exit
