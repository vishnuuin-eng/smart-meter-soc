load comp_rc
box 0 0 10 10
magic::gencell gf180mcu::cap_mim_2p0fF cdev -spice w 32u l 32u nx 1 ny 1
box 760 0 770 10
magic::gencell gf180mcu::ppolyf_u_1k rdev -spice w 2u l 25.84u m 1 snake 1 nx 4
select top cell
expand
box -40 -46 1020 -34
paint metal3
box -40 -70 1020 -58
paint metal3
box -40 -94 1020 -82
paint metal3
box -40 -118 1020 -106
paint metal3
box 34 -46 46 7
paint metal4
box 37 -43 43 -37
paint via3
box 314 314 326 326
paint metal4
box 317 317 323 323
paint via4
box 314 314 326 706
paint metal5
box 314 694 726 706
paint metal5
box 714 -70 726 706
paint metal5
box 717 -67 723 -61
paint via4
box 714 -70 726 -58
paint metal4
box 717 -67 723 -61
paint via3
box 798 14 810 24
paint metal1
box 801 16 807 22
paint m2c
box 800 -70 808 24
paint metal2
box 801 -67 807 -61
paint m3c
box 942 14 954 24
paint metal1
box 945 16 951 22
paint m2c
box 944 -94 952 24
paint metal2
box 945 -91 951 -85
paint m3c
box 870 -4 882 4
paint metal1
box 873 -3 879 3
paint m2c
box 872 -118 880 4
paint metal2
box 873 -115 879 -109
paint m3c
box -30 -88 -30 -88
label PG
port make
box -30 -40 -30 -40
label X
port make
box -30 -112 -30 -112
label VSS
port make
box -30 -64 -30 -64
label M
select top cell
expand
drc check
drc count
puts "RESULT comp_rc DRC_DONE"
foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c] || [string match cap_* $c]} { load $c; save } }
load comp_rc
save
load comp_rc
select top cell
expand
extract all
ext2spice lvs
ext2spice -o comp_rc_hier.spice
flatten comp_rc_flat
load comp_rc_flat
select top cell
expand
drc check
drc count
puts "RESULT comp_rc FLAT_DRC_DONE"
save
gds write comp_rc.gds
extract all
ext2spice -o comp_rc_pex.spice
ext2spice lvs
ext2spice -o comp_rc_lvs.spice
puts "RESULT comp_rc DONE"
quit -noprompt
