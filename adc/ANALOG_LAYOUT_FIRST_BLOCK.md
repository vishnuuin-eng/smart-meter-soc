# Analog layout first block (5ax, part C)
Block: SC integrator-1 capacitor array Cs1=Cd1=2pF, Cf1=4pF (verified
schematic values, 5as). Tools: Magic 8.3.715 (~/workspace/tools/magic;
apt 8.3.105 cannot parse GF180 tech), PDK gf180mcuD via Ciel
354ca965b3ea7bc881dc849e27f00d1e1d7a2376, PCell gf180mcu::cap_mim_2p0fF
(carea 1.99 fF/um2, cperi 0.2383 fF/um). Script layout/make_cap_array.tcl,
log layout/cap_array_layout.log, GDS layout/cap_array.gds (not pushed:
binary; regenerate from script), extracted layout/cap_array_extracted.spice.
Result: Cs1/Cd1 31.6x31.6um = ~2.02 pF, Cf1 44.7x44.7um = ~4.02 pF,
ratio 1.993 (target 2.000, -0.35% -- trim w to 31.7um next iteration).
Magic DRC: 0 errors. Extraction: correct device type/sizes.
LVS: BLOCKED (no port labels/routing/common-centroid yet -- extracted
nets are floating internal nodes). PEX/post-layout sim: NOT DONE.
Area: caps ~0.004 mm2/ch for Int1 array; full 3ch cap arrays well inside
0.33 mm2 south keepout. Next: port labels + netgen LVS, dummy/common-
centroid array, then OTA layout. No full-chip analog layout started.
