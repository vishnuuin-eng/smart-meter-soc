set PDK /home/hatch/workspace/pdk/gf180mcuD/libs.ref
read_liberty $PDK/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib
read_liberty $PDK/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__tt_025C_3v30.lib
read_liberty $PDK/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__tt_025C_3v30.lib
read_lef $PDK/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDK/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_lef $PDK/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
read_db /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission147_drt_continue/chip_pads_routed.odb
read_sdc /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission145_option1/chip_pads.sdc
estimate_parasitics -placement
puts "STA147 tt setup WNS [sta::worst_slack -max] hold WNS [sta::worst_slack -min]"
report_checks -path_delay max -format summary
report_checks -path_delay min -format summary
