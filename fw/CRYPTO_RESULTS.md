# DLMS security suite 0 crypto (milestone 5ah, 2026-12-19)

Association/security was next in the queue and is needed under
every die/imem option, so the crypto core was built and verified
now; AARQ/AARE association framing and glo-GET integration wait
for the die-size + imem decision (5ag), because they assume a
code budget this step has now measured.

## What was built (`fw/dlms_crypto.c/h`)

- AES-128 encrypt + decrypt, tableless: S-box computed in
  GF(2^8) (ROM is not data-readable on this SoC, 5t, so const
  tables would read 0xDEADBEEF; no SRAM table build either).
  MixColumns via xtime chains.
- AES-GCM-128: 12-byte IV, arbitrary AAD/plaintext, bitwise
  GHASH, 12-byte truncated tag (DLMS), constant-time tag
  compare, decrypt verifies before writing plaintext.
- Suite-0 wrapper `dlms_cipher`/`dlms_decipher`:
  IV = system title (8 B) || invocation counter (4 B BE),
  AAD = security-control byte || authentication key (16 B),
  wire body = SC || IC || ciphertext/plaintext || tag(12).
  SC 0x30 (auth+enc) and 0x10 (auth-only, HLS-GMAC shape)
  supported; enc-only 0x20 deliberately not emitted/accepted.
- AES key wrap/unwrap (RFC 3394) for DLMS key transfer.

Caller duties documented in the header: persist/monotonically
increase invocation counter, never reuse (key, IV), replay
check on received IC, key provisioning. None of that exists in
firmware yet -- this is the verified primitive layer only.

## Verification (`fw/dlms_crypto_test.c`, 27 checks PASS)

Vectors independent of the C code: FIPS-197 AES (incl. zero
vector), NIST SP 800-38D GCM case 2 and the AAD case (60 B pt /
20 B AAD, partial blocks), RFC 3394 wrap -- cross-checked
against openssl AES-ECB/AES-wrap plus an independent Python GCM
construction. Suite-0 and HLS-GMAC vectors from that oracle
(default keys, ST `MMM\0\0\0\0\1`, IC=1, GET APDU). Tamper
cases: flipped ciphertext/tag/challenge rejected, plaintext
buffer untouched on tag failure, enc-only SC rejected both
ways, bad wrap length/corruption rejected.
Existing host regressions re-run PASS: dlms_host_test,
profile_flash_test. No RTL change; crypto not yet linked into
main firmware (build_soc_fw.sh unchanged), soc_fw.hex untouched.

## PPA / size consequence (feeds the 5af/5ag decision)

clang rv32imc -Oz -fno-jump-tables object: **text 4,064 B,
data/bss 0**. Byte-wise software AES+GCM+wrap is simply large;
noinline GF helpers and xtime MixColumns already applied
(first cut 4,074 B). Firmware was 9,359 B (clang, 5af) before
crypto, so software suite 0 takes it to ~13.4 KB before
AARQ/AARE association (~1-2 KB more, unmeasured). Consequences:

- 8 KB imem: impossible with selective access + security in
  software. Already true at 5af; now quantified end-to-end.
- 16 KB imem (5af option 1, +1.243 mm2 macros, pairs with
  3.3 mm die per 5ag): fits with ~1-2 KB headroom. Tight but
  workable if association is written lean.
- **Hardware AES option (new, unmeasured):** a serial AES-128
  accelerator is typically a few thousand gates -- order
  0.02-0.05 mm2 in GF180, versus +1.243 mm2 for 8 KB more SRAM
  macros -- and would cut most of the 4 KB software (GHASH +
  wrapper + wrap sequencing stay in firmware, ~1-1.5 KB est.).
  It does not by itself save the 8 KB imem (9,359 B already
  overflows before crypto), but paired with the 2.9 mm die /
  8 KB imem it still needs ~1.2 KB of firmware slimming
  elsewhere; paired with 16 KB it buys comfortable headroom
  at small area. Needs a synthesis measurement before it can
  be recommended -- yosys is wiped from the VM again.
- SPI XIP (5af option 3) remains the unbounded-code option.

Recommendation unchanged in shape, sharper in numbers: decide
die + imem (2.9 mm/8 KB only with XIP or major slimming;
3.3 mm/16 KB fits software security; HW AES is worth one
synthesis step to price before committing silicon area).

Next: that decision, then AARQ/AARE + glo-GET integration
within the chosen budget, DRT convergence, post-route
STA/DRC/LVS, EM/IR+DFM. Synced locally to repo/smart-meter-soc/
only -- NO push (awaiting morning approval).
