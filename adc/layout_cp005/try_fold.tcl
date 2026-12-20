load fold_src
units internal
box 0 0 100 100
magic::gencell gf180mcu::ppolyf_u dev -spice w 4u l 110.33u m 1 snake 1 nx 10
select top cell
expand
puts "FOLD_BBOX [box values]"
flatten res_fold_r2
load res_fold_r2
select top cell
expand
drc check
drc count
save res_fold_r2
gds write res_fold_r2.gds
extract all
ext2spice lvs
ext2spice -o res_fold_r2_lvs.spice
puts "FOLD_DONE"
quit -noprompt
