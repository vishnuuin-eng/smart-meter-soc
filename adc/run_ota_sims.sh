#!/bin/sh
# OTA verification: AC (gain/GBW/phase) + transient settling, tt/ss/ff corners.
# Usage: sh run_ota_sims.sh   (from project/meter/adc/)
# Bias voltages tuned at tt (see tb_ota_op.spice / op.log); corners reuse
# the same ideal bias voltages to expose PVT sensitivity of the core.
set -e
PDK=/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice
BIAS='Vpb_tail pb_tail 0 2.10
Vpb_fold pb_fold 0 0.82
Vnb_cascn nb_cascn 0 1.93
Vpb_cascp pb_cascp 0 1.95
Vpb_out pb_out 0 2.3053'

for corner in typical ss ff; do
  # --- AC deck ---
  {
    echo "OTA AC $corner"
    echo ".include $PDK/design.ngspice"
    echo ".lib $PDK/sm141064.ngspice $corner"
    cat ota_fc.spice
    echo 'Vdd vdd 0 3.3'
    echo "$BIAS"
    echo 'Va inp 0 DC 1.65 AC 0.5'
    echo 'Vb inn 0 DC 1.65 AC -0.5'
    echo 'Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn pb_cascp pb_out ota_fc'
    echo 'Cl out 0 1p'
    echo '.ac dec 40 100 10g'
    echo '.control'
    echo 'run'
    echo 'set filetype=ascii'
    echo "write ota_ac_${corner}.raw v(out)"
    echo '.endc'
    echo '.end'
  } > tb_ota_ac.spice
  ngspice -b tb_ota_ac.spice > ota_ac_${corner}.log 2>&1 || echo "AC $corner FAILED (see ota_ac_${corner}.log)"

  # --- Transient settling deck: 10mV differential step ---
  {
    echo "OTA tran $corner"
    echo ".include $PDK/design.ngspice"
    echo ".lib $PDK/sm141064.ngspice $corner"
    cat ota_fc.spice
    echo 'Vdd vdd 0 3.3'
    echo "$BIAS"
    echo 'Va inp 0 DC 1.65 PULSE(1.6495 1.6505 0.2u 1n 1n 5u 10u)'
    echo 'Vb inn 0 DC 1.65 PULSE(1.6505 1.6495 0.2u 1n 1n 5u 10u)'
    echo 'Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn pb_cascp pb_out ota_fc'
    echo 'Cl out 0 1p'
    echo '.tran 1n 3u'
    echo '.control'
    echo 'run'
    echo 'set filetype=ascii'
    echo "write ota_tran_${corner}.raw v(out)"
    echo '.endc'
    echo '.end'
  } > tb_ota_tran.spice
  ngspice -b tb_ota_tran.spice > ota_tran_${corner}.log 2>&1 || echo "TRAN $corner FAILED (see ota_tran_${corner}.log)"
done
echo done
