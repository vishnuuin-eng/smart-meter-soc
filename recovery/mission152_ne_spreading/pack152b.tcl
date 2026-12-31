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
set voids {{2745 395 2915 1175}}
# select slow/interface drivers by net hierarchy
set prefixes {u_core.u_droop.}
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
puts "PACK152B selected [array size sel] slow/interface instances"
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
puts "PACK152B obstacles in voids: [llength $obstacles]"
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
puts "PACK152B row intervals: [llength $rowlist]"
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
    if {!$done} { incr failed; puts "PACK152B FAIL [$inst getName] w=$w" }
}
puts "PACK152B placed $placed failed $failed cellarea_um2 [expr {$area/double($units*$units)}]"

# Mission152 hard NE strip blockages (spreading only, no logic change)
foreach v {{2400 1850 2420 2920} {2570 1850 2590 2920} {2740 1850 2760 2920} {2247 2380 2920 2400}} {
    lassign $v x1 y1 x2 y2
    odb::dbBlockage_create $block [expr {int($x1*$units)}] [expr {int($y1*$units)}] [expr {int($x2*$units)}] [expr {int($y2*$units)}]
    puts "PACK152B hard NE strip $v"
}
puts "PACK152B blockages now [llength [$block getBlockages]]"
write_db $::env(OUT_ODB)
