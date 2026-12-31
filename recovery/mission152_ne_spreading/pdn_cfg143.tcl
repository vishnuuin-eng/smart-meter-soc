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

# --- Mission143: analog supply separation ---
# u_pad_avdd/avss and the south analog sense pads must NOT tie to core
# VDD/VSS. Odb.SetPowerConnections + generic global connections have
# already tied their VDD/VSS pins to core nets by PDN time (measured
# iter2: pre-registering specific global connections does not win), so
# move the iterms directly after set_global_connections.
# AVDD/AVSS are special nets fed only by their pads + stub straps into
# the analog envelope (sm_analog_stubs below); no core grid shapes are
# generated inside the envelope (PDN_OBSTRUCTIONS in config143.yaml).
foreach {net_name sig} {AVDD POWER AVSS GROUND} {
    if { [[ord::get_db_block] findNet $net_name] == "NULL" } {
        set n [odb::dbNet_create [ord::get_db_block] $net_name]
        $n setSpecial
        $n setSigType $sig
    }
}
set_global_connections
foreach inst_name {u_pad_avdd u_pad_avss u_pad_v_sense_p u_pad_v_sense_n \
              u_pad_i_sense_p u_pad_i_sense_n u_pad_in_sense_p \
              u_pad_in_sense_n} {
    set inst [[ord::get_db_block] findInst $inst_name]
    foreach iterm [$inst getITerms] {
        set pin [[$iterm getMTerm] getName]
        if {$pin eq "VDD" || $pin eq "VNW"} {
            $iterm disconnect
            $iterm connect [[ord::get_db_block] findNet AVDD]
        } elseif {$pin eq "VSS" || $pin eq "VPW"} {
            $iterm disconnect
            $iterm connect [[ord::get_db_block] findNet AVSS]
        }
    }
    puts "Mission143 analog supply: $inst_name VDD/VNW->AVDD VSS/VPW->AVSS"
}
# Remove stale core bterm pin shapes sitting on the analog pads
# (padring created VDD/VSS bpins at u_pad_avdd/avss locations before
# separation; measured iter4: VDD-AVDD / VSS-AVSS short at bond area).
foreach {net_name px0 px1} {VDD 964 1039 VSS 532 607} {
    # analog net terminal over its stub finger zone
    set anet_name [expr {$net_name eq "VDD" ? "AVDD" : "AVSS"}]
    set anet [[ord::get_db_block] findNet $anet_name]
    if {[$anet getBTerms] eq ""} {
        set dbu [[ord::get_db_tech] getDbUnitsPerMicron]
        set bterm [odb::dbBTerm_create $anet $anet_name]
        $bterm setSigType [expr {$anet_name eq "AVDD" ? "POWER" : "GROUND"}]
        $bterm setIoType "INOUT"
        set bpin [odb::dbBPin_create $bterm]
        odb::dbBox_create $bpin [[ord::get_db_tech] findLayer Metal5] \
            [expr {int($px0*$dbu)}] [expr {int(368*$dbu)}] \
            [expr {int($px1*$dbu)}] [expr {int(379*$dbu)}]
        $bpin setPlacementStatus "PLACED"
        puts "Mission143 created $anet_name bterm over stub fingers"
    }
    set net [[ord::get_db_block] findNet $net_name]
    foreach bterm [$net getBTerms] {
        foreach bpin [$bterm getBPins] {
            foreach box [$bpin getBoxes] {
                set dbu [[ord::get_db_tech] getDbUnitsPerMicron]
                set cx [expr {([$box xMin] + [$box xMax]) / 2.0 / $dbu}]
                set cy [expr {([$box yMin] + [$box yMax]) / 2.0 / $dbu}]
                if {$cx > $px0 && $cx < $px1 && $cy < 376} {
                    puts "Mission143 removing stale $net_name bpin box at $cx,$cy"
                    odb::dbBox_destroy $box
                }
            }
        }
    }
}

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


# --- Mission143: obstruction-aware channel straps ---
# SRAM macros sit on a 313.3 um column pitch with 12 um channels; the
# default 153.6 um strap pitch misses most channels, leaving rail
# segments in the channels (and the east strip) fed from one side only.
# Add a strap pair centred in every inter-macro channel (VDD centre
# 685.65 + 313.3k, pair spans centre+-2.45 um, inside the 12 um
# channel) and a horizontal pair in every 40 um macro-row gap
# (VDD centre 1208.35 + 555.81k: analog/SRAM gap, inter-row gap,
# north of macros, north logic). pdngen clips these at the analog /
# eFuse PDN obstructions; add_pdn_connect inserts M1-M4 and M4-M5 vias.
add_pdn_stripe \
    -grid stdcell_grid \
    -layer $::env(PDN_VERTICAL_LAYER) \
    -width $::env(PDN_VWIDTH) \
    -pitch 313.3 \
    -offset 305.41 \
    -spacing $::env(PDN_VSPACING) \
    -starts_with POWER \
    -extend_to_core_ring
add_pdn_stripe \
    -grid stdcell_grid \
    -layer $::env(PDN_HORIZONTAL_LAYER) \
    -width $::env(PDN_HWIDTH) \
    -pitch 555.81 \
    -offset 828.11 \
    -spacing $::env(PDN_HSPACING) \
    -starts_with POWER \
    -extend_to_core_ring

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
proc sm_add_strap {net_name x0 y0 x1 y1 wx0 wy0 wx1 wy1 ring_c horiz {notch ""}} {
    # all coords um; (x0,y0)-(x1,y1) full strap, (wx..) via-stack
    # window at finger zone, ring_c = own-net ring centre coord
    # along strap direction, horiz=1 for W/E straps.
    # Mission143 notch: {layer lo hi} splits that layer's box along the
    # strap long axis, excluding [lo,hi], so an opposite-net band can
    # cross on that layer (south VDD jog over VSS fingers on Metal5;
    # east ring bands over opposite fingers on Metal4). Other layers
    # + via stacks keep the finger continuous.
    set block [ord::get_db_block]
    set tech [ord::get_db_tech]
    set dbu [$tech getDbUnitsPerMicron]
    set net [$block findNet $net_name]
    set wire [odb::dbSWire_create $net ROUTED]
    foreach layer_name {Metal2 Metal3 Metal4 Metal5} {
        set layer [$tech findLayer $layer_name]
        if {$notch ne "" && $layer_name eq [lindex $notch 0]} {
            lassign $notch _ lo hi
            if {$horiz} {
                odb::dbSBox_create $wire $layer \
                    [expr {int($x0*$dbu)}] [expr {int($y0*$dbu)}] \
                    [expr {int($lo*$dbu)}] [expr {int($y1*$dbu)}] STRIPE
                odb::dbSBox_create $wire $layer \
                    [expr {int($hi*$dbu)}] [expr {int($y0*$dbu)}] \
                    [expr {int($x1*$dbu)}] [expr {int($y1*$dbu)}] STRIPE
            } else {
                odb::dbSBox_create $wire $layer \
                    [expr {int($x0*$dbu)}] [expr {int($y0*$dbu)}] \
                    [expr {int($x1*$dbu)}] [expr {int($lo*$dbu)}] STRIPE
                odb::dbSBox_create $wire $layer \
                    [expr {int($x0*$dbu)}] [expr {int($hi*$dbu)}] \
                    [expr {int($x1*$dbu)}] [expr {int($y1*$dbu)}] STRIPE
            }
        } elseif {$layer_name ne "Metal5" && $x0 < 380 && $horiz} {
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
                S { if {$bx1 < 2726.1} {
                        # Mission143: u_pad_vdd_s sits under the analog
                        # envelope x-range; cap fingers below y=380 and
                        # jog east under the envelope (sm_repair_straps).
                        sm_add_strap $net_name [expr {$bx0+$f0}] 368 \
                            [expr {$bx0+$f1}] 379 \
                            [expr {$bx0+$f0}] 370 [expr {$bx0+$f1}] 379 \
                            378 0
                    } else {
                        # VSS fingers notch Metal5 for the VDD jog band
                        set notch [expr {$net_name eq "VSS" ?
                            {Metal5 376.5 379.5} : ""}]
                        # VSS via window stops below jog band
                        set wy1 [expr {$net_name eq "VSS" ? 376 : 379}]
                        sm_add_strap $net_name [expr {$bx0+$f0}] 368 \
                            [expr {$bx0+$f1}] 392 \
                            [expr {$bx0+$f0}] 370 [expr {$bx0+$f1}] $wy1 \
                            $rc 0 $notch
                    } }
                N { sm_add_strap $net_name [expr {$bx0+$f0}] 2906 \
                        [expr {$bx0+$f1}] 2932 \
                        [expr {$bx0+$f0}] 2918 [expr {$bx0+$f1}] 2930 \
                        $rc 0 }
                W { sm_add_strap $net_name 368 [expr {$by0+$f0}] \
                        712 [expr {$by0+$f1}] \
                        370 [expr {$by0+$f0}] 378 [expr {$by0+$f1}] \
                        $rc 1 }
                E { # notch Metal4 for opposite east ring band; via
                    # window east of VSS band (x2919.84) so VDD finger
                    # vias do not land on the VSS band
                    set notch [expr {$net_name eq "VDD" ?
                        {Metal4 2915.5 2920.2} : {Metal4 2909.5 2914.2}}]
                    sm_add_strap $net_name 2908 [expr {$by0+$f0}] \
                        2932 [expr {$by0+$f1}] \
                        2921 [expr {$by0+$f0}] 2930 [expr {$by0+$f1}] \
                        $rc 1 $notch }
            }
            incr nstrap
        }
    }
    puts "5az pad straps created: $nstrap finger straps"
}
sm_pad_straps

# --- Mission143: PDN island repair (measured, pdn_components.py) ---
# Skeleton connectivity of Mission138/iter1: main grid (rails+straps+
# ring+bterm+E/N VDD pads) is one component, but (a) every SRAM macro
# is its own island -- macro-grid M4 edge straps cross stdcell M5
# straps with no via (add_pdn_connect only vias within one grid);
# (b) west pad straps land on SRAM/macro straps, not the main grid;
# (c) north ring segments are trimmed short of the NE corner, isolating
# u_pad_vss_n fingers; (d) u_pad_vdd_s fingers end under the analog
# envelope, south ring there is obstruction-clipped. Manual dbSWire
# shapes/vias below bridge exactly those gaps. Strap centres measured
# from Mission138 PDN DEF: M4 VDD x=396.56+153.6k (VSS +3.3),
# M5 VDD y=396.89+153.18k (VSS +3.3), core origin 380.24.
proc sm_box {net_name layer_name x0 y0 x1 y1} {
    set block [ord::get_db_block]
    set tech [ord::get_db_tech]
    set dbu [$tech getDbUnitsPerMicron]
    set net [$block findNet $net_name]
    set wire [odb::dbSWire_create $net ROUTED]
    odb::dbSBox_create $wire [$tech findLayer $layer_name] \
        [expr {int($x0*$dbu)}] [expr {int($y0*$dbu)}] \
        [expr {int($x1*$dbu)}] [expr {int($y1*$dbu)}] STRIPE
    return $wire
}
proc sm_via4 {net_name x y} {
    set block [ord::get_db_block]
    set tech [ord::get_db_tech]
    set dbu [$tech getDbUnitsPerMicron]
    set net [$block findNet $net_name]
    set wire [odb::dbSWire_create $net ROUTED]
    odb::dbSBox_create $wire [$tech findVia Via4_HH] \
        [expr {int($x*$dbu)}] [expr {int($y*$dbu)}] STRIPE
}
proc sm_repair_straps {} {
    set nvia 0
    # (a) SRAM + west pads: pdngen trims stdcell straps over macro
    # interiors/halos, so macro-grid straps never cross a stdcell
    # strap (measured iter2). Bridge in the 12 um channels instead:
    # continuous manual M4 channel verticals (same x as the pdngen
    # channel strap pair, VDD centre cx-1.65 / VSS cx+1.65) from the
    # analog-top gap to north of the macros, M5 bridges across each
    # channel at every macro bottom strap (VDD y=my+6.8, VSS my+10.1)
    # and top edge straps (VDD y=my+506.8, VSS my+509.8), Via4 at
    # every crossing incl. pdngen channel horizontal straps
    # (VDD y=1208.35/1764.16/2319.97, VSS +3.3).
    for {set c 0} {$c < 5} {incr c} {
        set cx [expr {687.3 + 313.3*$c}]
        sm_box VDD Metal4 [expr {$cx-2.45}] 1190 [expr {$cx-0.85}] 2330
        sm_box VSS Metal4 [expr {$cx+0.85}] 1190 [expr {$cx+2.45}] 2330
        foreach yvdd {1208.35 1764.16 2319.97} {
            sm_via4 VDD [expr {$cx-1.65}] $yvdd
            sm_via4 VSS [expr {$cx+1.65}] [expr {$yvdd+3.3}]
            incr nvia 2
        }
        for {set r 0} {$r < 2} {incr r} {
            set my [expr {1230.0 + 555.81*$r}]
            # bottom-strap bridges (macro strap ends x=cx-8 / cx+6)
            sm_box VDD Metal5 [expr {$cx-9}] [expr {$my+6.0}] \
                [expr {$cx+10}] [expr {$my+7.6}]
            sm_box VSS Metal5 [expr {$cx-9}] [expr {$my+9.3}] \
                [expr {$cx+10}] [expr {$my+10.9}]
            sm_via4 VDD [expr {$cx-1.65}] [expr {$my+6.8}]
            sm_via4 VSS [expr {$cx+1.65}] [expr {$my+10.1}]
            # top edge-strap bridges (edge straps x=cx-8.7..cx-7.9 and
            # cx+6.2..cx+7.0 VDD; VSS offset +1.8)
            sm_box VDD Metal5 [expr {$cx-9}] [expr {$my+506.0}] \
                [expr {$cx+10}] [expr {$my+507.6}]
            sm_box VSS Metal5 [expr {$cx-9}] [expr {$my+509.0}] \
                [expr {$cx+10}] [expr {$my+510.6}]
            sm_via4 VDD [expr {$cx-8.3}] [expr {$my+506.8}]
            sm_via4 VDD [expr {$cx+6.6}] [expr {$my+506.8}]
            sm_via4 VDD [expr {$cx-1.65}] [expr {$my+506.8}]
            sm_via4 VSS [expr {$cx-6.5}] [expr {$my+509.8}]
            sm_via4 VSS [expr {$cx+8.4}] [expr {$my+509.8}]
            sm_via4 VSS [expr {$cx+1.65}] [expr {$my+509.8}]
            incr nvia 8
        }
    }
    # (b) west pad straps (M5 fingers) -> channel-0 verticals.
    # u_pad_vdd_w bbox y0=1955, u_pad_vss_w y0=2092 (measured).
    set fingers {{1.36 10.86} {13.76 24.01} {25.61 35.86} \
                 {39.14 49.39} {50.99 61.24} {64.14 73.64}}
    foreach {net_name by0 xc} {VDD 1955.0 685.65 VSS 2092.0 688.95} {
        foreach f $fingers {
            lassign $f f0 f1
            sm_via4 $net_name $xc [expr {$by0 + ($f0 + $f1)/2.0}]
            incr nvia
        }
    }
    # (c) north VSS ring band east segment only (x2787-2919.84):
    # west of that, u_pad_vdd_n fingers cross the band on Metal5;
    # east segment ties u_pad_vss_n fingers to the east ring corner.
    # VDD north band already reaches u_pad_vdd_n fingers.
    sm_box VSS Metal5 2787 2912.48 2919.84 2916.48
    sm_via4 VSS 2917.84 2914.48
    incr nvia
    # (e) east ring bands north extension: pdngen trims east ring at
    # y2738, below u_pad_vdd_e/vss_e fingers. Extend M4 bands north;
    # opposite fingers notch Metal4 (sm_pad_straps) so bands cross
    # without shorting. VSS band vias to north VSS band at corner.
    sm_box VDD Metal4 2909.84 2700 2913.84 2908.48
    sm_box VSS Metal4 2915.84 2700 2919.84 2914.48
    sm_via4 VSS 2917.84 2914.48
    incr nvia
    # (d) south VDD jog: M5 band below analog envelope (y376.5-379.5,
    # between pad top 376 and core/analog bottom 380) from u_pad_vdd_s
    # fingers east to x2858 (VSS fingers notch Metal5 there), then M4
    # leg north over the VSS ring band (no via) with Via4 into the
    # VDD ring band (centre y388.24) and into the jog band.
    sm_box VDD Metal5 2620 376.5 2858 379.5
    sm_box VDD Metal4 2852 376.5 2858 392
    sm_via4 VDD 2855 378
    sm_via4 VDD 2855 388.24
    incr nvia 2
    puts "Mission143 repair vias created: $nvia"
}
sm_repair_straps

# --- Mission143: AVDD/AVSS stub straps into analog envelope ---
# Finger straps (same finger geometry as core pads) from u_pad_avdd /
# u_pad_avss north to y=450, i.e. 70 um inside the analog envelope
# south edge, where analog assembly routing takes over. No connection
# to core VDD/VSS: core grid is obstruction-clipped out of the
# envelope, and these nets exist only on the analog pads + stubs.
proc sm_analog_stubs {} {
    set fingers {{1.36 10.86} {13.76 24.01} {25.61 35.86} \
                 {39.14 49.39} {50.99 61.24} {64.14 73.64}}
    foreach {inst_name net_name} {u_pad_avdd AVDD u_pad_avss AVSS} {
        set block [ord::get_db_block]
        set tech [ord::get_db_tech]
        set dbu [$tech getDbUnitsPerMicron]
        set inst [$block findInst $inst_name]
        set bb [$inst getBBox]
        set bx0 [expr {[$bb xMin]/double($dbu)}]
        foreach f $fingers {
            lassign $f f0 f1
            sm_add_strap $net_name [expr {$bx0+$f0}] 368 \
                [expr {$bx0+$f1}] 450 \
                [expr {$bx0+$f0}] 370 [expr {$bx0+$f1}] 379 \
                378 0
        }
        puts "Mission143 $net_name stubs from $inst_name (x0=$bx0) to y=450"
    }
}
sm_analog_stubs
