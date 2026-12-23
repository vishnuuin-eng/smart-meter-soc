# SM-RECOVERY-011 — physical + firmware workstream

Heads (given): smart `c1d6385`, AEIC `a05a8f87`. Owner-approved scope:
(1) Option C reversible floorplan pilot 1650×275, ≤1 PGA; (2) cap-2 FW
verification. No push, no production `fw/` edits, baseline A 1650×200
preserved untouched (009 P2). Labels [M] measured · [E] estimate ·
[P] proposal · [U] unknown.

**Verdicts: (1) C pilot packs geometrically at nominal+1 PGA in abstract
rects (0 overlaps, checker-verified) with usable margin +7.864k µm² but
reserve-90% margin −4.511k — NOT closure. (2) FW build 1/2 PASS
byte-identical reproducible; build 2/2 FAILed on a harness linker-script
defect before measuring integrated size — cap spent, not rerun; reserve
gate FAIL preserved arithmetically at ≥811 B short. A cap-1 retry with
the corrected script is the exact next approval needed.**

## 1. Option C pilot — 1650×275 µm, 1 PGA (current/I channel)

Die rect [380,380]–[2030,655] µm; north edge +75 µm vs A ([380,380]–
[2030,580]), i.e. 75 µm taken from logic/SRAM-row space — the 259-violation
DRT keepout-edge band (89/259 at y≈580) moves to y≈655, unrouted [U].
Guard 10+10 µm [P] ⇒ usable y∈[10,265], 255 µm, **420.75k µm²**;
keepout 453.75k; reserve-90% 408.375k.
Nominal total+PGA1 = 317.509 subtotal + 79.377 routing/guard (25%) +
16.0 PGA [E] = **412.886k**. Margins: keepout **+40.864k**, usable
**+7.864k (1.9%)**, reserve-90% **−4.511k FAIL**.

Placement (`placement_c.py` → `evidence/placement_c_coordinates.csv`,
`placement_c.json`, `placement_c.svg`; strip-local µm, die = +[380,380]):
shared west, then identical V/I/N channel modules (344 µm wide; I = 454
with PGA), 15 µm inter-channel guard/matching corridors, east reserve.

| Block | x,y | w×h | Area k | Label |
|---|---|---|---|---|
| bandgap | 5,10 | 300×250 | 75.0 | [U] point est; verified ref cells 19.548k [M] subsumed inside |
| bias / bias_decap | 310,10 / 310,215 | 55×200 / 55×21.8 | 11.0 / 1.2 | [E] REG repricing risk |
| int1_V/I/N | 375/734/1203,10 | 154×156 | 24.024 ea | [M] drawn, dummy ring inside |
| switches_V/I/N | same x,171 | 154×43.3 | 6.667 ea | [E] undesigned |
| comp_V/I/N | same x,219.3 | 154×32.5 | 5.0 ea | [U] no drawn cell |
| ota1/2_V/I/N | 534/893/1362, 10/137.4 | 100×122.4 | 12.240 ea | [E] gate×3.25; CC pair+dummies inside [P] |
| int2_V/I/N | 639/998/1467,10 | 60×150 | 9.0 ea | [E] PCell regen req |
| decap_V/I/N | same x,165 | 80×95 | 7.6 ea | [P] split; 1.2+3×7.6=24.0 row ✓ |
| pga_I | 1083,10 | 100×160 | 16.0 | [E] MOS-Cl |
| pga_decap_I | 1083,175 | 100×85 | 8.5 | [P] from free pool |
| east_reserve | 1552,10 | 93×255 | 23.715 | [P] ECO/escape |

Checker [computed]: **0 block overlaps, 0 out-of-usable-bounds**; placed
ledger blocks 333.509k (=317.509+16.0 ✓) + pga_decap 8.5k = 342.009k;
free in usable 78.741k vs routing/guard allowance 79.377k (pga_decap
over-allocates the 7.864k margin by 0.636k — drop/shrink it or accept
routing at 78.741k). Drawn corridors (from allowance, not additive):
north bias/reference distribution 1280×12 at y253 (M4/M5 over-block,
coupling [U]) + 3 vertical guard/substrate corridors 10×255 = 23.01k;
east reserve 23.715k; remainder ~32.0k unassigned local routing/guard.
Matching [P]: identical channel modules, Int1 dummy rings drawn [M],
OTA common-centroid inside rect, decap local per channel + at bias,
bandgap guard ring inside its rect; PGA on I only breaks V/I/N symmetry
(gradient/matching asymmetry [U], east-reserve symmetry not claimed).

Sensitivities (usable margin): no PGA +23.864k / reserve +11.489k;
PGA MIM-Cl 27k ⇒ **−3.136k FAIL**; north halo 15 µm instead of 10 ⇒
**−0.386k FAIL**; bandgap at 140k range top ⇒ −57.136k; high scenario
+PGA1 −80.743k; PGA×3 −24.136k. **No closure claim**: bandgap/comp/
switches undrawn [U/E] = 100k of the 412.886k is unproven geometry,
routing is allowance+corridors not routed wires, north-edge DRT impact
unknown, freeze/adoption untouched. C remains a reversible pilot;
reverting = keep A keepout, nothing in production changed.

## 2. Firmware cap-2 — 2/2 spent

Script `build_cap2.sh` (refuses rerun; scratch copies only), log
`evidence/fw_build/build_cap2.log`, ledger `evidence/fw_build/ledger.json`,
artifacts `evidence/fw_build/b1/`. Toolchain clang 23.1.8 [M].

**Build 1 — baseline reproducible: PASS byte-identical.**
Source→ELF→BIN→HEX via production `build_soc_fw.sh`+`soc_fw.ld`:
bin **14,718 B** sha256 `03362eb7…`, elf `82afc21c…`, hex `3522bc01…`
— all identical to existing `fw/soc_fw.bin/.elf`, `tb/soc_fw.hex`.
.text 14,718 B, .bss 1,796 B, gate max 14,745 B ⇒ margin **+27 B**,
reserve 1,666 B (10.2%). HEX defects stay retired; source→bin now
re-proven, not just bin→hex.

**Build 2 — integrated authz: FAIL (harness defect), size NOT measured.**
Intended: baseline + `authz.c/audit.c/keychange.c` (sources exist:
`recovery/mission/continuous-hostbuild-exec/`, host-measured 838 B
per-object / 832 B linked) retained via 15 `--undefined` roots +
`sec_provision` root (excluded-cost probe), production flags incl.
`-flto`, measurement ld = `soc_fw.ld` minus only the 14,745 reserve
ASSERT. Defect: my `grep -v 14745` also deleted a comment line inside
`/* */`, so ld.lld rejected `soc_fw_meas.ld:51` before any size existed.
**Not rerun — cap-2 spent, failures preserved.** Script corrected
(`grep -v 'ASSERT.*14745'`); exact retry ask: **cap-1, build 2 only**.

Preserved arithmetic [M inputs, E integration]: 14,718 + 838 =
**15,556 B** (15,550 linked-host) vs gate 14,745 ⇒ **shortfall 811 B**
(805 linked); vs imem 16,384 reserve falls to **828 B = 5.05%**.
Production ld ASSERT would reject the integrated image by that amount.
Excluded, still [U] and additive: `sec_provision` integrated LTO delta
(its `read_prov` 182 B already resident in baseline [M], `sec_rng`
166 B resident), DLMS dispatch/SET glue, session FSM+lockout, NOR audit
medium policy (flash/pf helpers already resident [M]), bias_valid FW
cost, alignment. GET-cluster overlay recovery (gross 2,364 B [M], 010)
remains the identified path to clear ≥811 B + allowances; not built here.

## Files
`report.md`, `placement_c.py`, `build_cap2.sh`,
`evidence/{placement_c.json, placement_c_coordinates.csv, placement_c.svg,
fw_build/{build_cap2.log, ledger.json, b1/{soc_fw.elf,soc_fw.bin,soc_fw.hex},
b2/soc_fw_meas.ld}}`. Replay placement: `python3 placement_c.py`.
FW replay needs fresh cap (ledger guard). No push.
