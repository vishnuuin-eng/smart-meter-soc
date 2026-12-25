#!/usr/bin/env python3
"""M087: pack real M086 resident+15 slots into SPI flash image.
Variants: normal | corrupt_pf | wrongabi_pf | fallback (resident A
MAC corrupt, B valid) | bothbad. TEST key only (TB otp_key)."""
import sys, os, pathlib
from concurrent.futures import ProcessPoolExecutor
REC = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REC / "mission069_rtlfw/fw"))
from pack_image2 import pack
KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
B = REC / "mission086_firmware/build"
SLOTS = {1:"get",2:"assoc",3:"set",4:"sec",5:"pf",6:"state",7:"crypto",
         8:"profile",9:"boot",10:"blk_parse",11:"blk_count",12:"blk_fetch",
         13:"blk_last4",14:"blk_encode",15:"frame"}
def job(t):
    kind, payload, seq, abi, sid = t
    return pack(kind, payload, KEY, seq=seq, abi=abi, slot_id=sid)
def corrupt(b):
    b = bytearray(b); b[-1] ^= 0xFF; return bytes(b)
if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]
    resident = (B / "resident.bin").read_bytes()
    jobs = [("boot", resident, 2, 1, 0), ("boot", resident, 1, 1, 0)] + \
           [("ovl", (B / f"slot_{n}.bin").read_bytes(), 1,
             2 if (mode == "wrongabi_pf" and i == 5) else 1, i)
            for i, n in sorted(SLOTS.items())]
    with ProcessPoolExecutor(max_workers=8) as ex:
        imgs = list(ex.map(job, jobs))
    bootA, bootB, slots = imgs[0], imgs[1], imgs[2:]
    if mode in ("fallback", "bothbad"): bootA = corrupt(bootA)
    if mode == "bothbad": bootB = corrupt(bootB)
    if mode == "corrupt_pf": slots[4] = corrupt(slots[4])  # slot 5 pf
    segs = [(0x000000, bootA), (0x020000, bootB)] + \
           [(0x0D0000 + 0x1000 * i, s) for i, s in enumerate(slots, 1)]
    with open(out, "w") as f:
        for addr, data in segs:
            f.write("@%x\n" % addr)
            for byte in data:
                f.write("%02x\n" % byte)
    print(f"mode={mode} resident={len(resident)}B slots=" +
          ",".join(f"{i}:{len(s)-32}" for i, s in enumerate(slots, 1)))
