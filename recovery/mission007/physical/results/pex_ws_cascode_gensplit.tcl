load ws_cascode_gensplit_flat
select top cell
expand
extract all
ext2spice -o ws_cascode_gensplit_cap_pex.spice
extresist threshold 0
extresist minresist 0
extresist all
ext2spice extresist on
ext2spice rthresh 0
ext2spice -o ws_cascode_gensplit_r_pex.spice
puts PEX_DONE
quit -noprompt
