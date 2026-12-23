#!/usr/bin/env python3
"""SM-RECOVERY-009 unit tests for fw/imem_image.py + pack_boot_image.

Run from project/meter/:
  python3 -m unittest recovery.smrecovery009.fw.test_imem_image -v
  (or) python3 recovery/smrecovery009/fw/test_imem_image.py
"""
import binascii
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "fw"))
import imem_image as ii          # noqa: E402
import pack_boot_image as pb     # noqa: E402

NOP = 0x00000013


def pattern(n):
    return bytes((i * 37 + 11) & 0xFF for i in range(n))


class TestPadToWord(unittest.TestCase):
    def test_all_lengths_mod4(self):
        for n in range(0, 65):
            data = pattern(n)
            img = ii.pad_to_word(data)
            self.assertEqual(len(img) % 4, 0, n)
            self.assertEqual(img[:n], data, n)
            self.assertEqual(img[n:], b"\x13\x00\x00\x00"[:len(img) - n], n)

    def test_tail_word_is_nop_completed(self):
        # 6 code bytes: word1 = code[4],code[5],0x13,0x00 (LE)
        img = ii.pad_to_word(bytes([1, 2, 3, 4, 5, 6]))
        self.assertEqual(ii.hex_words(img), [0x04030201, 0x00130605])


class TestPadToImem(unittest.TestCase):
    def test_exact_length_all_mod4(self):
        for n in list(range(0, 33)) + [14716, 14717, 14718, 14719,
                                       16380, 16381, 16382, 16383, 16384]:
            img = ii.pad_to_imem(pattern(n))
            self.assertEqual(len(img), 16384, n)
            self.assertEqual(img[:n], pattern(n), n)
            w = ii.hex_words(img)
            self.assertEqual(len(w), 4096, n)
            for i in range((n + 3) // 4, 4096):
                self.assertEqual(w[i], NOP, (n, i))

    def test_oversized_rejected(self):
        for n in (16385, 16388, 32768):
            with self.assertRaises(ValueError):
                ii.pad_to_imem(pattern(n))

    def test_custom_size_and_unaligned_size(self):
        self.assertEqual(len(ii.pad_to_imem(pattern(5), 16)), 16)
        with self.assertRaises(ValueError):
            ii.pad_to_imem(pattern(5), 15)
        with self.assertRaises(ValueError):
            ii.pad_to_imem(pattern(17), 16)

    def test_empty_firmware_is_all_nop(self):
        self.assertTrue(all(w == NOP
                            for w in ii.hex_words(ii.pad_to_imem(b""))))


class TestHexWordsLE(unittest.TestCase):
    def test_little_endian_known_vector(self):
        self.assertEqual(ii.hex_words(bytes([0x13, 0, 0, 0])), [NOP])
        self.assertEqual(ii.hex_words(bytes([1, 2, 3, 4])), [0x04030201])
        self.assertEqual(ii.hex_words(b""), [])

    def test_unaligned_rejected(self):
        with self.assertRaises(ValueError):
            ii.hex_words(b"\x01\x02\x03")


class TestPackBootImage(unittest.TestCase):
    def test_all_mod4_tail_and_crc(self):
        for n in (0, 1, 2, 3, 4, 5, 14717, 14718, 14719, 14720):
            slot = pb.pack(pattern(n), seq=7)
            magic, length, seq, crc = slot[:4], *struct.unpack(
                "<III", slot[4:16])
            self.assertEqual(magic, b"SMET")
            self.assertEqual(length, (n + 3) // 4 * 4, n)
            self.assertEqual(seq, 7)
            self.assertEqual(slot[16:16 + n], pattern(n), n)
            self.assertEqual(slot[16 + n:],
                             b"\x13\x00\x00\x00"[:length - n], n)
            self.assertEqual(crc, binascii.crc32(slot[16:]) & 0xFFFFFFFF)

    def test_oversized_rejected(self):
        with self.assertRaises(SystemExit):
            pb.pack(pattern(16385), seq=1)


class TestRealFirmwareIdentity(unittest.TestCase):
    """Fixed hex must differ from preserved original only in pad words."""

    def test_real_bin(self):
        data = (ROOT / "fw/soc_fw.bin").read_bytes()
        self.assertEqual(len(data), 14718)
        img = ii.pad_to_imem(data)
        self.assertEqual(len(img), 16384)
        w = ii.hex_words(img)
        orig = [int(x, 16) for x in
                (Path(__file__).parent / "original/soc_fw.hex")
                .read_text().split()]
        self.assertEqual(len(orig), 4096)
        # words 0..3679 (incl. half-code tail word 3679) byte-identical
        self.assertEqual(w[:3680], orig[:3680])
        self.assertEqual(w[3679], 0x00138282)
        # pad words 3680..4095: was 0x00130000*415 + 0x00000000, now NOP
        self.assertTrue(all(x == 0x00130000 for x in orig[3680:4095]))
        self.assertEqual(orig[4095], 0)
        self.assertTrue(all(x == NOP for x in w[3680:]))
        # boot-slot image length agrees with hex code region (14720 B)
        self.assertEqual(len(pb.pack(data, 1)) - 16, 14720)
        self.assertEqual(img[:14720], pb.pack(data, 1)[16:])


if __name__ == "__main__":
    unittest.main(verbosity=2)
