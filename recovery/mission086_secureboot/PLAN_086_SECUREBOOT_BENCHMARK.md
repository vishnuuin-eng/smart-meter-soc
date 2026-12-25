# Mission 086 P1 — Secure-boot signature benchmark: PREPARE ONLY

Status: PREPARED / BLOCKED on owner approval to download/vendor.
No code downloaded, vendored, or written in this mission. No push.
Signature selection NOT_QUALIFIED. REQUIRE_MANIFEST remains 0.
Production HOLD, baseline UNFROZEN.

Labels: [M] measured/local file, [R] reported web/prior mission,
[BLOCKED] cannot know without approved fetch + target run.

## 0. Mission080/081 verification [M, local files]

- Present: `mission080_SUMMARY.md`, `mission081_SUMMARY.md`,
  `mission080_manifest_loader/rtl/{manifest_gate,sha256_stream,
  manifest_loader_glue}.v`, TBs + runners, `mission085_workstreamA/`.
- Content confirms: 080 gate standalone 22/22 but loader handshake
  stale-verdict defect; 081 `ld_done&&ld_ok` glue fix, loader+gate
  8/8, gate 28/28, pwr_fault mid-hash abort (ld_error=6).
  Mission085 reproduced 080 negative control (8 cases, 3 errors)
  and re-verified 081. Not rerun in 086 (prepare-only scope).
- Still open from 080/081: signature algorithm unselected (stub
  checks nothing in RTL), manifest fetch/A-B slots, SRAM readback
  arbitration, REQUIRE_MANIFEST enablement (owner-gated, keep off),
  OTP qualification, independent security/ROM review.

## 1. Bounded evaluation (the whole scope, nothing more)

Exactly two candidates, verify-only, one primary config each:

| # | Algorithm | Library (candidate pin, §2) | Why |
|---|-----------|------------------------------|-----|
| A | Ed25519 (RFC 8032) | Monocypher | Mission079 working candidate; pk 32 B fits existing 256-bit fuse-hash/`sha256_1block` path |
| B | ECDSA P-256 + SHA-256, raw r\|\|s | micro-ecc (uECC) | FIPS-curve alternative if tender/utility requires NIST; digest-input API matches `sig_digest` |

Excluded, with reasons:
- BearSSL: CORRECTION to Mission085 §1(d) — upstream states EdDSA
  is *not yet implemented* (planned) [R, bearssl.org, searched
  2026-12-25]. It cannot benchmark Ed25519. Optional P-256-only
  tie-breaker only if A/B result is ambiguous; not in base scope.
- mbedTLS / wolfSSL / libsodium / OpenSSL: larger / host-only /
  no local source [M, Mission085]; revisit only if DLMS TLS
  reuses the same library (separate owner decision).
- Writing our own primitive: prohibited. Hardware RTL accelerator:
  separate architecture decision (§4), not this benchmark.

Bounds: 2 libraries × 2 opt levels (`-Oz` primary, `-O2` reference)
× 1 target config. No sign/keygen benchmarking (signing is
off-meter), no side-channel lab work, no algorithm beyond A/B,
stop and report if either library fails KATs (§5) — a KAT failure
eliminates, it does not trigger a search for a third library
without owner approval.

## 2. Candidate pins — REPORTED, verify at fetch [R/BLOCKED]

Nothing below is provenance yet. Pins become provenance only via
the fetch procedure in §3. Aggregator/secondary sources were used
for version discovery; do not trust their hashes.

| Library | Candidate pin [R] | Licence [R] | Upstream [R] |
|---|---|---|---|
| Monocypher | 4.0.3 (reported 2026-06-15; fixes EdDSA signing timing leak vs 4.0.2 — signing is off-meter, but pin latest anyway) | BSD-2-Clause OR CC0-1.0 (choose BSD-2, keep notices) | monocypher.org / github.com/LoupVaillant/Monocypher |
| micro-ecc | v1.2 (reported 2026-10-09, contains CVE-2020-27209 fix; v1.1 = 2022-01-22 fallback if v1.2 tag cannot be verified upstream) | BSD-2-Clause | github.com/kmackay/micro-ecc |
| BearSSL (excluded) | 0.6 (2018, beta) | MIT | bearssl.org — no EdDSA, see §1 |

Checks at fetch time (any failure = stop, report, do not substitute):
1. Tag/version exists at the upstream URL above; record commit SHA
   (git) or tarball SHA-256 (release archive) computed locally.
2. Licence file in the fetched tree matches the table; copy it
   verbatim into the vendor dir + NOTICE/SBOM entry.
3. Monocypher: confirm which file/API gives RFC 8032 Ed25519
   (core EdDSA vs optional `monocypher-ed25519`); RFC 8032 KATs
   in §5 are the arbiter — if core API fails them, that is a
   finding, not a licence to patch the library.
4. micro-ecc: build P-256 only (`uECC_SUPPORTS_secp256r1=1`, others
   0), `uECC_OPTIMIZATION_LEVEL` recorded, constant-time config
   recorded (`uECC_CONSTANT_TIME`); verify-only entry point
   `uECC_verify`. Note its RNG/blinding expectations for verify.
5. No modifications to vendored files. Any local patch = separate
   diff file + owner approval, never silent.

## 3. Fetch procedure (requires owner approval naming A+B)

Owner approval must name: libraries, pinned versions, source URLs,
and destination dir (suggested `mission086_secureboot/vendor/`).
Then, in order: download → SHA-256 archive + every vendored file
→ verify against upstream-published checksum/signature if one
exists (second channel; if none exists, record that fact) →
licence check (§2) → `PROVENANCE.md` (URL, version, commit/archive
hash, licence, fetch date, fetcher) → build (§4). Test-vector
files (§5) are third-party data too: same approval covers them,
same provenance record; vectors are never compiled into ROM.

## 4. Measurement plan [BLOCKED until §3]

Target config [M]: clang/LLD 23.1.8 (pinned FW toolchain,
Mission085), `--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32`,
`-ffreestanding -nostdlib`, `-ffunction-sections -fdata-sections`
+ `--gc-sections`, verify-only harness, no asm specialisations
(none exist for RV32 in either lib — confirm at fetch).

Measure per candidate, `-Oz` and `-O2`:
- Size: `.text+.rodata` (ROM/flash footprint), `.data+.bss` (RAM),
  via `llvm-size` on the linked verify-only ELF; also report
  incremental size over empty-harness baseline so harness/libc
  stubs (memcpy/memset) are not charged to the library.
- Stack: `-fstack-usage` worst frame chain (static) AND runtime
  watermark (paint stack, run KAT, scan) — report both; static
  alone misses library-internal frames if inlined differently.
- Cycles: `mcycle` delta around verify in SoC RTL simulation
  (real CPU + imem wait states) — preferred. qemu-riscv32 is NOT
  installed [M] and is not cycle-accurate: acceptable for KAT/
  functional only, never for cycle claims. If RTL harness cannot
  run bare-metal C yet, cycles stay BLOCKED — do not substitute
  host or qemu numbers. Report ms at 10 MHz [M, Mission080 clock
  assumption] alongside cycles.
- Inputs: message = 32 B `sig_digest` (current gate interface)
  and, for Ed25519 only, full manifest bytes (~12+38×entries B)
  as a second data point (see signed-payload decision, §6).
  ≥3 runs, report min/median; RTL sim is deterministic, variance
  indicates harness error.
- Negative control: bit-flipped signature must reject in the same
  harness (guards against a stub/optimised-away verify).

Pre-registered decision inputs (owner sets budgets; none invented
here): ROM size budget, stack budget, boot-latency budget,
tender/NIST-curve requirement. Until owner sets them, output is a
comparison table, not a pass/fail.

## 5. Test-vector plan (plan only; no vectors downloaded)

| Suite [R] | Covers | Use |
|---|---|---|
| RFC 8032 §7.1 (TEST 1/2/3 + SHA-512 variants excluded) | Ed25519 KAT accept | A must pass all pure-Ed25519 cases |
| Wycheproof `ed25519_test.json` (Apache-2.0) | S+L malleability, small-order A/R, cofactor cases | A: record accept/reject per `result`/`flags`; strictness policy (§6) decides which `acceptable` cases must reject |
| NIST CAVP ECDSA SigVer, P-256/SHA-256 slice | ECDSA KAT accept/reject | B must pass |
| Wycheproof `ecdsa_secp256r1_sha256_p1363_test.json` | raw r\|\|s edge cases (r/s=0, ≥n, point not on curve) | B; P1363 file, NOT DER — no ASN.1 parser in boot path |
| RFC 6979 A.2.5 (P-256/SHA-256) | signer interop only | Host-side signing tool check, not ROM |

Plus local negative tests (generated, no download): bit-flip in
each of {digest, sec_version, pubkey, sig R/S or r/s}; wrong-key;
revoked-slot key; truncated/oversized sig and pubkey; manifest
tamper after signing; rollback version not covered by signature
(must fail — regression for Mission080 design intent).
KAT harness runs on host first (fast fail), then identical vectors
in target harness (§4). Vector provenance pinned like §3.

## 6. Decisions the benchmark cannot make (owner / design)

1. Signed payload definition: sign `SHA-256(manifest)` as a 32 B
   message (current `sig_digest` interface; needs domain
   separation, e.g. sign `domain ‖ digest ‖ sec_version ‖ abi`)
   vs sign manifest bytes directly. ECDSA/micro-ecc takes a
   digest natively; Ed25519 is PureEdDSA over a message — both
   work, signer tool and verifier must agree byte-exactly. Freeze
   before integration, benchmark covers both sizes (§4).
2. Ed25519 strictness: cofactored (RFC 8032) vs cofactorless vs
   ZIP-215 acceptance sets differ on small-order/malleability
   cases. Pick one, encode in §5 expectations; library default
   is not a policy.
3. P-256 pubkey format: 64 B uncompressed exceeds `sha256_1block`
   55 B cap and the 256-bit presented-key RTL path [M, Missions
   077/080] — ECDSA choice forces RTL change (hash via
   `sha256_stream`, or 33 B compressed key + decompression code).
   Ed25519 32 B pk needs no such change. Cost this into B.
4. Budgets (§4) and tender key requirements (still absent [M]).
5. DLMS/device keys: separate decision (Mission075), untouched.

## 7. Estimates — REPORTED only, target BLOCKED

From Mission085 [R, other ISAs/libs, planning range only]:
Ed25519 verify ~2.0–3.0M cycles (~200–300 ms @10 MHz), code
~4 KB verify-only claimed / 13.9 KB whole-lib / 26.3 KB incl.
sign+SHA-512, stack ~2.2 KB. ECDSA P-256 verify ~7.6M cycles
Cortex-M33 with UMAAL asm (~760 ms+ @10 MHz; RV32IMC has no
equivalent, expect worse), code ~3 KB class. Host OpenSSL
(x86_64) numbers exist but do not transfer [M, Mission085].
Target ROM/RAM/stack/cycles: **BLOCKED** — no vendored source,
no qemu-riscv32, RV32 cross-compile of host bench failed [M].
Do not select an algorithm from §7.

## 8. Owner gate (single approval unblocks execution)

Approve: (a) download Monocypher 4.0.3 + micro-ecc v1.2 from
§2 upstreams, vendor verify-only under `mission086_secureboot/
vendor/` with §3 provenance; (b) download §5 vector files;
(c) budgets in §4 or "report-only, no pass/fail". Anything else
(qemu install, BearSSL tie-break, HW accelerator study) is a
separate approval. Until then: BLOCKED, stub remains, nothing
in this plan is a secure-boot claim.
