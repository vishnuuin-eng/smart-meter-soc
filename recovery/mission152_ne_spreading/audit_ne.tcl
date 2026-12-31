read_db $::env(IN_ODB)
set db [ord::get_db]; set block [[$db getChip] getBlock]; set units [$block getDefUnits]
# module by output net hierarchy (flattened synth: driver net prefix)
array set modof {}
foreach net [$block getNets] {
  set nm [$net getName]
  set parts [split $nm .]
  if {[llength $parts]>=3 && [lindex $parts 1] eq "u_soc"} {set mod [join [lrange $parts 0 2] .]} elseif {[llength $parts]>=2} {set mod [join [lrange $parts 0 1] .]} else {set mod flat}
  foreach it [$net getITerms] {
    if {[[$it getMTerm] getIoType] ne "OUTPUT"} continue
    set inst [$it getInst]; set iname [$inst getName]
    if {![info exists modof($iname)]} { set modof($iname) $mod }
  }
}
array set cnt {}; array set area {}; array set necnt {}; array set nearea {}
array set grid {}; array set gridn {}
set totarea 0; set nearea_tot 0; set ne_n 0
foreach inst [$block getInsts] {
  if {![$inst isPlaced]} continue
  set m [$inst getMaster]; set mn [$m getName]
  if {[string match "*tap*" $mn] || [string match "*fill*" $mn] || [string match "*sram*" $mn] || [string match "gf180mcu_ocd_io*" $mn]} continue
  set bb [$inst getBBox]
  set cx [expr {([$bb xMin]+[$bb xMax])/2.0/$units}]; set cy [expr {([$bb yMin]+[$bb yMax])/2.0/$units}]
  set a [expr {[$m getWidth]*[$m getHeight]/double($units*$units)}]
  set totarea [expr {$totarea+$a}]
  set iname [$inst getName]
  set mod flat; if {[info exists modof($iname)]} {set mod $modof($iname)}
  incr cnt($mod); set area($mod) [expr {[expr {[info exists area($mod)] ? $area($mod) : 0}]+$a}]
  # grid 170um bins over core
  set gx [expr {int(($cx-380)/170)}]; set gy [expr {int(($cy-380)/170)}]
  set k "$gx,$gy"
  set grid($k) [expr {[expr {[info exists grid($k)] ? $grid($k) : 0}]+$a}]
  incr gridn($k)
  if {$cx>=2247 && $cy>=1785} {
    incr ne_n; set nearea_tot [expr {$nearea_tot+$a}]
    incr necnt($mod); set nearea($mod) [expr {[expr {[info exists nearea($mod)] ? $nearea($mod) : 0}]+$a}]
  }
}
puts "TOTAL stdcell area $totarea NE n $ne_n NE area $nearea_tot NE region area [expr {(2920-2247)*(2920-1785)}] NE occ [expr {$nearea_tot/((2920-2247)*(2920-1785))}]"
puts "MODULES by NE area:"
set rows {}
foreach mod [array names nearea] { lappend rows [list $nearea($mod) $mod $necnt($mod) $area($mod) $cnt($mod)] }
foreach r [lsort -real -decreasing -index 0 $rows] { puts "MOD [lindex $r 1] ne_area [format %.0f [lindex $r 0]] ne_n [lindex $r 2] tot_area [format %.0f [lindex $r 3]] tot_n [lindex $r 4]" }
puts "GRID 170um bins occ (cellarea/28900, uncorrected for macro/analog):"
for {set gy 14} {$gy>=0} {incr gy -1} {
  set line "y[expr {380+$gy*170}] "
  for {set gx 0} {$gx<15} {incr gx} {
    set k "$gx,$gy"; set v 0; if {[info exists grid($k)]} {set v [expr {$grid($k)/289.0}]}
    append line [format "%4.0f" $v]
  }
  puts $line
}
