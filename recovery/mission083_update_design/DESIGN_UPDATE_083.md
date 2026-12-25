# Mission 083 — update selection, A/B image sets, latency recount

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype, not secure-boot pass.
Record unchanged: **"loader handshake fixed; signed gate
not yet in SoC; REQUIRE_MANIFEST off."** Design fixes to
Mission082 before RTL; no soc_full8 RTL change.
Supersedes Mission082 §1 A/B rule, §3 fetch-slowdown
figure, §4 boot-latency line. DLMS/HDLC response deadline
and metrology ISR deadline still UNSPECIFIED [U] (owner /
tender input) — 17 ms overlay load still cannot be
passed or failed.

## 1. Signed update sequence (routine updates selectable)

Problem (082): tie on sec_version -> A, and sec_version
rises only for security fixes, so a routine update on B
would never be picked.

Fix: manifest format v2 header (all inside signed bytes):

    magic, fmt=2, abi, sec_version u32, update_seq u32,
    set_id u8, reserved

- sec_version: fused rollback version, <=32, rises ONLY
  for security fixes (Mission075/078 semantics unchanged).
- update_seq: rises on EVERY release, routine included.
  Signer discipline: strictly monotonic per product line;
  u32 at 1 release/day = 11M years, wrap not a practical
  concern, but signer must never reuse/reset (factory
  provisioning starts at seq of shipped image).
- set_id: 0=A, 1=B, must match the sector it was read
  from; a manifest copied to the other sector is rejected
  even though its signature is valid.

Selection (both sides always verified first — signature,
pubkey-hash slot, set_id, sec_version >= fused counter;
unauthenticated fields never select):

    winner = max by (sec_version, update_seq); exact tie -> A

sec_version primary so a security release can never lose
to a higher-seq routine build signed before it; seq
secondary so same-sec routine updates are picked.
sec_version < fused counter rejects that side regardless
of seq (replay with high seq gains nothing). Tampering
seq in flash breaks the signature. Exact tie with
different images = signer error; deterministic A, and FW
update flow must refuse to write a seq <= active seq
(except factory re-provisioning).

Write-side alternation: update always targets the side
NOT currently booted/selected, so writes alternate
A->B->A... The active side is known from boot selection;
if neither side verifies (blank/corrupt), factory
provisioning writes A first. Never write the active set.

## 2. Each manifest owns a complete image set

Problem (082): resident A/B existed, overlay A/B sets did
not; overwriting an overlay the old manifest references
would break fallback after a power cut.

Flash layout (4 KB erase sectors, candidate):

| Region | Addr | Size |
|---|---|---|
| Resident set A | 0x000000 | 128 KB region (5 KB used) |
| Resident set B | 0x020000 | 128 KB region |
| Manifest A | 0x040000 | 4 KB |
| Manifest B | 0x041000 | 4 KB |
| Overlay set A | 0x050000 | 8 slots x 4 KB = 32 KB |
| Overlay set B | 0x060000 | 32 KB |

(Supersedes TB overlay addresses 0x0D1000/0x0D2000.)
Image flash location derives from manifest side, not
from a signed offset field: manifest A can only load
set-A images. Entries still bind exact bytes by SHA-256,
so cross-set mixing fails per-load hash even if location
derivation were bypassed.

Update write order (atomicity):
1. Erase inactive manifest sector FIRST (invalidates any
   stale manifest on that side before its images change).
2. Write complete inactive image set: resident + ALL
   overlays, including unchanged ones (full-set write;
   delta updates forbidden in v1 — flash wear/time cost
   accepted, revisit only with per-slot A/B proof).
3. FW readback-verifies every image hash vs new manifest
   entries before commit.
4. Write manifest sector LAST = single commit point.

Power loss: before step 4, old manifest+set untouched
and bootable (inactive side has no valid manifest);
during step 4, torn manifest fails signature, old side
selected; after step 4, new complete set selected by
seq. No interleaving yields a mixed set, because the
only manifest that can reference new images appears
after all of them are written, and the old manifest's
images are never written. Model-tested at every step
boundary incl. between overlay writes (§5).

Fallback: if winner's resident load hash-fails, try the
other verified manifest + its set (bounded 2 tries);
both fail -> boot_fail, CPU held, never MAC-only.

## 3. ISR fetch budget: 25%, not 12.5%

082 counted only the granted read: 1 cycle in 8 = 12.5%.
Each steal also forces fetch re-presentation (Mission073
stale-Q rule); at up to 2 lost cycles per 8, fetch loss
is nearer 25% during the readback-hash window.

Budget until simulation shows otherwise:
- Fetch throughput during overlay readback hash: 75%.
- Metrology ISR WCET inflation factor x1.33 for any ISR
  execution overlapping the ~0.63 ms hash window; ISR
  deadline check must use inflated WCET, not nominal.
- Data-read clash + steal interaction still owed at RTL;
  grant never during assist write to same bank, never in
  a data-read clash cycle (082 §3c retained).

Cannot pass/fail against ISR deadline: deadline value
still unknown [U]. Requirement stands: owner/tender
supplies metrology ISR deadline + DLMS/HDLC response
deadline before REQUIRE_MANIFEST enablement; overlay
scheduling rule (outside DLMS windows) retained.

## 4. Boot latency recount (signature checks dominate)

082 understated: verifying A and B then re-ingesting the
winner can be THREE signature checks (ingest A, verify;
ingest B, verify; winner A re-ingested + re-verified
because gate retains only last ingest).

Design fix: digest-bound ingest, max TWO signature
checks. Fetch+hash both manifests, signature-verify both
digests (rom_verifier sequencing), then ingest only the
winner into the gate and bind ingested bytes by comparing
their SHA-256 to the already-verified digest — no third
signature check. Fallback to the other manifest reuses
its verified digest the same way. Gate RTL must expose
digest-compare ingest mode; dual entry retention
(~342 B flops, 082) is the alternative, decide at RTL
by area. Verifying both is unavoidable: skipping the
other side on an unauthenticated seq hint could ignore
a security release (higher sec_version) — seq hint may
order verification, never skip it.

Recount @10 MHz [E], signature 10-50 ms each (082
Ed25519 HW estimate, UNMEASURED, alg unselected):

| Path | Non-sig | + signatures | Total |
|---|---|---|---|
| Normal boot (2 manifest, winner resident ok) | 1.3+28.2=29.5 ms | 2 sig | 49.5-129.5 ms |
| Resident fallback (2nd resident try) | 57.7 ms | 2 sig | 77.7-157.7 ms |
| 082 design as written (re-ingest winner) | 57.7 ms | 3 sig | 87.7-207.7 ms |
| Overlay load (runtime, unchanged) | 17.0 ms | 0 (manifest retained) | 17.0 ms |

Signature verify is the largest boot term at the high
end. Alg selection must measure verify latency on
candidate HW/SW before freeze; if 50 ms/sig is real,
consider sig verify in resident-adjacent HW accel or
accept ~130 ms boot — product decision, needs boot-time
requirement from tender/owner [U].

## 5. Prototype + tests

tools/update_model.py: design-level model (HMAC stub for
signature — algorithm unselected; NOT production crypto,
NOT RTL). tools/test_update_model.py 11/11 PASS:
- same-sec_version routine update on B selected (owner
  case 1); write side alternates; security bump wins;
  rollback sec<fused rejected despite seq=9999; tampered
  seq fails signature; exact tie -> A; manifest copied to
  wrong sector rejected; cross-set overlay mixing fails.
- power loss at EVERY write-step boundary (erase,
  resident, overlay1, overlay2, manifest, after commit):
  always old-complete or new-complete, never mixed,
  never unbootable (owner case 2); torn manifest falls
  back; active set bytes+manifest never written.

RTL test plan owed at implementation: same two owner
cases in tb (same-sec update boot; power-cut between
overlay writes via flash model), fetch-integrity + ISR
latency under steal at 25% budget, digest-bound ingest
(no third sig), fallback resident hash-fail.

## 6. Enablement checklist delta (082 §5)

Add: manifest fmt v2 (seq+set_id) in gate/parser +
signer monotonic-seq discipline; full-set update writer
in FW with readback verify + manifest-last commit;
digest-bound ingest (or dual retention) in gate;
DLMS + ISR deadlines supplied. Rest unchanged:
signature selection, OTP qualification, 5+3 production
ELF guards, independent security/ROM review.
REQUIRE_MANIFEST stays off.
