load nmos_mirror_abba_flat
select top cell
expand
extract all
ext2spice -o nmos_mirror_abba_pex.spice
quit -noprompt
