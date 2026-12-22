load probe
box 0 0 10 10
magic::gencell gf180mcu::nfet_03v3 u0 -spice w 10u l 1.5u m 1 nf 1 doports 0
box 100 400 110 410
magic::gencell gf180mcu::nfet_03v3 u1 -spice w 10u l 1.5u m 1 nf 1 doports 0
select cell u1
upsidedown
select top cell
expand
save
flatten probe_flat
load probe_flat
save
puts PROBE_DONE
quit -noprompt
