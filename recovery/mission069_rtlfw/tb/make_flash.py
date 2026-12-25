#!/usr/bin/env python3
"""Build SPI flash images for tb_soc_full8 scenarios.
Test key only (candidate TB); production key = OTP provisioning."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fw"))
from pack_image2 import pack
KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")  # FIPS-197 ex.
FW = os.path.join(os.path.dirname(__file__), "..", "fw")
resident = open(os.path.join(FW, "resident.bin"), "rb").read()
payload = open(os.path.join(FW, "payload1.bin"), "rb").read()

def corrupt(b):
    b = bytearray(b); b[-1] ^= 0xFF; return bytes(b)

def emit(path, segments):
    with open(path, "w") as f:
        for addr, data in segments:
            f.write("@%x\n" % addr)
            for byte in data:
                f.write("%02x\n" % byte)

mode = sys.argv[1]
if mode == "big":  # Mission070: resident >4KB, main in bank1
    resident = open(os.path.join(FW, "resident_big.bin"), "rb").read()
bootA = pack("boot", resident, KEY, seq=2, abi=1)
bootB = pack("boot", resident, KEY, seq=1, abi=1)
ovl1 = pack("ovl", payload, KEY, seq=1, abi=1, slot_id=1)
ovl2bad = corrupt(pack("ovl", payload, KEY, seq=1, abi=1, slot_id=2))
if mode in ("normal", "big"):
    segs = [(0x000000, bootA), (0x020000, bootB),
            (0x0D1000, ovl1), (0x0D2000, ovl2bad)]
elif mode == "fallback":   # A corrupt MAC, B valid older
    segs = [(0x000000, corrupt(bootA)), (0x020000, bootB),
            (0x0D1000, ovl1), (0x0D2000, ovl2bad)]
elif mode == "bothbad":
    segs = [(0x000000, corrupt(bootA)), (0x020000, corrupt(bootB))]
elif mode == "wrongabi":   # overlay abi 2 vs resident abi 1
    segs = [(0x000000, bootA), (0x020000, bootB),
            (0x0D1000, pack("ovl", payload, KEY, seq=1, abi=2, slot_id=1)),
            (0x0D2000, ovl2bad)]
elif mode == "wrongslot":  # slot1 image carries slot_id 7
    segs = [(0x000000, bootA), (0x020000, bootB),
            (0x0D1000, pack("ovl", payload, KEY, seq=1, abi=1, slot_id=7)),
            (0x0D2000, ovl2bad)]
else:
    raise SystemExit("unknown mode")
emit(sys.argv[2], segs)
# expected payload accumulator
k = [0x11111111,0x22222222,0x33333333,0x44444444]
acc = 0x1234
for i in range(30000):
    acc = (acc + k[i & 3] + i) & 0xFFFFFFFF
print("expected_acc=%08x resident=%dB payload=%dB" %
      (acc, len(resident), len(payload)))
