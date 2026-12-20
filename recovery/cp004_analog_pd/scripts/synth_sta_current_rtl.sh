#!/bin/bash
# CP004 bounded PD check: mapped synthesis of CURRENT chip_top RTL
# (overlay fetch mux + CIC saturation fix included) + OpenROAD
# pre-PnR STA at tt/ss/ff liberty corners on that netlist.
# NOT a PnR run: no floorplan/placement/CTS/route. Exit criteria:
# synth completes with 0 unmapped cells; STA reports worst slack
# per corner. Bounded by timeouts; logs persisted in ../logs.
set -uo pipefail
ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
. "$ROOT/recovery/env_init.sh" >/dev/null
OUT="$ROOT/recovery/cp004_analog_pd"
LIBDIR="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lib"
SRAMLIB="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lib"
RTL="chip_top adc_timing adc_dither soc_full soc_mem boot_loader cpu_rv32imc soc_top metrology_v4 meter_post_serial cic_decimator droop_comp rtc uart spi lcd relay aes128 trng ro_entropy"
FILES=""; for m in $RTL; do FILES="$FILES $ROOT/rtl/$m.v"; done
BB="$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/verilog/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.blackbox.v"
TT="$LIBDIR/gf180mcu_as_sc_mcu7t3v3__tt_025C_3v30.lib"
if [ "${STA_ONLY:-0}" != 1 ]; then
echo "== yosys mapped synth chip_top (current RTL) $(date -u +%FT%TZ)"
timeout 900 yosys -p "read_verilog -DGF180_SRAM_MACRO $BB $FILES; hierarchy -top chip_top -check; synth -top chip_top -flatten; dfflibmap -liberty $TT; abc -liberty $TT; stat -liberty $TT; write_verilog $OUT/logs/chip_top_cp004_mapped.v" \
  > "$OUT/logs/synth_chip_top_cp004.log" 2>&1
echo "yosys exit=$?"
grep -E "Chip area|Number of cells" "$OUT/logs/synth_chip_top_cp004.log" | tail -4
fi
# OpenROAD STA parser rejects yosys "wire signed" decls; strip signed (netlist unchanged logically)
sed 's/wire signed/wire/g; s/input signed/input/g; s/output signed/output/g' "$OUT/logs/chip_top_cp004_mapped.v" > "$OUT/logs/chip_top_cp004_sta.v"
for corner in tt_025C_3v30 ss_125C_3v00 ff_n40C_3v60; do
  cat > "$OUT/logs/sta_$corner.tcl" <<EOF
read_lef $PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/techlef/gf180mcu_as_sc_mcu7t3v3__nom.tlef
read_lef $PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_as_sc_mcu7t3v3/lef/gf180mcu_as_sc_mcu7t3v3.lef
read_lef $PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_ocd_ip_sram/lef/gf180mcu_ocd_ip_sram__sram1024x8m8wm1.lef
read_liberty $LIBDIR/gf180mcu_as_sc_mcu7t3v3__$corner.lib
read_liberty $SRAMLIB/gf180mcu_ocd_ip_sram__sram1024x8m8wm1__$corner.lib
read_verilog $OUT/logs/chip_top_cp004_sta.v
link_design chip_top
read_sdc $ROOT/pnr/chip_top.sdc
puts "STA_CORNER $corner"
report_checks -path_delay max -format summary
report_checks -path_delay min -format summary
report_wns
report_tns
exit
EOF
  echo "== openroad STA $corner"
  timeout 300 openroad -no_init -no_splash -exit "$OUT/logs/sta_$corner.tcl" \
    > "$OUT/logs/sta_chip_top_cp004_$corner.log" 2>&1
  echo "openroad $corner exit=$?"
  grep -E "wns|tns|slack" "$OUT/logs/sta_chip_top_cp004_$corner.log" | head -8
done
sha256sum "$OUT/logs/chip_top_cp004_mapped.v"
echo DONE
