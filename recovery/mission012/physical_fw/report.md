# MISSION012 — physical + firmware workstream

Context (given): smart `9630080`, AEIC `8771e6e`; Option C 1650×275 packs,
reserve FAIL (011); FW 14,718 B margin 27 B, cap-2 build 2 harness defect,
integrated size NOT measured. Owner Mission012 authorizes resolving
integrated size = the cap-1 retry, **1 build only, corrected ld**.
Labels [M] measured · [E] estimate · [P] proposal · [U] unknown.
No push, no freeze/A0/POR42, production `fw/` untouched (scratch copy).

**Verdicts: (1) FW integrated size RESOLVED [M]: 16,016 B, delta +1,298 B,
gate margin −1,271 B FAIL, reserve 368 B = 2.25% (gate ≥10%). The 011
arithmetic shortfall (811 B) understated it because the excluded-cost
probe `sec_provision` is 478 B [M], now measured. GET-cluster overlay
(net est. 2,224–2,294 B) still clears the 1,271 B need alone.
(2) Chopper switch array cell drawn and verified: Magic DRC 0 (hier+flat),
netgen LVS PASS unique/no property errors, PEX cap-only, 1,268.8 µm²/ch;
KLayout foundry DRC BLOCKED (deck crash, not a pass). (3) AFE Option C
ledger restated with explicit Cnb/PGA/chopper sub-rows; margins unchanged:
usable +7.864k, reserve-90% −4.511k FAIL. No closure claim.**

## 1. Firmware cap-1 integrated build — 1/1 spent, PASS (measurement)

`build_cap1.sh` (ledger-guarded, refuses rerun), log
`evidence/fw_build/build_cap1.log`, `ledger.json`, `analysis.json`
(`src/analyze_fw.py`, offline symbol analysis, no extra compiles).
Toolchain clang 23.1.8 [M]. Corrected ld preflight diff-verified before
compiling: `grep -v 'ASSERT.*14745'` removes **exactly 1 line** (the
reserve ASSERT; 011 defect also cut a `/* */` comment line). Same roots
as 011 build 2: baseline + `authz/audit/keychange` (15 `--undefined`
roots) + `sec_provision` root, production flags incl. `-flto`.

| Quantity | Value | Label |
|---|---|---|
| Baseline bin | 14,718 B, gate margin +27 B, reserve 10.17% | [M] 011 byte-identical |
| **Integrated bin** | **16,016 B** sha256 `2707e9f1…` | [M] |
| Delta | **+1,298 B** (text symbols attribute 1,298/1,298, 0 unattributed) | [M] |
| Gate margin (≤14,745) | **−1,271 B FAIL** | [M] |
| Reserve vs 16,384 imem | 368 B = **2.25%** (target ≥1,639 B) | [M] |
| .bss | 1,796 → 1,852 B (+56: audit state) | [M] |
| authz/audit/keychange symbols | 768 B + `k_cmds` table 40 B = 808 B | [M] |
| `sec_provision` (011 excluded probe) | **478 B** (deps `read_prov` 178 B, `sec_rng` 168 B already resident) | [M] |
| Authz-only delta (delta − sec_provision) | 820 B, gate margin −793 B | [E] subtraction, not a build; cf. host est. 838/832 B — close |

Production `soc_fw.ld` ASSERT would reject this image by 1,271 B.
Still excluded and additive [U]: DLMS dispatch/SET glue calling authz,
session FSM + lockout, NOR audit-medium policy, bias_valid FW cost.
True recovery need = 1,271 B + those exclusions; prudent target
≥1,271 + ~400 allowance [P].

### Code-size options (offline, gross [M] symbols in integrated ELF)

Net = gross − stub/ctx [E, 010 hook precedent 70–140 B]. GET gross
2,364 B and crypto gross 1,638 B reproduce 010 exactly [M cross-check].

| Option | Gross B | Net est. B | Clears 1,271 alone? |
|---|---|---|---|
| **GET cluster → overlay** (get_one 1,328 + process_get 836 + desc_len 200) | 2,364 | **2,224–2,294** | **Yes**, ~950–1,020 spare for exclusions; 2–3 phases ≤1,152 B window, fail-closed |
| GET + sec_provision → overlay | 2,842 | 2,580–2,702 | Yes, largest margin |
| Crypto cluster → overlay | 1,638 | 1,498–1,568 | Yes arithmetically — **defer**: CRC-only overlay authenticity (010) |
| sec_provision → overlay (factory-only path) | 478 | 356–408 | No; good second step, lowest runtime risk |
| Boot tail → overlay | 1,854 gross | [U] 600–1,150 (010) | Unproven; movable fraction unmeasured |
| keychange subset → overlay | 92 | −48…+22 | No — stub eats it; keep resident with authz/audit |

Recommendation unchanged from 010, now against a measured need:
**GET cluster first** (clears 1,271 + allowances alone), sec_provision
second; crypto only after overlay signing. Each needs its own build
cap + slot allocation + fail-closed bench — none built here.

## 2. AFE layout cell — chopper switch array `chop_sw_array`

`src/gen_chopper.py` → Magic Tcl, `src/run_layout.sh`, evidence in
`evidence/layout/`. Flow identical to mission003 (GF180 Magic/netgen,
`~/workspace/tools/magic`, pnr-venv netgen, gf180mcuD PDK). Note: first
run failed on missing `libGLU.so.1` (apt layer lost on VM restart,
`env_init.sh`); after the layer was restored the same script ran clean —
no install performed by this workstream.

Design: 4 NMOS switches × 2 units `nfet_03v3` W10/L2 (mission003
qualified-geometry unit) + 2 end dummies, sequence **X A B C D D C B A X**
(A INP→OUTP/PHI, B INN→OUTN/PHI, C INP→OUTN/PHIB, D INN→OUTP/PHIB);
all centroids index 4.5 / x=28.95 µm (asserted in generator). Body/guard
VSS; metal1 straps, metal2 stubs, metal3 buses (7 pins). **Switch core
only** — no level shifters/drivers/bootstrap, no dummy-switch
charge-injection compensation, no PMOS/TG; W10/L2 is not Ron-optimized
vs a chop spec (none booked).

| Check | Result |
|---|---|
| Magic DRC hier + flat | **0 errors** both [M] |
| netgen LVS vs golden schematic | **PASS** "Circuits match uniquely", 0 property errors, 10 devices [M] |
| PEX (fresh-session ext2spice) | 10 devices + 12 caps (2.07–10.07 fF; INP–VSS 10.07 fF largest); **cap-only, no extracted R** [M] |
| KLayout GF180 foundry deck (0.28.16) | **BLOCKED** — "Heap lost" DeepShapeStore crash, same as mission003–008; not a pass |
| Area | bbox −2.0..59.0 × −0.3..20.5 µm = **1,268.8 µm²/ch** [M], GDS readback identical, sha256 `12fb405c…` |
| Ron (PEX netlist, ngspice tt) | **1.40 kΩ** straight path at PHI=3.3 V, INP=OUTP=1.65 V, body VSS (dV/dI 1.64–1.66 V) [M at stated bias only] |

Ron read: 2×W10/L2 with Vgs=1.65 V and body effect (Vbs=−1.65 V) is
high for a chopper in series with a 2 pF-class integrator cap
(τ≈2.8 ns into 2 pF — actually not settling-limiting at µs phases, but
charge injection / Ron modulation vs signal are unmeasured [U]).
Sizing/topology (TG, bootstrap, shorter L) remains an analog decision;
this cell proves drawn/verified geometry + area, not chop performance.

## 3. AFE fit ledger update (Option C 1650×275, incl. Cnb/PGA)

`src/afe_ledger.py` → `evidence/afe_ledger.json`. Sub-rows are **inside**
existing rows (no double count, no new credit):

| Row (nominal) | kµm² | Sub-row now explicit |
|---|---|---|
| bandgap [U] | 75.0 | verified ref cells 19.548k subsumed (009) |
| bias [E] | 11.0 | REG repricing risk retained |
| decap [E] | 24.0 | **Cnb 2 pF** part of REG noise result, not deletable, locality is its function; drawn area [U] inside row |
| int1 [M] / int2 [E] | 72.072 / 27.0 | — |
| ota [E] | 73.437 | 6× gate×3.25 |
| comp [U] | 15.0 | no drawn cell |
| switches [E] | 20.0 | **chopper core 1.269k/ch ×3 = 3.806k [M drawn, §2]**; remainder 16.194k level-shift/driver/bootstrap still undesigned [U/E] |
| Subtotal + routing/guard 25% | 317.509 + 79.377 = 396.886 | |
| **PGA adder** (not in subtotal) | **16.0 MOS-Cl / 27.0 MIM-Cl [E]** | OTA ~4.5 + Cs/Cf 6.25 + Cl MOS ~4.4 + sw/route ~1; routing inside estimate (25% on top double-counts ~4k) |

Option C margins (keepout 453.75k / usable 420.75k / reserve-90% 408.375k):
PGA×0: +56.864 / +23.864 / +11.489k. **PGA×1 MOS-Cl: +40.864 / +7.864 /
−4.511k — usable packs (1.9%), reserve FAIL** (011, unchanged).
PGA×1 MIM-Cl: usable **−3.136k FAIL** — PGA cap technology stays on the
critical path. PGA×3 MOS-Cl: usable −24.136k FAIL. Unproven geometry
still 106.194k (bandgap 75 + comp 15 + switches remainder 16.194) of
412.886k total. **No closure claim**; C remains a reversible pilot,
north-edge DRT impact [U], freeze/adoption untouched.

## Files
`report.md`, `build_cap1.sh`, `src/{analyze_fw.py, gen_chopper.py,
run_layout.sh, afe_ledger.py}`, `evidence/{afe_ledger.json,
fw_build/{build_cap1.log, ledger.json, analysis.json, soc_fw.elf/.bin/.hex/.map,
soc_fw_meas.ld}, layout/{gen_chop.tcl, model.json, schematic.spice,
chop_sw_array{.gds,.mag,_flat.mag,_lvs.spice,_pex.spice,_hier.spice},
chop.{magic,lvs,klayout}.log, pex_extract.{tcl,log}, ron_pex.{spice,log}}}`,
`MANIFEST.sha256`. Replay: FW needs fresh cap (ledger guard);
`python3 src/analyze_fw.py`, `bash src/run_layout.sh`,
`python3 src/afe_ledger.py`. No push.
