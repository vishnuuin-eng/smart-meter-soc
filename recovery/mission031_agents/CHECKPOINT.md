# Mission031 agents reimagined
15 working agents: spec, topology, sizing, noise_mismatch, simulation, floorplan, matching, cell, routing, power, parasitic, drc_lvs, ppa, audit, learning.
Test on clean OTA sizing029: ALL PASS 15/15, matching centroid, routing funnel, audit mutation reject.
Layout agents now exist as decision modules (floorplan signal-flow, ABBA matching, finger cell, routing layers, power IR, parasitic budget) — Level1 decision, not yet GDS generation. Next: ALIGN/glayout backend evaluation + Magic/KLayout cell generation.
Capability honest: schematic Level2, layout Level1. Production HOLD, blockers unchanged.
