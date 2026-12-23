#!/usr/bin/env python3
"""Pack a firmware binary into a boot_loader.v flash slot image (5aa).

Slot format (see rtl/boot_loader.v): 16 B little-endian header
  magic 'SMET', length bytes, sequence, CRC-32/IEEE of image
followed by the image bytes (padded to a multiple of 4 with the
RISC-V nop 0x00000013). Slot A flash offset 0x000000, slot B
0x020000; write the inactive slot with a higher seq for a safe
field update (DLMS image transfer writes the inactive slot, then
reboots; CRC failure falls back to the previous slot).

Usage:
  pack_boot_image.py fw.bin --seq 7 --slot B -o slot_b.bin
  pack_boot_image.py fw.bin --seq 7 --flash flash.bin   # 256 KB
      flash image with this slot placed, other slot left 0xFF
      (erased NOR), plus --hex flash.hex for $readmemh testbenches.
"""
import argparse
import binascii
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imem_image import pad_to_word

MAGIC = b"SMET"
SLOT_OFFSET = {"A": 0x000000, "B": 0x020000}
IMEM_BYTES = 16384


def pack(data: bytes, seq: int) -> bytes:
    if len(data) > IMEM_BYTES:
        sys.exit(f"firmware {len(data)} B exceeds {IMEM_BYTES} B imem")
    # SM-RECOVERY-009: NOP byte stream 13 00 00 truncated (the old
    # expression emitted 13 13 / 13 13 13 for pad 2 / 3, so the tail
    # word was not a NOP; length and CRC coverage were unaffected in
    # size but the CRC value changes vs pre-fix packed images).
    data = pad_to_word(data)
    if not 0 <= seq <= 0xFFFF:
        sys.exit("seq must fit 16 bits (boot_loader compares low 16)")
    crc = binascii.crc32(data) & 0xFFFFFFFF
    header = MAGIC + struct.pack("<III", len(data), seq, crc)
    return header + data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("firmware")
    ap.add_argument("--seq", type=int, default=1)
    ap.add_argument("--slot", choices="AB", default="A")
    ap.add_argument("-o", "--output", help="slot image output path")
    ap.add_argument("--flash", help="full 256 KB flash image output path")
    ap.add_argument("--hex", help="$readmemh byte-hex of the flash image")
    args = ap.parse_args()

    slot = pack(open(args.firmware, "rb").read(), args.seq)
    print(f"slot {args.slot}: seq={args.seq} image={len(slot) - 16} B "
          f"crc32=0x{struct.unpack('<I', slot[12:16])[0]:08x}")
    if args.output:
        open(args.output, "wb").write(slot)
    if args.flash or args.hex:
        flash = bytearray(b"\xff" * 0x40000)
        off = SLOT_OFFSET[args.slot]
        flash[off:off + len(slot)] = slot
        if args.flash:
            open(args.flash, "wb").write(flash)
        if args.hex:
            with open(args.hex, "w") as f:
                f.write("\n".join(f"{b:02x}" for b in flash) + "\n")


if __name__ == "__main__":
    main()
