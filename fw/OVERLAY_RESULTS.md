# SPI code overlay execution path (5bd, 2026-12-20)

Queued item "SPI overlay + SET/block/event": this step builds and
proves the overlay mechanism; SET/block/event payload is next.
Dual reporting unchanged: R-EN budget ~0.40% worst-case vs
proposed 0.5% (5ba-5bc), R-SNDR still FAIL as-built (4.9% of
trials >=85 dB/500 Hz, 5aw) -- no spec changed, Option C
(chopping + loop redesign) still the fallback.

## Why

Firmware is 16,373 B in 16 KB imem (11 B spare, 5bc); gcc build
overflows by ~770 B. Any further feature needs code space that
is not imem. Fetch previously came only from imem (pc[13:2]), so
pc=0x4000 aliased imem 0 -- executing from SRAM was impossible
without an RTL change. That change is this step.

## RTL (rtl/soc_full.v)

- pc in 0x4000-0x4FFF fetches from dmem SRAM; elsewhere imem.
- dmem is single-port: bus owns it during S_MEM (bus_req), fetch
  owns it otherwise. CPU samples fetch data only in
  S_FETCH/S_FETCH2 (bus_req=0) and fetch_wait gives the sync
  SRAM its address cycle, so no extra stall cycles.
- imem/dmem select registered one cycle to match sync-SRAM Q
  timing (behavioural async models unaffected: pc stable across
  fetch_wait). Spanning compressed instructions at pc[1]=1 work
  through S_FETCH2 the same way.
- Interrupts during overlay execution trap to imem mtvec and
  return normally (mux is per-pc). Self-modifying overlay code
  is possible; not used.
- PPA: fetch mux standalone GF180 tt synth 52 cells /
  0.0014 mm2. Die 3.3x3.3 mm, logic ~1.03 mm2, SRAM 3.109 mm2,
  AFE keepout 0.33 mm2, AFE 4.77 mW tt unchanged. PnR netlist
  predates this change (like droop_comp at 5au): next full PnR
  rerun must include it; DRT convergence evidence from the
  current netlist still applies to floorplan/density.

## Firmware (fw/overlay.h/.c, fw/pack_overlay.py)

- Overlay window: top 1 KB of dmem, 0x4C00-0x4FFF. Stack top
  moved to 0x4C00 in fw/soc_fw.ld (bss ends 0x4820, 992 B stack
  below window; linker ASSERT guards >=512 B).
- Flash: overlay image at CS0 0x0C4000 (after sec_store
  0x0C0000-0x0C4000), 16 B header magic "OVL1" + len + CRC32
  (IEEE) + entry offset, payload <=1024 B linked at 0x4C00.
- overlay_load() validates magic/length/entry/CRC via the
  pf_ops_t flash vtable; overlay_call() loads and calls with a
  context pointer (payload has no own .data/.bss).
- Loader size: 360 B clang / 340 B gcc -Oz object. NOT yet
  linked into main firmware -- gc-sectioned out (verified: no
  overlay symbols, image still 16,373 B) until the SET step
  moves a feature into the overlay and frees its space. This is
  the honest limit of this step: mechanism proven, headroom not
  yet realised.
- Integrity only (CRC32), same as boot loader: signature
  verification is a production decision; overlay runs with full
  privilege, factory-provisioned images only.

## Verification

- tb/tb_overlay.v PASS: imem program stores payload to 0x4C00,
  calls it; payload addi/store/load/addi/ret; result 43,
  mailbox store 42, done marker, no fault. Payload words
  regenerated/checked by fw/gen_overlay_test.py
  (tb/overlay_test.hex).
- fw/overlay_test.c host PASS (10 checks): CRC32 check value,
  valid load byte-exact, entry offset, corrupt/magic/oversize/
  entry==len/odd-entry/transport rejections.
- tb_soc_fw PASS with regenerated soc_fw.hex (new stack top):
  p_acc phase-rotation check, Vrms 230020 mV, Irms 10000 mA,
  freq 5000 cHz, back in WFI. Firmware 16,373 B unchanged.
- pack_overlay.py verified on the test payload (18 B, CRC
  51008b34).

## Next

DLMS SET (clock + phase_cal persistence) as first overlay
payload + loader linked in (frees imem by moving SET out);
block transfer GET for profile; DRT convergence -> post-route
STA ss/ff + DRC/LVS, EM/IR+DFM; sensor selection + IS 16444 /
IEC 62053-21 class-1 table (Option A conditions b, c).
