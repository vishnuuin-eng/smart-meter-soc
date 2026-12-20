# CP003-07 fresh-load Magic DRC per cell (generation-session drc check is
# incremental/silent; loading from disk forces a full check + count line).
foreach cell {nfet_prim pfet_prim cap_prim res_prim pnp_prim cap_array_conn} {
    load $cell
    select top cell
    expand
    puts "VERIFY_DRC $cell"
    drc check
    drc count
}
puts "VERIFY_DRC_DONE"
quit -noprompt
