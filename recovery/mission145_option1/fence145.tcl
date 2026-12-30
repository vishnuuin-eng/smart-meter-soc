# Mission145 Option1: fence slow/interface cells into analog voids.
# Selection: instances driving nets whose name carries slow/interface
# hierarchy (synthesis flattened inst names; net names preserved).
# LCD excluded (north/east pads; forcing south = long routes).
# Voids (um): above channels x380-1417 y1110-1190 (16um guard over
# channel top), above stack x1417-1810 y1000-1190 (35um guard over
# LDO/CLK/BIAS/POR stack top). Guards are in the obstruction split.
read_db $::env(IN_ODB)
set db [ord::get_db]
set block [[$db getChip] getBlock]
set units [$block getDefUnits]
puts "DEF units $units"
set region [odb::dbRegion_create $block "void_slow145"]
foreach {x1 y1 x2 y2} {380 1110 1417 1190  1417 1000 1810 1190} {
    odb::dbBox_create $region [expr {int($x1*$units)}] [expr {int($y1*$units)}] \
                   [expr {int($x2*$units)}] [expr {int($y2*$units)}]
}
$region setRegionType EXCLUSIVE
puts "region type=[$region getRegionType]"
set prefixes {u_core.u_adc_timing. u_core.u_droop. u_core.u_soc.u_rtc. \
              u_core.u_soc.u_uart. u_core.u_soc.u_spi. u_core.u_soc.u_relay.}
array set assigned {}
foreach net [$block getNets] {
    set nm [$net getName]
    set sel 0
    foreach p $prefixes { if {[string match "$p*" $nm]} { set sel 1; break } }
    if {!$sel} continue
    foreach iterm [$net getITerms] {
        if {[[$iterm getMTerm] getSigType] ne "SIGNAL"} continue
        if {[[$iterm getMTerm] getIoType] ne "OUTPUT"} continue
        set inst [$iterm getInst]
        if {[$inst isFixed]} continue
        set assigned([$inst getName]) 1
    }
}
set n 0
foreach name [array names assigned] {
    set inst [$block findInst $name]
    if {$inst eq "NULL"} continue
    $region addInst $inst
    incr n
}
puts "FENCE145 assigned $n instances to void_slow145"
write_db $::env(OUT_ODB)
