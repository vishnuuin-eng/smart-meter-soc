# Missions 104-109 push note (2026-12-28, owner authorized: "Push the last steps")

Candidate/research evidence only. Production baseline unchanged, REQUIRE_MANIFEST off,
AFE NOT closed, layout gated, production HOLD, POR42 not executed, <=105C.

- 104 flicker: buffer symmetric+chop 26.07->14.31uV static (eff 6.1-8.8uV est),
  dual-core BG SNDR20 incl BG 83.8-84.2dB FAIL, PGA w1.75 rejected keep w1.25.
- 105 x4-core BG: averaging circuit-proven ratio 0.4997, SNDR20 straddle
  84.96-85.22dB tt / 84.80-85.07 ss105, 499uA, ~273k um2 est.
- 106 dynamic residual measured: x4 SNDR20 85.17-85.36dB PASS thin schematic;
  DAC flicker largest unchopped group.
- 107 AFE PVT/MC: PGA 15/15 PASS, LDO PSRRmin cold/low-V 28.29dB finding,
  ss105 SNDR yield 93.7% est, energy calibration residual owed.
- 108 LDO PSRR: Cc6p/Rz100k, PSRRmin >=31.45dB all 14 PVT conditions.
- 109 DAC flicker: att+stand WL-scaling (servo chop falsified), x4 SNDR20
  86.15/86.23dB, x2 85.76/85.91dB candidate not adopted; trim MC/ff startup owed.

ZIPs verified on disk, unzip -t clean, staged byte-identical to ZIP sources
(paths normalized to recovery/); __pycache__/*.pyc excluded as regenerable;
Mission107 dependency files already in both repos byte-identical excluded:
- AEIC-AUTONOMY104-2026-12-27.zip 203440B SHA-256 3f32d7245fd8083e7a64be36c83d4bbac404b2acfa151abb3ce8b509c22af87f
- AEIC-AUTONOMY105-2026-12-27.zip 124498B SHA-256 84cac4e4cb8ce9b08eabcd494bf1a2ccb31cc1131c2921682b3a6b89eba3b104
- AEIC-AUTONOMY106-2026-12-27.zip 293346B SHA-256 d93bc8caa44c1f57bebecf642c76b061252fd6cd9dfa474549f189f34c2e514f
- AEIC-AUTONOMY107-2026-12-27.zip 228797B SHA-256 4e14e417239619182320c3e235688de82e618a5338897a838e87274969692790
- AEIC-AUTONOMY108-2026-12-27.zip 294614B SHA-256 0eda1eff387cd4df7a5302f71a1f6f9fd6ebcfd0ccc5eb4906c58d6ea1c31f4e
- AEIC-AUTONOMY109-2026-12-27.zip 494159B SHA-256 7fd9965b62510aac4be5960daa5e7b52efd9a20c8621789737cfa55bbcc9ed9d
