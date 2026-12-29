# Mission126 — Deep audit + integration AMPIC/gmid/pygmid, GF180 qualify (no push)

## Verdicts
- **AMPIC (personal, stale 2022, Transistor_sizing empty): REJECT.** AMPICLab active: AMPICBench CC BY-NC 4.0 — clean-room pattern only, never vendor into commercial smart-meter/AEIC product; spec2si-flowkit Apache-2.0 adapt governance/status/drift-gate; cdl_gen MIT adapt l/w_f/n_f+techmap concept (Cadence-only); rapidpassives AGPL reject copy; ALIGN/OpenFASOC-gLayout/cicpy evaluate UPSTREAM not forks; no-licence repos reference only. No GF180 sizing/layout agent released; OPERA paper only.
- **medwatt/gmid Mosplot @6c4c5e1 Apache-2.0: ADOPT pinned+wrapped pilot.** ngspice/HSPICE/Spectre LUT gen, expression lookup, residual-equation multicorner optimizer (CMA-ES+SLSQP, knob roles op/geom/external, W derived never knob), 25 topologies. Risks: no releases, API rewritten, bus-factor1, soft objective no feasibility cert, no noise/mismatch/finger/layout, Spectre-default netlist, .npz pickle trust, deps unverified (cma/numba).
- **dreoilin/pygmid @a956398 Apache-2.0: ADOPT pinned+wrapped oracle.** Murmann Lookup/lookupVGS/EKV, golden MATLAB tests. Risks: Spectre-only sweep (no ngspice GF180 gen), PyPI 1.2.12 stale vs main, silent extrapolation/[]/NaN->0, METHOD ignored #37, EKV/noise untested, pickle trust, unpinned deps.

## Integration done (original code, no upstream copy)
`src/gf180_agents.py`: pygmid-style Lookup, Mosplot-style residual sizing size_role() multicorner (ID=gm/(gm/ID), W per corner, design W=worst), AMPIC-style ROLE_FENCE per role, finger_plan() layout bridge (finger<=10um model bin). Backend our CP008 GF180 LUT 40,986pts (nfet/pfet_03v3 tt/ss/ff, L0.5-8, Vds0.2-3.3, Vsb0 T27) with typed abstention preserved — fixes pygmid silent extrapolation by construction.
Qualification: CP008 holdout 240pts gm/ID p95 0.40%, ID p95 2.43%, inverse Vgs p95 3.74mV (prior evidence). Mission126 tests 4/4 PASS: inverse lookup, abstain out-of-range+role fence, multicorner sizing input gm382uS gm/ID12 L2 -> ID31.8uA W typ214.9/ss238.3/ff193.6um design238.3um Vdsat~0.12V, fingers 225um->m>=23.
Limits: T27/Vsb0 only, no flicker/mismatch/temp/fs-sf in LUT, ngspice verify candidate mandatory, Mosplot/pygmid not yet installed/pinned in env (next pilot), AMPICBench not used.

## Next
Pin Mosplot+pygmid in isolated env, exporter canonical LUT->both formats, cross-check lookup vs ngspice, one OTA sizing A/B vs our solver, spec2si governance adapt. No push, production HOLD.
