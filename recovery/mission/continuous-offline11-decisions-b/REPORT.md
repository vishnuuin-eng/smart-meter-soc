# Offline11 Decisions B — Items 5–8 (exact options / caps / defaults)

**Offline only: 0 simulator/MC/build/layout/install/production/registry/freeze/
route/commit/push/send/scheduler.** No fit/adoption claim. F5 preferred research,
candB fallback, REG C05 subject, adoption/architecture/freeze HOLD, freeze
unsigned (259 DRT @iter4; 231 UNVERIFIED, not cited), Master Plan v1.1/18
sprints/SMIC180 MVP preserved, CPA unknown. Sources: `continuous-next-mission/
DECISION_SHEET.md`, `task3-4/REPORT.md+results.json` (15/15), `task5-6/
REPORT.md+results.json+unknowns.json` (22/22). Labels [M] measured/file ·
[E] estimate · [P] proposal · [U] unknown. Replay: `python3 analysis.py &&
python3 -m unittest test_decisions_b -v`.

**Default if owner says nothing (all items): HOLD / ABSTAIN / NO PUSH, book 0
relief, spend 0 live.** Each item below is a *separate* approval; approving one
approves none of the others, and unspent cap expires (no carry-over).

---

## Item 5 — AFE boundary, D1/D2, layout pilot

Facts [M/E]: R0 ledger 396.89 kµm² vs gross keepout 330.0 (1,650×200) /
usable-reserve 297.0 (1,650×180). Favourable O1+O2 still misses gross by
**45.06–54.38 kµm²**. Only Int1 154×156 µm/ch is drawn; rest abstract rects.

| Option | Boundary | Footprint | Cost / displacement | Risk |
|---|---|---:|---|---|
| **5A Expanded (rec. planning frame)** | 1,650×266 | 438.9 kµm² | North +66 µm, **108.9 kµm² displaced** = 1.0% of 3.3×3.3 die, 3.5% of SRAM (3,109), 10.5% of logic (1,037); ~+132 µm digital detour/north crossing [E] | SRAM macros indivisible [U] → macro reflow, not a shaved strip; [U] rows can only grow it |
| 5B Stacked | 1,100×432 | 475.2 kµm² | North +232 µm (255.2 displaced), east freed 550 µm (110.0); **net +145.2 vs keepout, +36.3 worse than 5A** | Splits V/I vs N channel environment, fragments north SRAM/digital; only wins if east width > north height to digital floorplan |
| 5C Keep strip + cut | 1,650×200 | 330.0 kµm² | Must cut **66.89 kµm² gross / 99.89 vs usable** (45.06–54.38 even after favourable O1+O2); today shelf overflows **+175.5 µm east** (+616.5 with routing in-strip) | No identified cut of that size; placement cannot create area. Choosing 5C = ordering a cut programme, not a fit |

Upside risks that break even 5A (must be priced in): bandgap allowance
75 kµm² vs poly lower bound 61.26, planning range **75–140** → +65 upside =
**+39.4 µm extra height** at 1,650 width if booked north; REG bias row:
6× bias_gen gate 9.43 kµm² vs 11.0 allowance (max multiplier 1.17) → layout
23.57/30.65/37.72 kµm² at 2.5/3.25/4.0×, **deficit 12.57–26.72 kµm²**,
unbooked. Balanced OTA growth adds 0.90–1.45 kµm² layout [E].

**D1/D2 signing (sub-decision 5D):** sign only whether the 1k pair-IN/reg-OUT
relief **1.47–6.42 kµm² subtotal (≤8.025 total at ×1.25)** may be booked vs
R0 — 17.8% of even the low favourable residual, so it **cannot close the gap
alone**; the 350 branch only restates the baseline. Options: sign-book /
sign-reject / leave unsigned. **Default: unsigned ⇒ ABSTAIN, book 0.**
Recommendation: sign the narrow 1k scope (it removes an ABSTAIN, costs 0 live)
but do not present it as area closure; adoption HOLD unchanged either way.

**Layout pilot (sub-decision 5E) — proposed cap [P], not started:**
1 channel slice (Int1 drawn + Int2 + OTA pair + comparator + switches + local
bias/decap share, CC/dummy/well/guard/access/shield *drawn*) + bandgap O6 draw
in parallel; **≤3 DRC/LVS/PEX rounds, ≤12 extracted-comparison decks** (SC
cold/tt, PM, SNDR f0/f1, offset-σ sensitivity, nb-star R/C vs schematic
anchors); KLayout privileged install = separate approval (still blocked).
Stop: any round needing new topology/geometry/adoption, or pilot area
> slice share of 5A frame ⇒ stop and re-approve. **Default: no pilot.**
Recommendation: approve 5A as *planning frame only* + 5D narrow signing now
(0 live); gate 5E pilot behind KLayout + owner layout-gate, sequenced after
Item-3 σ-margin policy (pilot geometry depends on grown-vs-C05 choice).

## Item 6 — SEC / DFT / POR picks + host build

17 state-changing command paths inventoried; unknowns stay ABSTAIN until picked.

| # | Pick | Options | Default (no pick) | Recommendation |
|---|---|---|---|---|
| 6A | O10-SEC-1 channels | DLMS-only / DLMS+optical (IEC 62056-21 mode-E) / +factory-DFT | Non-DLMS has no IC ⇒ counter-reuse ABSTAIN | Declare channel list explicitly; any non-DLMS mutation channel gets IC+authz or is hardware-disabled in field |
| 6B | O10-MMIO-1 decode (8/8 windows occupied, 0x4000_0800 aliases metrology) | Widen [11:8]=16 windows (breaks aliases, FW alias use [U]) / squat unused words [U] / **T-07 FW-only, no MMIO** | ABSTAIN | FW-only split now; widen only with alias grep before freeze |
| 6C | Save engine | **HW commit sequencer** (prepare A/B in FIELD_RUN, commit-marker only in WARN_SAVE, no overlay fetch) / `cpu_run_save` exception + deadline watchdog (contradicts cpu_run-only-FIELD_RUN, must be signed) | Nobody can save in WARN_SAVE as written | HW commit; repeated WARN pre-recharge = no 2nd save/relay/NOR write |
| 6D | O8-SEC-1 DFT policy | P1 hard-lock / P2 auth+zeroize; pins 4/10/18 for 1/4/8 chains, shift 1.85/0.46/0.23 s/die, scan area 51.9 [31–124] kµm² [E], pad budget [U] | test_en ABSTAIN, fail-closed; no TEST_ACTIVE→FIELD_RUN | Pick P1 unless field-return debug is a product requirement; 8-chain (18 pins) may be pin-infeasible — do not commit before pad budget |
| 6E | POR | Thresholds/holdup derating/save medium/recharge dwell/relay safe-state (hold-last vs disconnect) — all [U]; holdup anchor 833 µF → nominal 1,666 µF @derate 0.5, 1,190 @0.7; save write 0.032–25.6 ms (800× spread), recharge 0.7–50 ms | por_window() ABSTAIN on any null | Owner supplies thresholds + safe-state; until then no holdup/fit claim (800× write-time spread gates even commit-only) |
| 6F | SRAM test | MBIST exists? [U] (0.164 s [S]) / CPU-March 0.82–3.28 s, destructive, virgin/P2-zeroized only | ABSTAIN DFT-5/7 | Decide with 6D; zeroize scope needs secret inventory first |

**Host build (sub-decision 6G) — proposed cap [P]: exactly 1 build**, authz +
audit + key-change as separate objects at production flags; outputs per-object
.text/.rodata, linker map, worst-case stack, table bytes, summed vs **1,666 B
reserve** (FW 14,718 / imem 16,384, 10.2%) with explicit headroom line.
Overlay escape **barred** (CRC-only ≠ authentication). Audit scenario priced:
32 B × 1,024 = 32 KB, 102.4 d @10/day, 10.2 d @100/day (NOR capacity [U]).
Stop: sum > 1,666 B ⇒ owner picks imem growth / ROM / feature cut — no silent
overlay move, no second build without re-approval. **Default: no build,
footprint ABSTAIN.** Recommendation: approve 6G cap-1 (it is the only way to
retire the footprint unknown) together with 6A/6B/6C picks; 6D/6E need owner
product inputs (pad budget, thresholds, safe-state) — request those, don't guess.

## Item 7 — AEIC fixture gate + kickback definition/budget

Fixtures ready [M]: L1 phantom-credit (50 phantom, 6.4175 bookable), L2 bracket
[10,12.5] no point quote, L3 350-in-bias-row INFEASIBLE, L4 REG endpoint
400.05 vs 330 (residual 70.05), L5 unknown-flag ABSTAIN, Q8 corner (k=1.52
passes typical/27 °C only; k_max 1.421 slow/27, 1.408 typ/125, **1.319
slow/125**; no corner ⇒ ABSTAIN), combined-error (30+30 µV vs 50 budget =
60 FAIL, no RSS credit), comparator kickback ABSTAIN. Tests 22/22, reason-code
asserted (wrong-reason mutant still fails).

- **7A Fixture adoption:** adopt L1–L5+Q8+combined as regression gate in a
  *future RD slice* / keep as local tests only / reject. **Cap [P]: 0 registry
  mutation now, RD-012 HOLD unchanged, Python-3.13/OP-47/G0 separate.**
  Default: local only, unregistered. Recommendation: adopt-in-future-slice
  (0 live now; each fixture encodes a real past defect).
- **7B Kickback freeze (before any live deck):** ΔV_allow allocation (100 µV
  is [P], not spec), Cf2 tolerance (1 pF [M] nominal), Q definition
  (single-ended-into-Cf2 only; differential = ABSTAIN [U]), context (Vid,
  clock slope, corner, OTA Zout, precharge). Ceiling Qmax = ΔV·Cf2:
  50 µV→0.045/0.050/0.055 fC, **100 µV→0.090/0.100/0.110 fC**,
  200 µV→0.180/0.200/0.220 fC at Cf2 0.9/1.0/1.1 pF; ∂ΔV/∂Q = 1 mV/fC @1 pF.
  Measured Q is [U] ⇒ headline ABSTAIN; boundary 0.1 fC PASS / 0.100001 FAIL
  is declared-input arithmetic, never evidence. **Live cap [P]: 0 now**
  (C3 ≤30 decks cited earlier = separate approval). Default: unfrozen ⇒
  evaluator stays unregistered arithmetic. Recommendation: freeze
  100 µV / Cf2 tolerance / single-ended definition on paper (0 live), spend
  no decks until comparator context exists.

## Item 8 — Any future push

Prior separate owner-authorized push [M, decision sheet]: smart-meter
`5144ccb`, AEIC `f3a0025`, 161 files each verified. That authorizes nothing new.

Options: **8A No push (default, rec. until owner names scope)** / 8B one capped
push / 8C recurring push (not recommended — needs its own schedule approval).
**Cap [P] for 8B: ≤1 push, ≤2 repos**, preconditions all met first: owner names
repos + commit range; manifest sha256 verified; private-exclusion grep = 0 hits
for `FOUNDRY_ANNEX_PRIVATE.md`, `FOUNDRY_DRAFT_PRIVATE.md` and any private
foundry material (excluded always, no exception path in this cap); file count +
HEAD recorded before/after and matched. Stop: any mismatch or private hit ⇒
abort, 0 retry without re-approval. ZIP/bundle/commit must be identical content
with verifiable manifest, else proof note, not assurance.

---

## One-line owner reply format (each item independent)

`5A/5B/5C + 5D sign/reject/hold + 5E pilot cap3/12 or hold · 6A channels ·
6B fw-only/widen/squat · 6C hw-commit/cpu_run_save · 6D P1/P2 + chains ·
6E thresholds+safe-state · 6G build cap1 yes/no · 7A adopt-future/local ·
7B dv/Cf2-tol/definition · 8A no-push / 8B capped-push scope`
Silence on any item = its default above (HOLD/ABSTAIN/NO PUSH, 0 spend).
