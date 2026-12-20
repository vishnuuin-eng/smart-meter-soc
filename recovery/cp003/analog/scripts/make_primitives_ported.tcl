# CP003-07 primitive port-promotion correction.
# Root cause (CP002): PCell placed hierarchically; subcell port labels do
# not promote to top extracted ports, and cap_mim PCell has no ports at all.
# Fix proven CP003: flatten PCell into top cell, add NEW labels offset from
# the flattened dev.* labels (port make requires exactly one label under
# box), then `port make <idx>` per terminal. Coordinates are Magic internal
# units (200/um; magscale 1 10) taken from CP002 flattened geometry.
# Run from output dir: magic -dnull -noconsole -rcfile \
#   $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc this.tcl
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
    puts "PRIM $cell DRC_DONE"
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
# Port order matches cp002 golden netlists (lowercase there; netgen is
# case-insensitive for names, verified by LVS harness).
prim nfet_prim nfet_03v3 {w 10u l 2u m 1 nf 1 doports 1} {
    D ndiffc 138 1000 1  G polycontact 300 2206 2
    S ndiffc 642 1000 3  B psubdiffcont 390 0 4}
prim pfet_prim pfet_03v3 {w 10u l 2u m 1 nf 1 doports 1} {
    D pdiffc 138 1000 1  G polycontact 300 2206 2
    S pdiffc 642 1000 3  B nsubdiffcont 390 0 4}
# Cap: TOP = metal5 plate; BOT = metal4 frame/east strip node.
prim cap_prim cap_mim_2p0fF {w 31.6u l 31.6u} {
    TOP metal5 1000 1000 1  BOT metal4 60 3000 2}
prim res_prim ppolyf_u {w 4u l 114u m 1} {
    A polycontact 300 192 1  B polycontact 300 23124 2
    SUB psubdiffcont 0 1000 3}
# PNP is a fixed PDK cell, not a PCell: flattening it loses marker layers
# and introduces KLayout PP.5dii x4 (measured CP003). Keep hierarchical;
# via-stack straps south: C on metal1, B via1->metal2, E via1/metal2/
# via2->metal3 (crosses B/C rings on upper metal, no shorts).
proc paintbox {lay x1 y1 x2 y2} {
    units internal; box $x1 $y1 $x2 $y2; paint $lay
}
load pnp_prim
units internal
box 0 0 100 100
magic::gencell gf180mcu::pnp_10p00x10p00 dev -spice
paintbox metal1 900 -400 1100 100
paintbox via1 1400 150 1600 230
paintbox metal2 1400 -400 1600 230
paintbox via1 1900 1900 2100 2100
paintbox metal2 1900 1900 2100 2100
paintbox via2 1920 1920 2080 2080
paintbox metal3 1900 -400 2100 2100
addport C metal1 1000 -200 1
addport B metal2 1500 -200 2
addport E metal3 2000 -200 3
finish pnp_prim
puts "PRIMITIVES_PORTED_DONE"
quit -noprompt
