# Authenticated overlay design + security verification plan (CP002-06)

Status: DESIGN ONLY — not implemented. Current overlay integrity is
CRC32 only and payload code runs privileged; that is explicitly
**prototype-grade**. CRC32 detects corruption, not tampering: anyone
who can write the SPI NOR (factory, field rework, malicious
provisioning) can substitute arbitrary privileged code. CP002-06
widens the overlay surface from 4 to 9 images (block-transfer
phases), so authentication must land before production provisioning
is treated as trusted. Crypto/keys themselves stay resident in imem
(sec_store, DLMS suite 0); no key material moves to overlay.

## Threat model

- Attacker with physical/flash-write access, or a compromised
  provisioning/update path, replaces an overlay image.
- Rollback to an older, vulnerable-but-validly-signed image.
- Slot confusion: a valid image for slot A replayed into slot B
  (e.g. AARE payload in a block slot) or across meter models.
- Fault injection / torn writes producing a partially valid image
  (must fail closed, as CRC failure does today).
- Out of scope: invasive silicon attacks, side channels on the
  verification itself (note as residual risk for BIS evaluation).

## Design

Header v2 (`OVL2`), keeping the 2 KB slot / ≤1 KB payload geometry:

```
magic "OVL2" | len u32 | entry_off u32 | slot_id u32 |
version u32 (monotonic per slot) | image_id / model binding |
payload | signature
```

- Signature: Ed25519 (preferred: small verify code, no secret on
  device) or ECDSA P-256 if a qualified implementation is already
  available. Verify key: public key pinned in imem ROM (or OTP when
  available); private key offline in factory HSM, never on device.
  HMAC with a device key is rejected as primary: extraction of one
  meter's key forges images for that meter and complicates
  provisioning; acceptable only as a fallback if signature verify
  does not fit the reserve (measure first — verify code must come
  out of the 1,922 B reserve or a further relocation, never by
  shrinking the reserve below 10%).
- Signed data covers header fields + payload, binding slot_id and
  model so images cannot be transplanted between slots/products.
- Anti-rollback: per-slot minimum version in sec_store (existing
  persistent, fail-closed store); reject version < stored minimum;
  update minimum only after a successful authenticated update.
- Loader flow: read header, bounds-check len/entry, read payload,
  verify signature, then CRC32 may be dropped (signature subsumes
  integrity) or kept as a cheap corruption pre-check. Any failure
  returns NULL exactly as today, so every existing degradation path
  (SET temp-failure, AARE drop, pf_append defer, block
  temp-failure/abort) is preserved unchanged.
- Provisioning: factory writes signed images + sec_store minimum
  versions atomically per slot; field update (if ever) writes the
  inactive copy first — note current slots are single-copy, so a
  field-update feature needs A/B slots (flash-map change, owner
  decision) or accepts brick-on-power-cut for that feature only
  (metering must remain unaffected, which the degradation design
  already guarantees).
- Boot images (slots A/B) need the same treatment; overlay
  authentication without boot authentication leaves the loader
  itself replaceable. Sequence both under one signing policy.

## Security verification plan

1. Unit/host: valid image loads; bit-flip in payload/header/
   signature/slot_id/version each rejected; truncated/oversize/
   odd-entry rejected (extend fw/overlay_test.c vectors).
2. Transplant tests: image signed for slot A rejected in slot B;
   image for another model rejected.
3. Rollback test: older signed version rejected after minimum
   version raised; minimum-version update survives power cut
   (simulated NOR, as sec_store_test does).
4. Fuzz the header parser (host, ASan/UBSan) — lengths, entry
   offsets, version wraparound.
5. Timing: verify latency per load measured on target; if per-phase
   verify breaks block-transfer latency budget, cache verification
   per slot per boot with a resident bitmap + payload hash re-check
   on each load (hash of ≤1 KB is cheap vs signature verify) —
   design decision to record with measurements, not assumed.
6. Negative provisioning test: unsigned/CRC-only (`OVL1`) image
   rejected in production build; `OVL1` acceptance, if kept for
   development, behind a build flag that production builds assert
   off.
7. Independent review of verify implementation choice (no homebrew
   crypto; use a reviewed public-domain/licensed implementation
   compatible with the open-source flow) and key-ceremony procedure
   before first production provisioning.

## Open decisions (owner)

- Signature algorithm + implementation licence; verify-code size
  vs reserve.
- Public-key storage: imem ROM now, OTP later?
- A/B slots for field update, or factory-only provisioning.
- Boot-loader authentication in the same programme (recommended).
