#!/usr/bin/env python3
import copy, unittest
from recovery_model import (boot, burn_after_boot_success,
                            refresh_second_side, set_fully_intact)
from update_model import Flash, load_ok, write_update, KIND_OVERLAY, KIND_RESIDENT

KEY = b"prototype-stub-key-not-production"
RES1, RES2 = b"resident-v1" * 10, b"resident-v2" * 10
OV1 = {1: b"overlay1-v1" * 8, 2: b"overlay2-v1" * 8}
OV2 = {1: b"overlay1-v2" * 8, 2: b"overlay2-v2" * 8}


def provisioned():
    f = Flash()
    write_update(f, KEY, "B", 1, 10, 1, RES1, OV1)  # A: sec1 seq10
    return f


class TestBurnOnlyBooted(unittest.TestCase):
    def test_fallback_boot_burns_booted_sec_not_newer(self):
        # Owner probe 1: B sec2 resident corrupt, A sec1 boots.
        # Burn must target 1, not rom_verifier's last-start latch (2).
        f = provisioned()
        write_update(f, KEY, "A", 2, 11, 1, RES2, OV2)   # B sec2
        f.images["B"][(KIND_RESIDENT, 0)] = b"corrupt" * 10
        booted = boot(f, KEY, fused_counter=1)
        self.assertEqual((booted["side"], booted["sec"]), ("A", 1))
        self.assertEqual(booted["burn_target"], 1)
        counter = burn_after_boot_success(1, booted)
        self.assertEqual(counter, 1)
        # Next boot still works: not bricked.
        self.assertEqual(boot(f, KEY, counter)["side"], "A")

    def test_old_rule_counterfactual_bricks(self):
        # Negative control: burning last-verified sec (2) while A
        # booted rejects A next boot and B resident is corrupt.
        f = provisioned()
        write_update(f, KEY, "A", 2, 11, 1, RES2, OV2)
        f.images["B"][(KIND_RESIDENT, 0)] = b"corrupt" * 10
        self.assertIsNotNone(boot(f, KEY, 1))
        self.assertIsNone(boot(f, KEY, fused_counter=2))  # brick

    def test_security_update_then_refresh_restores_fallback(self):
        # B sec2 boots, burn to 2, old A sec1 rejected forever.
        # FW refreshes A at same sec2; then B corrupt -> A boots.
        f = provisioned()
        write_update(f, KEY, "A", 2, 11, 1, RES2, OV2)
        booted = boot(f, KEY, 1)
        self.assertEqual(booted["side"], "B")
        counter = burn_after_boot_success(1, booted)
        self.assertEqual(counter, 2)
        f.images["B"][(KIND_RESIDENT, 0)] = b"corrupt" * 10
        self.assertIsNone(boot(f, KEY, counter))  # no fallback yet
        f.images["B"][(KIND_RESIDENT, 0)] = RES2
        booted = boot(f, KEY, counter)
        target = refresh_second_side(f, KEY, booted, RES2, OV2, 12)
        self.assertEqual(target, "A")
        f.images["B"][(KIND_RESIDENT, 0)] = b"corrupt" * 10
        booted2 = boot(f, KEY, counter)
        self.assertEqual((booted2["side"], booted2["sec"]), ("A", 2))


class TestBadOverlayFallback(unittest.TestCase):
    def test_bad_overlay_in_winner_falls_back_at_boot(self):
        # Owner probe 2: one overlay corrupt in B. Boot must not
        # select B and fail that overlay on every load; A boots.
        f = provisioned()
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)   # B winner
        f.images["B"][(KIND_OVERLAY, 1)] = b"corrupt" * 8
        booted = boot(f, KEY, 1)
        self.assertEqual(booted["side"], "A")
        for slot in (1, 2):
            self.assertTrue(load_ok(f, "A", booted["manifest"],
                                    KIND_OVERLAY, slot))

    def test_runtime_corruption_caught_on_reboot(self):
        f = provisioned()
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)
        self.assertEqual(boot(f, KEY, 1)["side"], "B")
        f.images["B"][(KIND_OVERLAY, 2)] = b"bitrot" * 8
        self.assertEqual(boot(f, KEY, 1)["side"], "A")  # reboot

    def test_both_sets_bad_overlay_fail_closed(self):
        f = provisioned()
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)
        f.images["B"][(KIND_OVERLAY, 1)] = b"x" * 64
        f.images["A"][(KIND_OVERLAY, 1)] = b"x" * 64
        self.assertIsNone(boot(f, KEY, 1))

    def test_no_mutable_bad_mark_to_forge(self):
        # Fallback derives only from signed-manifest hash checks;
        # corrupting the winner's overlay cannot force a sec
        # downgrade: fallback side still sec >= fused counter.
        f = provisioned()                                # A sec1
        write_update(f, KEY, "A", 2, 11, 1, RES2, OV2)   # B sec2
        f.images["B"][(KIND_OVERLAY, 1)] = b"attack" * 8
        # Counter already 2: A is rollback-rejected, so attacker
        # forcing B bad yields fail-closed, never sec1 boot.
        self.assertIsNone(boot(f, KEY, fused_counter=2))


class TestUpdateSeqRestoreAccepted(unittest.TestCase):
    def test_flash_restore_older_same_sec_accepted_documented(self):
        # ACCEPTED residual (084 rule 3): flash-access attacker
        # restores older same-sec release; it boots. Signer must
        # bump sec_version for any security-relevant fix.
        f = provisioned()                                # A seq10
        write_update(f, KEY, "A", 1, 11, 1, RES2, OV2)   # B seq11
        self.assertEqual(boot(f, KEY, 1)["seq"], 11)
        saved = copy.deepcopy(f)
        write_update(f, KEY, "B", 1, 12, 1, RES2, OV2)   # A seq12
        self.assertEqual(boot(f, KEY, 1)["seq"], 12)
        f.manifest, f.images = saved.manifest, saved.images  # restore
        booted = boot(f, KEY, 1)
        self.assertEqual(booted["seq"], 11)   # older same-sec boots

    def test_flash_restore_older_sec_rejected(self):
        f = provisioned()
        write_update(f, KEY, "A", 2, 11, 1, RES2, OV2)
        booted = boot(f, KEY, 1)
        counter = burn_after_boot_success(1, booted)
        f.images["B"][(KIND_RESIDENT, 0)] = b"corrupt" * 10
        self.assertIsNone(boot(f, KEY, counter))  # sec1 never again


if __name__ == "__main__":
    unittest.main(verbosity=2)
