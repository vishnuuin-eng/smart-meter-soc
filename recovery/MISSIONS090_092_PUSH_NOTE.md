# Missions 090-092 push note (2026-12-26, owner authorized "Upto here push and do commits")

Candidate evidence only. Production baseline unchanged, REQUIRE_MANIFEST off,
AFE schematic NOT closed, layout gated, production HOLD, POR42 not executed.

- Mission090: PGA w1.25 first ALL_PASS ideal clocks; bootstrap integrated FAIL;
  BG 6b PTAT DAC trim MC 56/56; comparator kick 0.17mV conditional;
  LDO PSRR 28.9-42.9dB conditional; POR ff-40 stuck new blocker. Failures retired 0 fully qualified.
- Mission091: PGA driver-integrated ALL_PASS (failures retired 1 schematic-level);
  BG ff-40 startup fixed 16/16, trim 18/18; comparator CMFB kick <=0.171mV;
  LDO PSRR >=28.4dB; POR raw nb +366..410mV FAIL.
- Mission092: BGR raw nb overshoot +428mV -> +31.2mV candidate 13/13 (failures retired 1 candidate);
  const -10mV audit (R2/R1 recentre rejected); chopped MC: drop chopping for offset,
  outside-chopper sigma 8.58mV. BG not closed.

ZIPs verified on disk, unzip -t clean:
- AEIC-AUTONOMY090-2026-12-26.zip 92K SHA-256 f88ea1f161ff707a85554b102822174045eb5de09b8a50121c847114fb978d26
- AEIC-AUTONOMY091-2026-12-26.zip 3.3M SHA-256 396576e9874337c5d0d3b388827bba7af1353361be31c375d9b9803dfea4c0be
- AEIC-AUTONOMY092-2026-12-26.zip 780K SHA-256 03e29afe0349f2f647263767e1fc3e429ee4745c638b1906354bb7bb8ffe4ee3

Pushed: summaries/reports/src/scripts/decks/results/manifests from the ZIPs.
Excluded from UTF-8 snapshot: Mission091 logs/ (1040 files, ~12.5MB, regenerable
via pushed decks+scripts) and __pycache__/*.pyc. Large raw simulation outputs
remain local under the mission directories.
