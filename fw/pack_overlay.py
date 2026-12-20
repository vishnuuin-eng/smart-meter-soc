#!/usr/bin/env python3
"""Pack an overlay payload binary into a flash image (5bd).
Usage: pack_overlay.py payload.bin overlay.img [entry_off]
Write overlay.img at flash offset 0x0C4000 (one 4 KB sector).
Payload must be linked at 0x4C00 and <= 1024 B (fw/overlay.h)."""
import binascii, struct, sys
payload = open(sys.argv[1], "rb").read()
entry = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
assert 0 < len(payload) <= 1024, f"payload {len(payload)} B > 1024"
assert entry < len(payload) and entry % 2 == 0
hdr = b"OVL1" + struct.pack("<III", len(payload),
                             binascii.crc32(payload) & 0xFFFFFFFF, entry)
open(sys.argv[2], "wb").write(hdr + payload)
print(f"overlay.img: {len(payload)} B payload, entry +{entry}, "
      f"crc32 {binascii.crc32(payload) & 0xFFFFFFFF:08x}, flash @0x0C4000")
