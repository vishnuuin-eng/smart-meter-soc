#!/usr/bin/env python3
"""Generate/verify MANIFEST.sha256 for mission017/integration/.
Excludes MANIFEST.sha256 itself and __pycache__. Sorted paths.
Usage: generate_manifest.py [--verify] [dir]"""
import hashlib, pathlib, sys
d = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else \
    pathlib.Path(__file__).resolve().parent
verify = "--verify" in sys.argv
files = sorted(p for p in d.rglob("*") if p.is_file()
               and p.name != "MANIFEST.sha256"
               and "__pycache__" not in p.parts)
lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
         f"{p.relative_to(d)}" for p in files]
if verify:
    cur = (d / "MANIFEST.sha256").read_text().strip().splitlines()
    ok = cur == lines
    print("MANIFEST", "OK" if ok else "MISMATCH", len(lines), "files")
    sys.exit(0 if ok else 1)
(d / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
print("wrote", d / "MANIFEST.sha256", len(lines), "files")
