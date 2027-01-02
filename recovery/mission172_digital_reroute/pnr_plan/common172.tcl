# Mission172 common: analog routing obstructions + signal-wire strip.
# Sourced by probe/grt/route/antenna stage scripts after io.tcl +
# read_current_odb. Env knobs:
#   M172_VARIANT  stepped (default) | full | stepped_north | full_north
#   M172_LAYERS   default "Metal4 Metal5"; add Metal3 only deliberately
#   M172_GUARD_UM default 0 (expand rects, clipped to core [380,380]-[2920,2920])
#   M172_OBS_API  obstruction (default, LibreLane ROUTING_OBSTRUCTIONS
#                 mechanism: odb::dbObstruction_create) | blockage
#                 (odb::dbBlockage_create with layer, cf. ../probe_blockage.tcl)
# Geometry [M] Mission171 digital_audit.md SS1.3 / DEF BLOCKAGES:
#   analog bbox die [380,380]-[2726.1,1190]; hard placement/M2/M3 union
#   1,736,776 um2; soft-partial 0.7 notches (4,562 cells inside):
#   (380,1110)-(1417,1190) (1417,1000)-(1810,1190) (1417.1,943.6)-(1522,1000)
#   analog circuit stubs extend north to die y=1225.2 (40um channel
#   y1190-1230 below SRAM row), east AVSS stub to x=2828.5, south y=364.4.

proc m172_rects {} {
    set variant [expr {[info exists ::env(M172_VARIANT)] ? $::env(M172_VARIANT) : "stepped"}]
    # stepped = deduplicated union of existing hard rects (DEF-verified):
    # solid south band + stepped NW top + east block full height.
    set stepped {
        {380 380 1810 721.1}
        {380 721.1 1810 943.6}
        {380 943.6 1417.1 1000}
        {1522.0 943.6 1810 1000}
        {380 1000 1417 1110}
        {1810 380 2726.1 1190}
    }
    switch -- $variant {
        stepped       { return $stepped }
        full          { return {{380 380 2726.1 1190}} }
        stepped_north { return [concat $stepped {{380 1190 2726.1 1225.2}}] }
        full_north    { return {{380 380 2726.1 1225.2}} }
        default { error "M172_VARIANT=$variant unknown (stepped|full|stepped_north|full_north)" }
    }
}

proc m172_counts {tag} {
    set block [ord::get_db_block]
    set insts [$block getInsts]
    set dly 0; set diode 0
    foreach inst $insts {
        set m [[$inst getMaster] getName]
        if {[string match *dlybuff_2 $m]} { incr dly }
        if {[string match *diode_2 $m]} { incr diode }
    }
    set special 0
    foreach net [$block getNets] { if {[$net isSpecial]} { incr special } }
    set nobs -1
    catch { set nobs [llength [$block getObstructions]] }
    puts "M172 $tag insts=[llength $insts] dlybuff_2=$dly diode_2=$diode \
nets=[llength [$block getNets]] special=$special \
blockages=[llength [$block getBlockages]] obstructions=$nobs \
defunits=[$block getDefUnits]"
}

proc m172_add_obstructions {} {
    set block [ord::get_db_block]
    set tech [ord::get_db_tech]
    set units [$block getDefUnits]
    set layers [expr {[info exists ::env(M172_LAYERS)] ? $::env(M172_LAYERS) : "Metal4 Metal5"}]
    set guard [expr {[info exists ::env(M172_GUARD_UM)] ? $::env(M172_GUARD_UM) : 0}]
    set api [expr {[info exists ::env(M172_OBS_API)] ? $::env(M172_OBS_API) : "obstruction"}]
    # existing routing rects (either API) to skip exact duplicates,
    # e.g. Metal3 over hard rects already present from config155.
    array set existing {}
    foreach blk [$block getBlockages] {
        catch {
            set lay [$blk getLayer]
            if {$lay ne "NULL"} {
                set bb [$blk getBBox]
                set existing([list [$lay getName] [$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]]) 1
            }
        }
    }
    catch {
        foreach obs [$block getObstructions] {
            set bb [$obs getBBox]
            set existing([list [[$bb getTechLayer] getName] [$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]]) 1
        }
    }
    set added 0; set skipped 0
    foreach layer_name $layers {
        set layer [$tech findLayer $layer_name]
        if {$layer eq "NULL"} { error "M172 layer $layer_name not found" }
        foreach r [m172_rects] {
            lassign $r x1 y1 x2 y2
            set x1 [expr {max(380.0, $x1 - $guard)}]
            set y1 [expr {max(380.0, $y1 - $guard)}]
            set x2 [expr {min(2920.0, $x2 + $guard)}]
            set y2 [expr {min(2920.0, $y2 + $guard)}]
            set ix1 [expr {int(round($x1 * $units))}]
            set iy1 [expr {int(round($y1 * $units))}]
            set ix2 [expr {int(round($x2 * $units))}]
            set iy2 [expr {int(round($y2 * $units))}]
            set key [list $layer_name $ix1 $iy1 $ix2 $iy2]
            if {[info exists existing($key)]} { incr skipped; continue }
            if {$api eq "blockage"} {
                odb::dbBlockage_create $block $ix1 $iy1 $ix2 $iy2 $layer
            } else {
                odb::dbObstruction_create $block $layer $ix1 $iy1 $ix2 $iy2
            }
            set existing($key) 1
            incr added
            puts "M172 obstruction $layer_name ($x1,$y1)-($x2,$y2) um api=$api"
        }
    }
    puts "M172 obstructions added=$added skipped_duplicate=$skipped layers=$layers guard_um=$guard"
    if {$added == 0} { error "M172 added 0 obstructions - API/variant problem, stop" }
}

# Mission157h-proven: incremental DRT on routed ODB dies DRT-1010
# (non-orthogonal patch wires); strip ALL non-special signal wires,
# retain PDN special nets (VDD/VSS/AVDD/AVSS), fresh GRT+DRT.
# Placement/CTS buffers/hold buffers/diodes are instances: untouched.
proc m172_strip_signal_wires {} {
    set block [ord::get_db_block]
    set stripped 0
    foreach net [$block getNets] {
        if {![$net isSpecial]} {
            set w [$net getWire]
            if {$w ne "NULL"} { odb::dbWire_destroy $w; incr stripped }
            $net clearGuides
        }
    }
    puts "M172 stripped $stripped signal wires, special nets (PDN) retained"
}
