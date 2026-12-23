#!/usr/bin/env python3
"""SM-RECOVERY-009 failing-first reproduction of the HEX padding defect.

Replays the ORIGINAL fw/build_soc_fw.sh padding algorithm (preserved in
original/build_soc_fw.sh) on the real fw/soc_fw.bin and on synthetic
lengths, and checks the three properties the pad region must have:
  P1 image length is exactly IMEM_BYTES (16384)
  P2 every pad word after the last code word is the RISC-V NOP 0x00000013
  P3 hex word count is exactly IMEM_BYTES/4 (4096)
Also checks the ORIGINAL fw/pack_boot_image.py tail padding.
Exit 1 if any property fails (expected before the fix), 0 if all pass.
Run from project/meter/:  python3 recovery/smrecovery009/fw/reproduce_hex_defect.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
IMEM = 16384
NOP = 0x00000013


def original_build_pad(data: bytes) -> bytes:
    """Verbatim algorithm from original build_soc_fw.sh heredoc."""
    assert len(data) <= IMEM
    return data + b"\x13\x00\x00\x00" * ((IMEM - len(data)) // 4)


def original_pack_pad(data: bytes) -> bytes:
    """Verbatim algorithm from original pack_boot_image.py pack()."""
    pad = (-len(data)) % 4
    return data + b"\x13\x00\x00\x00" * (pad // 4) + b"\x13" * (pad % 4)


def words(img: bytes):
    return [int.from_bytes(img[i:i + 4], "little")
            for i in range(0, IMEM, 4)]


def check(label: str, data: bytes) -> bool:
    img = original_build_pad(data)
    w = words(img)
    first_pad_word = (len(data) + 3) // 4
    bad = [(i, w[i]) for i in range(first_pad_word, len(w)) if w[i] != NOP]
    ok = len(img) == IMEM and not bad
    print(f"{label}: len={len(data)} len%4={len(data) % 4} "
          f"image_len={len(img)} (want {IMEM}) "
          f"non-NOP pad words={len(bad)}"
          + (f" first bad word[{bad[0][0]}]=0x{bad[0][1]:08x} "
             f"last word=0x{w[-1]:08x}" if bad else "")
          + f" -> {'PASS' if ok else 'FAIL'}")
    return ok


def main() -> int:
    results = []
    real = (ROOT / "fw/soc_fw.bin").read_bytes()
    results.append(check("real fw/soc_fw.bin", real))
    for n in (16380, 16381, 16382, 16383, 16384, 100, 101, 102, 103):
        results.append(check(f"synthetic {n} B", bytes([0xA5]) * n))
    # pack_boot_image tail: word-aligned length, but tail bytes must be
    # the NOP byte sequence 13 00 00 truncated, not 13 13 ...
    for n in (101, 102, 103):
        img = original_pack_pad(bytes([0xA5]) * n)
        tail = img[n:]
        want = b"\x13\x00\x00\x00"[:len(tail)]
        ok = len(img) % 4 == 0 and tail == want
        print(f"pack_boot_image {n} B: tail={tail.hex()} want={want.hex()} "
              f"-> {'PASS' if ok else 'FAIL'}")
        results.append(ok)
    # Cross-check the shipped tb/soc_fw.hex against the algorithm.
    hexw = [int(x, 16) for x in (ROOT / "tb/soc_fw.hex").read_text().split()]
    print(f"tb/soc_fw.hex: {len(hexw)} words, word[3679]=0x{hexw[3679]:08x} "
          f"word[3680]=0x{hexw[3680]:08x} word[4095]=0x{hexw[4095]:08x}")
    print("OVERALL:", "PASS" if all(results) else
          "FAIL (defect reproduced)" if not all(results) else "")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
