#!/usr/bin/env python3
"""Tests for provision.py (Mission 077, unfrozen baseline).

Run: python3 -m unittest test_provision -v   (from tools/)
     python3 -m unittest discover -s tools -v (from mission077_otp_rom/)
"""

import contextlib
import hashlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import provision as prov

PUB0 = bytes(range(1, 65))          # stand-in public key bytes
PUB1 = bytes(range(101, 165))       # distinct stand-in public key bytes
DIG0 = hashlib.sha256(PUB0).digest()
DIG1 = hashlib.sha256(PUB1).digest()


def full_map(**kwargs):
    kwargs.setdefault("slot0_digest", DIG0)
    kwargs.setdefault("slot1_digest", DIG1)
    return prov.build_map(**kwargs)


class TestFuseMapLayout(unittest.TestCase):
    def test_slot_hashes_and_control_bits(self):
        value = full_map(rollback=3, provision_lock=True,
                         test_lock=True, debug_lock=True)
        hex_text = prov.map_to_hex(value)
        self.assertEqual(len(hex_text), 256)
        # Serialisation: slot digests are the first 128 hex chars.
        self.assertEqual(hex_text[:64], DIG0.hex())
        self.assertEqual(hex_text[64:128], DIG1.hex())
        self.assertEqual(prov.get_bit(value, 512), 1)   # valid0
        self.assertEqual(prov.get_bit(value, 513), 0)   # revoke0
        self.assertEqual(prov.get_bit(value, 514), 1)   # valid1
        self.assertEqual(prov.get_bit(value, 515), 0)   # revoke1
        self.assertEqual(prov.get_bit(value, 580), 1)   # provision_lock
        self.assertEqual(prov.get_bit(value, 581), 1)   # test_lock
        self.assertEqual(prov.get_bit(value, 582), 1)   # debug_lock
        self.assertEqual(prov.map_from_hex(hex_text), value)
        decoded = prov.decode_map(value)
        self.assertEqual(decoded["slot0"]["hash_sha256"], DIG0.hex())
        self.assertEqual(decoded["rollback_level"], 3)
        self.assertFalse(decoded["reserved_nonzero"])

    def test_reserved_bits_zero_and_checked(self):
        value = full_map()
        self.assertEqual(
            prov.get_field(value, 583, 1024 - 583), 0)
        bad = prov.set_bit(value, 1023)
        errors, _ = prov.verify_map(bad)
        self.assertTrue(any("reserved" in e for e in errors))

    def test_manifest_carries_hashes_and_hold_status(self):
        manifest = prov.make_manifest(full_map(rollback=1))
        self.assertIn("PRODUCTION_HOLD", manifest["status"])
        self.assertEqual(manifest["slot0"]["hash_sha256"], DIG0.hex())
        self.assertEqual(manifest["slot1"]["hash_sha256"], DIG1.hex())
        self.assertEqual(manifest["fuse_map_sha256"],
                         prov.map_sha256(full_map(rollback=1)))
        self.assertTrue(manifest["reserved_bits_583_1023_zero"])


class TestRollbackEncoding(unittest.TestCase):
    def test_unary_pair_prefix_encoding(self):
        for level in (0, 1, 2, 17, 32):
            value = full_map(rollback=level)
            states = prov.rollback_pair_states(value)
            self.assertEqual(states[:level], [0b11] * level)
            self.assertEqual(states[level:], [0b00] * (32 - level))
            self.assertEqual(prov.rollback_level(value), level)
            self.assertEqual(prov.effective_rollback_level(value), level)
            # Pair i occupies bits 516+2i and 517+2i.
            if level:
                self.assertEqual(prov.get_bit(value, 516), 1)
                self.assertEqual(prov.get_bit(value, 517), 1)

    def test_rollback_out_of_range_rejected(self):
        with self.assertRaises(prov.ProvisionError):
            full_map(rollback=33)
        with self.assertRaises(prov.ProvisionError):
            full_map(rollback=-1)

    def test_partial_pair_flagged_and_fail_closed(self):
        value = full_map(rollback=2)
        partial = prov.set_bit(value, prov.ROLLBACK_BASE + 2 * 2)  # pair2 low
        self.assertIsNone(prov.rollback_level(partial))
        # Boot counts the half-burned pair as the new level.
        self.assertEqual(prov.effective_rollback_level(partial), 3)
        errors, _ = prov.verify_map(partial)
        self.assertTrue(any("partially burned" in e for e in errors))

    def test_non_prefix_rollback_flagged(self):
        value = full_map(rollback=0)
        bad = value | (0b11 << (prov.ROLLBACK_BASE + 2 * 5))
        self.assertIsNone(prov.rollback_level(bad))
        self.assertIsNone(prov.effective_rollback_level(bad))
        errors, _ = prov.verify_map(bad)
        self.assertTrue(any("prefix" in e for e in errors))


class TestInvariantViolations(unittest.TestCase):
    def test_valid_slot_zero_hash_rejected(self):
        value = prov.set_bit(0, prov.VALID0)
        errors, _ = prov.verify_map(value)
        self.assertTrue(any("valid bit set but hash is all zero" in e
                            for e in errors))
        with self.assertRaises(prov.ProvisionError):
            prov.build_map(slot0_digest=b"\x00" * 32)

    def test_revoked_implies_was_valid(self):
        value = prov.set_bit(full_map(), prov.REVOKE0)
        # Revoking a valid slot is legitimate; slot1 remains active.
        errors, _ = prov.verify_map(value)
        self.assertEqual(errors, [])
        # Revoke bit without valid bit is a violation.
        bad = prov.set_bit(0, prov.REVOKE1)
        errors, _ = prov.verify_map(bad, allow_no_active_slot=True)
        self.assertTrue(any("revoked but not valid" in e for e in errors))
        with self.assertRaises(prov.ProvisionError):
            prov.build_map(slot1_digest=None, revoke1=True)

    def test_hash_without_valid_bit_flagged(self):
        value = full_map() & ~(1 << prov.VALID0)
        errors, _ = prov.verify_map(value)
        self.assertTrue(any("valid bit clear" in e for e in errors))

    def test_duplicate_slot_hashes_rejected(self):
        with self.assertRaises(prov.ProvisionError):
            prov.build_map(slot0_digest=DIG0, slot1_digest=DIG0)
        value = prov.build_map(slot0_digest=DIG0)
        value = prov.set_field(value, prov.SLOT1_BASE, 256,
                               int.from_bytes(DIG0, "little"))
        value = prov.set_bit(value, prov.VALID1)
        errors, _ = prov.verify_map(value)
        self.assertTrue(any("identical hashes" in e for e in errors))

    def test_no_active_slot_and_single_slot_warnings(self):
        errors, _ = prov.verify_map(0)
        self.assertTrue(any("no valid, non-revoked" in e for e in errors))
        errors, warnings = prov.verify_map(0, allow_no_active_slot=True)
        self.assertEqual(errors, [])
        self.assertTrue(warnings)
        one = prov.build_map(slot0_digest=DIG0, provision_lock=True,
                             test_lock=True, debug_lock=True)
        errors, warnings = prov.verify_map(one)
        self.assertEqual(errors, [])
        self.assertTrue(any("only one key slot" in w for w in warnings))

    def test_provision_lock_with_no_active_slot_is_error(self):
        value = prov.set_bit(0, prov.PROVISION_LOCK)
        errors, _ = prov.verify_map(value, allow_no_active_slot=True)
        self.assertTrue(any("provision_lock burned with no active" in e
                            for e in errors))

    def test_good_locked_map_passes_clean(self):
        value = full_map(rollback=1, provision_lock=True,
                         test_lock=True, debug_lock=True)
        errors, warnings = prov.verify_map(value)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])


class TestPrivateKeyRefusal(unittest.TestCase):
    def test_pem_private_key_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "key.pem")
            with open(path, "wb") as handle:
                handle.write(b"-----BEGIN PRIVATE KEY-----\nAAAA\n"
                             b"-----END PRIVATE KEY-----\n")
            with self.assertRaises(prov.ProvisionError):
                prov.load_public_key(path)

    def test_private_named_file_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "signing_private.bin")
            with open(path, "wb") as handle:
                handle.write(PUB0)
            with self.assertRaises(prov.ProvisionError):
                prov.load_public_key(path)

    def test_hex_and_file_pubkey_inputs(self):
        key, _ = prov.load_public_key(PUB0.hex())
        self.assertEqual(key, PUB0)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "pubkey0.hex")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(PUB0.hex() + "\n")
            key, warnings = prov.load_public_key(path)
            self.assertEqual(key, PUB0)
            self.assertTrue(warnings)  # hex-text decode is reported


class TestBurnPlan(unittest.TestCase):
    def test_burn_order_hashes_first_locks_last(self):
        target = full_map(rollback=2, provision_lock=True,
                          test_lock=True, debug_lock=True)
        steps = prov.burn_plan(0, target)
        phases = [s["phase"] for s in steps]
        self.assertEqual(phases[0], "hash_slot0")
        self.assertEqual(phases[1], "hash_slot1")
        # Valid bits only after a readback checkpoint that follows hashes.
        self.assertLess(phases.index("hash_slot1"),
                        phases.index("verify_readback"))
        self.assertLess(phases.index("verify_readback"),
                        phases.index("valid_bits"))
        # Locks are the last burn phases; provision_lock is final burn.
        burn_phases = [p for p in phases if p != "verify_readback"]
        self.assertEqual(burn_phases[-2:], ["locks_test_debug",
                                            "lock_provision"])
        self.assertEqual(phases[-1], "verify_readback")
        # Applying the whole plan reaches the target exactly.
        self.assertEqual(prov.apply_steps(0, steps), target)

    def test_resume_after_partial_pair(self):
        # In-field rollback bump 2 -> 3, power lost mid-pair: only the
        # low bit of pair 2 burned.
        current = full_map(rollback=2, provision_lock=True,
                           test_lock=True, debug_lock=True)
        partial = prov.set_bit(current, prov.ROLLBACK_BASE + 2 * 2)
        target = full_map(rollback=3, provision_lock=True,
                          test_lock=True, debug_lock=True)
        # Boot already counts level 3 (fail-closed)...
        self.assertEqual(prov.effective_rollback_level(partial), 3)
        # ...and the resume plan completes exactly the missing bit.
        steps = prov.burn_plan(partial, target)
        burn_bits = [b for s in steps for b in s["bits"]]
        self.assertEqual(burn_bits, [prov.ROLLBACK_BASE + 2 * 2 + 1])
        self.assertEqual(prov.apply_steps(partial, steps), target)

    def test_resume_after_power_loss_mid_hash(self):
        target = full_map(provision_lock=True, test_lock=True,
                          debug_lock=True)
        steps = prov.burn_plan(0, target)
        partial = prov.apply_steps(0, steps, 1)  # slot0 hash only
        decoded = prov.decode_map(partial)
        self.assertFalse(decoded["slot0"]["valid"])  # not yet trusted
        resume = prov.burn_plan(partial, target)
        # Resume never re-burns an already-burned bit.
        for step in resume:
            for bit in step["bits"]:
                self.assertEqual(prov.get_bit(partial, bit), 0)
        self.assertEqual(prov.apply_steps(partial, resume), target)

    def test_impossible_burn_clearing_bit_rejected(self):
        current = full_map(rollback=3)
        target = full_map(rollback=2)
        with self.assertRaises(prov.ProvisionError):
            prov.burn_plan(current, target)

    def test_noop_plan_is_verify_only(self):
        target = full_map(provision_lock=True, test_lock=True,
                          debug_lock=True)
        steps = prov.burn_plan(target, target)
        self.assertTrue(all(s["bit_count"] == 0 for s in steps))


def run_cli(argv):
    with contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        return prov.main(argv)


class TestCli(unittest.TestCase):
    def test_make_and_verify_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            map_path = os.path.join(tmp, "map.hex")
            manifest_path = os.path.join(tmp, "manifest.json")
            rc = run_cli([
                "make-map", "--pubkey0", PUB0.hex(),
                "--pubkey1-hash", DIG1.hex(), "--rollback", "1",
                "--lock-all", "--out-map", map_path,
                "--out-manifest", manifest_path])
            self.assertEqual(rc, 0)
            self.assertEqual(run_cli(["verify-map", "--map", map_path]), 0)
            self.assertEqual(
                run_cli(["verify-map", "--map", manifest_path]), 0)
            self.assertEqual(run_cli([
                "simulate-burn", "--map", map_path,
                "--fail-after-step", "2"]), 0)

    def test_verify_rejects_bad_map(self):
        self.assertEqual(
            run_cli(["verify-map", "--map", "00" * 128]), 1)


if __name__ == "__main__":
    unittest.main()
