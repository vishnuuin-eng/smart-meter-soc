tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read rc_test062.gds
load RC_TEST062
select top cell
extract do resistance
extract all
extresist threshold 1
extresist minresist 1
extresist force A
extresist force B
extresist tolerance 0
extresist mindelay 0
extresist all
ext2spice extresist on
ext2spice cthresh 0.01
ext2spice rthresh 1
ext2spice -o rc_test2.spice
quit -noprompt
