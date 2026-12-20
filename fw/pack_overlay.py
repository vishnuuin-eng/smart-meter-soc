#!/usr/bin/env python3
"""Pack an overlay payload binary into a flash image (5bd/5be).
Usage: pack_overlay.py payload.bin overlay.img [entry_off]
Write the DLMS image at flash 0x0C4000 and the BOOT image at
0x0C4800 (two 2 KB slots in one 4 KB sector, fw/overlay.h).
Payload must be linked at 0x4C00 and <= 1024 B."""
import binascii, struct, sys
payload = open(sys.argv[1], "rb").read()
entry = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
assert 0 < len(payload) <= 1024, f"payload {len(payload)} B > 1024"
assert entry < len(payload) and entry % 2 == 0
hdr = b"OVL1" + struct.pack("<III", len(payload),
                             binascii.crc32(payload) & 0xFFFFFFFF, entry)
open(sys.argv[2], "wb").write(hdr + payload)
print(f"{sys.argv[2]}: {len(payload)} B payload, entry +{entry}, "
      f"crc32 {binascii.crc32(payload) & 0xFFFFFFFF:08x}")
