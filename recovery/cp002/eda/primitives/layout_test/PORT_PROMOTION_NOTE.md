Magic primitive generation (layout_test/): all 5 PCells DRC 0 (Magic),
extracted device/params correct. Top-level port promotion NOT achieved:
extracted top subckts have zero/floating ports (cap/pfet/pnp/res) or
dev/D-style nodes (nfet). Flatten+label+port make attempts: only bulk
promoted; metal1 straps shorted terminals. Next: correct label layer/
port semantics or via-stack straps on upper metal avoiding diff/poly/
substrate ring, per-primitive terminal coordinates from .mag labels.
KLayout 0.30.9 deck: 6-7 density-only violations per isolated primitive
(M*.4/MT.3/DCF/PL.8), no spacing/geometry violations; density is a
die/block-level fill requirement, not primitive geometry failure.
