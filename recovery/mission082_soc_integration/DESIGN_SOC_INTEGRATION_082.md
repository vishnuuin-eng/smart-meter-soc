# Mission 082 — SoC integration design (before RTL)

Status record (owner, 2026-12-25): **"loader handshake fixed;
signed gate not yet in SoC; REQUIRE_MANIFEST off."**
CONDITIONAL_PASS evidence, baseline UNFROZEN, production HOLD.
Prototype, not secure-boot pass. This mission is design only:
no soc_full8 RTL change, REQUIRE_MANIFEST stays 0.

## 1. Flash layout (proposed, freeze pending update flow)

Existing candidate map: resident A 0x000000, resident B
0x020000, overlays 0x0D1000/0x0D2000 (TB addresses).
Proposed additions, 4 KB erase-sector aligned, in unused
space between resident B and overlays:

| Region | Addr | Size | Contents |
|---|---|---|---|
| Manifest A | 0x040000 | 4 KB sector | signed manifest blob |
| Manifest B | 0x041000 | 4 KB sector | signed manifest blob |

Manifest blob = [len u16][reserved u16][manifest bytes
(12 + 38/entry, max 9 entries = 354 B)][signature
(alg-dependent, <=512 B budget)][pubkey (<=64 B budget)].
Total <= ~1 KB, one sector each. Length field is
UNTRUSTED: bounds-checked (<= sector- header) before
ingest; signature covers manifest bytes only, so a forged
length can at most truncate/extend into signature bytes
and fail verification. Pubkey is untrusted input whose
SHA-256 must match a fused slot (rom_verifier) — that is
the trust anchor, not its flash location.

A/B rule: try higher sec_version first ONLY after its
signature+rollback check passes; selection by unauthenticated
header fields is forbidden (attacker picks the old one).
Order: ingest A -> verify; ingest B -> verify; keep the
verified one with higher sec_version; tie -> A. If the
kept manifest is B, entries must be re-ingested (gate
retains only last ingest) — or gate gains dual retention
(area: 9 entries x 38 B ~ 342 B flops; decide at RTL).
Simpler v1: verify both digests first via rom_verifier
sequencing, ingest only the winner into the gate.
Rollback: sec_version < fused counter rejects that slot;
both reject -> boot_fail, CPU held. Never fall back to
MAC-only boot.

Update atomicity: write inactive manifest sector + its
images first, verify readback in FW, flip by sec_version
bump (no pointer to corrupt). Power loss mid-update
leaves previous manifest+images intact and bootable;
mixed new-manifest/old-image fails per-load hash
(fail-closed, retry other manifest slot at next boot —
boot FSM must try second manifest if resident load
hash-fails under the first; bounded: 2 manifests x 2
resident slots worst case, see latency).

## 2. Boot order (manifest before resident)

1. pwr_seq: 3.3 V -> pump -> 5 V stable -> level shifters
   -> OTP read enable (Mission077). Brownout latches
   fault, CPU held.
2. OTP fuse map read (hash slots, revoke, rollback).
3. Manifest fetch A/B (SPI, assist owns pins), verify
   signature (stub until alg selected) + pubkey-hash slot
   + sec_version vs rollback. manifest_verified rises.
4. Resident load: boot_verify streams A (then B on fail)
   with interim MAC, then gate readback-hash vs manifest
   entry. boot_done only on both. CPU released.
5. boot_success (FW self-test passed) -> rollback burn
   if pending (Mission078 semantics).
6. Overlay loads at runtime: same MAC + gate hash path;
   overlay_valid only after ld_done&&ld_ok (Mission081).

CPU is held through step 4; no code executes before the
manifest and resident are both verified. Resident FW
never parses the manifest (hardware gate retains entries),
so no resident parser attack surface.

## 3. SRAM readback port sharing

imem8 is single-port sync SRAM (macro: Q cycle after
address, stale-hold on write clash — Mission073).
Current users: CPU fetch (imem_addr), CPU data read
(bus, muxed, fetch not sampling in S_MEM), assist write
(boot_wr). New user: gate readback rb_req/rb_addr.

Arbitration design (priority, by phase):
- Boot phase (CPU held): gate owns read port exclusively
  after loader stream ends. No contention.
- Overlay load (CPU running resident hot bank0):
  loader writes overlay window 0x1400-0x1FFF while CPU
  fetches bank0 — existing clash logic stalls data reads
  to the written bank + re-presentation cycle.
  Readback hash runs AFTER stream+MAC, loader idle.
  Gate readback must NOT steal fetch cycles from bank0
  resident code (metrology ISR deadline). Options:
  (a) Stall CPU fetch during readback hash: 0.63 ms
      full stall — ISR latency unacceptable if ISR in
      bank0 (it is, by 5+3 design). REJECT.
  (b) Interleave: gate gets port only in cycles CPU is
      in S_MEM/S_EXEC not sampling fetch, or fetch addr
      in bank0 while gate reads bank1 — but single port
      is per-macro-bank? imem8 = 8 macros 1KBx8? Verify
      bank granularity at RTL: if macros split by
      address bits, bank0 fetch + bank1 readback may be
      genuinely parallel. NOT assumed here.
  (c) Cycle-steal with bounded fetch stall: gate takes
      1 of every N cycles; fetch_wait inserts bubble.
      Hash latency x N/(N-1)... gate needs ~1 word per
      ~8 cycles (feed 4 B at ~2 cyc/B SHA-bound), so
      port utilisation ~12.5%: steal only when gate
      requests, expected fetch bubble rate <= 1/8 of
      cycles during 0.63 ms, worst-case single bubble
      1 cycle + sync re-presentation. ISR worst-case
      added latency bounded by bubbles in its fetch
      stream (~12.5% slower fetch during hash window).
  DECISION: (c), with rb_req granted only when CPU not
  in a data-read clash cycle; grant = 1 cycle address
  presentation, rb_valid next cycle, fetch re-presents
  its address after (same re-presentation rule as
  Mission073 — stale Q must never be sampled).
  Formal/TB checks owed at RTL: fetch data integrity
  under steal, data-read clash + steal interaction,
  no grant during assist write to same bank.
- Data reads of overlay window during load/hash:
  bus_rdata already gated by overlay_valid; keep.

## 4. Worst-case latency (10 MHz, SCK=clk/2) [E]

Per-16B-block loader cost ~846 cycles (256 SPI + ~590
AES+bus, boot_verify header). SHA readback ~2 cyc/B.

| Path | Cycles | Time |
|---|---|---|
| Manifest fetch+hash (354 B, SPI only) | ~6.5k | 0.65 ms |
| Signature verify | alg TBD | TBD (Ed25519 HW est. 10-50 ms — measure at selection) |
| Resident 5 KB load+MAC+readback | ~282k | 28.2 ms |
| Overlay 3 KB load+MAC+readback | ~170k | 17.0 ms |
| Boot worst (2 manifest tries + 2 resident slots) | ~565k+sig | ~57 ms+sig |
| Boot retry x3 (both slots bad) | — | boot_fail, CPU held |

Overlay load total ~17 ms, of which readback hash adds
0.63 ms (+3.9%) over Mission069 MAC-only. During load:
SPI+AES owned by assist, CPU SPI/AES MMIO gated off,
main-loop DLMS waits; metrology ISR (bank0, no SPI/AES)
runs, fetch bubbles <=12.5% during hash window only.
Protocol impact: DLMS/HDLC response deadline is still
UNSPECIFIED in-tree (Mission068/069 [U]) — 17 ms overlay
stall cannot be judged against an unknown deadline.
Requirement before REQUIRE_MANIFEST enablement: FW must
schedule overlay loads outside DLMS transaction windows
or deadline must be shown > worst-case load + response
build time. Tender/DLMS timing input needed (owner).
Mitigations if deadline tight: double-buffer SPI/AES
(overlay ~11 ms AES-bound), faster SCK, wider SHA feed;
none in candidate.

## 5. Enablement checklist (REQUIRE_MANIFEST 0 -> 1)

1. Manifest fetch FSM + A/B selection per §1-2 (RTL+TB:
   tampered A/good B, old-sec A/new B, both bad,
   mixed manifest/image, power loss mid-fetch).
2. Readback arbiter per §3c (TB: fetch integrity,
   ISR latency bound, clash+steal).
3. Signature algorithm selected + implemented (stub
   removal); sig covers digest+sec_version+latched key.
4. OTP qualified (foundry/ChipIN pack, Mission076) or
   fallback architecture decision.
5. DLMS deadline specified; overlay scheduling rule in FW.
6. Partitioned production ELF guards (5+3) pass.
7. Independent security + ROM verifier review.

Until then: loader handshake fixed; signed gate not yet
in SoC; REQUIRE_MANIFEST off.
