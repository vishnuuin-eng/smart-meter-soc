# CP005 folded R2: ppolyf_u w4, snake nx10, segment l=110.33u calibrated
# so extracted r_length=1071.94u vs schematic 1072u (bend effect -2.9%
# at naive 107.2u segment, measured try_fold2/3/4.log).
proc addport {lab lay x y idx} {
    units internal
    box $x $y $x $y
    label $lab center $lay
    port make $idx
}
load res_fold_r2_src
units internal
box 0 0 100 100
magic::gencell gf180mcu::ppolyf_u dev -spice w 4u l 110.33u m 1 snake 1 nx 10
select top cell
expand
flatten res_fold_r2
load res_fold_r2
addport A polycontact 8500 156 1
addport B polycontact 450 156 2
addport SUB psubdiffcont 0 2000 3
select top cell
expand
drc check
drc count
save res_fold_r2
gds write res_fold_r2.gds
extract all
ext2spice default
ext2spice format ngspice
ext2spice cthresh 0
ext2spice scale off
ext2spice hierarchy on
ext2spice -o res_fold_r2_pex.spice
extract all
ext2spice lvs
ext2spice -o res_fold_r2_lvs.spice
puts "FOLD_R2_DONE"
quit -noprompt
