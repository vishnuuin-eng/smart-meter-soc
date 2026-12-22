load diffpair_nmos_flat
select top cell
expand
extract all
ext2spice -o diffpair_nmos_cap_pex.spice
extresist threshold 0
extresist minresist 0
extresist all
ext2spice extresist on
ext2spice rthresh 0
ext2spice -o diffpair_nmos_r_pex.spice
puts PEX_DONE
quit -noprompt
