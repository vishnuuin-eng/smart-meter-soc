gds read cap_cc_int1_v2.gds
load cap_cc_int1_v2
select top cell
expand
drc check
puts "DRC_COUNT_BEGIN"
drc count
puts "DRC_COUNT_END"
extract all
ext2spice lvs
ext2spice -o cap_cc_int1_v2_lvs.spice
extract all
ext2spice default
ext2spice format ngspice
ext2spice cthresh 0
ext2spice scale off
ext2spice hierarchy on
ext2spice -o cap_cc_int1_v2_pex.spice
puts "CAP_CC_V2_DONE"
quit -noprompt
