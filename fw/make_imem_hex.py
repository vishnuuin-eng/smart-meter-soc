#!/usr/bin/env python3
"""Emit tb/soc_fw.hex ($readmemh imem image) from fw/soc_fw.bin.

Usage: make_imem_hex.py <fw.bin> <out.hex> [--imem-bytes N]
Pads with RISC-V NOP words to exactly the imem size (default 16 KB)
via imem_image.pad_to_imem; oversized firmware is rejected.  Split out
of build_soc_fw.sh (SM-RECOVERY-009) so the padding is unit-testable;
the previous inline version mis-padded non-word-aligned binaries.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imem_image import IMEM_BYTES, pad_to_imem, write_hex


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("firmware")
    ap.add_argument("output")
    ap.add_argument("--imem-bytes", type=int, default=IMEM_BYTES)
    args = ap.parse_args()
    data = open(args.firmware, "rb").read()
    try:
        img = pad_to_imem(data, args.imem_bytes)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    reserve = args.imem_bytes - len(data)
    print(f"imem reserve: {reserve} B "
          f"({100.0 * reserve / args.imem_bytes:.1f}% of "
          f"{args.imem_bytes // 1024} KB; "
          f"CP002-06 target >= 1639 B / image <= 14745 B)")
    n = write_hex(img, args.output)
    assert len(img) == args.imem_bytes and n == args.imem_bytes // 4
    print(f"{args.output}: {len(img)} bytes image ({n} words), "
          f"code+rodata+data-load = {len(data)} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
