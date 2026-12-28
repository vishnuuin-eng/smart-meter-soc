tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../bg119_notchbuf.gds
load BG119_NOTCHBUF
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o bg119_magic_pex.spice
quit -noprompt
