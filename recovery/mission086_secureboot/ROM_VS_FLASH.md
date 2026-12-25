# Mission 086 — Where must signature verify live: ROM vs flash

Status: analysis only [M/R]. No size is measured; all sizes
REPORTED (PLAN §7) or BLOCKED. Production HOLD.

## The circularity constraint [M, Missions 075–081]

Root of trust today: eFuse holds SHA-256(pubkey) in 2 revocable
slots; RTL `rom_verifier` checks presented key hash + rollback
version, then hits the signature stub. The manifest gate hashes
manifest + SRAM readback, but nothing yet checks the signature.

Verify code in external flash / flash-loaded resident image
cannot be the root verifier: it would run before anything has
authenticated it, so an attacker who replaces flash replaces
verifier + manifest + presented key together (fuse hash check
alone does not bind the *code* doing the checking). Flash-resident
verify is only sound for later stages (e.g. overlay re-verify)
after a ROM-rooted stage has authenticated the resident image —
and even then it adds no root security, only defence in depth.

Therefore the root signature verify must be one of:

| Option | Trust | Cost / risk | Fit vs 5+3 [R] |
|---|---|---|---|
| A. Mask-ROM SW verify (RV32 code in ROM, CPU executes from ROM or ROM copies itself to SRAM) | Immutable root; matches Mission075 eFuse+ROM baseline | ROM macro + CPU fetch path do not exist yet in SoC [M]; unpatchable — library/algorithm bug = respin; ROM size unknown until §4 measurement | Independent of 5 KB resident / 3 KB overlay partitions; needs its own ROM budget (owner) |
| B. HW RTL accelerator (Ed25519 or P-256 verify in gates, `rom_verifier` drives it) | Immutable root, no ROM code | Largest design/verification burden; area/power unestimated [BLOCKED]; side-channel/fault review; algorithm frozen in silicon | Independent of partitions; area vs 3.3×3.3 mm die unknown |
| C. Flash-resident verify as root | **Unsound** (circular, above) | — | Reported sizes also do not fit: neither candidate fits 3 KB overlay; Ed25519 at reported sizes does not fit 5 KB resident alongside boot code (resident already 4,606 B, 2 B to reserve [M, Mission085]) |
| D. Symmetric MAC only (interim AES-CBC-MAC, current SoC path) | Shared secret in OTP; extraction = forge for all units sharing key; no per-signer revocation story | Already built [M] | Fits, but it is the interim being replaced, not secure boot |

## Recommendation (for owner decision, not taken here)

Option A (ROM-resident verify) is the likely landing spot —
consistent with Mission085 conclusion — *provided* measured
verify-only size + ROM boot code fits a ROM macro the process/
ChipIN can actually supply, and the signed-payload/strictness
decisions (PLAN §6) are frozen before ROM freeze. Option B only
if measured SW latency breaks a real boot deadline (none is
recorded yet — owner to state) or ROM is unavailable. Option C
must not be presented as secure boot in any tender/compliance
document. Option D stays interim until REQUIRE_MANIFEST path is
wired and qualified; REQUIRE_MANIFEST remains 0.

Open inputs: ROM macro availability/size granularity on GF180
(foundry/ChipIN, same channel as OTP qualification [M,
Mission075]), boot-latency budget, tender algorithm requirement.
All BLOCKED/owner — benchmark (PLAN §4) supplies only the
size/stack/cycle row of this table.
