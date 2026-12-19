# Copyright 2025 LibreLane Contributors
#
# Adapted from OpenLane
#
# Copyright 2020-2022 Efabless Corporation
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_global_connections.tcl
set_global_connections

set secondary []
foreach vdd $::env(VDD_NETS) gnd $::env(GND_NETS) {
    if { $vdd != $::env(VDD_NET)} {
        lappend secondary $vdd

        set db_net [[ord::get_db_block] findNet $vdd]
        if {$db_net == "NULL"} {
            set net [odb::dbNet_create [ord::get_db_block] $vdd]
            $net setSpecial
            $net setSigType "POWER"
        }
    }

    if { $gnd != $::env(GND_NET)} {
        lappend secondary $gnd

        set db_net [[ord::get_db_block] findNet $gnd]
        if {$db_net == "NULL"} {
            set net [odb::dbNet_create [ord::get_db_block] $gnd]
            $net setSpecial
            $net setSigType "GROUND"
        }
    }
}

set_voltage_domain -name CORE -power $::env(VDD_NET) -ground $::env(GND_NET) \
    -secondary_power $secondary



if { $::env(PDN_MULTILAYER) == 1 } {

    set arg_list [list]
    if { $::env(PDN_ENABLE_PINS) } {
        lappend arg_list -pins "$::env(PDN_VERTICAL_LAYER) $::env(PDN_HORIZONTAL_LAYER)"
    }

    define_pdn_grid \
        -name stdcell_grid \
        -starts_with POWER \
        -voltage_domain CORE \
        {*}$arg_list

    set arg_list [list]
    append_if_equals arg_list PDN_EXTEND_TO "core_ring" -extend_to_core_ring
    append_if_equals arg_list PDN_EXTEND_TO "boundary" -extend_to_boundary

    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_VERTICAL_LAYER) \
        -width $::env(PDN_VWIDTH) \
        -pitch $::env(PDN_VPITCH) \
        -offset $::env(PDN_VOFFSET) \
        -spacing $::env(PDN_VSPACING) \
        -starts_with POWER \
        {*}$arg_list

    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_HORIZONTAL_LAYER) \
        -width $::env(PDN_HWIDTH) \
        -pitch $::env(PDN_HPITCH) \
        -offset $::env(PDN_HOFFSET) \
        -spacing $::env(PDN_HSPACING) \
        -starts_with POWER \
        {*}$arg_list

    add_pdn_connect \
        -grid stdcell_grid \
        -layers "$::env(PDN_VERTICAL_LAYER) $::env(PDN_HORIZONTAL_LAYER)"
} else {

    set arg_list [list]
    if { $::env(PDN_ENABLE_PINS) } {
        lappend arg_list -pins "$::env(PDN_VERTICAL_LAYER)"
    }

    define_pdn_grid \
        -name stdcell_grid \
        -starts_with POWER \
        -voltage_domain CORE \
        {*}$arg_list

    set arg_list [list]
    append_if_equals arg_list PDN_EXTEND_TO "core_ring" -extend_to_core_ring
    append_if_equals arg_list PDN_EXTEND_TO "boundary" -extend_to_boundary

    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_VERTICAL_LAYER) \
        -width $::env(PDN_VWIDTH) \
        -pitch $::env(PDN_VPITCH) \
        -offset $::env(PDN_VOFFSET) \
        -spacing $::env(PDN_VSPACING) \
        -starts_with POWER \
        {*}$arg_list
}

# Adds the standard cell rails if enabled.
if { $::env(PDN_ENABLE_RAILS) == 1 } {
    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $::env(PDN_RAIL_LAYER) \
        -width $::env(PDN_RAIL_WIDTH) \
        -followpins

    add_pdn_connect \
        -grid stdcell_grid \
        -layers "$::env(PDN_RAIL_LAYER) $::env(PDN_VERTICAL_LAYER)"
}


# Adds the core ring if enabled.
if { $::env(PDN_CORE_RING) == 1 } {
    if { $::env(PDN_MULTILAYER) == 1 } {
        set arg_list [list]
        append_if_flag arg_list PDN_CORE_RING_ALLOW_OUT_OF_DIE -allow_out_of_die
        append_if_flag arg_list PDN_CORE_RING_CONNECT_TO_PADS -connect_to_pads
        append_if_equals arg_list PDN_EXTEND_TO "boundary" -extend_to_boundary

        set pdn_core_vertical_layer $::env(PDN_VERTICAL_LAYER)
        set pdn_core_horizontal_layer $::env(PDN_HORIZONTAL_LAYER)

        if { [info exists ::env(PDN_CORE_VERTICAL_LAYER)] } {
            set pdn_core_vertical_layer $::env(PDN_CORE_VERTICAL_LAYER)
        }

        if { [info exists ::env(PDN_CORE_HORIZONTAL_LAYER)] } {
            set pdn_core_horizontal_layer $::env(PDN_CORE_HORIZONTAL_LAYER)
        }

        # 5ay: upstream template built arg_list but never called
        # add_pdn_ring, so PDN_CORE_RING=true was a no-op and the
        # core VDD/VSS grid stayed an island inside [380,2920],
        # never tied to the DVDD/DVSS pads (check_sram_pdn.py).
        add_pdn_ring \
            -grid stdcell_grid \
            -layers "$pdn_core_vertical_layer $pdn_core_horizontal_layer" \
            -widths "$::env(PDN_CORE_RING_VWIDTH) $::env(PDN_CORE_RING_HWIDTH)" \
            -spacings "$::env(PDN_CORE_RING_VSPACING) $::env(PDN_CORE_RING_HSPACING)" \
            -core_offsets "$::env(PDN_CORE_RING_VOFFSET) $::env(PDN_CORE_RING_HOFFSET)" \
            {*}$arg_list

                if { [info exists ::env(PDN_CORE_VERTICAL_LAYER)] } {
            add_pdn_connect \
                -grid stdcell_grid \
                -layers "$::env(PDN_CORE_VERTICAL_LAYER) $::env(PDN_HORIZONTAL_LAYER)"
        }

        if { [info exists ::env(PDN_CORE_HORIZONTAL_LAYER)] } {
            add_pdn_connect \
                -grid stdcell_grid \
                -layers "$::env(PDN_CORE_HORIZONTAL_LAYER) $::env(PDN_VERTICAL_LAYER)"
        }

        if { [info exists ::env(PDN_CORE_VERTICAL_LAYER)] && [info exists ::env(PDN_CORE_HORIZONTAL_LAYER)] } {
            add_pdn_connect \
                -grid stdcell_grid \
                -layers "$::env(PDN_CORE_VERTICAL_LAYER) $::env(PDN_CORE_HORIZONTAL_LAYER)"
        }

    } else {
        throw APPLICATION "PDN_CORE_RING cannot be used when PDN_MULTILAYER is set to false."
    }
}

define_pdn_grid \
    -macro \
    -default \
    -name macro \
    -starts_with POWER \
    -halo "$::env(PDN_HORIZONTAL_HALO) $::env(PDN_VERTICAL_HALO)"

add_pdn_connect \
    -grid macro \
    -layers "$::env(PDN_VERTICAL_LAYER) $::env(PDN_HORIZONTAL_LAYER)"
# --- SRAM macro power hookup (5z attempt, 5aa root-cause fix) ---
# gf180mcu_ocd_ip_sram VDD/VSS Metal3 tabs are on the macro LEFT
# and RIGHT edges (x 0-3 um and 298.3-301.3 um, many tabs along y;
# verified from the LEF 2026-12-18), plus a VDD Metal3 top bar.
# The 5z straps (width 1.6, spacing 1.7, offset 6.8) landed at
# macro-relative x 6.0-7.6 (VDD) and 9.3-10.9 (VSS) -- confirmed
# in the step-21 DEF (VDD Metal4 centre = macro_x + 6.8) -- i.e.
# they missed the edge tabs entirely, which is why PSM reported
# the macro rings unconnected (608,792 violations). The earlier
# "tabs at top-left x 5.09-12.87" reading was wrong.
# Fix: narrow strap pair over the edge tabs. Width 0.8, spacing
# 1.0, offset 0.6 => VDD centre x=0.6 (0.2-1.0), VSS centre
# x=2.4 (2.0-2.8), both over the x 0-3 tabs; pitch 298.4 repeats
# the pair over the right-edge tabs (VDD centre 299.0, VSS 300.8).
# Straps cross opposite-net Metal3 tabs on Metal4 -- legal, vias
# are only placed at same-net crossings by add_pdn_connect.
# UNPROVEN until the next full PnR run (with boot loader, 5aa):
# PSM/LVS must confirm macro VDD/VSS connected.
add_pdn_stripe \
    -grid macro \
    -layer Metal4 \
    -width 0.8 \
    -spacing 1.0 \
    -pitch 298.4 \
    -offset 0.6
add_pdn_stripe \
    -grid macro \
    -layer Metal5 \
    -width 1.6 \
    -spacing 1.7 \
    -pitch 1000 \
    -offset 6.8
add_pdn_connect \
    -grid macro \
    -layers "Metal3 Metal4"

# --- Core supply pad straps (5az) ---
# Measured 5az: dvdd/dvss pads feed only the IO supply (their VDD
# pin is noconn in the extracted netlist); core VDD/VSS exits the
# __vdd/__vss pads on Metal2 fingers at the pad inner edge (6
# fingers, LEF x 1.36-73.64, symmetric). Metal5 tab straps would
# short the interleaved DVDD/DVSS tabs, and pdngen
# -connect_to_pads finds no pads. So: explicit straps extending
# each finger to the core ring (width 4, offset -10: south/west
# VSS centre 382.24, VDD 388.24; north VDD 2908.48, VSS 2914.48;
# east VDD 2911.84, VSS 2917.84 -- measured from PDN DEF), with
# via stacks at the finger zone and at the ring band. West
# Metal2/3/4 truncated at x=382.5 (SRAM Metal2/3 OBS starts
# x=383); Metal5 carries the strap over the macro edge.
# West ring segments survive only in macro-row gaps, so west
# straps run on Metal5 over the SRAM column to the first vertical
# Metal4 grid stripe (VDD x=703.76, VSS x=707.06, measured).
# u_pad_avdd/avss excluded: south analog segment, isolated by
# brk_s0/brk_s1, feeds the AFE keepout later, not the core grid.
proc sm_add_strap {net_name x0 y0 x1 y1 wx0 wy0 wx1 wy1 ring_c horiz} {
    # all coords um; (x0,y0)-(x1,y1) full strap, (wx..) via-stack
    # window at finger zone, ring_c = own-net ring centre coord
    # along strap direction, horiz=1 for W/E straps.
    set block [ord::get_db_block]
    set tech [ord::get_db_tech]
    set dbu [$tech getDbUnitsPerMicron]
    set net [$block findNet $net_name]
    set wire [odb::dbSWire_create $net ROUTED]
    foreach layer_name {Metal2 Metal3 Metal4 Metal5} {
        set layer [$tech findLayer $layer_name]
        if {$layer_name ne "Metal5" && $x0 < 380 && $horiz} {
            # west: truncate lower metals before SRAM OBS
            odb::dbSBox_create $wire $layer \
                [expr {int($x0*$dbu)}] [expr {int($y0*$dbu)}] \
                [expr {int(380*$dbu)}] [expr {int($y1*$dbu)}] STRIPE
        } else {
            odb::dbSBox_create $wire $layer \
                [expr {int($x0*$dbu)}] [expr {int($y0*$dbu)}] \
                [expr {int($x1*$dbu)}] [expr {int($y1*$dbu)}] STRIPE
        }
    }
    # via stacks: Via2/3/4 in finger window, Via4 at ring band
    foreach via_name {Via2_HH Via3_HH Via4_HH} {
        set via [$tech findVia $via_name]
        for {set x [expr {$wx0+0.8}]} {$x < $wx1-0.4} {set x [expr {$x+1.4}]} {
            for {set y [expr {$wy0+0.8}]} {$y < $wy1-0.4} {set y [expr {$y+1.4}]} {
                odb::dbSBox_create $wire $via \
                    [expr {int($x*$dbu)}] [expr {int($y*$dbu)}] STRIPE
            }
        }
    }
    set via [$tech findVia Via4_HH]
    if {$horiz} {
        for {set y [expr {$y0+0.8}]} {$y < $y1-0.4} {set y [expr {$y+1.4}]} {
            foreach dx {-1.4 0 1.4} {
                odb::dbSBox_create $wire $via \
                    [expr {int(($ring_c+$dx)*$dbu)}] \
                    [expr {int($y*$dbu)}] STRIPE
            }
        }
    } else {
        for {set x [expr {$x0+0.8}]} {$x < $x1-0.4} {set x [expr {$x+1.4}]} {
            foreach dy {-1.4 0 1.4} {
                odb::dbSBox_create $wire $via \
                    [expr {int($x*$dbu)}] \
                    [expr {int(($ring_c+$dy)*$dbu)}] STRIPE
            }
        }
    }
}

proc sm_pad_straps {} {
    set block [ord::get_db_block]
    set tech [ord::get_db_tech]
    set dbu [$tech getDbUnitsPerMicron]
    # finger offsets along pad width (LEF, symmetric set)
    set fingers {{1.36 10.86} {13.76 24.01} {25.61 35.86} \
                 {39.14 49.39} {50.99 61.24} {64.14 73.64}}
    # ring centres per side/net (measured, see above)
    array set ring_c {S,VSS 382.24 S,VDD 388.24 W,VSS 707.06 \
        W,VDD 703.76 N,VDD 2908.48 N,VSS 2914.48 \
        E,VDD 2911.84 E,VSS 2917.84}
    set nstrap 0
    foreach inst [$block getInsts] {
        set name [$inst getName]
        if {![regexp {^u_pad_(vdd|vss)_[swne]$} $name -> kind]} continue
        set net_name [string toupper $kind]
        set bb [$inst getBBox]
        set bx0 [expr {[$bb xMin]/double($dbu)}]
        set by0 [expr {[$bb yMin]/double($dbu)}]
        set bx1 [expr {[$bb xMax]/double($dbu)}]
        set by1 [expr {[$bb yMax]/double($dbu)}]
        if {$by0 < 100} {set side S} elseif {$by1 > 3200} {set side N} \
        elseif {$bx0 < 100} {set side W} else {set side E}
        set rc $ring_c($side,$net_name)
        foreach f $fingers {
            lassign $f f0 f1
            switch $side {
                S { sm_add_strap $net_name [expr {$bx0+$f0}] 368 \
                        [expr {$bx0+$f1}] 392 \
                        [expr {$bx0+$f0}] 370 [expr {$bx0+$f1}] 382 \
                        $rc 0 }
                N { sm_add_strap $net_name [expr {$bx0+$f0}] 2906 \
                        [expr {$bx0+$f1}] 2932 \
                        [expr {$bx0+$f0}] 2918 [expr {$bx0+$f1}] 2930 \
                        $rc 0 }
                W { sm_add_strap $net_name 368 [expr {$by0+$f0}] \
                        712 [expr {$by0+$f1}] \
                        370 [expr {$by0+$f0}] 382 [expr {$by0+$f1}] \
                        $rc 1 }
                E { sm_add_strap $net_name 2908 [expr {$by0+$f0}] \
                        2932 [expr {$by0+$f1}] \
                        2918 [expr {$by0+$f0}] 2930 [expr {$by0+$f1}] \
                        $rc 1 }
            }
            incr nstrap
        }
    }
    puts "5az pad straps created: $nstrap finger straps"
}
sm_pad_straps
