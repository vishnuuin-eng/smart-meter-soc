load ws_cascode_1to4_flat
select top cell
expand
extract all
ext2spice -o caponly_pex.spice
extresist threshold 0
extresist minresist 0
extresist all
extresist stats
ext2spice extresist on
ext2spice rthresh 0
ext2spice -o r_pex.spice
puts "RPEX_DONE"
quit -noprompt
