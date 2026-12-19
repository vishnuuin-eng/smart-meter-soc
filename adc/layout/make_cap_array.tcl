load cap_array
box 0 0 10 10
magic::gencell gf180mcu::cap_mim_2p0fF cs1 -spice w 31.6u l 31.6u
box 800 0 810 10
magic::gencell gf180mcu::cap_mim_2p0fF cd1 -spice w 31.6u l 31.6u
box 1600 0 1610 10
magic::gencell gf180mcu::cap_mim_2p0fF cf1 -spice w 44.7u l 44.7u
select top cell
expand
drc check
drc count
save cap_array
gds write cap_array.gds
extract all
ext2spice lvs
ext2spice -o cap_array_extracted.spice
puts "LAYOUT_DONE"
quit -noprompt
