# CP002-07 primitive layout generation (READY TO RUN once magic/libGLU restored).
# Run from a scratch dir: magic -dnull -noconsole -rcfile \
#   $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc make_primitives.tcl
# Each primitive: PCell (doports where supported) -> DRC -> GDS -> extract ->
# ext2spice lvs (LVS netlist) + ext2spice (PEX-ish, parasitics retained).
# FIRST-RUN CHECKS (cannot verify while magic blocked): confirm PCell port
# labels promote to top-cell extracted nodes; cap_mim has NO ports (5ax
# evidence) so cap_prim needs manual metal4/metal5 straps+labels after
# inspecting terminal geometry -- see cap_array_connected.tcl.
proc prim {cell gen params} {
    load $cell
    box 0 0 10 10
    magic::gencell gf180mcu::$gen dev -spice {*}$params
    select top cell
    expand
    drc check
    puts "PRIM $cell DRC_COUNT [drc count total]"
    save $cell
    gds write ${cell}.gds
    extract all
    ext2spice lvs
    ext2spice -o ${cell}_lvs.spice
    extract all
    ext2spice -o ${cell}_pex.spice
    puts "PRIM $cell DONE"
}
prim nfet_prim  nfet_03v3      {w 10u l 2u m 1 nf 1 doports 1}
prim pfet_prim  pfet_03v3      {w 10u l 2u m 1 nf 1 doports 1}
prim cap_prim   cap_mim_2p0fF  {w 31.6u l 31.6u}
prim res_prim   ppolyf_u       {w 4u l 114u m 1}
prim pnp_prim   pnp_10p00x10p00 {}
puts "PRIMITIVES_DONE"
quit -noprompt
