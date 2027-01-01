# Mission151 Option1 v2: deterministic region restriction.
# GPL ignores EXCLUSIVE dbRegion fence (measured: 2306 cells in voids,
# only 366 slow; DPL then failed legalizing). Mechanism instead:
#  1. Shelf-pack slow/interface cells legally on real rows inside the
#     analog voids, avoiding existing tap cells, mark FIRM.
#  2. Hard placement blockages over both voids so no other movable
#     cell (incl. repair/CTS buffers) can enter.
# Voids keep Mission144 guards (16um over channels, 35um over stack).
read_db $::env(IN_ODB)
set db [ord::get_db]
set block [[$db getChip] getBlock]
set units [$block getDefUnits]
set voids {{380 1110 1417 1190} {1417 1000 1810 1190} {1417.1 943.6 1522.0 1000}}
# select slow/interface drivers by net hierarchy
set prefixes {u_core.u_soc.u_rtc. u_core.u_soc.u_uart. \
              u_core.u_soc.u_spi. u_core.u_soc.u_relay.}
array set sel {}
foreach net [$block getNets] {
    set nm [$net getName]; set s 0
    foreach p $prefixes { if {[string match "$p*" $nm]} { set s 1; break } }
    if {!$s} continue
    foreach iterm [$net getITerms] {
        if {[[$iterm getMTerm] getSigType] ne "SIGNAL"} continue
        if {[[$iterm getMTerm] getIoType] ne "OUTPUT"} continue
        set inst [$iterm getInst]
        if {[$inst isFixed]} continue
        set sel([$inst getName]) $inst
    }
}
puts "PACK151 selected [array size sel] slow/interface instances"
# existing placed/fixed inst bboxes inside voids (tap cells)
set obstacles {}
foreach inst [$block getInsts] {
    if {![$inst isPlaced]} continue
    set bb [$inst getBBox]
    set cx [expr {([$bb xMin]+[$bb xMax])/2.0/$units}]
    set cy [expr {([$bb yMin]+[$bb yMax])/2.0/$units}]
    foreach v $voids {
        lassign $v x1 y1 x2 y2
        if {$cx>=$x1 && $cx<$x2 && $cy>=$y1 && $cy<$y2} {
            lappend obstacles [list [$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]]
            break
        }
    }
}
puts "PACK151 obstacles in voids: [llength $obstacles]"
# rows intersecting voids -> free intervals
set rowlist {}
foreach row [$block getRows] {
    set bb [$row getBBox]
    foreach v $voids {
        lassign $v vx1 vy1 vx2 vy2
        set ix1 [expr {max([$bb xMin], int($vx1*$units))}]
        set ix2 [expr {min([$bb xMax], int($vx2*$units))}]
        if {$ix2-$ix1 < 2000} continue
        if {[$bb yMin] < int($vy1*$units) || [$bb yMax] > int($vy2*$units)} continue
        # subtract obstacles overlapping this row band
        set intervals [list [list $ix1 $ix2]]
        foreach o $obstacles {
            lassign $o ox1 oy1 ox2 oy2
            if {$oy2 <= [$bb yMin] || $oy1 >= [$bb yMax]} continue
            set new {}
            foreach iv $intervals {
                lassign $iv a b
                if {$ox2 <= $a || $ox1 >= $b} { lappend new $iv; continue }
                if {$ox1 > $a} { lappend new [list $a $ox1] }
                if {$ox2 < $b} { lappend new [list $ox2 $b] }
            }
            set intervals $new
        }
        foreach iv $intervals {
            lassign $iv a b
            if {$b-$a > 3000} {
                lappend rowlist [list [$bb yMin] [$row getOrient] $a $a $b [$bb xMin]]
            }
        }
        break
    }
}
puts "PACK151 row intervals: [llength $rowlist]"
# sort cells by width desc, pack round-robin over intervals, 1-site gap
set cells {}
foreach name [array names sel] {
    set inst $sel($name)
    lappend cells [list [[$inst getMaster] getWidth] $inst]
}
set cells [lsort -integer -decreasing -index 0 $cells]
set gap 1120
set nrows [llength $rowlist]
set placed 0; set failed 0; set area 0
set ri 0
foreach c $cells {
    lassign $c w inst
    set done 0
    for {set k 0} {$k < $nrows} {incr k} {
        set idx [expr {($ri+$k) % $nrows}]
        lassign [lindex $rowlist $idx] ry orient start cursor endx rowxmin
        set off [expr {($cursor-$rowxmin) % 1120}]
        if {$off} { set cursor [expr {$cursor + 1120 - $off}] }
        # align cursor to site grid (1120 units) from interval start
        if {$cursor + $w <= $endx} {
            $inst setOrient $orient
            $inst setLocation $cursor $ry
            $inst setPlacementStatus FIRM
            lset rowlist $idx 3 [expr {$cursor + $w + $gap}]
            set ri [expr {$idx+1}]
            set done 1; incr placed
            set area [expr {$area + $w*[[$inst getMaster] getHeight]}]
            break
        }
    }
    if {!$done} { incr failed; puts "PACK151 FAIL [$inst getName] w=$w" }
}
puts "PACK151 placed $placed failed $failed cellarea_um2 [expr {$area/double($units*$units)}]"
# soft density-capped blockages over voids (hard blockage
# made DPL legalizer fail: 138 violations remain, measured attempt2)
if {$::env(MAXDENS) < 1.0} { foreach v $voids {
    lassign $v x1 y1 x2 y2
    set blk [odb::dbBlockage_create $block [expr {int($x1*$units)}] [expr {int($y1*$units)}] \
        [expr {int($x2*$units)}] [expr {int($y2*$units)}]]
    $blk setSoft
    $blk setMaxDensity $::env(MAXDENS)
} }
puts "PACK151 blockages now [llength [$block getBlockages]]"
write_db $::env(OUT_ODB)

# Mission151: PGA freed strips routing/decap only (no logic beside PGA
# inputs, PDN disconnected there): hard placement blockages.
foreach v {{654.5 380 716.3 721.1} {991.2 380 1053.0 721.1} {1327.9 380 1401.1 721.1}} {
    lassign $v x1 y1 x2 y2
    odb::dbBlockage_create $block [expr {int($x1*$units)}] [expr {int($y1*$units)}] [expr {int($x2*$units)}] [expr {int($y2*$units)}]
}
puts "PACK151 hard blockages over PGA strips added"
write_db $::env(OUT_ODB)
# Mission155: east PDN ring/finger placement keepout only.
# Hard placement blockage x2900-2920 (ring bands VDD 2909.84-2913.84,
# VSS 2915.84-2919.84 M4 inside core; east pad fingers M2).
# Rows/PDN untouched, unlike FP_OBSTRUCTION which cut rails (PSM up).
set blk155 [odb::dbBlockage_create $block [expr {int(2900*$units)}] [expr {int(380*$units)}] [expr {int(2920*$units)}] [expr {int(2920*$units)}]]
$blk155 setSoft
$blk155 setMaxDensity 0.0
puts "PACK155 east placement blockage added, blockages now [llength [$block getBlockages]]"
write_db $::env(OUT_ODB)
