# Mission 075 — eFuse OTP + ROM verifier working baseline (owner decision)

Status: WORKING BASELINE, NOT frozen for tapeout. Production HOLD.
5+3 split stays open until guards run on partitioned production ELF.

Owner decision 2026-12-25: eFuse OTP plus ROM verifier.
Rationale recorded: ROM-only key cannot be provisioned/revoked
per unit and gives no anti-rollback; external secure element
adds cost + another interface to secure (revisit only for meter
secrets, below).

## Conditions attached (owner)

1. Boot key: fuse ONLY public-key hashes, at least TWO slots
   for revocation. Signing private key never on the meter.
   ROM verifier checks presented public key hash against a
   non-revoked slot, then verifies image signature.
2. Meter secrets (DLMS/device keys): SEPARATE decision.
   They need rotation; eFuses may be readable by a physical
   attacker, so a secure element may still be justified for
   these even though boot trust is eFuse+ROM.
3. Rollback counter: fuses finite — bump ONLY for security
   fixes. Burn AFTER new image boots successfully; burn must
   be power-loss safe (interrupted burn must not brick the
   meter nor leave rollback open: redundant/unary encoding +
   verify-after-burn + boot fallback design required).
4. Before freezing:
   a. Confirm process has a QUALIFIED OTP macro, including
      in-field programming (see research below — NOT yet
      confirmed).
   b. Check utility tender key requirements (tender absent).
   c. Independent review of ROM verifier.
   Plus existing gates: licensed IS 16444 / IS 15959 check,
   independent security review before production.

## GF180 OTP/eFuse availability research (2026-12-25)

Evidence labels: [M] measured/local file, [R] reported web.

- [M] Open PDK (local gf180mcuD) ships
  libs.ref/gf180mcu_re_efuse: precompiled eFuse macros from
  open-source gf180_efuse_compiler — async 1x8, SPI 256x8,
  Wishbone 32x8 / 128x8 / 64x32 / 1024x32, native array
  64x32. GDS/LEF/lib/verilog present.
- [M] Macro sizes (LEF): wb 32x8 = 222.73 x 365.825 um
  (~81,470 um2, 256 bits); wb 128x8 = 464.46 x 365.825
  (~169,925 um2, 1024 bits); wb 64x32 = 206.13 x 1311.065
  (~270,249 um2, 2048 bits); spi 256x8 = 849.72 x 365.825.
  Two 256-bit public-key hash slots + rollback unary +
  revocation bits fit in 1024-bit class macro; exact fuse
  map TBD (hash width, ECC/redundancy, counter bits).
- [M] Liberty corners are 4.50 / 5.00 / 5.50 V and cells are
  5 V library (gf180mcu_fd_sc_mcu7t5v0): these macros are
  5 V-domain. Our SoC core is 3.3 V. In-field programming
  therefore needs a 5 V rail or charge pump + level shifting
  + programming-current delivery; NOT a drop-in 3.3 V block.
- [R] PDK design manual has eFuse rules (PLFUSE/EFUSE_MK,
  drm_10_11) and OTP_MK rules: process supports eFuse/OTP
  devices. Design rules != qualified macro.
- [R] Tiny Tapeout GF180 eFuse experiments report stock
  compiler sized for 5 V; on one measured chip no stock
  eFuse blew at 3.3 V, all blew at 5 V, some at 4.5 V.
  3.3 V programming is experimental/unproven.
- NOT FOUND: GF-qualified OTP macro datasheet, programming
  voltage/current/pulse spec, retention/endurance, read
  margin over PVT/temp (<=105 C), in-field programming
  qualification, or failure-rate data in open PDK.

Verdict: eFuse DEVICE + open macros EXIST; QUALIFIED OTP
macro for production, incl. in-field programming at our
supply, is NOT confirmed. Baseline stands, freeze blocked
on foundry/ChipIN confirmation: qualified macro or IP,
programming conditions, 5 V generation cost/area, sense
margin, retention, test/provisioning flow.

## Reserve-assert padding fix (owner gap)

resident.ld SIZEOF-sum reserve ASSERT missed alignment
padding between sections. Added owner-specified:
ASSERT(__data_load + SIZEOF(.data) <= 4608,
       "resident breaks 10% reserve")
Probe probe_reserve_padding.S: section sum 4052 B (old
ASSERT passes, verified pre-fix link rc=0, __data_load=
0x1200, SIZEOF(.data)=4, end 4612 > 4608); post-fix link
rejected "resident breaks 10% reserve". Wired into
build_candidate.sh; full build rc=0, 070-074 negatives
still rejected.
