set ::env(STEP_ID) OpenROAD.GeneratePDN
set ::env(TECH_LEF) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
set ::env(MACRO_LEFS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
set ::env(STD_CELL_LIBRARY) gf180mcu_as_sc_mcu7t3v3
set ::env(VDD_PIN) VDD
set ::env(GND_PIN) VSS
set ::env(TECH_LEFS) "\"nom_*\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef \"min_*\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__min.tlef \"max_*\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__max.tlef"
set ::env(PRIMARY_GDSII_STREAMOUT_TOOL) magic
set ::env(DEFAULT_CORNER) nom_tt_025C_3v30
set ::env(STA_CORNERS) "nom_tt_025C_3v30 min_tt_025C_3v30 max_tt_025C_3v30 nom_ff_n40C_3v60 min_ff_n40C_3v60 max_ff_n40C_3v60 nom_ss_125C_3v00 min_ss_125C_3v00 max_ss_125C_3v00"
set ::env(RT_MIN_LAYER) Metal2
set ::env(RT_MAX_LAYER) Metal5
set ::env(SCL_GROUND_PINS) "VSS VPW"
set ::env(SCL_POWER_PINS) "VDD VNW"
set ::env(TRISTATE_CELLS) "\"gf180mcu_as_sc_mcu7t3v3__invz*\""
set ::env(FILL_CELLS) "\"gf180mcu_as_sc_mcu7t3v3__fill_*\""
set ::env(DECAP_CELLS) "\"gf180mcu_as_sc_mcu7t3v3__fillcap_*\""
set ::env(LIB) "\"*_tt_025C_3v30\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib \"*_ff_n40C_3v60\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__ff_n40C_3v60.lib \"*_ss_125C_3v00\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib/gf180mcu_as_sc_mcu7t3v3__ss_125C_3v00.lib"
set ::env(CELL_LEFS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
set ::env(CELL_GDS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/gds/gf180mcu_as_sc_mcu7t3v3.gds
set ::env(CELL_VERILOG_MODELS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/verilog/gf180mcu_as_sc_mcu7t3v3.v
set ::env(CELL_SPICE_MODELS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/spice/gf180mcu_as_sc_mcu7t3v3.spice
set ::env(CELL_CDLS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/cdl/gf180mcu_as_sc_mcu7t3v3.cdl
set ::env(SYNTH_EXCLUDED_CELL_FILE) /home/hatch/workspace/pdk/gf180mcuD/libs.tech/librelane/gf180mcu_as_sc_mcu7t3v3/synth_exclude.cells
set ::env(PNR_EXCLUDED_CELL_FILE) /home/hatch/workspace/pdk/gf180mcuD/libs.tech/librelane/gf180mcu_as_sc_mcu7t3v3/pnr_exclude.cells
set ::env(OUTPUT_CAP_LOAD) 72.91
set ::env(MAX_FANOUT_CONSTRAINT) 20
set ::env(MAX_TRANSITION_CONSTRAINT) 1.5
set ::env(MAX_CAPACITANCE_CONSTRAINT) 0.2
set ::env(CLOCK_UNCERTAINTY_CONSTRAINT) 0.25
set ::env(CLOCK_TRANSITION_CONSTRAINT) 0.15
set ::env(TIME_DERATING_CONSTRAINT) 5.0
set ::env(IO_DELAY_CONSTRAINT) 20.0
set ::env(SYNTH_DRIVING_CELL) gf180mcu_as_sc_mcu7t3v3__inv_2/Y
set ::env(SYNTH_CLK_DRIVING_CELL) gf180mcu_as_sc_mcu7t3v3__inv_4/Y
set ::env(SYNTH_TIEHI_CELL) gf180mcu_as_sc_mcu7t3v3__tieh_4/ONE
set ::env(SYNTH_TIELO_CELL) gf180mcu_as_sc_mcu7t3v3__tiel_4/ZERO
set ::env(SYNTH_BUFFER_CELL) gf180mcu_as_sc_mcu7t3v3__buff_2/A/Y
set ::env(PLACE_SITE) unithd
set ::env(CELL_PAD_EXCLUDE) "gf180mcu_as_sc_mcu7t3v3__tap_2 \"gf180mcu_as_sc_mcu7t3v3__fill_*\""
set ::env(DIODE_CELL) gf180mcu_as_sc_mcu7t3v3__diode_2/DIODE
set ::env(WELLTAP_CELL) gf180mcu_as_sc_mcu7t3v3__tap_2
set ::env(ENDCAP_CELL) gf180mcu_as_sc_mcu7t3v3__tap_2
set ::env(DESIGN_NAME) chip_pads
set ::env(CLOCK_PERIOD) 100.0
set ::env(CLOCK_PORT) pad_clk
set ::env(DIE_AREA) "0.0 0.0 3300.0 3300.0"
set ::env(MACROS) "gf180mcu_ocd_ip_sram__sram1024x8m8wm1 \"gds /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/gds/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.gds lef /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef instances \\\"\\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[0].u_b0\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"380.0 1230.0\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[0].u_b1\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"380.0 1785.81\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[1].u_b0\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"693.30 1230.0\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[1].u_b1\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"693.30 1785.81\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[2].u_b0\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1006.60 1230.0\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[2].u_b1\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1006.60 1785.81\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[3].u_b0\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1319.90 1230.0\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_imem.g_lane\\\\\\\\\\\\\\\[3].u_b1\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1319.90 1785.81\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_dmem.g_lane\\\\\\\\\\\\\\\[0].u_lane\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1633.20 1230.0\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_dmem.g_lane\\\\\\\\\\\\\\\[1].u_lane\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1946.50 1230.0\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_dmem.g_lane\\\\\\\\\\\\\\\[2].u_lane\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1633.20 1785.81\\\\\\\\\\\\\\\" orientation N\\\\\\\" \\\\\\\"u_core.u_soc.u_dmem.g_lane\\\\\\\\\\\\\\\[3].u_lane\\\\\\\" \\\\\\\"location \\\\\\\\\\\\\\\"1946.50 1785.81\\\\\\\\\\\\\\\" orientation N\\\\\\\"\\\" vh /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/verilog/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.blackbox.v nl \\\"\\\" pnl \\\"\\\" spef \\\"\\\" lib \\\"\\\\\\\"*_tt_025C_3v30\\\\\\\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__tt_025C_3v30.lib \\\\\\\"*_ss_125C_3v00\\\\\\\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__ss_125C_3v00.lib \\\\\\\"*_ff_n40C_3v60\\\\\\\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lib/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__ff_n40C_3v60.lib\\\" spice \\\"\\\" sdf \\\"\\\" json_h None\""
set ::env(FALLBACK_SDC) /home/hatch/workspace/tools/pnr-venv/lib/python3.12/site-packages/librelane/scripts/base.sdc
set ::env(PAD_LIBS) "\"*_tt_025C_5v00\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__tt_025C_5v00.lib \"*_ff_n40C_5v50\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__ff_n40C_5v50.lib \"*_ss_125C_4v50\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__ss_125C_4v50.lib \"*_tt_025C_3v30\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__tt_025C_3v30.lib \"*_ff_n40C_3v60\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__ff_n40C_3v63.lib \"*_ss_125C_3v00\" /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/lib/gf180mcu_ocd_io__ss_125C_2v97.lib"
set ::env(PAD_LEFS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/lef/gf180mcu_ocd_io.lef
set ::env(PAD_GDS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/gds/gf180mcu_ocd_io.gds
set ::env(PAD_VERILOG_MODELS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/verilog/gf180mcu_ocd_io__blackbox_pp.v
set ::env(PAD_SPICE_MODELS) /home/hatch/workspace/pdk/gf180mcuD/libs.ref/gf180mcu_ocd_io/spice/gf180mcu_ocd_io.spice
set ::env(PAD_CDLS) ""
set ::env(PAD_CORNER) gf180mcu_ocd_io__cor
set ::env(PAD_FILLERS) "gf180mcu_ocd_io__fill10 gf180mcu_ocd_io__fill5 gf180mcu_ocd_io__fill1 gf180mcu_ocd_io__fillnc"
set ::env(PAD_SITE_NAME) GF_IO_Site
set ::env(PAD_CORNER_SITE_NAME) GF_COR_Site
set ::env(PAD_FAKE_SITES) "GF_IO_Site \"0.1 355.0\" GF_COR_Site \"355.0 355.0\""
set ::env(PAD_PLACE_IO_TERMINALS) "gf180mcu_ocd_io__asig_3p3/ASIG3V3 gf180mcu_ocd_io__bi_t/PAD gf180mcu_ocd_io__in_c/PAD gf180mcu_ocd_io__in_s/PAD gf180mcu_ocd_io__dvss/DVSS gf180mcu_ocd_io__dvdd/DVDD gf180mcu_ocd_io__vss/VSS gf180mcu_ocd_io__vdd/VDD"
set ::env(PAD_EDGE_SPACING) 26.0
set ::env(SET_RC_VERBOSE) 0
set ::env(LAYERS_RC) "\"*\" \"Metal2 \\\"res 0.225636 cap 0.000135357\\\" Metal3 \\\"res 0.225636 cap 0.000146141\\\" Metal4 \\\"res 0.225636 cap 0.000150688\\\" Metal5 \\\"res 0.0585545 cap 0.000155595\\\"\""
set ::env(VIAS_R) "\"nom_*\" \"Via1 \\\"res 4.5\\\" Via2 \\\"res 4.5\\\" Via3 \\\"res 4.5\\\" Via4 \\\"res 4.5\\\"\" \"min_*\" \"Via1 \\\"res 4.23\\\" Via2 \\\"res 4.23\\\" Via3 \\\"res 4.23\\\" Via4 \\\"res 4.23\\\"\" \"max_*\" \"Via1 \\\"res 16.845\\\" Via2 \\\"res 16.845\\\" Via3 \\\"res 16.845\\\" Via4 \\\"res 16.845\\\"\""
set ::env(SIGNAL_WIRE_RC_LAYERS) "Metal2 Metal3 Metal4"
set ::env(CLOCK_WIRE_RC_LAYERS) "Metal2 Metal3 Metal4"
set ::env(PDN_CONNECT_MACROS_TO_GRID) 1
set ::env(PDN_MACRO_CONNECTIONS) "\"u_core\\\\.u_soc\\\\..* VDD VSS VDD VSS\""
set ::env(PDN_ENABLE_GLOBAL_CONNECTIONS) 1
set ::env(PNR_SDC_FILE) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission138_fullchip_pnr/trial/pnr/chip_pads.sdc
set ::env(DEDUPLICATE_CORNERS) 0
set ::env(PDN_SKIPTRIM) 0
set ::env(PDN_CORE_RING) 1
set ::env(PDN_ENABLE_RAILS) 1
set ::env(PDN_HORIZONTAL_HALO) 10.0
set ::env(PDN_VERTICAL_HALO) 10.0
set ::env(PDN_MULTILAYER) 1
set ::env(PDN_RAIL_OFFSET) 0.0
set ::env(PDN_VWIDTH) 1.6
set ::env(PDN_HWIDTH) 1.6
set ::env(PDN_VSPACING) 1.7
set ::env(PDN_HSPACING) 1.7
set ::env(PDN_VPITCH) 153.6
set ::env(PDN_HPITCH) 153.18
set ::env(PDN_VOFFSET) 16.32
set ::env(PDN_HOFFSET) 16.65
set ::env(PDN_CORE_RING_VWIDTH) 4.0
set ::env(PDN_CORE_RING_HWIDTH) 4.0
set ::env(PDN_CORE_RING_VSPACING) 2.0
set ::env(PDN_CORE_RING_HSPACING) 2.0
set ::env(PDN_CORE_RING_VOFFSET) -10.0
set ::env(PDN_CORE_RING_HOFFSET) -10.0
set ::env(PDN_CORE_RING_CONNECT_TO_PADS) 0
set ::env(PDN_CORE_RING_ALLOW_OUT_OF_DIE) 1
set ::env(PDN_RAIL_LAYER) Metal1
set ::env(PDN_RAIL_WIDTH) 0.6
set ::env(PDN_HORIZONTAL_LAYER) Metal5
set ::env(PDN_VERTICAL_LAYER) Metal4
set ::env(PDN_EXTEND_TO) core_ring
set ::env(PDN_ENABLE_PINS) 1
set ::env(PDN_CFG) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission143_routing/digital/pnr/pdn_cfg143.tcl
set ::env(CURRENT_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission143_routing/digital/pdn_trial/iter6_final_pdn/in.odb
set ::env(SAVE_ODB) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission143_routing/digital/pdn_trial/iter6_final_pdn/chip_pads.odb
set ::env(SAVE_DEF) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission143_routing/digital/pdn_trial/iter6_final_pdn/chip_pads.def
set ::env(SAVE_SDC) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission143_routing/digital/pdn_trial/iter6_final_pdn/chip_pads.sdc
set ::env(SAVE_NL) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission143_routing/digital/pdn_trial/iter6_final_pdn/chip_pads.nl.v
set ::env(SAVE_PNL) /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission143_routing/digital/pdn_trial/iter6_final_pdn/chip_pads.pnl.v
