load probe_cell
box 0 0 10 10
magic::gencell gf180mcu::nfet_03v3 u0 -spice w 10u l 1.5u m 1 nf 1 doports 0
select top cell
expand
drc check
drc count
foreach c [cellname list allcells] { if {[string match nfet_* $c]} { load $c; save } }
load probe_cell
save
quit -noprompt
