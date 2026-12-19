# DLMS load profile (milestone 5ad, 2026-12-18)

Profile Generic class 7 object 1.0.99.1.0.255 (IS 15959 load
profile) on top of the 5y HDLC/GET service, implemented while the
5ac detailed-routing run was resumed in the background (see
pnr/PNR_RESULTS.md). PPA first: 16 B packed entries, no const
tables, capture check is a few integer compares per 2 s window.

## What was built

- `fw/dlms_profile.c/h`: 64-entry SRAM ring, capture every
  `capture_period` seconds (default 1800 = 30 min), aligned to the
  clock slot (minute-of-day multiple of the period, second < 2 to
  absorb the 2 s window phase; duplicate slot suppressed).
  Capture objects in buffer order: clock 0.0.1.0.0.255 (class 8),
  active import 1.0.1.8.0.255, Vrms 1.0.12.7.0.255,
  Irms 1.0.11.7.0.255, frequency 1.0.14.7.0.255 (class 3).
- Entry packing (16 B): timestamp in 32 bits
  ((year-2024)<<26 | month<<22 | day<<17 | hour<<12 | min<<6 | sec),
  energy uint32 (1e-2 kWh), Vrms in decivolts (GET returns
  dV*100 mV, 0.1 V resolution), Irms mA capped at 65.535 A,
  frequency cHz. 64 entries = 1 KB SRAM = 32 h at 30 min.
- `fw/dlms_hdlc.c`: GET class 7 attr 1 logical_name, 2 buffer
  (array of structures{date-time, energy, Vrms mV, Irms mA,
  freq cHz}; newest entries that fit one HDLC frame, max 4),
  3 capture_objects (array of 5 descriptors), 4 capture_period,
  7 entries_in_use, 8 profile_entries. Wrong class -> error 9,
  other attributes -> error 3.
- Bug found by the new test: the GET response scratch cap
  (DLMS_MAX_FRAME-16-12 = 148 B) starved a 4-entry profile buffer
  (147 B result + 6 B LLC/APDU header). Cap is now
  DLMS_MAX_FRAME-16 = 160 B (framed length = resp+11 <= 171).
- `fw/main.c`: capture attempted after each metrology window using
  the RTC date-time; mailbox words 24/25 mirror entries_in_use /
  total captures. `fw/build_soc_fw.sh` builds dlms_profile.c.

## Verification

- `fw/dlms_host_test.c`: 35 checks PASS (18 from 5y + 17 new):
  unaligned slot rejected, 07:30 capture, duplicate slot
  suppressed, 08:00 capture, entry packing, packed-timestamp
  round-trip, GET entries_in_use/profile_entries/capture_period,
  GET buffer byte-checked for two entries (energy 12345/12400),
  GET capture_objects, class-3-on-profile error 9, ring wrap
  (72 captures -> newest 64 retained in order, oldest = capture
  #9 of the wrap sequence), buffer GET caps at 4 entries/frame.
- Firmware size: the VM restart wiped the apt RISC-V gcc /
  iverilog / verilator, so the gcc firmware rebuild + RTL
  regression could not run this step. Proxy check with clang
  rv32imc -Os + lld --gc-sections: text 5,880 B (fits the 8 KB
  ROM; clang is not the gcc build, 4,364 B at 5y), bss 1,464 B
  (profile ring ~1 KB of it; +128 B mailbox leaves ~2.5 KB stack
  in the 4 KB SRAM). soc_fw.hex was NOT regenerated -- rebuild
  with gcc and re-run tb_soc_fw/tb_soc_dlms once tools are back.

## Honest limits / next

- Selective access (range/entry descriptor) still returns error
  250, so a client can only read the newest <=4 entries per GET;
  full buffer readout needs selective access or block transfer.
- 32 h of profile in SRAM is a staging ring only. The product
  profile (weeks) must flush to the external SPI NOR flash
  (CS0, shared with the 5aa boot image -- needs a flash partition
  decision) with wear/power-fail handling.
- Capture period is fixed at init (no SET yet); association
  (AARQ/AARE) and AES-GCM security remain pending product
  decisions, as at 5y.
- No new always-on logic; capture runs in the existing window ISR.
  Logic PPA unchanged (firmware only): chip_top logic 0.835 mm2
  (5ac), die 2.6x2.6 mm, STA tt +59.94/+0.27 ns pre-route.
