tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../../../mission118_bg_complete/notchbuf/bg118_notchbuf.gds
load BG118_NOTCHBUF
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o bg118_magic_pex.spice
quit -noprompt
