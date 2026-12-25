#!/usr/bin/env python3
"""Mission 077 -- eFuse OTP provisioning prototype (UNFROZEN baseline).

Production HOLD. This tool builds, verifies and simulates burning of the
1024-bit fuse map for the GF180 smart-meter eFuse OTP + ROM verifier
baseline (Mission 075 owner decision; Mission 076 foundry/ChipIN pack
prepared, NOT sent). It does NOT drive hardware, does NOT know the
foundry programming conditions (voltage/current/pulse -- unqualified,
5 V-domain macro, boot reads at 3.3 V uncharacterised), and must not be
used to provision production units.

Security invariant of the baseline: fuse ONLY SHA-256 hashes of public
keys. The private signing key never goes on the meter, never into this
tool, and never into a fuse map. DLMS/device keys are a separate
decision and are out of scope here.

Fuse map (1024 bits, bit n = (value >> n) & 1):

    [255:0]    slot0  SHA-256(pubkey0), digest byte 0 in bits [7:0]
    [511:256]  slot1  SHA-256(pubkey1), digest byte 0 in bits [263:256]
    512        valid0
    513        revoke0
    514        valid1
    515        revoke1
    [579:516]  rollback counter, 32 unary pairs (pair i = bits
               516+2i, 517+2i); level N = first N pairs fully burned
    580        provision_lock
    581        test_lock
    582        debug_lock
    [1023:583] reserved, must be zero

Serialisation: 128 bytes little-endian (byte 0 first), hex encoded, so
the first 64 hex characters are exactly the slot0 digest hex and the
next 64 are the slot1 digest hex.

eFuse bits are monotonic 0 -> 1. A target map that would require
clearing a burned bit is impossible and is rejected.

Stdlib only. Python 3.8+.
"""

import argparse
import hashlib
import json
import os
import sys

TOTAL_BITS = 1024
SLOT0_BASE = 0
SLOT1_BASE = 256
HASH_BITS = 256
VALID0 = 512
REVOKE0 = 513
VALID1 = 514
REVOKE1 = 515
ROLLBACK_BASE = 516
ROLLBACK_PAIRS = 32
ROLLBACK_END = ROLLBACK_BASE + 2 * ROLLBACK_PAIRS  # 580, exclusive
PROVISION_LOCK = 580
TEST_LOCK = 581
DEBUG_LOCK = 582
RESERVED_BASE = 583

STATUS = "UNFROZEN_BASELINE_PRODUCTION_HOLD"

PRIVATE_KEY_MARKERS = (
    b"PRIVATE KEY",
    b"private key",
    b"BEGIN EC PRIVATE",
    b"BEGIN RSA PRIVATE",
    b"BEGIN OPENSSH PRIVATE",
    b"BEGIN PGP PRIVATE",
)
PRIVATE_NAME_HINTS = ("private", "secret", "signing_key", "signing-key")


class ProvisionError(Exception):
    """User-facing provisioning error (bad input, impossible burn, ...)."""


# --------------------------------------------------------------------------
# Bit helpers
# --------------------------------------------------------------------------

def get_bit(value, index):
    return (value >> index) & 1


def set_bit(value, index):
    return value | (1 << index)


def get_field(value, base, width):
    return (value >> base) & ((1 << width) - 1)


def set_field(value, base, width, field):
    if field < 0 or field >= (1 << width):
        raise ProvisionError("field value %r does not fit in %d bits" % (field, width))
    mask = ((1 << width) - 1) << base
    return (value & ~mask) | (field << base)


def map_to_hex(value):
    """Serialise a 1024-bit fuse map as 256 hex chars (byte 0 first)."""
    if value < 0 or value >= (1 << TOTAL_BITS):
        raise ProvisionError("fuse map value out of 1024-bit range")
    return value.to_bytes(TOTAL_BITS // 8, "little").hex()


def map_from_hex(text):
    """Parse a 256-char hex fuse map. Whitespace and a 0x prefix are ok."""
    cleaned = "".join(text.split())
    if cleaned[:2].lower() == "0x":
        cleaned = cleaned[2:]
    if len(cleaned) != TOTAL_BITS // 4:
        raise ProvisionError(
            "fuse map hex must be exactly %d hex characters (1024 bits), got %d"
            % (TOTAL_BITS // 4, len(cleaned)))
    try:
        raw = bytes.fromhex(cleaned)
    except ValueError as exc:
        raise ProvisionError("fuse map is not valid hex: %s" % exc)
    return int.from_bytes(raw, "little")


def map_sha256(value):
    """SHA-256 of the 128 serialised map bytes (audit fingerprint)."""
    return hashlib.sha256(value.to_bytes(TOTAL_BITS // 8, "little")).hexdigest()


# --------------------------------------------------------------------------
# Public-key input handling -- hashes only, never private keys
# --------------------------------------------------------------------------

def _refuse_private_key_material(data, source_desc):
    for marker in PRIVATE_KEY_MARKERS:
        if marker in data:
            raise ProvisionError(
                "REFUSED: %s looks like private-key material (%r found). "
                "This tool fuses ONLY SHA-256 hashes of PUBLIC keys. "
                "The private signing key must never reach the meter, the "
                "factory provisioning station input, or this tool."
                % (source_desc, marker.decode("ascii", "replace")))


def _looks_like_hex_text(data):
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        return None
    cleaned = "".join(text.split())
    if cleaned[:2].lower() == "0x":
        cleaned = cleaned[2:]
    if cleaned and len(cleaned) % 2 == 0:
        try:
            return bytes.fromhex(cleaned)
        except ValueError:
            return None
    return None


def load_public_key(spec):
    """Load public-key bytes from a hex string or a file path.

    Returns (key_bytes, warnings). The exact bytes supplied are what get
    hashed: the canonical public-key encoding is NOT selected yet
    (signature algorithm unselected -- freeze gate), so callers must
    supply the agreed canonical encoding once it is frozen.
    """
    warnings = []
    if spec is None:
        return None, warnings
    if os.path.isfile(spec):
        lowered = os.path.basename(spec).lower()
        for hint in PRIVATE_NAME_HINTS:
            if hint in lowered:
                raise ProvisionError(
                    "REFUSED: file name %r suggests private/secret key "
                    "material. Supply only the PUBLIC key (or its SHA-256 "
                    "hash via --pubkeyN-hash)." % spec)
        with open(spec, "rb") as handle:
            data = handle.read()
        _refuse_private_key_material(data, "file %r" % spec)
        hex_bytes = _looks_like_hex_text(data)
        if hex_bytes is not None:
            warnings.append(
                "%s contained hex text; decoded to %d raw bytes before "
                "hashing" % (spec, len(hex_bytes)))
            data = hex_bytes
        else:
            data = data.strip()
    else:
        _refuse_private_key_material(spec.encode("utf-8"), "command-line value")
        cleaned = "".join(spec.split())
        if cleaned[:2].lower() == "0x":
            cleaned = cleaned[2:]
        try:
            data = bytes.fromhex(cleaned)
        except ValueError:
            raise ProvisionError(
                "public key %r is neither an existing file nor valid hex. "
                "Supply the PUBLIC key as hex or a file path -- never a "
                "private key." % spec)
    if not data:
        raise ProvisionError("public key input is empty")
    if b"PUBLIC KEY" in data or data.startswith(b"-----"):
        warnings.append(
            "input looks like PEM/text encoding; the exact supplied bytes "
            "are hashed. Canonical public-key encoding is unselected "
            "(freeze gate) -- do not provision production units until "
            "the encoding is frozen and this input matches it")
    if len(data) == 32:
        warnings.append(
            "32-byte input: confirm this is a PUBLIC key, not a raw "
            "private scalar -- this tool cannot distinguish them")
    return data, warnings


def parse_hash_hex(spec, label):
    """Parse a pre-computed SHA-256 public-key hash (64 hex chars)."""
    if spec is None:
        return None
    _refuse_private_key_material(spec.encode("utf-8"), label)
    cleaned = "".join(spec.split())
    if cleaned[:2].lower() == "0x":
        cleaned = cleaned[2:]
    if len(cleaned) != 64:
        raise ProvisionError(
            "%s must be a SHA-256 hash: exactly 64 hex characters, got %d"
            % (label, len(cleaned)))
    try:
        digest = bytes.fromhex(cleaned)
    except ValueError:
        raise ProvisionError("%s is not valid hex" % label)
    if digest == b"\x00" * 32:
        raise ProvisionError("%s is all zero; a valid slot hash must be nonzero" % label)
    return digest


def resolve_slot_digest(pubkey_spec, hash_spec, slot):
    """Return (digest_bytes_or_None, warnings) for one slot."""
    if pubkey_spec is not None and hash_spec is not None:
        raise ProvisionError(
            "slot%d: give either --pubkey%d or --pubkey%d-hash, not both"
            % (slot, slot, slot))
    if hash_spec is not None:
        return parse_hash_hex(hash_spec, "--pubkey%d-hash" % slot), []
    key_bytes, warnings = load_public_key(pubkey_spec)
    if key_bytes is None:
        return None, warnings
    return hashlib.sha256(key_bytes).digest(), warnings


# --------------------------------------------------------------------------
# Rollback counter (unary pairs)
# --------------------------------------------------------------------------

def encode_rollback(level):
    """Field value for [579:516] at rollback level 0..32 (prefix pairs)."""
    if not isinstance(level, int) or isinstance(level, bool):
        raise ProvisionError("rollback level must be an integer")
    if level < 0 or level > ROLLBACK_PAIRS:
        raise ProvisionError(
            "rollback level must be 0..%d (finite fuses: bump only for "
            "security fixes), got %d" % (ROLLBACK_PAIRS, level))
    field = 0
    for i in range(level):
        field |= 0b11 << (2 * i)
    return field


def rollback_pair_states(value):
    """List of 32 pair states: 0b00, 0b01, 0b10 or 0b11."""
    return [get_field(value, ROLLBACK_BASE + 2 * i, 2)
            for i in range(ROLLBACK_PAIRS)]


def rollback_level(value):
    """Complete-pair rollback level, or None if encoding is malformed.

    Malformed = a partial pair (01/10) or a burned pair after an
    unburned pair (non-prefix). The ROM verifier must treat a partial
    NEXT pair fail-closed (see effective_rollback_level); verify-map
    flags it as an invariant violation so provisioning completes it.
    """
    level = 0
    seen_unburned = False
    for state in rollback_pair_states(value):
        if state == 0b11:
            if seen_unburned:
                return None
            level += 1
        elif state == 0b00:
            seen_unburned = True
        else:
            return None
    return level


def effective_rollback_level(value):
    """Fail-closed level for boot: a partial next pair counts as burned.

    Rationale: the rollback burn starts only AFTER the new image has
    booted successfully, so counting a half-burned pair as the new
    level blocks the old image (rollback stays closed) without
    bricking the new one. Returns None for non-prefix corruption
    (burned pair after an unburned pair, or partial pair not in the
    next position) -- boot must fail closed on that, not guess.
    """
    level = 0
    for i, state in enumerate(rollback_pair_states(value)):
        if state == 0b11:
            level += 1
        elif state == 0b00:
            if any(s != 0b00 for s in rollback_pair_states(value)[i:]):
                return None
            return level
        else:  # partial pair
            if any(s != 0b00 for s in rollback_pair_states(value)[i + 1:]):
                return None
            return level + 1
    return level


# --------------------------------------------------------------------------
# Map construction / decoding
# --------------------------------------------------------------------------

def build_map(slot0_digest=None, slot1_digest=None, rollback=0,
              revoke0=False, revoke1=False,
              provision_lock=False, test_lock=False, debug_lock=False):
    """Build a 1024-bit fuse map value from slot digests and flags."""
    value = 0
    for slot, digest, base, valid_bit, revoke_bit, revoke in (
            (0, slot0_digest, SLOT0_BASE, VALID0, REVOKE0, revoke0),
            (1, slot1_digest, SLOT1_BASE, VALID1, REVOKE1, revoke1)):
        if digest is not None:
            if len(digest) != 32:
                raise ProvisionError(
                    "slot%d digest must be 32 bytes (SHA-256), got %d"
                    % (slot, len(digest)))
            if digest == b"\x00" * 32:
                raise ProvisionError(
                    "slot%d digest is all zero; a valid slot hash must "
                    "be nonzero" % slot)
            value = set_field(value, base, HASH_BITS,
                              int.from_bytes(digest, "little"))
            value = set_bit(value, valid_bit)
            if revoke:
                value = set_bit(value, revoke_bit)
        elif revoke:
            raise ProvisionError(
                "slot%d: cannot revoke an empty slot (revoked implies "
                "the slot was valid)" % slot)
    if (slot0_digest is not None and slot1_digest is not None
            and slot0_digest == slot1_digest):
        raise ProvisionError(
            "slot0 and slot1 hold the same public-key hash; revocation "
            "slots must be distinct keys or revoking one revokes both")
    value = set_field(value, ROLLBACK_BASE, 2 * ROLLBACK_PAIRS,
                      encode_rollback(rollback))
    if provision_lock:
        value = set_bit(value, PROVISION_LOCK)
    if test_lock:
        value = set_bit(value, TEST_LOCK)
    if debug_lock:
        value = set_bit(value, DEBUG_LOCK)
    return value


def decode_map(value):
    """Decode a fuse map value into a plain dict (manifest/verify view)."""
    def slot(base, valid_bit, revoke_bit):
        digest = get_field(value, base, HASH_BITS).to_bytes(32, "little")
        return {
            "hash_sha256": digest.hex(),
            "hash_nonzero": digest != b"\x00" * 32,
            "valid": bool(get_bit(value, valid_bit)),
            "revoked": bool(get_bit(value, revoke_bit)),
        }
    return {
        "slot0": slot(SLOT0_BASE, VALID0, REVOKE0),
        "slot1": slot(SLOT1_BASE, VALID1, REVOKE1),
        "rollback_level": rollback_level(value),
        "rollback_effective_level_fail_closed": effective_rollback_level(value),
        "rollback_pairs": [format(s, "02b") for s in rollback_pair_states(value)],
        "provision_lock": bool(get_bit(value, PROVISION_LOCK)),
        "test_lock": bool(get_bit(value, TEST_LOCK)),
        "debug_lock": bool(get_bit(value, DEBUG_LOCK)),
        "reserved_nonzero": get_field(value, RESERVED_BASE,
                                      TOTAL_BITS - RESERVED_BASE) != 0,
    }


def make_manifest(value, warnings=None, source=None):
    decoded = decode_map(value)
    return {
        "schema": "mission077-otp-fuse-map/1",
        "status": STATUS,
        "warning": ("UNFROZEN baseline, production HOLD. Fuse ONLY "
                    "public-key hashes; private signing key never on "
                    "the meter. GF180 eFuse macro unqualified "
                    "(5 V-domain; boot reads at 3.3 V uncharacterised); "
                    "foundry/ChipIN pack (Mission 076) prepared, not sent."),
        "fuse_map_bits": TOTAL_BITS,
        "fuse_map_hex": map_to_hex(value),
        "fuse_map_sha256": map_sha256(value),
        "slot0": decoded["slot0"],
        "slot1": decoded["slot1"],
        "rollback_level": decoded["rollback_level"],
        "locks": {
            "provision_lock": decoded["provision_lock"],
            "test_lock": decoded["test_lock"],
            "debug_lock": decoded["debug_lock"],
        },
        "reserved_bits_583_1023_zero": not decoded["reserved_nonzero"],
        "source": source or {},
        "input_warnings": warnings or [],
    }


# --------------------------------------------------------------------------
# Verification of invariants
# --------------------------------------------------------------------------

def verify_map(value, allow_no_active_slot=False):
    """Check fuse-map invariants. Returns (errors, warnings) lists.

    Errors are invariant violations. Warnings are states that can be
    legitimate mid-provisioning (locks not yet burned) but must not be
    mistaken for a finished, locked production map.
    """
    errors = []
    warnings = []
    decoded = decode_map(value)

    if decoded["reserved_nonzero"]:
        errors.append("reserved bits [1023:583] must be zero")

    active = 0
    for name in ("slot0", "slot1"):
        slot = decoded[name]
        if slot["valid"] and not slot["hash_nonzero"]:
            errors.append("%s: valid bit set but hash is all zero" % name)
        if slot["revoked"] and not slot["valid"]:
            errors.append(
                "%s: revoked but not valid (revoked implies was valid)" % name)
        if not slot["valid"] and slot["hash_nonzero"]:
            errors.append(
                "%s: hash present but valid bit clear (partial or "
                "abandoned burn -- complete it or treat slot as unusable; "
                "never set valid before hash readback verifies)" % name)
        if slot["valid"] and not slot["revoked"]:
            active += 1

    if (decoded["slot0"]["valid"] and decoded["slot1"]["valid"]
            and decoded["slot0"]["hash_sha256"]
            == decoded["slot1"]["hash_sha256"]):
        errors.append(
            "slot0 and slot1 hold identical hashes; revocation slots "
            "must be distinct keys")

    # Rollback: prefix-filled, both bits of each burned pair.
    states = rollback_pair_states(value)
    seen_unburned = False
    for i, state in enumerate(states):
        if state in (0b01, 0b10):
            errors.append(
                "rollback pair %d is partially burned (%s); complete "
                "the pair before relying on the level (boot counts it "
                "fail-closed, provisioning must finish it)" % (i, format(state, "02b")))
            seen_unburned = True
        elif state == 0b11 and seen_unburned:
            errors.append(
                "rollback pair %d burned after an unburned/partial pair; "
                "encoding must be prefix-filled" % i)
        elif state == 0b00:
            seen_unburned = True

    if active == 0:
        message = ("no valid, non-revoked public-key slot: ROM verifier "
                   "has no key to trust (unprovisioned, or all slots "
                   "revoked)")
        if allow_no_active_slot:
            warnings.append(message)
        else:
            errors.append(message)
    if active == 1 and not (decoded["slot0"]["valid"]
                            and decoded["slot1"]["valid"]):
        warnings.append(
            "only one key slot provisioned; baseline requires >=2 slots "
            "for revocation -- provision slot1 before locking")

    if decoded["provision_lock"] and active == 0:
        errors.append(
            "provision_lock burned with no active key slot: unit can "
            "never be provisioned with a trusted key")
    if not decoded["provision_lock"]:
        warnings.append(
            "provision_lock not burned: map is not final, further "
            "provisioning still possible")
    if not decoded["test_lock"]:
        warnings.append("test_lock not burned")
    if not decoded["debug_lock"]:
        warnings.append("debug_lock not burned")
    if (decoded["test_lock"] or decoded["debug_lock"]) \
            and not decoded["provision_lock"]:
        warnings.append(
            "test/debug lock burned before provision_lock; expected "
            "order is locks last, provision_lock final")

    return errors, warnings


# --------------------------------------------------------------------------
# Burn sequencing with power-loss resume semantics
# --------------------------------------------------------------------------

# Ordered phases. Hashes first, valid bits only after hash readback,
# verify readback, locks last (provision_lock final). Rollback pairs and
# revoke bits sit between valid bits and the final verify: in-field
# operations burn only those bits on an already-provisioned unit.
_PHASES = (
    ("hash_slot0", "Burn slot0 public-key hash bits [255:0]",
     range(SLOT0_BASE, SLOT0_BASE + HASH_BITS)),
    ("hash_slot1", "Burn slot1 public-key hash bits [511:256]",
     range(SLOT1_BASE, SLOT1_BASE + HASH_BITS)),
    ("rollback", "Burn rollback unary pair bits [579:516], pair by pair",
     range(ROLLBACK_BASE, ROLLBACK_END)),
    ("valid_bits", "Burn valid bits (512, 514) -- only after hash readback",
     (VALID0, VALID1)),
    ("revoke_bits", "Burn revoke bits (513, 515)",
     (REVOKE0, REVOKE1)),
    ("locks_test_debug", "Burn test_lock (581) and debug_lock (582)",
     (TEST_LOCK, DEBUG_LOCK)),
    ("lock_provision", "Burn provision_lock (580) LAST",
     (PROVISION_LOCK,)),
)

_RESUME_NOTES = {
    "hash_slot0": ("valid0 still clear, so ROM ignores the partial "
                   "hash; resume burns only the still-zero hash bits, "
                   "then readback-verifies before valid0"),
    "hash_slot1": ("valid1 still clear, so ROM ignores the partial "
                   "hash; resume burns only the still-zero hash bits, "
                   "then readback-verifies before valid1"),
    "rollback": ("a half-burned pair counts fail-closed at boot (new "
                 "level, old image blocked, new image unaffected "
                 "because burn starts only after it booted); resume "
                 "completes the pair first, then any later pairs"),
    "valid_bits": ("slot stays untrusted until its valid bit reads 1; "
                   "hash was already readback-verified, resume burns "
                   "the valid bit only"),
    "revoke_bits": ("until the revoke bit reads 1 the old key is still "
                    "accepted -- revocation window stays open; resume/"
                    "retry must complete and readback-verify it"),
    "locks_test_debug": ("test/debug access may still be open; resume "
                         "burns the remaining lock bit(s) and verifies"),
    "lock_provision": ("provisioning still possible until this bit "
                       "reads 1; resume burns it last and verifies; "
                       "never burn it before all other bits verify"),
}


def burn_plan(current, target):
    """Ordered burn steps to go from `current` to `target` (0->1 only).

    Returns a list of step dicts, including readback-verify checkpoints
    after the hash phase and before locks. Raises ProvisionError if the
    target would require clearing a burned bit, or if either map has
    reserved bits set. Already-burned target bits are skipped, which is
    what makes re-running the plan after power loss a safe resume:
    re-read the fuses, recompute the plan, burn only what remains.
    Never re-burn a bit that already reads 1 (re-burn behaviour is a
    foundry question, Mission 076 pack, not assumed safe).
    """
    if decode_map(current)["reserved_nonzero"]:
        raise ProvisionError("current map has reserved bits [1023:583] set")
    if decode_map(target)["reserved_nonzero"]:
        raise ProvisionError("target map has reserved bits [1023:583] set")
    impossible = current & ~target
    if impossible:
        bits = [i for i in range(TOTAL_BITS) if get_bit(impossible, i)]
        raise ProvisionError(
            "impossible burn: bits %s are already burned but clear in "
            "target; eFuse bits are monotonic 0->1 and cannot be "
            "cleared" % (bits[:16],))

    steps = []
    seq = 0

    def add_step(phase, action, bits, resume):
        nonlocal seq
        seq += 1
        steps.append({
            "step": seq,
            "phase": phase,
            "action": action,
            "bits": list(bits),
            "bit_count": len(bits),
            "power_loss_resume": resume,
        })

    for phase, action, phase_bits in _PHASES:
        if phase == "valid_bits":
            # Checkpoint: hashes must read back exactly before any
            # valid bit makes a slot trusted.
            add_step("verify_readback",
                     "Read back full fuse map; verify hash bits match "
                     "target exactly before burning valid bits",
                     [], "no bits burned; repeat readback on resume")
        if phase == "locks_test_debug":
            add_step("verify_readback",
                     "Read back full fuse map; verify it matches target "
                     "except lock bits before burning any lock",
                     [], "no bits burned; repeat readback on resume")
        todo = [b for b in phase_bits
                if get_bit(target, b) and not get_bit(current, b)]
        if not todo:
            continue
        if phase == "rollback":
            # One step per pair so a power loss lands between pairs or
            # inside exactly one pair (the resume case analysed).
            pairs = {}
            for bit in todo:
                pairs.setdefault((bit - ROLLBACK_BASE) // 2, []).append(bit)
            for pair_index in sorted(pairs):
                add_step(phase,
                         "Burn rollback pair %d (bits %s)"
                         % (pair_index, pairs[pair_index]),
                         pairs[pair_index], _RESUME_NOTES[phase])
        else:
            add_step(phase, action, todo, _RESUME_NOTES[phase])

    add_step("verify_readback",
             "Final readback: full fuse map must equal target exactly; "
             "record map + SHA-256 in audit log",
             [], "no bits burned; repeat readback on resume")
    return steps


def apply_steps(current, steps, count=None):
    """Apply the first `count` burn steps to `current` (simulation)."""
    value = current
    for step in steps[:count]:
        for bit in step["bits"]:
            value = set_bit(value, bit)
    return value


# --------------------------------------------------------------------------
# CLI helpers
# --------------------------------------------------------------------------

def load_map_spec(spec, label):
    """Load a fuse map from hex, a file of hex, or a manifest JSON file."""
    if spec is None:
        return 0
    if os.path.isfile(spec):
        with open(spec, "r", encoding="utf-8") as handle:
            text = handle.read()
        stripped = text.strip()
        if stripped.startswith("{"):
            try:
                manifest = json.loads(stripped)
            except ValueError as exc:
                raise ProvisionError("%s: invalid JSON manifest: %s" % (label, exc))
            hex_text = manifest.get("fuse_map_hex")
            if not hex_text:
                raise ProvisionError(
                    "%s: manifest has no fuse_map_hex field" % label)
            return map_from_hex(hex_text)
        return map_from_hex(text)
    return map_from_hex(spec)


def _add_slot_args(parser):
    parser.add_argument("--pubkey0", help="slot0 PUBLIC key: hex or file path")
    parser.add_argument("--pubkey1", help="slot1 PUBLIC key: hex or file path")
    parser.add_argument("--pubkey0-hash",
                        help="slot0 pre-computed SHA-256(pubkey0), 64 hex chars")
    parser.add_argument("--pubkey1-hash",
                        help="slot1 pre-computed SHA-256(pubkey1), 64 hex chars")


def _add_lock_args(parser):
    parser.add_argument("--provision-lock", "--lock-provision",
                        action="store_true", dest="provision_lock")
    parser.add_argument("--test-lock", "--lock-test",
                        action="store_true", dest="test_lock")
    parser.add_argument("--debug-lock", "--lock-debug",
                        action="store_true", dest="debug_lock")
    parser.add_argument("--lock-all", action="store_true",
                        help="burn all three locks in the target map")


def _target_from_args(args):
    digest0, warn0 = resolve_slot_digest(args.pubkey0, args.pubkey0_hash, 0)
    digest1, warn1 = resolve_slot_digest(args.pubkey1, args.pubkey1_hash, 1)
    value = build_map(
        slot0_digest=digest0, slot1_digest=digest1,
        rollback=args.rollback,
        revoke0=getattr(args, "revoke0", False),
        revoke1=getattr(args, "revoke1", False),
        provision_lock=args.provision_lock or args.lock_all,
        test_lock=args.test_lock or args.lock_all,
        debug_lock=args.debug_lock or args.lock_all)
    source = {
        "slot0_input": ("hash" if args.pubkey0_hash else
                        "pubkey" if args.pubkey0 else None),
        "slot1_input": ("hash" if args.pubkey1_hash else
                        "pubkey" if args.pubkey1 else None),
        "rollback_requested": args.rollback,
    }
    return value, warn0 + warn1, source


def cmd_make_map(args):
    value, warnings, source = _target_from_args(args)
    errors, verify_warnings = verify_map(
        value, allow_no_active_slot=args.allow_no_active_slot)
    manifest = make_manifest(value, warnings=warnings, source=source)
    manifest["verify_errors"] = errors
    manifest["verify_warnings"] = verify_warnings
    if args.out_map:
        with open(args.out_map, "w", encoding="utf-8") as handle:
            handle.write(map_to_hex(value) + "\n")
    if args.out_manifest:
        with open(args.out_manifest, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2)
            handle.write("\n")
    print("fuse_map_hex: %s" % map_to_hex(value))
    print(json.dumps(manifest, indent=2))
    for warning in warnings + verify_warnings:
        print("WARNING: %s" % warning, file=sys.stderr)
    if errors:
        for error in errors:
            print("ERROR: %s" % error, file=sys.stderr)
        return 1
    return 0


def cmd_verify_map(args):
    value = load_map_spec(args.map, "--map")
    errors, warnings = verify_map(
        value, allow_no_active_slot=args.allow_no_active_slot)
    report = {
        "status": STATUS,
        "fuse_map_hex": map_to_hex(value),
        "fuse_map_sha256": map_sha256(value),
        "decoded": decode_map(value),
        "errors": errors,
        "warnings": warnings,
        "verdict": "PASS" if not errors else "FAIL",
    }
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


def cmd_simulate_burn(args):
    current = load_map_spec(args.current, "--current") if args.current else 0
    if args.map:
        target = load_map_spec(args.map, "--map")
        warnings = []
    else:
        target, warnings, _source = _target_from_args(args)
    errors, verify_warnings = verify_map(
        target, allow_no_active_slot=args.allow_no_active_slot)
    steps = burn_plan(current, target)
    report = {
        "status": STATUS,
        "note": ("Simulation only: no hardware driven, foundry "
                 "programming conditions unqualified. Resume after "
                 "power loss = re-read fuses, recompute plan from the "
                 "readback as --current, burn only remaining bits, "
                 "never re-burn a bit that reads 1."),
        "current_hex": map_to_hex(current),
        "target_hex": map_to_hex(target),
        "target_sha256": map_sha256(target),
        "target_verify_errors": errors,
        "target_verify_warnings": verify_warnings,
        "input_warnings": warnings,
        "steps": steps,
    }
    if args.fail_after_step is not None:
        if args.fail_after_step < 0 or args.fail_after_step > len(steps):
            raise ProvisionError(
                "--fail-after-step must be 0..%d" % len(steps))
        partial = apply_steps(current, steps, args.fail_after_step)
        report["power_loss_simulation"] = {
            "failed_after_step": args.fail_after_step,
            "partial_map_hex": map_to_hex(partial),
            "partial_decoded": decode_map(partial),
            "resume_steps": burn_plan(partial, target),
        }
    print(json.dumps(report, indent=2))
    for warning in warnings + verify_warnings:
        print("WARNING: %s" % warning, file=sys.stderr)
    return 0 if not errors else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Mission 077 eFuse OTP provisioning prototype "
                    "(UNFROZEN, production HOLD). Fuses ONLY SHA-256 "
                    "hashes of public keys; never supply a private key.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_make = sub.add_parser("make-map", help="build fuse map + JSON manifest")
    _add_slot_args(p_make)
    p_make.add_argument("--rollback", type=int, default=0,
                        help="rollback level 0..32 (default 0)")
    p_make.add_argument("--revoke0", action="store_true")
    p_make.add_argument("--revoke1", action="store_true")
    _add_lock_args(p_make)
    p_make.add_argument("--allow-no-active-slot", action="store_true")
    p_make.add_argument("--out-map", help="write fuse map hex to this file")
    p_make.add_argument("--out-manifest", help="write JSON manifest to this file")
    p_make.set_defaults(func=cmd_make_map)

    p_verify = sub.add_parser("verify-map", help="check fuse-map invariants")
    p_verify.add_argument("--map", required=True,
                          help="fuse map hex, hex file, or manifest JSON file")
    p_verify.add_argument("--allow-no-active-slot", action="store_true")
    p_verify.set_defaults(func=cmd_verify_map)

    p_sim = sub.add_parser(
        "simulate-burn",
        help="ordered burn steps + power-loss resume simulation")
    _add_slot_args(p_sim)
    p_sim.add_argument("--map",
                       help="target fuse map hex/file/manifest "
                            "(instead of --pubkeyN options)")
    p_sim.add_argument("--current",
                       help="current fuse map hex/file/manifest "
                            "(default all-zero, unprovisioned)")
    p_sim.add_argument("--rollback", type=int, default=0)
    p_sim.add_argument("--revoke0", action="store_true")
    p_sim.add_argument("--revoke1", action="store_true")
    _add_lock_args(p_sim)
    p_sim.add_argument("--allow-no-active-slot", action="store_true")
    p_sim.add_argument("--fail-after-step", type=int, default=None,
                       help="simulate power loss after this many steps "
                            "and show the resume plan")
    p_sim.set_defaults(func=cmd_simulate_burn)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ProvisionError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
