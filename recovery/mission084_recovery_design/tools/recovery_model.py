#!/usr/bin/env python3
"""Mission084 prototype: recovery semantics on Mission083 model.

Design-level model only (HMAC signature stub inherited). NOT RTL.

Rules modelled (DESIGN_RECOVERY_084.md):
1. Burn only the sec_version of the manifest that ACTUALLY booted.
   rom_verifier's last-start latch may hold the newer side B while
   fallback booted A; burning that would brick the meter. The burn
   target is therefore bound at boot-commit time to the booted
   manifest, never to the last verified/last started one.
2. Bad overlay triggers fallback: boot verifies resident AND every
   overlay hash of a candidate set before that set is declared
   booted (and before any rollback burn). A set with a corrupt
   overlay is skipped for the other verified set. No mutable
   "bad set" mark exists, so there is no mark to forge into a
   downgrade. Runtime overlay corruption -> load fails -> reboot
   -> boot check catches it -> fallback.
3. update_seq only orders what is in flash. Restoring an older
   same-sec_version release with flash access is ACCEPTED
   (documented residual); sec_version rollback remains fused.
"""
import hashlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__),
                                "..", "..", "mission083_update_design",
                                "tools"))
from update_model import (Flash, PowerLoss, build_manifest, load_ok,
                          parse_and_verify, write_update,
                          KIND_OVERLAY, KIND_RESIDENT, SIDES)


def verified_sides(flash, key, fused_counter):
    """Both manifests signature/set_id/sec verified, in selection
    order max(sec, seq), tie -> A. Unauthenticated fields never
    select (083 rule retained)."""
    verified = {}
    for i, side in enumerate(SIDES):
        m = parse_and_verify(key, flash.manifest[side], i, fused_counter)
        if m is not None:
            verified[side] = m
    return sorted(verified,
                  key=lambda s: (verified[s]["sec"], verified[s]["seq"],
                                 s == "A"), reverse=True), verified


def set_fully_intact(flash, side, manifest):
    """Resident + EVERY overlay hash matches signed entries.
    This is the boot-time full-set check (084 rule 2)."""
    return all(load_ok(flash, side, manifest, kind, slot)
               for (kind, slot) in manifest["entries"])


def boot(flash, key, fused_counter):
    """Returns dict(side, sec, seq, manifest, burn_target) or None.
    Tries verified sides in selection order; a side boots only if
    its complete set is intact. burn_target is bound HERE to the
    booted manifest's sec_version (084 rule 1) -- the only value
    boot_success may burn toward."""
    order, verified = verified_sides(flash, key, fused_counter)
    for side in order:
        m = verified[side]
        if set_fully_intact(flash, side, m):
            return {"side": side, "sec": m["sec"], "seq": m["seq"],
                    "manifest": m, "burn_target": m["sec"]}
    return None


def burn_after_boot_success(fused_counter, booted):
    """New fused counter after boot_success. Burns ONLY toward the
    booted manifest's sec_version; never decreases, never exceeds
    booted sec even if a newer verified manifest exists in flash."""
    if booted is None:
        return fused_counter
    return max(fused_counter, booted["burn_target"])


def refresh_second_side(flash, key, booted, resident, overlays,
                        update_seq):
    """After a successful security update the old set (lower sec)
    is rejected forever, so fallback is gone until FW writes the
    inactive side with a release at the SAME sec_version as the
    booted one (084 rule 1b). Same release repackaged or newer
    routine release; seq must exceed booted seq so the refreshed
    side is selectable, and it becomes the next boot's winner --
    which is safe because it is a complete verified set at the
    same sec. Returns target side."""
    if update_seq <= booted["seq"]:
        raise ValueError("refresh seq must exceed booted seq")
    return write_update(flash, key, booted["side"], booted["sec"],
                        update_seq, booted["manifest"]["abi"],
                        resident, overlays)
