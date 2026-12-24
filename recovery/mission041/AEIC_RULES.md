# AEIC rules Mission041 (PARTIAL, not VERIFIED)
R41-1 nd-pole: UGB limited by pcas gate cap at na/no + ncasc gm; shrink pcas/widen ncasc before input widening (PM collapse). Evidence 9 candidates, holdout ranking I>H>G.
R41-2 CM static settle: 0.1% plateau at CM beyond PMOS range is static, not doublet; test in-range step + Cnb sweep falsifier.
R41-3 sampled noise: continuous noise << sampled; gm/UGB increase worsens aliasing; PGA must be BW-limited dedicated, same-OTA PGAx8 fails estimate.
Applicability GF180 folded-cascode SC OTA CM1.65 Cl3pF; counterexample unknown other PDK/topology.
