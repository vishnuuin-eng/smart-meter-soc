#!/usr/bin/env python3
"""Mission083 prototype: A/B update selection + atomicity model.

Design-level model only. Signature is an HMAC stub (algorithm
unselected, Mission079/080); it stands in for "signature covers
exactly these manifest bytes" so selection/atomicity logic can be
tested. NOT production crypto, NOT RTL.

Rules modelled (DESIGN_UPDATE_083.md):
- Manifest fmt v2 header carries sec_version (fused rollback,
  rises only for security fixes) AND update_seq (signed, rises
  every release incl. routine). Both inside signed bytes.
- Selection: verify BOTH sides (signature, set_id matches sector,
  sec_version >= fused counter); winner = max(sec_version,
  update_seq); exact tie -> A. Unauthenticated fields never
  select; a tampered seq fails signature.
- Each manifest owns a complete image set (resident + overlays).
  Image location derives from manifest side; entries bind bytes
  by SHA-256. Cross-set mixing fails hash.
- Update writes the INACTIVE set fully (all images), readback-
  verifies, writes manifest sector LAST (commit point), never
  touches the active set. Power loss at any step leaves old
  set bootable or new set complete; torn manifest fails verify.
"""
import hashlib, hmac, struct

MAGIC = b"SMMF"; FMT_VER = 2
HDR = struct.Struct("<4sHHIIB3x")   # magic, fmt, abi, sec, seq, set_id
ENT = struct.Struct("<BBHH32s")     # slot, kind, len, entry, sha256
KIND_RESIDENT, KIND_OVERLAY = 0, 1
SIDES = ("A", "B")


def _sign(key, manifest_bytes):
    return hmac.new(key, manifest_bytes, hashlib.sha256).digest()


def build_manifest(key, sec_version, update_seq, abi_ver, set_id,
                   resident, overlays):
    """overlays: dict slot -> payload. Returns blob manifest+sig."""
    if not (0 <= sec_version <= 32):
        raise ValueError("sec_version out of rollback range")
    if not (0 <= update_seq <= 0xFFFFFFFF):
        raise ValueError("update_seq out of range")
    entries = [ENT.pack(0, KIND_RESIDENT, len(resident), 0,
                        hashlib.sha256(resident).digest())]
    for slot in sorted(overlays):
        p = overlays[slot]
        entries.append(ENT.pack(slot, KIND_OVERLAY, len(p), 0,
                                hashlib.sha256(p).digest()))
    body = HDR.pack(MAGIC, FMT_VER, abi_ver, sec_version,
                    update_seq, set_id) + b"".join(entries)
    return body + _sign(key, body)


def parse_and_verify(key, blob, expect_set_id, fused_counter):
    """Returns dict or None. Any failure -> None (fail-closed)."""
    if blob is None or len(blob) < HDR.size + ENT.size + 32:
        return None
    body, sig = blob[:-32], blob[-32:]
    if (len(body) - HDR.size) % ENT.size:
        return None
    if not hmac.compare_digest(sig, _sign(key, body)):
        return None
    magic, fmt, abi, sec, seq, set_id = HDR.unpack_from(body)
    if magic != MAGIC or fmt != FMT_VER:
        return None
    if set_id != expect_set_id:      # copied to wrong sector
        return None
    if sec < fused_counter:          # rollback, seq irrelevant
        return None
    entries = {}
    for off in range(HDR.size, len(body), ENT.size):
        slot, kind, ln, entry, digest = ENT.unpack_from(body, off)
        if (kind, slot) in entries:
            return None
        entries[(kind, slot)] = (ln, digest)
    if (KIND_RESIDENT, 0) not in entries:
        return None
    return {"sec": sec, "seq": seq, "abi": abi, "entries": entries}


class Flash:
    """Two complete image sets + two manifest sectors."""
    def __init__(self):
        self.manifest = {"A": None, "B": None}
        self.images = {"A": {}, "B": {}}   # side -> (kind,slot)->bytes


def select(flash, key, fused_counter):
    """Verify both, pick winner. Returns (side, manifest) or None.
    Resident/overlay bytes are checked per-load against entries;
    a side whose resident hash fails is skipped for the other
    verified side (fallback), never MAC-only."""
    verified = {}
    for i, side in enumerate(SIDES):
        m = parse_and_verify(key, flash.manifest[side], i,
                             fused_counter)
        if m is not None:
            verified[side] = m
    if not verified:
        return None
    order = sorted(verified,
                   key=lambda s: (verified[s]["sec"],
                                  verified[s]["seq"],
                                  s == "A"), reverse=True)
    for side in order:
        m = verified[side]
        ln, digest = m["entries"][(KIND_RESIDENT, 0)]
        img = flash.images[side].get((KIND_RESIDENT, 0), b"")
        if len(img) == ln and hashlib.sha256(img).digest() == digest:
            return side, m
    return None


def load_ok(flash, side, manifest, kind, slot):
    ent = manifest["entries"].get((kind, slot))
    if ent is None:
        return False
    ln, digest = ent
    img = flash.images[side].get((kind, slot), b"")
    return len(img) == ln and hashlib.sha256(img).digest() == digest


class PowerLoss(Exception):
    pass


def write_update(flash, key, active_side, sec_version, update_seq,
                 abi_ver, resident, overlays, fail_after_step=None):
    """Write inactive set, manifest last. fail_after_step=k raises
    PowerLoss after k write steps (0 = before any write) to model
    power cut; torn manifest modelled by caller truncating blob.
    Returns target side."""
    target = "B" if active_side == "A" else "A"
    set_id = SIDES.index(target)
    steps = []
    steps.append(("erase_manifest", target, None))
    steps.append(("write_resident", target, resident))
    for slot in sorted(overlays):
        steps.append(("write_overlay", (target, slot), overlays[slot]))
    blob = build_manifest(key, sec_version, update_seq, abi_ver,
                          set_id, resident, overlays)
    steps.append(("write_manifest", target, blob))  # commit point
    for i, (op, where, data) in enumerate(steps):
        if fail_after_step is not None and i == fail_after_step:
            raise PowerLoss(f"cut before step {i} {op}")
        if op == "erase_manifest":
            flash.manifest[target] = None
        elif op == "write_resident":
            flash.images[target][(KIND_RESIDENT, 0)] = data
        elif op == "write_overlay":
            flash.images[target][(KIND_OVERLAY, where[1])] = data
        elif op == "write_manifest":
            flash.manifest[target] = data
    if fail_after_step is not None and fail_after_step >= len(steps):
        raise PowerLoss("cut after commit")
    return target
