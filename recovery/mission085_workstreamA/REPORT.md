# Mission085 Workstream A — secure-boot signature benchmark + 080/081 handshake

Status: CONDITIONAL_PASS evidence (handshake) / BLOCKED (target
benchmark) / signature stub NOT_QUALIFIED, REQUIRE_MANIFEST off,
baseline UNFROZEN, production HOLD. No push/merge/production change.
No new crypto primitives written.

## 1. Tool / library audit [VERIFIED]

- qemu-riscv32: NOT FOUND. No riscv gcc, no spike/verilator on PATH.
- Cross compiler present: clang 23.1.8 + LLD 23.1.8 (pinned FW
  toolchain, rv32imc_zicsr/ilp32 per mission069 build_candidate.sh).
- Established crypto locally: OpenSSL 3.0.13 dev headers + libcrypto
  (x86_64 host only, .so 5,309,400 B — NOT a ROM footprint);
  libmbedcrypto 2.28.8 and libsodium 1.0.18 runtime .so only
  (amd64, no headers, no source). No vendored Monocypher /
  micro-ecc / mbedTLS / wolfSSL source in workspace (find/grep).
- RV32 cross-compile attempt of bench_host.c: exit 1,
  `fatal error: 'openssl/evp.h' file not found`
  (logs/rv32_cross_attempt.log). No target library source exists
  locally/offline to cross-compile, and downloading one was out of
  scope ("check what's available locally/offline").

=> Target ROM footprint, RAM/stack, cycles: **BLOCKED**, not
estimated from host .so. Provenance options to unblock (owner
approves source + licence, pin version + SHA-256, vendor into
candidate dir, build -Oz rv32imc, measure llvm-size + stack via
SoC RTL sim or qemu-riscv32 install):
  a) Monocypher (CC0/BSD-2, single .c/.h) — Ed25519 verify.
  b) micro-ecc (BSD-2, single uECC.c/.h) — ECDSA P-256 verify.
  c) mbedTLS 3.6 PSA / wolfSSL — larger, only if DLMS TLS reuses it.
  d) BearSSL — Ed25519 + P-256, constant-time, smallish.

## 2. Host benchmark [VERIFIED host-only, NOT target]

bench_host.c (OpenSSL EVP, gcc 13.3.0 -O2, Xeon Platinum 8321HC
shared VM, 32 B message = sig_digest interface size, N=2000,
includes EVP ctx alloc/free per op):
- Ed25519 RFC 8032 TEST 1 (empty msg): verify=1 PASS;
  bit-flipped sig: verify=0 PASS (rejected).
- ECDSA P-256/SHA-256: generated-key self-consistency verify=1,
  tampered DER sig rejected. NOT a KAT (no vector source local).
- Timing, 3 runs, high variance (shared CPU): Ed25519
  212–1756 us/op, ECDSA P-256 116–695 us/op; ECDSA ~1.8–2.5x
  faster on x86_64. Host maxrss ~5.9 MB (process, not target RAM).
  Exit 0 all runs (logs/bench_host.log).

Host ratio does NOT transfer to RV32IMC (no 64-bit mul, no
UMAAL); do not select algorithm from this.

## 3. Target cycle / size estimate [REPORTED + NOT_QUALIFIED]

External published figures, different ISA/lib config — planning
range only, must be replaced by §1 measurement:
- Ed25519 Monocypher: whole-lib flash 13,852 B (RIOT Cortex-M,
  qsig paper); verify-only ~4 KB claimed by a low-authority
  source; prior CP006 estimate 3–6 KB + 1–2 KB stack. Verify
  75.8 ms @40 MHz Cortex-M4F / 24.8 ms @80 MHz Cortex-M33
  (Monocypher 4.0.2, code 26,316–26,478 B incl. sign+SHA-512,
  stack ~2.2 KB) => ~2.0–3.0M cycles.
- ECDSA P-256 micro-ecc: ECDH+ECDSA "as little as 3 KB" Thumb;
  verify ~7.6M cycles LPC55S69 Cortex-M33 with UMAAL asm
  (RV32IMC has no equivalent, expect worse).
- At the 10 MHz clock assumed in Mission080 docs: Ed25519
  ~200–300 ms, ECDSA ~760 ms+ per manifest verify [estimate].
  Consistent with Mission084 "signature still largest" boot cost.
- Fit vs provisional 8 KB imem 5+3: neither verify fits the 5 KB
  resident partition alongside boot code at these sizes except
  possibly micro-ecc alone; 3 KB overlay partition is too small
  for both at reported sizes. ROM-resident verify (CP006 option A)
  or partition change needed. NOT_QUALIFIED until measured.

Key/sig sizes [VERIFIED standard]: Ed25519 pk 32 B sig 64 B;
P-256 pk 64 B uncompressed (33 compressed), sig 64 B raw r||s
(DER 70–72 B observed — use raw in manifest, no ASN.1 parser).

## 4. Mission080 failure reproduced / 081 fix verified [VERIFIED]

- 081 fix: `sh mission080_manifest_loader/tb/run_loader_gate_tb.sh`
  exit 0, tb_loader_gate 8/8 PASS incl. "old overlay rejected,
  valid never rose", pwr-fault mid-hash, recovery
  (logs/tb_loader_gate_081.log). tb_manifest_gate 28/28 PASS,
  exit 0 (logs/tb_manifest_gate.log). Icarus Verilog 12.0.
- 080 negative control: tb_loader_gate_NEG080.v = copy of TB with
  glue outputs disconnected and manifest_load_ok/fail rewired to
  ld_valid&&ld_ok / ld_valid&&!ld_ok (Mission080 level wiring).
  Compile exit 0; vvp exit 0 with CASES 8 ERRORS 3:
  FAIL old-overlay-rejected, FAIL good-after-failure,
  FAIL pwr-fault — exactly the 3 errors Mission081 reported.
  Stale-verdict mechanism reproduced, fix confirmed.
- Originals unmodified; REQUIRE_MANIFEST remains 0 in soc_full8.

## 5. Hashes / provenance

MANIFEST.sha256 covers bench_host.c, tb_loader_gate_NEG080.v,
all logs. Toolchain versions in logs/toolchain.txt.

## Next (owner-gated)
Approve vendoring Monocypher + micro-ecc pinned releases (or
qemu-riscv32 install) -> measure ROM/RAM/stack/cycles on
rv32imc -Oz -> algorithm selection. Until then signature
selection remains NOT_QUALIFIED / BLOCKED.
