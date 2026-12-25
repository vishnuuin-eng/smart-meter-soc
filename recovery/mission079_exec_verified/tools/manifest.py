#!/usr/bin/env python3
"""Mission079 signed-manifest prototype (hash table only).

The signature itself is NOT implemented (algorithm unselected).
This tool defines the canonical bytes a future signature must
cover and the per-load check that binds executed bytes to it:
manifest = header(version, abi) + resident entry + sorted
overlay entries (slot_id, length, entry_off, sha256(payload)).
At load time the loader hashes the bytes it copied on-chip
(readback hash preferred; see EXECUTED_EQUALS_VERIFIED.md)
and compares to the signed table entry for the requested
slot. Any flash swap after manifest verification therefore
fails the per-load hash; executing from flash (XIP) is
prohibited by the requirement.
"""
import hashlib, struct

MAGIC = b"SMMF"; FMT_VER = 1
HDR = struct.Struct("<4sHHI")          # magic, fmt, abi, sec_version
ENT = struct.Struct("<BBHH32s")        # slot, kind, len, entry, sha256
KIND_RESIDENT, KIND_OVERLAY = 0, 1
MAX_RESIDENT, MAX_OVERLAY = 5120, 3072

def _entry(slot, kind, payload, entry_off):
    limit = MAX_RESIDENT if kind == KIND_RESIDENT else MAX_OVERLAY
    if not (4 <= len(payload) <= limit):
        raise ValueError(f"payload length {len(payload)} out of range")
    if entry_off >= len(payload) or entry_off & 1:
        raise ValueError("entry_off out of range/odd")
    return ENT.pack(slot, kind, len(payload), entry_off,
                    hashlib.sha256(payload).digest())

def build_manifest(sec_version, abi_ver, resident, resident_entry,
                   overlays):
    """overlays: dict slot_id -> (payload, entry_off). Returns
    canonical bytes to be signed (signature appended by signer)."""
    if not (0 <= sec_version <= 32):
        raise ValueError("sec_version out of rollback range")
    entries = [_entry(0, KIND_RESIDENT, resident, resident_entry)]
    for slot in sorted(overlays):
        if slot == 0 or slot > 255:
            raise ValueError("bad overlay slot_id")
        payload, off = overlays[slot]
        entries.append(_entry(slot, KIND_OVERLAY, payload, off))
    return HDR.pack(MAGIC, FMT_VER, abi_ver, sec_version) + b"".join(entries)

def parse_manifest(data):
    if len(data) < HDR.size + ENT.size or (len(data) - HDR.size) % ENT.size:
        raise ValueError("truncated manifest")
    magic, fmt, abi, ver = HDR.unpack_from(data)
    if magic != MAGIC or fmt != FMT_VER:
        raise ValueError("bad magic/format")
    entries = {}
    for off in range(HDR.size, len(data), ENT.size):
        slot, kind, ln, entry, digest = ENT.unpack_from(data, off)
        key = (kind, slot)
        if key in entries:
            raise ValueError("duplicate entry")
        entries[key] = (ln, entry, digest)
    if (KIND_RESIDENT, 0) not in entries:
        raise ValueError("no resident entry")
    return abi, ver, entries

def verify_load(manifest, kind, slot, copied_bytes, entry_off):
    """Per-load check: copied_bytes are the on-chip copy (or the
    exact stream written to it). Returns True only on exact
    slot/kind/length/entry/hash match."""
    _, _, entries = parse_manifest(manifest)
    ent = entries.get((kind, slot))
    if ent is None:
        return False
    ln, entry, digest = ent
    return (len(copied_bytes) == ln and entry_off == entry and
            hashlib.sha256(copied_bytes).digest() == digest)
