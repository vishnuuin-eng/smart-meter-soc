load nmos_mirror_abba_flat
select top cell
expand
extract all
ext2spice -o caponly_pex.spice
extresist
ext2spice -o r_pex.spice
quit -noprompt
