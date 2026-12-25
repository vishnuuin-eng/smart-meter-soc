# Mission 075 — eFuse OTP + ROM baseline, reserve padding assert

CONDITIONAL_PASS evidence, production HOLD, baseline NOT frozen.

- Owner baseline recorded in mission075_OTP_ROM_BASELINE.md:
  eFuse OTP + ROM verifier; fuse only public-key hashes,
  >=2 revocation slots, private key never on meter;
  DLMS/device keys separate decision (rotation, physical
  readout — secure element may still be justified);
  rollback counter finite, security fixes only, burn after
  successful boot, power-loss-safe burn design required;
  before freeze: qualified OTP macro incl. in-field
  programming, tender key requirements, independent ROM
  verifier review (+ IS 16444/15959, independent security
  review gates unchanged).
- GF180 OTP research: open PDK gf180mcu_re_efuse macros exist
  (wb 32x8 222.73x365.825 um; 128x8 464.46x365.825;
  64x32 206.13x1311.065) but 5 V-domain (lib 4.5/5.0/5.5 V,
  5 V cells) vs our 3.3 V core; eFuse design rules exist;
  reported silicon: stock fuses blow at 5 V not 3.3 V.
  Qualified production OTP macro / in-field programming
  NOT confirmed — freeze blocked on foundry/ChipIN answer.
- Reserve assert fix: ASSERT(__data_load + SIZEOF(.data)
  <= 4608). Probe section sum 4052 B passed old assert
  (pre-fix rc=0, end 4612 B); post-fix correctly rejected.
  Full build_candidate.sh rc=0.
- 5+3 stays open until guards run on partitioned
  production ELF.
