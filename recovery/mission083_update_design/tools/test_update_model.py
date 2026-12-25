#!/usr/bin/env python3
import copy, unittest
from update_model import (Flash, PowerLoss, build_manifest, load_ok,
                          select, write_update, KIND_OVERLAY)

KEY = b"prototype-stub-key-not-production"
RES1, RES2 = b"resident-v1" * 10, b"resident-v2" * 10
OV1 = {1: b"overlay1-v1" * 8, 2: b"overlay2-v1" * 8}
OV2 = {1: b"overlay1-v2" * 8, 2: b"overlay2-v2" * 8}


def provisioned():
    """Side A active: sec=1 seq=10. Side B empty."""
    f = Flash()
    write_update(f, KEY, "B", 1, 10, 1, RES1, OV1)  # writes A
    return f


class TestSelection(unittest.TestCase):
    def test_same_sec_routine_update_selected(self):
        # Owner case 1: sec unchanged (no security fix), seq rises,
        # routine update on B must be picked, not ignored for A.
        f = provisioned()
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)
        side, m = select(f, KEY, fused_counter=1)
        self.assertEqual(side, "B")
        self.assertEqual((m["sec"], m["seq"]), (1, 11))
        self.assertTrue(load_ok(f, side, m, KIND_OVERLAY, 1))

    def test_alternate_write_side(self):
        f = provisioned()
        t1 = write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)
        side, _ = select(f, KEY, 1)
        t2 = write_update(f, KEY, side, 1, 12, 1, RES1, OV1)
        self.assertEqual((t1, t2), ("B", "A"))
        self.assertEqual(select(f, KEY, 1)[0], "A")

    def test_security_bump_wins(self):
        f = provisioned()
        write_update(f, KEY, "A", 2, 11, 1, RES2, OV2)
        self.assertEqual(select(f, KEY, 1)[0], "B")

    def test_rollback_rejected_despite_high_seq(self):
        # Replay: old sec with forged-looking high seq is signed
        # here to isolate the rule: sec < fused rejects outright.
        f = provisioned()
        write_update(f, KEY, "A", 0, 9999, 1, RES2, OV2)
        side, m = select(f, KEY, fused_counter=1)
        self.assertEqual(side, "A")

    def test_tampered_seq_fails_signature(self):
        f = provisioned()
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)
        blob = bytearray(f.manifest["B"])
        blob[12] ^= 0xFF          # update_seq field, unauthenticated edit
        f.manifest["B"] = bytes(blob)
        self.assertEqual(select(f, KEY, 1)[0], "A")

    def test_exact_tie_goes_a(self):
        f = provisioned()
        write_update(f, KEY, "A", 1, 10, 1, RES2, OV2)
        self.assertEqual(select(f, KEY, 1)[0], "A")

    def test_manifest_copied_to_wrong_sector_rejected(self):
        f = provisioned()
        f.manifest["B"] = f.manifest["A"]   # set_id mismatch
        f.images["B"] = dict(f.images["A"])
        side, m = select(f, KEY, 1)
        self.assertEqual(side, "A")

    def test_cross_set_overlay_mixing_fails(self):
        f = provisioned()
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)
        side, m = select(f, KEY, 1)
        f.images["B"][(KIND_OVERLAY, 1)] = OV1[1]  # old overlay in new set
        self.assertFalse(load_ok(f, side, m, KIND_OVERLAY, 1))


class TestPowerLoss(unittest.TestCase):
    def test_power_loss_every_step(self):
        # Owner case 2: cut between any writes incl. between
        # overlay writes. Result must be old set complete OR new
        # set complete, never mixed, never unbootable.
        base = provisioned()
        # steps: erase, resident, ov1, ov2, manifest = 5
        for cut in range(0, 7):
            f = copy.deepcopy(base)
            try:
                write_update(f, KEY, "A", 1, 11, 1, RES2, OV2,
                             fail_after_step=cut)
            except PowerLoss:
                pass
            got = select(f, KEY, fused_counter=1)
            self.assertIsNotNone(got, f"cut={cut} unbootable")
            side, m = got
            expect = OV1 if side == "A" else OV2
            for slot in (1, 2):
                self.assertTrue(
                    load_ok(f, side, m, KIND_OVERLAY, slot),
                    f"cut={cut} side={side} slot={slot} mixed/broken")
                self.assertEqual(
                    f.images[side][(KIND_OVERLAY, slot)], expect[slot])

    def test_torn_manifest_falls_back(self):
        f = provisioned()
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)
        f.manifest["B"] = f.manifest["B"][:40]   # torn commit write
        side, m = select(f, KEY, 1)
        self.assertEqual(side, "A")
        self.assertTrue(load_ok(f, side, m, KIND_OVERLAY, 2))

    def test_active_set_never_written(self):
        f = provisioned()
        before = copy.deepcopy(f.images["A"])
        man_before = f.manifest["A"]
        for cut in range(0, 6):
            g = copy.deepcopy(f)
            try:
                write_update(g, KEY, "A", 1, 11, 1, RES2, OV2,
                             fail_after_step=cut)
            except PowerLoss:
                pass
            self.assertEqual(g.images["A"], before)
            self.assertEqual(g.manifest["A"], man_before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
