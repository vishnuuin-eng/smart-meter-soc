# CP003-07 connected cap-array macro (bounded, not common-centroid unit
# array: golden stays 3 caps Cs/Cd 31.6um, Cf 44.79um trim for ratio
# 2.000; unit-array/common-centroid is a later matching upgrade that must
# update golden first). Placement (um): Cs (0,10) Cd (40,10) Cf (80,10);
# cell bbox ~118 x 55.9 um. Straps after flatten, internal units 200/um:
#  TOP plate (metal5): south strap x=origin+10..12um, y=0..12um.
#  BOT plate (metal4): east-strip tap -> east strap y=origin+25..27um
#    (absolute y 35..37um) -> south strap x=origin+36..38um, y=0..37um.
#    (Cf origin 80: east strip at 113.25um, strap x 116..118um.)
# Ports on south edge: cs_top cs_bot cd_top cd_bot cf_top cf_bot.
proc strap {lay x1 y1 x2 y2} {
    units internal
    box [expr {int($x1*200)}] [expr {int($y1*200)}] \
        [expr {int($x2*200)}] [expr {int($y2*200)}]
    paint $lay
}
proc addport {lab lay x y idx} {
    units internal
    box [expr {int($x*200)}] [expr {int($y*200)}] \
        [expr {int($x*200)}] [expr {int($y*200)}]
    label $lab center $lay
    port make $idx
}
load cap_array_conn_src
units internal
foreach {inst ox w} {cs1 0 31.6 cd1 40 31.6 cf1 80 44.79} {
    box [expr {int($ox*200)}] 2000 [expr {int($ox*200)+100}] 2100
    magic::gencell gf180mcu::cap_mim_2p0fF $inst -spice w ${w}u l ${w}u
}
select top cell
expand
flatten cap_array_conn
load cap_array_conn
foreach {ox top bot tidx bidx} {0 cs_top cs_bot 1 2  40 cd_top cd_bot 3 4  80 cf_top cf_bot 5 6} {
    strap metal5 [expr {$ox+10}] 0 [expr {$ox+12}] 12
    strap metal4 [expr {$ox+33}] 35 [expr {$ox+38}] 37
    strap metal4 [expr {$ox+36}] 0 [expr {$ox+38}] 37
    addport $top metal5 [expr {$ox+11}] 1 $tidx
    addport $bot metal4 [expr {$ox+37}] 1 $bidx
}
select top cell
expand
drc check
save cap_array_conn
gds write cap_array_conn.gds
extract all
ext2spice default
ext2spice format ngspice
ext2spice cthresh 0
ext2spice scale off
ext2spice hierarchy on
ext2spice -o cap_array_conn_pex.spice
extract all
ext2spice lvs
ext2spice -o cap_array_conn_lvs.spice
puts "CAP_ARRAY_CONN_DONE"
quit -noprompt
