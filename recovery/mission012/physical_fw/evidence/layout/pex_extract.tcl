load chop_sw_array_flat
select top cell
expand
extract all
ext2spice -o chop_sw_array_pex.spice
quit -noprompt
