# SM-RECOVERY-010 — physical + firmware workstream

Offline geometry + existing-artifact analysis only: **0 sims, 0 EDA/layout/
routing runs, 0 target compiles (cap-2 reserved), no git push.** Replay:
`python3 analyze.py` → `evidence/results.json`, `evidence/afe_alternatives.csv`,
`evidence/afe_two_region.csv`, `evidence/fw_symbols.csv`,
`evidence/clean_unittest.log`.
Labels [M] measured/file-verified · [E] estimate · [P] proposal/sensitivity ·
[U] unknown. Base: `smrecovery009/physical/{report.md,ledger.json}`,
`smrecovery009/analog/report.md` (PGA), `smrecovery009/fw/report.md`,
existing `fw/soc_fw.elf/.bin` (read-only symbol extraction).

**Verdicts: (1) AFE fit FAIL in the current 1650×200 strip at nominal for
every in-strip alternative (folded, shared-bias); minimum credible change is
C 1650×275 (usable-fit at nominal, ≤1 PGA) or D1/D2 two-region (south
usable-fit, secondary region elsewhere in core) — both are keepout/core
renegotiations (owner+freeze, O7 class), NOT die-size claims. 3×PGA fits
nothing credibly. (2) Firmware ≥811 B recovery is feasible on actual ELF
symbols: GET cluster gross 2,364 B [M], crypto cluster 1,638 B [M], boot
tail [U fraction of 2,024 B]; net estimates clear 811 B + allowances for
GET/crypto, boot alone may not. (3) HEX-padding child defect: clean-checkout
verification PASS — retire the child defect** (full target rebuild still
cap-2 reserved, not run). Reserved unchanged: POR42, cap-2, Phase B,
screen14/foundry, adoption, freeze/A0, tapeout, spec change, KLayout install.

## 1. AFE floorplan alternatives A–F

Inputs [M/E from 009]: nominal total **396.886 kµm²** (subtotal 317.509 +
25% routing/guard 79.377; low 313.874, high 485.493); strip width 1650 µm,
guard 10+10 µm [P] ⇒ usable height = h−20; reserve target = 90% of keepout
[P]. PGA adder **16 kµm²/ch [E]** (009 analog: OTA ~4.5k + Cs/Cf 6.25k +
Cl MOS-cap ~4.4k + switches/routing ~1k; ~27k if Cl is MIM — sensitivity
below). PGA area is added direct (its routing is inside the estimate);
applying the ledger 25% on top would double-count ~4k/ch [flagged].
Nominal margins (kµm², + = fits):

| Alt | PGA×0 keep/usable/reserve | PGA×1 | PGA×3 |
|---|---|---|---|
| **A 1650×200** (330.0/297.0/297.0) | −66.9 / −99.9 / −99.9 | −82.9/−115.9/−115.9 | −114.9/−147.9/−147.9 |
| **B 1650×250** (412.5/379.5/371.3) | **+15.6** / −17.4 / −25.6 | **−0.4**/−33.4/−41.6 | −32.4/−65.4/−73.6 |
| **C 1650×275** (453.8/420.8/408.4) | +56.9/**+23.9**/**+11.5** | +40.9/**+7.9**/−4.5 | +8.9/−24.1/−36.5 |

Low scenario fits A-keepout only (+16.1, usable −16.9) and B/C easily;
high scenario fits nothing (C keepout −31.7) — full table in
`evidence/afe_alternatives.csv`. Parity heights at nominal [computed]:
keepout 240.5 µm, usable (gross) 260.5, reserve-90% 267.3; with PGA×1
usable 270.2 / reserve 278.0; PGA×3 usable 289.6 / reserve 299.6. So B is
a keepout-only fit with zero ECO reserve and **fails keepout by 0.4k the
moment one PGA is added**; C is the first height with usable+reserve fit
(no PGA) and usable fit with 1 PGA (margin 7.9k = 1.9% of usable — thin,
reserve missed by 4.5k). If Cl is MIM (27k/ch), C+PGA×1 usable margin
goes to −3.1k (fail) — PGA cap technology is on the critical path.
Shelf check [computed, 009 model]: blocks-only shelf width 1910.5 µm (A) /
1614.1 (B) / 1509.5 (C); with routing as in-strip rect 2351.5/1959.2/
1820.8 µm vs 1650 available. Even at C the 1-D shelf overflows: Int1
(154×156 drawn [M]) wastes (255−156)×462 = 45.7k of height at C, so C
only closes with genuine 2-D packing (second row above/beside Int1 for
OTA/comp/switches — folding helps at 275, not at 200) and/or routing
over-block on M4/M5 (coupling [U]). Area bound width at C usable height
is 1556 µm < 1650, so packing closure is geometrically possible, not proven.

**D two-region** (south stays 1650×200; shared blocks to a secondary
region; 25% routing applied per region ⇒ total unchanged 396.886k before
inter-region routing penalty [U, +2–5% sensitivity = +8–20k would erase
D1's usable margin]):

| Variant | moved subtotal | south total (PGA 0/1/3) | south usable margin | secondary |
|---|---:|---|---|---|
| D0 bandgap only | 75.0k | 303.1/319.1/351.1 | −6.1/−22.1/−54.1 | 93.8k (375×250) |
| **D1 bandgap+decap** | 99.0k | 273.1/289.1/321.1 | **+23.9/+7.9**/−24.1 | 123.8k (495×250) |
| **D2 all shared** (+bias) | 110.0k | 259.4/275.4/307.4 | **+37.6/+21.6**/−10.4 | 137.5k (550×250) |
| D-neg bias+decap | 35.0k | 353.1/369.1/401.1 | −56.1/… | 43.8k |

D1/D2 south margins numerically mirror C (same area moved as C adds).
Costs [U]: secondary region consumes core placement area (137.5k ≈ 2.0%
of 2.6×2.6 core, on top of 67.1% occupancy and a non-converged DRT tail),
bandgap-to-channel distance (IR drop, substrate/thermal gradient, matching
of reference distribution), decap away from loads (D1/D2 move the very
decap whose locality is its function — Cnb 2pF is part of the REG noise
result), bias distribution length (D2). D is not obviously cheaper than C;
it trades strip height for core area + analog-distribution risk.

**E folded (inside A): FAIL, packing-independent.** Perfect packing is
bounded by area: 396.886k/180 µm = 2204.9 µm width-equivalent vs 1650
(overflow 554.9). Folding can recover at most the shelf-to-area-bound gap
(~147 µm width-equiv) and the Int1 sliver (24 µm × 462 µm = 11.1k
theoretical, before separation/matching) — an order below the 66.9k
keepout gap. Two-row Int1 stacking needs 2×156+20 = 332 µm height.
**F shared bias (inside A): FAIL by bound.** Bias row is 11.0k nominal
total [E]; removing 25/50/100% of it (×1.25 routing) saves 3.4/6.9/13.8k
vs 66.9k gap — and 100% is impossible (REG repricing pushes this row
*up*: C05 bias_gen gate alone 9.426k vs 11.0k allowance, 009 audit).
E+F combined optimistic ≈ 25k < 66.9k. Neither is a closure path; both
remain worthwhile hygiene inside B/C/D.

**1 vs 3 PGA:** PGA×1 (current channel only, architecture decision [owner])
is compatible only with C or D1/D2, thin margins; PGA×3 (+48k, +81k if MIM
Cl) fits only C-keepout (+8.9k, no usable/reserve) — not credible without
~300 µm strip or D2+height combined. **Minimum credible change:**
**C 1650×275 with PGA≤1 and proven 2-D packing**, or **D2 if strip height
is frozen but core area can be surrendered** — decision needs the routing
geography (south keepout-edge band is 34% of the 259-violation tail;
moving the edge north by 75 µm or placing a secondary analog region in
core both perturb it [U]). **No die-change claim either way:** B/C steal
50/75 µm from logic/SRAM-row space north of the strip and D consumes core
area; whether the 3.3 mm die absorbs either at routable density is
unproven (DRT not converged at current occupancy). AFE blocker stays FAIL
until a drawn/packed floorplan at the chosen alternative lands ≤ usable.

## 2. Firmware: recover ≥811 B resident — actual symbols

Existing artifacts [M]: `fw/soc_fw.elf` sha256 `82afc21c…`, `fw/soc_fw.bin`
14,718 B sha256 `03362eb7…`; `.text` 14,718 B, t/T symbol sum 14,536 B,
182 B unattributed (rodata/alignment/_start). Gate max 14,745 B ⇒ margin
+27 B today; +authz 838 B host estimate [E, no source in tree, exclusions
unquantified — cannot be verified from artifacts] ⇒ shortfall **811 B**.
True requirement = 811 + exclusions [U] + bias_valid FW cost [U] + margin;
prudent net-recovery target **≥1,300 B [P]** (811 + ~300 exclusions
allowance + ~100 bias_valid + ~90 margin — allowances, not measurements).
Overlay precedent [M]: resident hooks set 122 B / blk 106 B / aare 70 B,
`overlay_run` 202 B already resident; payload window 1,152 B, 13 existing
images payload 602–1,116 B (spare 36–550 B, `evidence/results.json`);
new slots must come from flash ≥0x0CD000 (event/billing reserved —
product allocation decision). Full symbol table: `evidence/fw_symbols.csv`.

| Candidate cluster (gross [M]) | Members | Net est. [E] | Payload split | Risk |
|---|---|---|---|---|
| **GET 2,364 B** | get_one 1,328 + process_get 836 + desc_len 200 (build2 222 retained resident, shared with frame TX) | **~2,200–2,290** (−70–140 stub/ctx) | 2–3 phases ≤1,152 by object group (blk-phase precedent) | per-GET overlay load latency; GET fail-closed if image absent (metering unaffected); descriptor tables/rodata move must be audited |
| **Crypto 1,638 B** | decipher 328 + cipher 258 + gcm_ctr 222 + gcm_tag 220 + ghash_mul 200 + aes_enc 174 + ghash_data 90 + suite0 82 + make_j0 42 + aes_expand 22 | **~1,500–1,570** | cipher/decipher phases, helpers duplicated in flash payloads (resident net unaffected) | **security**: moves crypto into CRC-only privileged overlay — worsens authenticity posture; defer until signed overlay |
| Boot tail ≤2,024 B | boot_init 1,842 (incl. inlined sec_init/dlms_init) + read_prov 182; sec_rng 166 separate | **[U] ~600–1,150** (only post-SPI-init tail movable; movable fraction unmeasured without a build) | 1–2 phases | chicken-egg: SPI/pf_ops/overlay loader must stay resident; once-only execution = lowest runtime risk; alone may miss 811+allowances |
| Never move | service_dlms 2,746 (incl. inlined HDLC feed, per-byte hot), metrology_window_isr 1,542, main 296, flash/pf helpers 548, overlay infra 500 | — | — | hot path / loader dependencies |

**Estimated vs actual:** gross sizes are actual ELF symbols [M]; stub cost
is estimated from hook precedent [M→E]; ctx-field/marshalling growth,
rodata relocation, and LTO re-inlining effects are [U] until a build —
which is cap-2 reserved, so **no net figure here is a measured recovery**.
Authz 838 B remains a host estimate with unquantified exclusions; the
1,300 B target is the hedge against that, not a measurement of it.
**Recommendation:** GET cluster first (clears target alone on estimates,
no security regression beyond existing overlay trust, direct blk-phase
precedent), boot tail second as margin; crypto only after overlay signing.
Each phase needs its own slot allocation + fail-closed bench + stack audit
(overlay window/stack geometry unchanged: bss ends 0x478C [M]).

## 3. HEX defect — clean-checkout verification: PASS, retire child defect

Located in project [M, sha256 in `evidence/results.json`]:
`fw/imem_image.py` `677ce927…`, `fw/make_imem_hex.py` `b5d0a0a8…`,
`fw/pack_boot_image.py` `0b90820e…`, `fw/build_soc_fw.sh` `8d5a8027…`,
`tb/soc_fw.hex` `3522bc01…`, `fw/soc_fw.bin` `03362eb7…` (unchanged).
Clean temp dir (only the 6 files above + 009 test + preserved original hex
copied in, nothing else from the tree), host Python only:
- 009 unit tests **11/11 PASS** (`evidence/clean_unittest.log`): all
  lengths mod 4, exact 16,384 B/4,096 words, LE vectors, oversized
  rejected, pack header/CRC/tail, real-bin identity vs preserved original.
- `make_imem_hex.py fw/soc_fw.bin regen.hex` → sha256 **identical to
  `tb/soc_fw.hex`**; 4,096 words, tail word 3679 `0x00138282`, pad words
  3680–4095 all `0x00000013` NOP.
- `pack_boot_image.py --seq 7 --slot B` → image 14,720 B, crc32
  `0x70bbd35b`, tail bytes NOP-completed (pre-fix `13 13` defect gone;
  note CRC value differs from pre-fix packs — repack any pre-packed slot).
- `build_soc_fw.sh` calls `make_imem_hex.py`; no inline NOP-padding
  heredoc remains.
**Verdict: retire the HEX-padding child defect** (both instances: hex pad
rotation + pack tail). Explicitly not done: full `build_soc_fw.sh` target
rebuild (cap-2 reserved) — bin→hex identity is proven, source→bin
reproduction is not re-proven here. Parent SM-P1-FW-MEM blocker stays
open on the 811 B reserve shortfall (§2), not on HEX.

## Files
`report.md`, `analyze.py`, `evidence/{results.json, afe_alternatives.csv,
afe_two_region.csv, fw_symbols.csv, clean_unittest.log}`. No push.
