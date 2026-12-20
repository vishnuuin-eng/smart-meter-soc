#!/usr/bin/env python3
"""CP004 folded-resistor layout plan (calculation only; PCell generation
BLOCKED: magic/libGLU absent, env_check FULL FAIL).
Values from adc/bandgap.spice + bias_gen_lp.spice. Pitch/segment
assumptions labelled [assumption], not PDK rules."""
import math
# name, type, ohm/sq, length um, width um
res = [("XR1 bandgap PTAT", "ppolyf_u", 350, 114, 4),
       ("XR2 bandgap Vref", "ppolyf_u", 350, 1072, 4),
       ("XRpb feed", "ppolyf_u_1k", 1000, 2864, 4),
       ("XRnb feed", "ppolyf_u_1k", 1000, 3264, 4),
       ("XRseed startup", "ppolyf_u_1k", 1000, 8000, 4)]
SEG = 114.0   # [assumption] fold segment = XR1 length (ratio unit)
PITCH = 8.0   # [assumption] serpentine pitch um (4um poly + 4um gap)
print(f"{'resistor':22s} {'type':12s} {'sq':>7s} {'R_ohm':>9s} {'folds@114u':>10s} {'bbox_um':>16s} {'area_mm2':>9s}")
for name, typ, rs, L, W in res:
    sq = L / W; folds = math.ceil(L / SEG)
    bbox = (folds * PITCH, SEG)
    print(f"{name:22s} {typ:12s} {sq:7.1f} {sq*rs:9.0f} {folds:10d} "
          f"{bbox[0]:7.0f}x{bbox[1]:<7.0f} {bbox[0]*bbox[1]/1e6:9.5f}")
print("""
Ratio matching: R2/R1 = 1072/114 = 9.4035 length units -- NOT an integer
unit count, so exact common-centroid unit interdigitation of R1/R2 is
impossible at current trim; options: (a) re-trim R1 length so ratio is
integer (e.g. R1=119.1u -> 9.0 units, re-verify Icore/Vref/TC in
ngspice), (b) segmented R2 = 9x114u + 46u trim segment placed at array
centroid, R1 split 2x57u symmetric about centroid. (b) preserves the
verified electrical trim; gradient error then dominated by trim segment.
Feed/seed resistors are bias/startup only (no ratio): simple serpentine,
dummy end segments, keep away from bandgap core thermal gradient.
ppolyf_u_1k primitive itself is NOT yet DRC/LVS qualified (CP003 did
ppolyf_u 4x114 only) -- first layout task when Magic returns.""")
