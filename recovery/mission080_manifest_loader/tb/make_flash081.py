#!/usr/bin/env python3
"""Mission081 loader+gate integration flash image.

Resident 64 B pattern (i*3+1) and overlay slot3 48 B pattern
(i*5+2) match the signed manifest in tb_loader_gate.v /
tb_manifest_gate.v. The OLD overlay (i*5+9) carries a VALID
interim AES-CBC-MAC tag, same ABI/slot/length/entry: only
the manifest hash can reject it. Test key only.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..",
                                "mission069_rtlfw", "fw"))
from pack_image2 import pack
KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")  # FIPS-197 ex.
resident = bytes((i * 3 + 1) & 0xFF for i in range(64))
ovl_good = bytes((i * 5 + 2) & 0xFF for i in range(48))
ovl_old = bytes((i * 5 + 9) & 0xFF for i in range(48))
segs = [(0x000000, pack("boot", resident, KEY, seq=2, abi=1)),
        (0x0D1000, pack("ovl", ovl_good, KEY, seq=1, abi=1, slot_id=3)),
        (0x0D2000, pack("ovl", ovl_old, KEY, seq=1, abi=1, slot_id=3))]
with open(sys.argv[1], "w") as f:
    for addr, data in segs:
        f.write("@%x\n" % addr)
        for byte in data:
            f.write("%02x\n" % byte)
print("flash081 resident=64 ovl=48 old=48 (valid MAC)")
