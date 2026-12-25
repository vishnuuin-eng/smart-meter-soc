import unittest
from manifest import (build_manifest, parse_manifest, verify_load,
                      KIND_RESIDENT, KIND_OVERLAY)
RES = bytes(range(256)) * 4
OVL1 = b"\x01\x02\x03\x04" * 64
OVL2 = b"\xaa\xbb\xcc\xdd" * 32
class T(unittest.TestCase):
    def setUp(self):
        self.m = build_manifest(3, 2, RES, 0, {1:(OVL1,0), 2:(OVL2,4)})
    def test_roundtrip(self):
        abi, ver, e = parse_manifest(self.m)
        self.assertEqual((abi, ver), (2, 3)); self.assertEqual(len(e), 3)
    def test_good_loads(self):
        self.assertTrue(verify_load(self.m, KIND_RESIDENT, 0, RES, 0))
        self.assertTrue(verify_load(self.m, KIND_OVERLAY, 1, OVL1, 0))
        self.assertTrue(verify_load(self.m, KIND_OVERLAY, 2, OVL2, 4))
    def test_flash_swap_after_manifest_verify(self):
        evil = bytearray(OVL1); evil[10] ^= 1
        self.assertFalse(verify_load(self.m, KIND_OVERLAY, 1, bytes(evil), 0))
    def test_slot_substitution(self):
        self.assertFalse(verify_load(self.m, KIND_OVERLAY, 2, OVL1, 0))
        self.assertFalse(verify_load(self.m, KIND_OVERLAY, 9, OVL1, 0))
    def test_entry_and_length_binding(self):
        self.assertFalse(verify_load(self.m, KIND_OVERLAY, 2, OVL2, 0))
        self.assertFalse(verify_load(self.m, KIND_OVERLAY, 1, OVL1 + b"x", 0))
        self.assertFalse(verify_load(self.m, KIND_OVERLAY, 1, OVL1[:-4], 0))
    def test_version_covered_by_signed_bytes(self):
        m2 = build_manifest(4, 2, RES, 0, {1:(OVL1,0), 2:(OVL2,4)})
        self.assertNotEqual(self.m, m2)  # signer signs different bytes
    def test_truncated_and_duplicate(self):
        with self.assertRaises(ValueError): parse_manifest(self.m[:-1])
        with self.assertRaises(ValueError):
            parse_manifest(self.m + self.m[12:12+38])
    def test_oversize_rejected(self):
        with self.assertRaises(ValueError):
            build_manifest(1, 1, b"x"*5121, 0, {})
        with self.assertRaises(ValueError):
            build_manifest(1, 1, RES, 0, {1:(b"x"*3073,0)})
if __name__ == "__main__":
    unittest.main()
