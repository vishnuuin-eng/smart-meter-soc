# Mission 079 — Executed bytes == verified bytes (owner requirement)

Status: **requirement adopted, prototype integrated, baseline
UNFROZEN, production HOLD.** Signature algorithm still
unselected; the stub does not check that a signature covers
version or image. This mission makes the requirement explicit
before scheme selection and closes the one concrete gap found
in the current candidate (stale-tail execution).

## 1. Requirement (normative for signature/image design)

**The bytes executed must be the bytes verified.** External
SPI flash is untrusted and mutable at all times, including
after a successful verification. Therefore:

1. **No XIP.** Code never executes directly from external
   flash. Every executable image is first copied on-chip
   (imem SRAM) and verified; execution is only from that copy.
2. **Verify the copy, or the exact stream written to it,**
   and gate fetch until verification passes. Preferred
   production form: hash/MAC computed over the on-chip copy
   read back from SRAM, so write-path faults are covered too.
   Current candidate hashes the stream as it is written
   (trusted write path assumption, recorded in §3).
3. **Every (re)load re-verifies.** A flash swap after boot is
   irrelevant while executing the SRAM copy; the moment code
   reloads (overlay slot change, A/B fallback, recovery), the
   new bytes are verified again before fetch is enabled.
   `overlay_valid` drops at load start and rises only on
   tag/hash + ABI + slot-id + entry/length match.
4. **Exact-range execution.** Fetch is legal only inside
   `[0, resident_len)` and `[0x1400, 0x1400+overlay_len)` —
   the exact verified lengths, latched only on success.
   Stale SRAM tail bytes beyond a shorter verified image
   (previous longer overlay/resident) must fault, not execute.
   Entry point and length are part of the verified header /
   signed manifest, so entry cannot point into unverified tail.
5. **No other writer.** CPU has no imem write path; DMA/debug/
   test paths must not write imem after verification without
   invalidating the verified state (debug/test lock fuses,
   Mission 077). Any imem write outside the loader clears
   boot/overlay validity.
6. **Data is bound too.** Constants (.rodata/.srodata) inside
   the verified length are covered by the same hash/MAC;
   constants outside it are unreachable as data only if the
   bus-read path is also range-checked — **open item**: the
   current guard gates fetch; imem data reads of stale tail
   are a lesser (non-execution) leak and must be audited
   before freeze.

## 2. TOCTOU timeline and where each swap is caught

| Swap moment | Caught by |
|---|---|
| Header read, then payload swapped before streaming | MAC/hash covers header words + payload as one message; mismatch ⇒ fail-closed, CPU held / overlay_valid stays 0 |
| Payload swapped mid-stream | Streamed bytes are what is MAC'd and written; tag mismatch at end; fetch never enabled for that load |
| Flash swapped after successful verify, code running from SRAM | Irrelevant: executed copy unchanged; no XIP path exists |
| Flash swapped, then overlay reload requested | Reload re-streams + re-verifies; swapped bytes fail tag/hash vs signed manifest entry |
| Shorter overlay replaces longer; jump into old tail | `exec_window_guard` length bound faults (new, §4) |
| Resident/overlay entry pointed into tail | Entry is in MAC'd header / signed manifest and range-checked `< length` |
| Version/key swapped during signature check | Latched at start (Mission 078); signature must cover latched version + manifest digest |
| Mutable code writes imem after verify | No CPU write path; loader-only writes clear validity first |

## 3. Current candidate audit (boot_verify, Mission 069)

Already satisfying the requirement in structure: streams
flash → imem while computing AES-128 CBC-MAC over
header+payload, CPU held until boot tag match,
`overlay_valid` only on tag+ABI+slot match, fetch gate
illegal-instruction otherwise, CPU has no imem write path.
Honest limits unchanged: symmetric MAC key has no qualified
OTP home yet (integrity-only with a known key), no
anti-rollback binding in the MAC image, stream-hash rather
than SRAM-readback hash, signature scheme unselected.

**Gap found and fixed this mission:** fetch gate checked
only the overlay *window* (0x1400–0x1FFF), not the verified
*length*. A shorter overlay (or resident) left the previous
image's tail executable — verified bytes ≠ executed bytes.
Fix: `boot_verify` now latches `resident_len`/`overlay_len`
only on tag match (cleared at load start / on error), and
`soc_full8` fetch goes through `exec_window_guard`, which
also closes cold resident (≥0x1000) during loads while
keeping the hot bank0 ISR/poll set running, and fails
closed on corrupt length values.

## 4. Signed image format (prototype, for scheme selection)

With 5 KB resident + 3 KB overlay window, whole-image
copy-verify works for resident; overlays need per-load
verification against a signed table because they reload
throughout runtime. Prototype in `tools/manifest.py`:

```
manifest (canonical bytes, signed as one payload):
  header: magic 'SMMF', format_ver, abi_ver, sec_version
  entry[0]: resident  slot0 kind0 len entry_off sha256(payload)
  entry[n]: overlay   slotN kind1 len entry_off sha256(payload)  (sorted)
signature over: manifest bytes exactly (covers version, abi,
  every slot's length/entry/hash -- no field substitutable)
```

Boot: verify signature under latched fused-hash key →
copy resident → hash copy → compare entry[0] → set
resident_len → release CPU. Overlay load: copy slot →
hash copy → compare that slot's entry (requested slot_id
must match) → set overlay_len/valid → call entry.
Manifest itself is copied on-chip and retained (or its
digest + table retained) so later overlay checks do not
re-trust flash; if manifest is re-read from flash per load,
its signature must be re-verified per load. Table size:
38 B/entry; ~7 slots ≈ 278 B + signature — fits resident
budget discussion, exact slot count from FW partition.

Alternatives considered: per-overlay individual signatures
(more verify operations, version/abi binding per slot must
be repeated; rejected as primary), Merkle tree over blocks
(unneeded at 3 KB slot size; revisit only if slot size or
count grows), whole-flash hash at boot only (**rejected**:
does not bind later overlay reloads — the TOCTOU hole this
requirement exists to close).

## 5. Signature scheme selection criteria (before choosing)

Must be decided with ROM size, verify time/energy at boot
and per overlay-manifest check, and tender/standards input
(all currently absent — do not invent requirements):

| Criterion | Why it binds here |
|---|---|
| Public-key size vs fused hash slot | Current latch/hash path is 256-bit; Ed25519 pubkey = 32 B fits as-is. ECDSA P-256 uncompressed = 64 B, RSA-3072 = 384 B: both force latch/hash-path redesign (hash still 256-bit, presented key wider) |
| Verify-only code/ROM size | ROM verifier is immutable; smallest auditable verify implementation wins. RSA verify is simple but key/sig large; Ed25519 verify moderate; ECDSA verify moderate + point validation pitfalls |
| Determinism / no RNG needed | Verify-only on meter; signing offline. Schemes needing verifier randomness or fault-sensitive inversions are disfavoured |
| Signature size in flash image | Ed25519/ECDSA ≈64 B; RSA-3072 384 B; hash-based (LMS/XMSS) 1–3 KB and stateful signing — likely too large/stateful for this image budget, list only if PQ is tender-mandated |
| Side-channel / fault behaviour | Public-key verify: secret is off-meter; main risk is fault injection skipping checks — duplicated/branchless decision + independent review, scheme-independent |
| Standards/tender acceptance | Unknown until licensed IS 16444/15959 + tender in hand; algorithm agility via format_ver + 2 key slots is the hedge |
| Long service life / PQ horizon | Meter life vs cryptanalytic horizon is a product decision; 2-slot revocation covers key compromise, not algorithm break of both slots |

Working candidate to evaluate first: **Ed25519** (32 B key
fits current design, 64 B signature, deterministic, mature
verify-only implementations) — candidate only, **not
selected**, pending ROM-size/verify-time measurement and
tender/standards check. Whatever is chosen, the signed
payload is the §4 manifest bytes; a scheme that cannot
cover version+table as one payload is disqualified.

## 6. Tests [M]

- `tb/tb_exec_window_guard.v`: **20/20 PASS** (iverilog
  12.0). Includes resident/overlay stale tail, shorter
  replacement overlay tail, reload TOCTOU (busy overrides
  stale valid), hot bank0 during load, alias/corrupt-length
  fail-closed. First run caught a real bug: `IMEM_BYTES`
  13-bit truncation of 0x2000 — fixed to 14-bit.
- `tools/test_manifest.py`: **8/8 PASS**. Flash swap after
  manifest verify, slot substitution, entry/length binding,
  version in signed bytes, truncation/duplicate/oversize.
- Regression: `tb_soc_full8` MODE=0 (normal) and MODE=5
  (big resident, IRQ during overlay load) **PASS** with
  guard integrated. Modes 1–4 not rerun this mission.
- Mission 077/078 TB (19/19) and provision tests (24/24)
  unchanged by this mission (rom_verifier.v untouched;
  DESIGN.md requirement cross-reference added).

## 7. Still open

Signature algorithm selection + implementation (stub),
SRAM-readback hash vs stream hash decision, imem data-read
range audit, manifest retention location, OTP qualification
(5 V macro), DLMS/device keys, licensed IS 16444/15959 +
tender, independent security + ROM review, 5+3 until
partitioned production ELF guards pass. Production HOLD.
