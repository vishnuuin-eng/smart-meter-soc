# 2 — Security root-of-trust contract (D-09 / D-20 / D-29)

Offline contract only; extends `continuous-prep/C6` §3 without changing
its conclusions. No crypto implemented, no key generated/provisioned,
no RTL/firmware change. Production security today: **FAIL by record**
(CRC ≠ authentication) [M].

## 1. Assets and adversaries `[P]` (owner confirms threat model)
Assets: billing energy/cal coefficients, DLMS enc/auth keys + invocation
counters, firmware/overlay authenticity, meter identity, relay control,
event/tamper log integrity. Adversaries: network (DLMS association),
board-access (external NOR readout/rewrite — keys readable today [M]),
factory/insider (cloning, overproduction), field tamper (cal/creep
manipulation). Out of scope until owner says otherwise: invasive
silicon attacks (FIB/probing), side-channel/fault-injection lab attacks
— state explicitly, do not silently claim resistance [U].

## 2. Current state [M]
- Boot: hardware SPI loader, A/B slots, CRC32, fallback, boot_fail holds
  CPU [M BOOT_RESULTS]. 13 overlay payloads CRC-only [M C6].
- sec_store in external NOR: provision record (titles, suite-0 keys,
  DRBG seed, LLS password), ping-pong + erase-superseded anti-rollback
  for counters, TX reserve-ahead / RX persist-before-reply, fail-closed
  when flash present-but-unprovisioned [M SEC_STORE_RESULTS]. This
  stops network/torn-write attacks, **not physical extraction** [M].
- DLMS suite-0/HLS-GMAC host+RTL verified [M]; link security ≠ boot
  authenticity — do not conflate [M C6].
- TRNG: RO-based, health register; min-entropy is a silicon measurement,
  no entropy claim yet [M TRNG_RESULTS]. DRBG seed secrecy rests on
  NOR today [M].
- Fit: Ed25519 verify 3–6 KB [E] + 1–2 KB stack [E] vs imem reserve
  1 666 B, stack margin 212 B ⇒ resident-imem verify FAIL [M arithmetic
  C6]; imem 32 KB +~2.7 mm² breaks die/PPA [E C6]. AES-CMAC interim
  ~0.3–0.6 KB imem [E C6]; HW AES exists [M].
- eFuse gf180mcu_re_efuse 32×8: 256 bit, 0.081 mm², 5 V nominal vs
  3.3 V die, unqualified, wrapper undesigned; bit budget 240–272
  tight/over; 128×8 ≈0.170 mm² [E/M C6]. No mask-ROM macro in open
  PDK libs; custom ROM 8–16 KB SRAM-macro-class area [E C6].

## 3. Root-of-trust options (decision matrix, none selected)
| Option | Chain | Area/power/cost | Freeze/floorplan impact | Residual risk |
|---|---|---|---|---|
| A. Integrity-only first silicon | CRC boot as-is, explicitly scoped [M C6 gate] | 0 [M] | None | Board-access attacker owns firmware+keys; production claim BLOCKED |
| B. Immutable boot ROM + pinned pubkey hash | ROM verifies signed image/overlay; eFuse holds hash/rollback counter | ROM 8–16 KB class [E]; verify cycles [U] until measured (proposal S1) | ROM macro floorplan + mask-freeze of ROM content; RTL boot change ⇒ freeze impact | ROM bug unpatchable; algorithm agility none [M C6] |
| C. eFuse-keyed symmetric auth (AES-CMAC/HMAC) | HW AES + per-device key in eFuse; NOR holds wrapped keys only | eFuse 0.081 mm² [M]; CMAC 0.3–0.6 KB imem [E] | eFuse macro + 5 V program supply question [U]; RTL/fw change | Factory key injection = cloning risk if process leaks; symmetric verify key = signing key |
| D. External secure element | Board chip holds keys/verify | Die 0; BOM cost [U], board area [U] | No die floorplan; board/package decision; bus protocol RTL/fw | Bus snooping between SoC and SE unless secure channel; supply-chain [U] |

Hybrid B+C (ROM verify + eFuse rollback/key-wrap) is the usual product
shape `[P]`, but recommending ≠ approving: owner decision SEC in
critical path, before freeze confirmation or explicit option-A scoping
[M C6]. Overlay format (OVL2 header+sig +80 B/slot ×13 [M C6]) and
D-29 provisioning rewrite must be designed **once**, after auth format
freezes — designing twice wastes the 1 666 B reserve.

## 4. Contract requirements `[P]` (any option B/C/D)
1. **Boot chain**: immutable first stage → verify image signature/MAC
   + version ≥ anti-rollback counter → only then release CPU; failure
   = boot_fail, CPU held, relay safe-state defined `[P]` (safe state
   itself is a product/standards decision, TBD-licensed).
2. **Anti-rollback**: monotonic counter in eFuse/OTP or fail-closed
   sec_store [M pattern]; A/B fallback must not resurrect revoked
   version — fallback-vs-revocation policy explicit `[P]`.
3. **Key hierarchy**: root (ROM hash / eFuse key) → device identity →
   DLMS enc/auth keys wrapped at rest; NOR never holds plaintext
   production keys. Key-change via DLMS SET wired before production
   claim (currently not wired [M]).
4. **Provisioning**: factory injection over authenticated channel,
   per-device uniqueness, no dummy/default keys (already policy [M]),
   audit log, HSM/key-ceremony process [U — organisational, owner].
   Test keys vs production keys separated by lifecycle state.
5. **Counters/entropy**: invocation-counter non-reuse preserved across
   rekey/power-fail (existing mechanism [M] regressed, not redesigned);
   TRNG health-test failure ⇒ fail-closed association `[P]`; entropy
   claim only after silicon characterisation [M].
6. **Cal/billing integrity**: cal coefficients + energy records
   authenticated (MAC) or held in protected store; cal_valid alone is
   not tamper evidence. Power-fail save trigger D-24 interaction:
   holdup budget [U] until POR/PSU interface designed.
7. **Debug/test lock**: lifecycle states (§5) gate DFT/test access
   (doc 1 §3), overlay load, and provisioning; lock is one-way in
   production state; failure-analysis return path defined without
   unlocking fleet keys.

## 5. Lifecycle states `[P]`
`blank/test → provisioned → production-locked → (field update via
signed image only) → decommissioned`. Transitions: who, where (wafer/
package/meter factory), what is programmed (trim, keys, counters,
lock), what evidence record is kept. Trim-before-lock ordering with
doc 1 §4: analog trim and cal must complete before production lock,
or lock must leave a narrow authenticated cal path — decide explicitly.

## 6. Acceptance gates `[P]`
| Gate | Criterion | Status |
|---|---|---|
| Threat model | owner-signed scope incl. physical-attack in/out | BLOCKED owner |
| Verify fit | measured verify code size/cycles/stack on target toolchain (C6 step F) | Not run — proposal S1 |
| Negative tests | tampered image/overlay/cal/key/counter each fail closed; rollback refused; torn provision fails closed (existing sec_store tests [M] extended) | Partial [M] |
| Provisioning drill | end-to-end factory flow on test keys, audit record, cloning resistance review | [U] |
| Lifecycle lock | test access demonstrably closed in production state, FA path defined | [U] no DFT yet |
| Standards | DLMS security profile + BIS requirements from licensed texts | BLOCKED D-06 |

## 7. Dependencies
- **Freeze**: boot ROM/loader RTL, overlay format, imem size, AES/TRNG
  interfaces — SEC decision before A2 signing or option-A scoping in
  writing. Flicker AZ/chop RTL change (A4) compounds re-freeze cost if
  sequenced separately.
- **Floorplan**: ROM/eFuse macro area vs 3.3 mm die core (2.6×2.6 mm
  core inside ring [E arithmetic doc 3]); 5 V eFuse program rail
  routing/ESD domain [U]; secure-element option moves cost to board.
- **Manufacturing**: provisioning station time, key-injection security,
  trim/lock ordering (doc 1). **Power**: POR/brown-out + D-24 holdup
  gate data-integrity claims.
