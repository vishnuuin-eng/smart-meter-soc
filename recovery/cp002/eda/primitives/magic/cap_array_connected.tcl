# CP002-07 cap-array rework: genuine connected, labelled macro.
# Golden: ../golden/cap_array_connected.spice (Cs/Cd 31.6, Cf 44.79 trim).
# Layout plan (execute/verify once magic restored; coordinates in magic
# internal units as in adc/layout/make_cap_array.tcl, 20 units/um approx --
# CONFIRM scale on first run from cap_array.mag transforms):
#  1. Common-centroid: Cf split 2x half-caps interleaved with Cs/Cd units
#     + dummy ring (dummy terminals tied to cs_bot). Unit-cap array preferred
#     over 3 dissimilar caps for matching; if unit array adopted, update
#     golden FIRST (parallel units) -- do not LVS against stale golden.
#  2. Routing: bottom plates (Metal4) and top plates (Metal5) strapped out
#     to 6 labelled ports cs_top/cs_bot/cd_top/cd_bot/cf_top/cf_bot with
#     via stacks; no floating plate, no shared hidden common.
#  3. Guard/substrate tie ring labelled SUB, tied per integrator common.
#  4. DRC (Magic + KLayout deck) 0, netgen LVS vs golden clean match
#     (no property errors), PEX plate-substrate + coupling reported,
#     extracted ratio Cf/Cs = 2.000 +/-0.1%.
# Skeleton below places trimmed caps; straps/labels added after terminal
# geometry inspection on first magic run (blocked CP002: libGLU missing).
load cap_array_conn
box 0 0 10 10
magic::gencell gf180mcu::cap_mim_2p0fF cs1 -spice w 31.6u l 31.6u
box 800 0 810 10
magic::gencell gf180mcu::cap_mim_2p0fF cd1 -spice w 31.6u l 31.6u
box 1600 0 1610 10
magic::gencell gf180mcu::cap_mim_2p0fF cf1 -spice w 44.79u l 44.79u
select top cell
expand
drc check
puts "CAP_ARRAY_CONN_SKELETON DRC_COUNT [drc count total] (straps/labels TODO first magic run)"
save cap_array_conn
gds write cap_array_conn.gds
quit -noprompt
