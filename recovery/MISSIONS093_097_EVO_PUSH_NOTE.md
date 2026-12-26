# Missions 093-097 + EVO-001 Stage C push note (2026-12-27, owner authorized)

Candidate/research evidence only. Production baseline unchanged, REQUIRE_MANIFEST off,
AFE schematic NOT closed, layout gated, production HOLD, POR42 not executed.

- Mission093: failures retired 3 schematic-level + 1 candidate. BG startup tran MC 48/48
  raw nb max +34.7mV; clock-gen PGA PASS; LDO 2-cap PSRRmin >=30.2dB PM >=59deg;
  comparator kick MC max 0.176mV. Seed312 oscillation, trim range, bias_valid FSM,
  Int2 freeze remained.
- Mission094 (first four only): seed312 fixed; trim widened x2 saturation tail
  0.94% -> 0.004%; bias_valid FSM 32 PASS/0 FAIL/2 LIMIT; Int2 frozen k0.25.
- Mission095 (PGA+LDO only): PGA ALL_PASS THD <=0.089%; LDO PSRR >=28.96dB PM >=57deg.
  PGA resistor recentre and LDO divider/inrush retained.
- Mission096 (PGA only): schematic-level closed. Gain -0.505..+0.805%, asym max 0.242%,
  MC n=8/corner 0 gain/asym fails, THD <=0.068%. 0 fully qualified.
- Mission097 (LDO only): CONDITIONAL_PASS/NOT_QUALIFIED. Inrush 286mA -> 26.9mA,
  backfeed -342mA -> -1.55mA, PSRRmin >=26.35dB. Brownout backfeed, degenerate OP
  latch, short timeouts retained.
- EVO-001 Stage C: evidence verifier corrected, tests 31/31 (original 16 preserved);
  real GF180 OTA pilot PM 33.3deg -> 47.5deg ss105, tt/ff corners FAIL >=45deg;
  CPA unknown (human/licence costs unknown). CONDITIONAL_PASS research,
  NOT_QUALIFIED production. Stage B upstream acquisition still pending authorization.

ZIPs verified on disk, unzip -t clean, staged contents byte-identical to ZIP sources
(paths normalized to recovery/):
- AEIC-AUTONOMY093-2026-12-26.zip 4.9M SHA-256 3e479583e4510a6b0a0f8f85a85e6bb5ccd5c1772e5e075c530506b03b874030
- AEIC-AUTONOMY094-2026-12-26.zip 997K SHA-256 61020f1aea0f08529cedbd6894e91ad9d9500f771b560624c0af5dd1a93e53ec
- AEIC-AUTONOMY095-2026-12-26.zip 2.1M SHA-256 ababd471b08ecf306aee1de89c91a6a29e8e9d0f27b776f4ef19eb805d18a13f
- AEIC-AUTONOMY096-2026-12-26.zip 397K SHA-256 b1295e50abe8a294f05755503e3376270405d60473d170b8ea2fdf0e56e2b02c
- AEIC-AUTONOMY097-2026-12-26.zip 1.2M SHA-256 cbbe50309c93e32009e946b6b046cd70b730bf8204488b7236f7a440f4f9c509
- AEIC-EVO001-STAGEC-2026-12-27.zip 218K SHA-256 84dc84e2b32133cdd2fcf5eaabe83266e6c7ee97c3876f8102d32dead4c19aee

Excluded from UTF-8 snapshot: __pycache__/*.pyc (Mission094, 5 files, regenerable) and
3 dependency files already in both repos byte-identical (mission049/051/054 blocks).
Large raw simulation outputs remain local under the mission directories.
Mission093 pushed in 3 chunks (snapshot limit 2,000 files).
