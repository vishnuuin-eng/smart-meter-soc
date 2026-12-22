load ws_cascode_1to4_flat
select top cell
expand
extract all
ext2spice -o ws_cascode_1to4_pex.spice
quit -noprompt
