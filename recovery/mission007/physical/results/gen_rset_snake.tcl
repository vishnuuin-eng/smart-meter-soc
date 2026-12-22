load rset_snake
box 0 0 10 10
magic::gencell gf180mcu::ppolyf_u dev -spice w 4u l 36.7u m 1 snake 1 nx 4
select top cell
expand
box -40 -46 420 -34
paint metal3
box -40 -70 420 -58
paint metal3
box 50 14 62 24
paint metal1
box 53 16 59 22
paint m2c
box 52 -46 60 24
paint metal2
box 52 -46 60 -34
paint metal2
box 53 -43 59 -37
paint m3c
box 314 14 326 24
paint metal1
box 317 16 323 22
paint m2c
box 316 -70 324 24
paint metal2
box 316 -70 324 -58
paint metal2
box 317 -67 323 -61
paint m3c
box 182 -4 194 4
paint metal1
box 185 -3 191 3
paint m2c
box 184 -70 192 4
paint metal2
box 185 -67 191 -61
paint m3c
box -30 -40 -30 -40
label X
port make
box -30 -64 -30 -64
label VSS
port make
select top cell
expand
drc check
drc count
puts "RESULT rset_snake DRC_DONE"
foreach c [cellname list allcells] { if {[string match nfet_* $c] || [string match pfet_* $c] || [string match ppolyf_* $c]} { load $c; save } }
load rset_snake
save
load rset_snake
select top cell
expand
extract all
ext2spice lvs
ext2spice -o rset_snake_hier.spice
flatten rset_snake_flat
load rset_snake_flat
select top cell
expand
drc check
drc count
puts "RESULT rset_snake FLAT_DRC_DONE"
save
gds write rset_snake.gds
extract all
ext2spice -o rset_snake_pex.spice
ext2spice lvs
ext2spice -o rset_snake_lvs.spice
puts "RESULT rset_snake DONE"
quit -noprompt
