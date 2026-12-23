#!/usr/bin/env python3
"""Shared imem image padding (SM-RECOVERY-009).

Single source of truth for turning a firmware binary into (a) the
word-aligned boot-slot image packed by pack_boot_image.py and (b) the
full-size $readmemh hex image emitted by build_soc_fw.sh.

Padding rule: first complete the partially-filled final code word
with the leading bytes of the RISC-V NOP word 0x00000013 in
little-endian byte order (13 00 00), then append whole NOP words.
Every pad word is then exactly 0x00000013 for every firmware length
mod 4.  (The pre-fix build script appended whole NOP words without
first aligning, so a non-word-aligned binary produced a short image
whose pad words were byte-rotated NOPs, e.g. 0x00130000, ending in
0x00000000; pack_boot_image.py padded with 13 13 .. instead.)
"""
IMEM_BYTES = 16384
NOP_WORD = 0x00000013
NOP_BYTES = NOP_WORD.to_bytes(4, "little")  # b"\x13\x00\x00\x00"


def _pad_bytes(count: int) -> bytes:
    """First `count` bytes of the repeating NOP byte stream."""
    return (NOP_BYTES * (count // 4 + 1))[:count]


def pad_to_word(data: bytes) -> bytes:
    """Pad to a multiple of 4 bytes with NOP bytes (boot-slot image)."""
    return data + _pad_bytes((-len(data)) % 4)


def pad_to_imem(data: bytes, imem_bytes: int = IMEM_BYTES) -> bytes:
    """Pad to exactly `imem_bytes`; reject oversized firmware."""
    if imem_bytes % 4:
        raise ValueError(f"imem size {imem_bytes} is not word-aligned")
    if len(data) > imem_bytes:
        raise ValueError(
            f"firmware {len(data)} B exceeds {imem_bytes} B imem")
    # Align first (completing the partial final word with 13 00 ..),
    # then append whole NOP words.  A single repeating byte stream
    # from the unaligned offset would byte-rotate every pad word.
    img = pad_to_word(data)
    img += NOP_BYTES * ((imem_bytes - len(img)) // 4)
    assert len(img) == imem_bytes
    return img


def hex_words(img: bytes) -> list:
    """Little-endian 32-bit words of a word-aligned image, as ints."""
    if len(img) % 4:
        raise ValueError(f"image {len(img)} B is not word-aligned")
    return [int.from_bytes(img[i:i + 4], "little")
            for i in range(0, len(img), 4)]


def write_hex(img: bytes, path) -> int:
    """Write $readmemh word image (one %08x word per line)."""
    words = hex_words(img)
    with open(path, "w") as f:
        for w in words:
            f.write(f"{w:08x}\n")
    return len(words)
