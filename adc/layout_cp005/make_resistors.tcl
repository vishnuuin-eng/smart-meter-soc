# CP005 resistor primitives via CP003 flatten+offset-label method.
proc addport {lab lay x y idx} {
    units internal
    box $x $y $x $y
    label $lab center $lay
    port make $idx
}
proc finish {cell} {
    select top cell
    expand
    drc check
    puts "PRIM $cell DRC:"
    drc count
    save $cell
    gds write ${cell}.gds
    extract all
    ext2spice default
    ext2spice format ngspice
    ext2spice cthresh 0
    ext2spice scale off
    ext2spice hierarchy on
    ext2spice -o ${cell}_pex.spice
    extract all
    ext2spice lvs
    ext2spice -o ${cell}_lvs.spice
    puts "PRIM $cell DONE"
}
proc prim {cell gen params ports} {
    load ${cell}_src
    units internal
    box 0 0 100 100
    magic::gencell gf180mcu::$gen dev -spice {*}$params
    select top cell
    expand
    flatten $cell
    load $cell
    foreach {lab lay x y idx} $ports { addport $lab $lay $x $y $idx }
    finish $cell
}
prim res1k_prim ppolyf_u_1k {w 4u l 114u m 1} {
    A polycontact 300 192 1  B polycontact 300 23124 2
    SUB psubdiffcont 0 1000 3}
puts "RESISTORS_DONE"
quit -noprompt
