# Mission 077 — eFuse OTP + ROM verifier design (prototype)

Status: **UNFROZEN working baseline, production HOLD.** This document
designs against the Mission 075 owner baseline and the Mission 076
foundry/ChipIN question pack. Nothing here is frozen for tapeout, no
foundry answer has been received (the Mission 076 pack is prepared,
**not sent**), and no numeric requirement from IS 16444 / IS 15959, a
utility tender, or a foundry datasheet is asserted anywhere below —
those sources are not in hand and their requirements are freeze gates,
not design inputs we may invent.

Companion files: `tools/provision.py` (fuse-map builder / verifier /
burn simulator, stdlib only), `tools/test_provision.py` (24 tests),
`PROVISIONING_FLOW.md` (factory + field procedures).

## 1. Baseline being designed to (Mission 075, owner decision)

1. Boot trust = eFuse OTP + ROM verifier. Fuse **only public-key
   hashes**, at least **two slots** for revocation. The private
   signing key never goes on the meter. The ROM verifier checks a
   presented public key's hash against a valid, non-revoked slot,
   then verifies the image signature with that key.
2. Meter secrets (DLMS/device keys) are a **separate decision**. They
   need rotation, eFuses may be readable by a physical attacker, and
   a secure element may still be justified for them even though boot
   trust is eFuse + ROM. Nothing in this design fuses a secret.
3. Rollback counter is finite: bump **only for security fixes**, burn
   **after** the new image boots successfully, and the burn must be
   power-loss safe — an interrupted burn must neither brick the meter
   nor leave rollback open (redundant/unary encoding +
   verify-after-burn + boot fallback, §6).
4. Freeze is blocked until: a qualified OTP macro including in-field
   programming is confirmed, utility tender key requirements are
   checked, the ROM verifier gets independent review, and the
   existing licensed IS 16444 / IS 15959 check plus independent
   security review gates pass (§9).

## 2. What is known and not known about the GF180 eFuse (Missions 075/076)

- [M] The open PDK ships precompiled eFuse macros
  (`gf180mcu_re_efuse`, from the open-source `gf180_efuse_compiler`):
  async 1x8, SPI 256x8, Wishbone 32x8 / 128x8 / 64x32 / 1024x32,
  native array 64x32, with GDS/LEF/lib/verilog.
- [M] Those macros are **5 V-domain** (Liberty corners 4.50 / 5.00 /
  5.50 V, 5 V standard-cell library). The SoC core is 3.3 V.
- [R] Reported Tiny Tapeout GF180 experiments: no stock eFuse blew at
  3.3 V on one measured chip, all blew at 5 V, some at 4.5 V. 3.3 V
  programming is experimental/unproven.
- NOT FOUND in the open PDK: qualified OTP macro datasheet,
  programming voltage/current/pulse specification, retention or
  endurance data, read margin over PVT/temperature (target ≤105 °C),
  in-field programming qualification, failure-rate data.
- Mission 076 additions: **boot reads are also uncharacterised at
  3.3 V** — the ROM depends on the 5 V rail plus level shifters on
  every boot, so rail sequencing/brownout behaviour is part of the
  freeze gate, not an afterthought. In-field programming carries the
  revocation and rollback functions; factory-only fusing keeps the
  key hashes but loses both field functions.

Verdict carried forward unchanged: eFuse device + open macros exist;
a **qualified** OTP macro for production, including in-field
programming at our supply, is **not confirmed**. Silence from the
foundry is not qualification.

## 3. Architecture

```
                 offline (never on meter)
              ┌────────────────────────────┐
              │ private signing key(s)     │  key ceremony,
              │ HSM / offline signer       │  PROVISIONING_FLOW.md
              └─────────────┬──────────────┘
                            │ signs firmware image
                            ▼
   presented pubkey ──► SHA-256 ──► compare vs fuse slots ──┐
   signed image ────────────────────────────────────────────┤
                                                            ▼
   ┌──────────────┐   read    ┌───────────────┐   pass   ┌────────────┐
   │ eFuse OTP    │ ────────► │ ROM verifier  │ ───────► │ boot image │
   │ 1024-bit map │  (5 V     │ (immutable)   │          └────────────┘
   │ hashes only  │   domain) │ fail-closed   │   fail   ┌────────────┐
   └──────────────┘           └───────────────┘ ───────► │ halt /     │
        ▲ burn (factory +                         │ recovery, no │
        │ in-field revoke/                        │ unsigned exec│
        │ rollback only)                          └────────────┘
   provisioning / update agent (authenticated, see flow doc)
```

Trust chain: ROM (immutable, assumed correct — independent review is
a freeze gate) → fuse map (hashes, validity, revocation, rollback
level, locks) → presented public key → image signature → image.
Anything after the ROM is replaceable only if it chains back to a
non-revoked fused hash at an acceptable rollback level.

Design rules that follow from the baseline:

- **Hashes only.** Fuse contents are public information by design;
  the design must remain secure if every fuse bit is read out by a
  physical attacker (see threat model, §7). This is precisely why
  DLMS/device keys are excluded.
- **Fail closed.** Any inconsistency — no active slot, malformed
  rollback encoding, hash mismatch, signature failure, image rollback
  level below the fused level, unreadable fuses, 5 V rail not proven
  good — stops the boot. There is no "boot anyway" path and no
  unsigned recovery image; recovery, if offered at all, is itself a
  signed image verified the same way (its exact form is a separate
  decision, not specified here).
- **Monotonic state only.** Every fuse transition is 0→1. Revocation,
  rollback and locks are all expressed as burning more bits, never
  clearing. The provisioning tool rejects any target that would
  require clearing a burned bit.
- **Two slots minimum.** Slot0/slot1 hold hashes of *distinct* keys
  (the tool rejects identical slot hashes — revoking one must not
  revoke both). A third slot is possible only by re-carving the
  reserved region before freeze; the current map does not provide
  one, and two is the owner-stated minimum, not a proven optimum.

## 4. Fuse map (1024 bits)

Bit numbering: bit *n* is `(value >> n) & 1`. Serialisation is
128 bytes little-endian, hex-encoded, so the first 64 hex characters
are exactly the slot0 digest hex and the next 64 the slot1 digest
hex — chosen so a human auditor can check a map against a manifest
without a tool.

| Bits | Field | Meaning |
|---|---|---|
| [255:0] | slot0 hash | SHA-256(pubkey0), digest byte 0 in bits [7:0] |
| [511:256] | slot1 hash | SHA-256(pubkey1), digest byte 0 in bits [263:256] |
| 512 | valid0 | slot0 hash complete + readback-verified; slot trusted (unless revoked) |
| 513 | revoke0 | slot0 permanently distrusted; implies valid0 was set |
| 514 | valid1 | as valid0, for slot1 |
| 515 | revoke1 | as revoke0, for slot1 |
| [579:516] | rollback | 32 unary pairs; pair *i* = bits 516+2*i*, 517+2*i*; level *N* = first *N* pairs fully burned |
| 580 | provision_lock | no further provisioning burns accepted |
| 581 | test_lock | test access locked out |
| 582 | debug_lock | debug access locked out |
| [1023:583] | reserved | must be zero; any set bit is an invariant violation |

Used: 583 of 1024 bits. The reserved 441 bits are deliberate headroom
for pre-freeze changes (e.g. ECC/redundancy for read margin, a third
key slot, per-unit identity bits) — **not** spare capacity to spend
casually, because several of those uses are exactly what foundry
answers may force (§8). Whether ECC/redundancy is needed at all
depends on read-margin data we do not have.

Invariants enforced by `tools/provision.py verify-map`:

- reserved bits all zero;
- a valid slot's hash is nonzero; a hash present without its valid
  bit is a partial/abandoned burn and is flagged, never trusted;
- revoked ⇒ valid (revocation of a never-valid slot is meaningless
  and indicates corruption or a sequencing bug);
- slot0 and slot1 hashes differ when both are valid;
- rollback pairs are prefix-filled and each burned pair has **both**
  bits burned (a half-burned pair is flagged for completion; boot
  counts it fail-closed, §6);
- at least one valid, non-revoked slot (error unless explicitly
  waived for an unprovisioned/end-of-life map);
- provision_lock burned with no active slot is an error (the unit
  could never be given a trusted key);
- unburned locks, and single-slot provisioning, are warnings: legal
  mid-provisioning states that must not be mistaken for a finished
  production map.

### Rollback encoding rationale

Unary pairs, 32 levels. One bit per level would be denser but a
single marginal/failed burn would silently leave rollback open, and
a single spurious read would falsely raise the level. A pair gives:
(i) redundancy — the level only advances cleanly when both bits read
burned; (ii) a detectable partial state (01/10) that provisioning
must complete and boot treats fail-closed; (iii) prefix structure —
any burned pair after an unburned pair is corruption, not a level.
32 levels is a **finite budget**: at one bump per security fix, the
counter must outlive the meter's update history. Whether 32 is
enough depends on update policy and service life, which are product
decisions not yet made; the number is a prototype choice inside a
1024-bit macro, not a derived requirement. When the counter is
exhausted, no further rollback protection can be added — that end
state needs a product decision before freeze, not after.

### Locks

Three independent lock bits so test/debug lockout and provisioning
lockout can be sequenced and audited separately. Burn order is
test/debug first, provision_lock **last** (§5): until provision_lock
reads burned, a provisioning error can still be corrected by burning
more bits; after it, the map is final except for the in-field
revoke/rollback burns, which the lock must be designed to still
permit — *how* the hardware distinguishes "provisioning" burns from
"field" burns (separate enables, ROM-mediated burn path, or
foundry macro features) is an open design/foundry question, listed
in §8. If the macro offers only a single global write-disable, this
lock semantics cannot be implemented as drawn and the architecture
must change before freeze. That is a real risk, not a detail.

## 5. Boot sequence (ROM verifier)

1. Power-on reset; hold core in reset until supplies are proven good
   (§6.1 sequencing — exact thresholds/timing are foundry/PMIC
   data, not invented here).
2. Bring up the 5 V eFuse domain; read the full 1024-bit fuse map
   through level shifters into the 3.3 V domain. Read failure,
   timeout, or rail-not-good ⇒ fail closed (halt, no execution of
   mutable code).
3. Validate map structure: reserved zero, at least one valid
   non-revoked slot, rollback encoding prefix-formed (partial next
   pair counted fail-closed per §6.2; non-prefix corruption ⇒ fail
   closed).
4. Load candidate image + presented public key + signature +
   image rollback level (image format itself is not frozen;
   signature algorithm unselected, §7). **Latch the presented
   public key and image rollback level when boot starts** and
   use only those copies thereafter: the signature verifier
   receives the latched key (`sig_pubkey`) and latched level
   (`sig_image_sec_version`), and the rollback burn target is
   the latched level. Mutating the live inputs during
   signature verification or after boot_allow must have no
   effect (otherwise a mutable source could swap in an
   unfused key after the hash check, or drive the version to
   32 and irreversibly exhaust the finite counter).
5. SHA-256(presented pubkey) must equal a valid, non-revoked slot
   hash. No match ⇒ reject image.
6. Image rollback level must be ≥ fused effective level. Below ⇒
   reject (this is the anti-rollback check).
7. Verify image signature under the **latched** public key. The
   signature must cover the image digest **and the latched
   image rollback level** in its signed payload, so the level
   cannot be substituted independently of the signed image.
   Failure ⇒ reject. (Requirement on the future verifier;
   the prototype stub does not implement it.)
   **Executed bytes == verified bytes (Mission 079):** no XIP
   from external flash; code executes only from the on-chip
   copy verified at load, every overlay (re)load re-verifies
   against a signed per-slot hash-table manifest (version +
   abi + slot length/entry/hash in one signed payload), and
   fetch is bounded to the exact verified lengths so stale
   SRAM tail cannot execute. See
   `../mission079_exec_verified/EXECUTED_EQUALS_VERIFIED.md`
   for the requirement, TOCTOU table, manifest prototype,
   signature-scheme selection criteria, and the stale-tail
   gap found/fixed in the Mission 069 candidate.
8. Only now transfer control to the image. If the image is a new
   security-fix level above the fused level, the rollback burn is
   performed **after** the image has booted successfully (defined
   success criteria and who triggers the burn: PROVISIONING_FLOW.md),
   then readback-verified; the next boot enforces the new level.
   A half-burned pair left by an interrupted burn is completed
   the same way even when the image level equals the effective
   (partial-counted) level: rollback_pending is set whenever a
   partial pair exists, so the level never rests on a single
   bit.

Ordering note: hash comparison (step 5) before signature verify
(step 7) means an attacker-supplied key is rejected cheaply and the
expensive verify only runs for a fused key. Constant-time concerns
for the hash compare are minor (hashes are public) but the ROM
review should still confirm no early-exit path skips later checks.

## 6. Power, sequencing and power-loss analysis

### 6.1 5 V sequencing / brownout (every boot, not just programming)

The macro is 5 V-domain; the core is 3.3 V. Consequences that must be
designed for, pending foundry answers:

- A 5 V rail (external supply or charge pump) plus level shifting is
  needed **on every boot** just to read the fuses, before any mutable
  code runs. Rail generation cost/area is unquantified (§8).
- Sequencing: core must not execute ROM verifier steps that consume
  fuse data until the 5 V domain is up and the read is complete and
  sane. A brownout of either rail mid-read must produce a failed
  boot, never a boot on garbage fuse data. In particular, a read
  that returns all-zeros (rail down, sense amps off) must not be
  interpretable as "no locks, level 0, slot invalid → try fallback":
  all-zero is *unprovisioned* and fails closed at step 3, and the
  design must additionally distinguish "read failed" from "read
  succeeded, map is zero" if the macro provides any status/error
  signalling — whether it does is a foundry question.
- Programming needs more than the read rail: programming
  voltage/current/pulse conditions are unqualified, current delivery
  during a burn must not collapse the rail for the rest of the SoC,
  and a brownout **during** a burn is the mid-burn case analysed
  below. In-field burn energy/thermal behaviour in a sealed meter
  is uncharacterised.
- No numeric thresholds, timings or currents are stated here because
  none are known; inventing them would be fabrication. They are
  Mission 076 question-pack items.

### 6.2 Mid-burn power-loss cases

General resume rule (implemented in `tools/provision.py
simulate-burn`): after any interruption, **re-read the fuses,
recompute the plan from the readback, burn only bits that still read
0, never re-burn a bit that reads 1** (re-burn safety is a foundry
question, not assumed). Burn order — hashes, rollback pairs,
readback checkpoint, valid bits, revoke bits, readback checkpoint,
test/debug locks, provision_lock last, final readback — is chosen so
every interruption lands in a state that is either untrusted-but-
resumable or fully committed:

| Interruption point | State after power loss | Boot behaviour | Resume |
|---|---|---|---|
| During slot hash burn | partial hash, valid bit clear | slot ignored (untrusted); other slot, if valid, still boots | burn remaining zero hash bits, readback-verify, then valid bit |
| After hash, before valid bit | complete hash, valid clear | slot ignored; flagged as partial provisioning | readback-verify hash, burn valid bit |
| During rollback pair burn | one bit of next pair burned | **fail-closed:** partial pair counts as the new level — old image blocked, new image (which already booted successfully before the burn started) unaffected | complete the pair first, then verify |
| Between rollback pairs | level = completed pairs | new level enforced for completed pairs only | burn remaining pairs |
| During valid-bit burn | valid bit reads 0 or 1 | 0: slot untrusted; 1: hash was already readback-verified, slot trusted | if 0, burn valid bit; if 1, nothing |
| During revoke-bit burn | revoke bit reads 0 or 1 | 0: **old key still accepted — revocation window open**; 1: revoked | retry/complete revoke + readback before declaring revocation done |
| During test/debug lock burn | that access may still be open | normal boot unaffected | burn remaining lock bit(s), verify |
| During provision_lock burn | provisioning may still be possible | normal boot unaffected | burn provision_lock last, final readback |
| Brownout corrupts a read (not a burn) | map readback garbage | must fail closed, never boot on it (§6.1) | re-read on clean power; a *burn* decision must never be taken from an unverified readback |

Two honest limits of this table: (1) it assumes a burn either
completes a bit or leaves it reading 0 — a bit left in a marginal
state that reads 1 now and 0 later (or vice versa over temperature/
ageing) breaks the reasoning, and only foundry read-margin/retention
data can retire that; the pair encoding and readback-verify mitigate
but do not eliminate it. (2) The revoke row is the one case where
power loss leaves a security window open rather than closed; the
procedure (PROVISIONING_FLOW.md) therefore treats revocation as
incomplete until readback confirms the bit, and retries on every
subsequent boot/contact until confirmed.

## 7. Threat model and residual risks

Assets: integrity of executed firmware; availability of the meter
(not bricking it); the private signing key (off-meter); DLMS/device
keys (separate decision, explicitly not protected by this design).

Adversaries considered: remote attacker who can deliver firmware
updates / network traffic but not touch the meter; physical attacker
with the meter in hand (readout, probing, fault injection); supply-
chain attacker at provisioning; compromised or lost signing key.

| Threat | Mitigation in this design | Residual risk |
|---|---|---|
| Forged firmware (remote) | ROM verifies signature under a key whose hash is fused | Signature algorithm **unselected**; ROM verifier unreviewed; image format unfrozen — all freeze gates |
| Rollback to vulnerable signed firmware | unary rollback counter, burn after successful boot, fail-closed partial pair | finite 32 levels; burn depends on in-field programming being qualified; exhaustion policy undecided |
| Signing-key compromise | ≥2 slots; revoke compromised slot, sign with the other | only two slots: second compromise (or loss) leaves no trusted key; revocation only takes effect on meters that receive and complete the revoke burn; meters never contacted keep trusting the old key |
| Physical fuse readout | hashes only — readout reveals public information | readout of *other* state (DLMS/device keys if stored insecurely) is the separate decision; secure element may still be justified there. Fuse readout may also aid targeted fault injection |
| Fault injection (glitch the verifier / fuse read) | fail-closed structure checks; pair encoding; hash-then-verify order | **not** designed against yet: no redundancy in ROM checks, no glitch sensors, no duplicated compare specified. Independent security review must scope this; do not claim resistance |
| Provisioning-station compromise / wrong hashes fused | manifest + readback verify + audit records (flow doc); hashes are public so station needs no secret | a station that fuses an attacker's key hash before provision_lock owns the unit permanently; process controls, not cryptography, carry this |
| Denial of service / bricking | burn order + resume semantics; rollback burn only after successful boot | attacker who can trigger burns (if burn path is reachable from mutable code) could exhaust rollback or revoke both slots — burn-path authorisation design is open (§8); marginal-bit behaviour unknown (§6.2) |
| Debug/test access left open | test_lock / debug_lock bits, burned before provision_lock | what these locks actually disable in hardware is undefined until the debug/test architecture is specified and reviewed |

Explicit non-goals / unselected: signature algorithm and key size
(therefore canonical public-key encoding, ROM code size, verify time
and energy are all unknown); image format; DLMS/device-key storage
and rotation; secure-element decision; anti-tamper enclosure
measures. Each needs its own decision; none is smuggled into this
prototype.

## 8. Dependencies on foundry / ChipIN answers (Mission 076 pack)

Prepared, **not sent**; sending needs explicit owner approval with
the pack's OWNER_FILL items complete. Design elements that cannot
freeze until answers arrive:

1. Qualified OTP macro exists for this process option, qualified to
   the ≤105 °C target, with retention / read-margin / failure-rate
   data — or the baseline itself must change (Mission 076
   contingency cases A–E: qualified+in-field; factory-only, losing
   field revocation/rollback; 5 V-every-boot rail cost; no qualified
   OTP; readable fuses — the last is already assumed).
2. Read supply and level shifting: can the macro be read reliably
   with a 3.3 V core, what 5 V generation (pump vs rail) is
   supported, area/cost, sequencing and brownout behaviour,
   read-error signalling.
3. In-field programming: voltage/current/pulse, qualification for
   field (vs factory-only) burns, re-burn of an already-burned bit,
   marginal-bit behaviour, burn authorisation/lock granularity
   (can provision_lock still permit revoke/rollback burns? §4).
4. Factory flow: per-unit provisioning support, test readout locks,
   signoff decks (DRC/LVS/timing for the macro in our flow).
5. Alternatives if no qualified OTP: what the foundry/ChipIN route
   offers instead, and at what cost/schedule.

Until (1)–(3) are answered, every burn in this document is a
simulation. `tools/provision.py` drives no hardware.

## 9. Freeze-gate checklist

Baseline must not freeze for tapeout until all of these close.
Sources: Mission 075 conditions, Mission 076 contingency checklist,
standing project gates.

- [ ] Foundry/ChipIN question pack sent (owner approval + OWNER_FILL)
      and answered: qualified macro, in-field programming, 5 V
      read/programme sequencing and brownout, retention/read margin
      to ≤105 °C, lock granularity, signoff decks (§8).
- [ ] Contingency case selected from the answers (Mission 076 A–E);
      if factory-only or no qualified OTP, owner decision on
      revocation/rollback replacement (e.g. secure element) —
      signed flash lists are replayable and are not equivalent.
- [ ] Signature algorithm, key size and canonical public-key
      encoding selected (criteria: Mission 079 §5; Ed25519 is
      the working candidate, not selected); ROM verifier
      implemented and independently reviewed. Signed payload
      must be the Mission 079 manifest (executed == verified).
- [ ] Image format frozen (presented key, signature, rollback level
      fields; recovery image policy decided).
- [ ] Burn-path authorisation designed (who/what may trigger revoke
      and rollback burns; mutable code must not burn arbitrarily)
      and reviewed, including fault-injection scope.
- [ ] DLMS/device-key storage + rotation decided separately
      (secure element yes/no) — not fused by default.
- [ ] Utility tender key requirements checked (tender currently
      absent; requirements unknown, not assumed).
- [ ] Licensed IS 16444 / IS 15959 check completed for the relevant
      security/provisioning clauses.
- [ ] Independent security review of the whole boot/provisioning
      design (not only the ROM code) before production.
- [ ] Rollback budget policy: what counts as a security fix worth a
      level, expected bumps over service life vs 32 available,
      exhaustion end-state.
- [ ] Provisioning process qualified end-to-end on real hardware
      (burn + readback + lock + audit) at the chosen macro's actual
      programming conditions.
- [ ] Area/power re-estimated from the actual qualified macro and
      5 V generation choice (§10 is a class estimate only).

## 10. Area estimate (labelled estimate, not a measurement)

Mission 075 measured the open-PDK macro LEF sizes [M]: the
1024-bit-class Wishbone macro (128x8) is 464.46 x 365.825 µm ≈
**169,925 µm²**. This design's 1024-bit map fits that class, so
~169,925 µm² is the current **area estimate for the eFuse macro
alone**.

What that number does **not** include: 5 V generation (charge pump
or rail routing), level shifters, burn-current delivery, ROM
verifier logic/ROM, SHA-256 + signature-verify hardware or software
cost, or any ECC/redundancy the foundry answers may require. It is
also the open macro's size, not a qualified production macro's. Treat
it as an order-of-magnitude placeholder for floorplanning discussion,
replaced by real numbers only after §8 answers and macro selection.
For scale only: 583 of 1024 bits are used; a smaller macro class
(e.g. 256-bit, ~81,470 µm² [M]) cannot hold two 256-bit hashes plus
control, so the 1024-bit class is the smallest open class that fits
this map as drawn.
