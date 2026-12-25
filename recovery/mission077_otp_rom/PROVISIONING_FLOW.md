# Mission 077 — Provisioning flow: factory, key ceremony, field operations

Status: **UNFROZEN working baseline, production HOLD.** Companion to
`DESIGN.md` (architecture, fuse map, threat model, freeze gates) and
`tools/provision.py` (map builder / verifier / burn simulator).
Nothing in this flow may be executed on production units until the
DESIGN.md §9 freeze gates close — in particular the GF180 eFuse macro
is unqualified (5 V-domain, boot reads at 3.3 V uncharacterised,
in-field programming unconfirmed) and the Mission 076 foundry/ChipIN
question pack is prepared but **not sent**. No IS 16444 / IS 15959,
tender, or foundry numeric requirement is asserted here; those are
gates to check, not inputs we may invent.

One rule governs everything below: **fuse only SHA-256 hashes of
public keys. The private signing key never goes on the meter, never
to the factory floor, and never into the provisioning tool.** The
tool refuses private-key-looking inputs as a backstop, but process
design — the private key simply never being present — is the real
control. DLMS/device keys are a separate decision (rotation, physical
readout, possible secure element) and are **not** provisioned by this
flow.

## 1. Roles

| Role | Holds | Never holds |
|---|---|---|
| Key ceremony participants (§2) | private signing keys, offline | production meters |
| Release signer | signing capability (offline/HSM), public keys | fuse-burning equipment |
| Factory provisioning station | public-key hashes, fuse maps/manifests, burn equipment | any private key, DLMS/device secrets (separate flow if decided) |
| Field update agent (on meter) | signed images, presented public key | private keys; arbitrary burn authority (§5, §6) |
| Auditor | manifests, audit records (§8) | — |

Exact organisational assignment (who operates the factory station,
whether provisioning is at wafer sort, package test, or meter
assembly) depends on foundry answers about the macro's factory flow
and per-unit provisioning support (DESIGN.md §8) and is not decided
here.

## 2. Key ceremony (offline signing keys)

Purpose: create the (at least two) signing key pairs whose public-key
hashes will be fused, such that compromise or loss of one does not
end the product's ability to sign or to revoke.

1. Generate key pair A (primary) and key pair B (revocation/
   successor) in an offline environment. Signature algorithm and key
   size are **unselected** (freeze gate); the ceremony procedure must
   be written for the selected algorithm once chosen, including
   canonical public-key encoding — the exact bytes whose SHA-256 is
   fused. Until the encoding is frozen, any hash produced is a
   prototype artefact, not a production value.
2. Private keys stay offline (HSM or equivalent custody, split
   knowledge / dual control as the owner decides — the mechanism is
   an owner decision, not specified here). They are never copied to
   the factory, the provisioning tool, a meter, or a build server
   that also handles unsigned images without controls.
3. Export only: public keys (canonical encoding), their SHA-256
   hashes, and a ceremony record (date, participants, algorithm,
   hash values, custody arrangement). The hashes are public
   information and are distributed to the factory as data, with
   integrity protection (e.g. signed manifest or out-of-band
   confirmation) because a substituted hash at provisioning time
   permanently owns the unit (DESIGN.md §7).
4. Rehearse revocation before it is needed: confirm a test image
   signed by key B verifies against slot1, and that the field
   revocation procedure (§5) works end-to-end on prototype hardware.
   A successor key that has never signed a booted image is an
   untested assumption.
5. Key lifecycle limits, stated plainly: with exactly two slots, one
   compromise is survivable (revoke + switch), a second is not.
   Whether two slots suffice for the product's service life, or the
   reserved fuse region should carry a third slot before freeze, is
   an owner decision informed by tender requirements once a tender
   exists.

## 3. Per-unit identity

- Each unit gets a unique identity in factory records (serial number
  and whatever binding to die/package the production flow provides).
  **This fuse map contains no per-unit identity bits and no per-unit
  secret**: every unit of a production batch fuses the same two
  public-key hashes, the same initial rollback level, and the same
  locks. That is deliberate — boot trust is a product-level property,
  and per-unit secrets are the separate DLMS/device-key decision.
- The audit record (§8) binds unit identity ↔ fused map (hex +
  SHA-256) ↔ readback result, so any unit's trust state is
  reconstructible from records even though the fuses themselves are
  identical across the batch.
- If a future decision requires on-chip per-unit identity (e.g. a
  fused serial), it must be carved from the reserved bits
  [1023:583] **before freeze**, with its own readout/privacy review.
  It is not in the current map and must not be improvised at the
  factory.

## 4. Factory provisioning flow

Preconditions: freeze gates closed for the macro and flow being used
(DESIGN.md §9); hashes received with integrity protection (§2.3);
burn equipment qualified at the macro's actual programming
conditions (currently unknown — foundry question).

1. **Build the target map** with `tools/provision.py make-map`
   (both public keys or their hashes, initial rollback level —
   normally 0 for a new unit; any nonzero initial level is a product
   decision that spends finite budget — and all three locks).
   Archive the JSON manifest; it is the unit's provisioning intent.
2. **Verify the manifest** independently: `verify-map` must pass
   with no errors and no warnings for a final production map (both
   slots valid and distinct, locks set, reserved zero). A second
   person or an independent station check confirms the two hashes
   against the ceremony record — the tool cannot know the hashes are
   the *right* hashes.
3. **Read the unit's current fuses.** Expect all-zero for a fresh
   unit. A non-zero map on a supposedly fresh unit stops the line
   for that unit: it is either rework, a returned unit, or a process
   escape, and burning on top of an unknown state is forbidden.
4. **Burn in order** (`simulate-burn` prints the exact sequence):
   slot0 hash → slot1 hash → rollback pairs (if any) → **readback
   checkpoint** (hash bits must match target exactly) → valid bits →
   revoke bits (none at factory, normally) → **readback checkpoint**
   (map matches target except locks) → test_lock + debug_lock →
   provision_lock **last** → **final readback** (map equals target
   exactly). Valid bits are never burned before their hash readback
   verifies; locks are never burned before everything else verifies.
5. **Functional check**: boot the unit with a signed test image
   (signed by key A; periodically also key B per §2.4) and confirm
   the ROM verifier accepts it, and rejects an unsigned/corrupted
   image. Fuse readback alone does not prove the boot path.
6. **Record audit entry** (§8) and release the unit. A unit whose
   final readback or functional check fails does not ship; see §7.

## 5. Revocation procedure (in-field)

Trigger: a signing private key is compromised, lost, or retired.
Precondition: in-field programming qualified and the burn path
authorised (DESIGN.md §8/§9) — if the foundry answer is
factory-only fusing, this procedure **does not exist** and the
Mission 076 contingency (secure element or equivalent owner
decision) applies instead; signed revocation lists in flash are
replayable and are not equivalent.

1. Stop signing new images with the affected key immediately;
   sign with the surviving slot's key. (Images already in the field
   signed by the old key remain bootable until each meter completes
   step 3 — revocation is per-meter and eventual, not global and
   instant. Fleet exposure during the rollout window must be
   assessed by the owner; this flow cannot close it faster than
   meters are contacted.)
2. Deliver to each meter, through the authenticated update channel,
   an instruction to burn the affected slot's revoke bit (513 or
   515), itself authorised by an image/instruction signed under the
   **surviving** key — a revocation authorised by the compromised
   key proves nothing. The exact authorisation mechanism is part of
   the burn-path design gate.
3. Meter burns the revoke bit, **readback-verifies it reads 1**, and
   reports completion. Until readback confirms, revocation is
   incomplete (power loss mid-burn leaves the old key accepted —
   DESIGN.md §6.2) and the meter retries on subsequent boots/
   contacts. Fleet tracking records per-unit revocation state;
   uncontacted units are listed as still trusting the old key, not
   assumed revoked.
4. After revocation, images signed by the revoked key must be
   rejected even if otherwise valid; verify this on prototype units
   before fleet rollout.
5. If both slots would end up revoked (second compromise), there is
   no remaining trusted key and no in-band recovery by design; that
   is a product-level incident (recall/replacement decision), not a
   procedure this document can invent.

## 6. Rollback burn procedure (in-field)

Trigger: a security fix raises the minimum acceptable image level.
Rollback levels are finite (32) and are spent **only** on security
fixes, never on routine releases (DESIGN.md §4).

1. Release the fixed image signed under a non-revoked key, carrying
   rollback level *N+1* where *N* is the level it supersedes.
2. Meter verifies and boots the new image **without** burning
   anything first. The burn happens only after the image has booted
   successfully — success criteria (e.g. reached normal operation,
   passed self-checks, survived a defined soak) are a product
   decision to freeze; burning on first boot before the image proves
   itself risks bricking the meter on a bad-but-signed image with no
   way back.
3. After successful boot, the meter burns rollback pair *N*
   (0-indexed next pair: both bits), readback-verifies the pair, and
   records completion. Power loss mid-pair is safe by design: boot
   counts a half-burned pair fail-closed as the new level (old image
   blocked, new image unaffected), and the next boot/contact
   completes the pair (DESIGN.md §6.2, `simulate-burn` resume plan).
4. From then on, images below level *N+1* are rejected at boot even
   if correctly signed.
5. Fleet records track each unit's confirmed rollback level. Units
   that never receive or never complete the update keep accepting
   the old level; that exposure is tracked, not assumed away.
6. Budget discipline: every bump is recorded against the 32-level
   budget with its security justification. Approaching exhaustion
   is escalated to the owner well before the last level, because
   after it, no further rollback protection can ever be added to
   fielded units.

## 7. Test/debug lockout, failure and retry

**Lockout.** test_lock (581) and debug_lock (582) are burned at the
factory after provisioning verifies and before provision_lock
(§4.4). What each lock disables in hardware (scan, debug port, test
modes, fuse readout path) must be specified in the SoC debug/test
architecture and independently reviewed; the fuse bits alone do not
define it. Factory test that needs debug/test access must therefore
complete **before** lockout, and any post-lockout failure analysis
must be planned around locked access — a returned-unit debug story
is an owner/process decision, not an assumption that locks can be
undone. They cannot: burns are irreversible.

**Failure/retry rules** (factory and field):

- **Never re-burn a bit that reads 1**, and never take a burn
  decision from an unverified readback. Resume is always: re-read,
  recompute plan from readback (`simulate-burn --current <readback>
  --map <target>`), burn only remaining zero bits, readback-verify.
  (Re-burn safety and marginal-bit behaviour are foundry questions;
  until answered, this conservative rule stands.)
- **Hash burn incomplete / readback mismatch before valid bit:**
  slot is untrusted and the unit has not shipped; resume the burn.
  If the hash bits cannot be made to match the target (a bit burned
  that should be 0, or a bit that will not burn), the slot is
  permanently wrong: the unit must not ship as a normal unit.
  Disposition (scrap, or downgrade to a single-slot engineering
  unit clearly marked as such) is a quality/owner decision; silently
  shipping single-slot units violates the ≥2-slot baseline.
- **Valid bit burned, later check fails:** the slot is trusted by
  ROM; if its hash is wrong, the only fuse-level remedy is revoking
  that slot, leaving a single-slot unit — same disposition rule as
  above, never silent shipment.
- **Lock burn incomplete:** unit does not ship until final readback
  equals target exactly, locks included. An unlocked unit in the
  field is a process escape to be recalled/quarantined per quality
  process, not patched over.
- **Field revoke/rollback burn incomplete:** retry until readback
  confirms (§5.3, §6.3); report state honestly per unit. A meter
  that cannot complete a burn (hardware fault) is flagged for
  service; it keeps operating on its current image/level — the
  design prefers a live meter at the old level over a bricked one,
  with the exposure recorded.
- **Any impossible target** (would require clearing a burned bit):
  stop; the tool rejects it. It indicates wrong unit, wrong manifest
  or corrupted records — investigate, do not force.

## 8. Audit records

Kept per unit and per fleet operation, retained per the owner's
quality/regulatory process (retention period is not invented here):

- unit identity (§3), date/station/operator or field-channel
  reference;
- target manifest (map hex, map SHA-256, slot hashes, rollback
  level, locks) and the ceremony-record reference for the hashes;
- pre-burn readback, checkpoint readbacks, final readback, and
  `verify-map` verdicts;
- functional boot check result (§4.5);
- every field operation: revocation (which slot, authorising key,
  per-unit completion readback), rollback bump (level, security
  justification, per-unit completion), retries and failures;
- disposition of every failed unit (§7) — no silent scrap/rework.

Records contain hashes and maps only — public information. If an
audit record ever contains a private key or a DLMS/device secret,
that is a security incident, not a filing error.

## 9. What depends on foundry answers

From the Mission 076 pack (prepared, not sent; owner approval +
OWNER_FILL required to send). Until answered, the corresponding flow
steps are simulations:

| Flow element | Depends on |
|---|---|
| Any burn at all (§4) | qualified macro, programming voltage/current/pulse, factory provisioning flow support |
| Boot-time fuse read (§4.5 functional check) | 5 V rail/pump + level shifting, read at 3.3 V core, sequencing/brownout behaviour |
| In-field revocation (§5) and rollback (§6) | in-field programming qualification; if factory-only, both procedures are void and the contingency decision applies |
| Lock semantics (§7) | lock granularity — can provision_lock still permit revoke/rollback burns? what test/debug locks disable |
| Retry rules (§7) | re-burn safety, marginal-bit and read-margin/retention data to ≤105 °C |
| Station design / throughput / cost | macro programming time/current, 5 V generation area/cost, signoff decks |

Also blocking, outside the foundry pack: signature algorithm +
canonical encoding selection, ROM verifier independent review,
burn-path authorisation design, DLMS/device-key decision, utility
tender key requirements, licensed IS 16444 / IS 15959 check, and
independent security review (DESIGN.md §9 checklist).
