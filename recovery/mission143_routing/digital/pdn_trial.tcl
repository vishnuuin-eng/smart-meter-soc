# Mission143 PDN harness tcl: env _TCL_ENV_IN (redirected mission138 step21
# env), STEP_DIR. Equivalent core of LibreLane pdn.tcl without liberty/STA.
source $::env(_TCL_ENV_IN)
source $::env(SCRIPTS_DIR)/openroad/common/set_global_connections.tcl
read_db $::env(CURRENT_ODB)
source $::env(SCRIPTS_DIR)/openroad/common/set_power_nets.tcl
# pdn_cfg compatibility vars (from io.tcl read_pdn_cfg)
set ::env(DESIGN_IS_CORE) $::env(PDN_MULTILAYER)
set ::env(PDN_ENABLE_MACROS_GRID) $::env(PDN_CONNECT_MACROS_TO_GRID)
set ::env(PDN_RAILS_LAYER) $::env(PDN_RAIL_LAYER)
set ::env(PDN_UPPER_LAYER) $::env(PDN_HORIZONTAL_LAYER)
set ::env(PDN_LOWER_LAYER) $::env(PDN_VERTICAL_LAYER)
foreach key [array names ::env] {
    if { [string match PDN_* $key] } { set ::env(FP_$key) $::env($key) }
}
source $::env(PDN_CFG)
pdngen
write_db $::env(SAVE_ODB)
write_def $::env(SAVE_DEF)
foreach net {VDD VSS AVDD AVSS} {
    set block [ord::get_db_block]
    if { [$block findNet $net] != "NULL" } {
        set report_file $::env(STEP_DIR)/$net-grid-errors.rpt
        if { [catch {check_power_grid -net $net -error_file $report_file} err] } {
            puts stderr "\[WARNING\] Grid check for $net failed: $err"
        }
    }
}
puts "PDN_TRIAL_DONE"
