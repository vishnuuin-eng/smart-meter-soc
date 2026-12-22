load single
box 0 0 10 10
magic::gencell gf180mcu::nfet_03v3 u0 -spice w 10u l 1.5u m 1 nf 1 doports 0
select top cell
expand
flatten single_flat
load single_flat
save
gds write single.gds
puts SINGLE_DONE
quit -noprompt
