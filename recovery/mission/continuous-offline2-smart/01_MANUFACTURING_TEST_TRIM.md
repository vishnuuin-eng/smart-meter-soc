# 1 — Manufacturing, test and trim contract

Offline contract only. No DFT insertion, test program, trim circuit or
factory flow was implemented or run. Standards numeric limits (accuracy
class, creep/starting current, EMC/ESD levels, reliability) are
**TBD-licensed (D-06)** — acceptance rows below are mechanism/coverage
gates `[P]`, never compliance limits.

## 1. Current state [M]
- Die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm², AFE keepout
  0.33 mm² (roll-up 0.31–0.42, no fit claim) [M CURRENT_STATE/AFE doc].
- Digital: RV32IMC + metrology + peripherals, 16 KB imem / 4 KB dmem
  SRAM macros, SPI-NOR A/B boot (CRC32), 13 overlay payloads [M].
- Analog: 3-ch sigma-delta AFE, bandgap Vref 1.2162 V tt, TC ±29 ppm/K
  −40..85 °C, line +17 mV/V, startup <30 µs, 0.431 mW tt [M C3];
  AFE 4.77 mW tt total [M]. OTA candidate adoption HOLD (F5/REG).
- Calibration exists: gain Q14 (fence 0.5–1.5), phase ±35 000 µrad,
  cal_valid provision-only activation, gain/phase/creep/energy flash
  records, fail-closed on corrupt newest record [M fw]. Creep threshold
  disabled (0), 0.013 W registers (D-14) [M]; creep-Q open (D-28) [M].
- Test access: **none found** — no scan chains, ATPG, MBIST/BIST,
  boundary scan, analog test bus/mux, or test-mode entry in RTL [M grep].
  Rev-A observability only: 8 ADC-digital pads (phi/comp/latch/bitstreams)
  planned for depopulation in product (80→72 in stale doc; 89→81 by
  current count [E arithmetic]) [M PAD_RESULTS + count].
- Yield, defect density, wafer/package/test cost, capacity: [U] —
  no foundry/assembly/test engagement recorded (A7/A8 owner-gated).

## 2. Trim vs calibration — keep them separate
| Layer | What it corrects | Exists? | Persistence | Risk if conflated |
|---|---|---|---|---|
| Analog trim (per-die, factory) | Vref absolute/TC, OTA offset, bias currents, comparator offset | **No** [M] | OTP/eFuse or metal/fuse — undecided (D-09) | Digital gain cal cannot fix TC drift or offset-induced tones |
| Digital calibration (per-meter) | Sensor+chain gain, phase (CT/shunt), creep threshold | Yes, gain/phase [M]; creep [P] | External NOR records, cal_valid [M] | Unauthenticated NOR ⇒ cal tampering = billing tampering (D-20 class) |
| Provisioning | Keys, titles, counters, boot/overlay authenticity | Partial, CRC-only [M] | External NOR sec_store [M] | See doc 2 |

Trim candidates in priority order `[P]`:
1. **Bandgap Vref/TC trim** — servo offset MC σ_Vref/σ_TC is [U] (C3
   contract: report N≥200 [P]); trim range/step **cannot be sized**
   until that MC and ±20% poly-Rsh corner coverage exist. Segmented
   R2 (9×114 + 46 µm at centroid) preserves trim point [M C3] — layout
   must not foreclose it. Acceptance `[P]`: post-trim Vref/TC
   distribution reported vs pre-trim, identical conditions; numeric
   pass limit TBD from accuracy budget (D-07) + licensed text (D-06).
2. **OTA offset trim / AZ-CDS interaction** — offset σ 0.585 mV candB
   class [M register]; flicker architecture (A4) may subsume offset
   handling. Do not design offset trim before A4 disposition `[P]`.
3. **Bias/REG trim** — REG deletes resistor-tolerance class [M] but
   replica mismatch σ unmeasured; trim need is [U] until REG MC
   (not approved — cold/MC budgets pending owner).
4. **RTC trim** — exists digitally: ±127 steps, 30.5 ppm/step [M RTL];
   factory setting procedure + persistence = cal-flow item `[P]`.
5. **Comparator offset** — noise/metastability unmeasured (C3 contract);
   trim need [U].

## 3. DFT contract `[P]` (decision needed before RTL freeze)
Options to evaluate (none selected here):
- **Scan + ATPG** for logic (37 030 cells class [M]): coverage target
  `[P]` owner/foundry to set; area/power overhead [E] typically
  single-digit % of logic — **not booked**, must be measured by a
  bounded synthesis trial (proposal M2). Freeze impact: RTL/netlist
  change ⇒ freeze candidate invalidated if inserted after signing.
- **MBIST** for imem/dmem SRAM macros (3.109 mm², largest block [M]):
  macro test pins/mode in OCD SRAM [U — PDK check needed]; without it,
  SRAM defect screening rests on functional boot/firmware tests [E].
- **Analog test access**: mux Vref/Vcm/Vdac/bias/comparator outputs to
  a test pad or ADC channel; inject known differential stimulus at
  sense pads. Area [E] small vs AFE keepout but routing into the
  200 µm strip couples to the 0.31–0.42 vs 0.33 mm² gap — floorplan
  item, not free. Acceptance `[P]`: every trim/cal observable is
  measurable at wafer sort without package; leakage of test mux into
  sense path bounded and reported (limit TBD from ND budget).
- **Test-mode entry + lock**: pin-strap vs SPI/UART command vs OTP
  lifecycle state; must be disabled/locked in production lifecycle
  (doc 2 §5) — DFT that stays open is a security hole, DFT that locks
  before final test is a yield hole. Sequence is a contract item.
- **Boundary scan / pad continuity**: 69 signal pads [M]; package
  test needs continuity/shorts coverage — method [U] until package
  chosen (doc 3).

## 4. Production test flow contract `[P]`
Stages (each: stimulus, observable, pass/fail record, traceability ID):
1. **Wafer sort**: continuity/leakage, IDDQ-class quiescent current
   (limit [U] until silicon), scan/MBIST if adopted, bandgap Vref +
   trim program/verify, bias currents, ADC offset/gain per channel
   with on-chip or probe stimulus, comparator sanity, RTC/UART/SPI/
   LCD/relay digital functional, boot from test flash image,
   eFuse/OTP program+verify if adopted (doc 2).
2. **Package/final test**: pin continuity, ESD-sensitive handling
   record, functional metrology vectors (known V/I phase points —
   values from metrology model [M], limits TBD-licensed), relay
   drive/feedback, LCD segment drive, DLMS association smoke test
   with factory keys, cal coefficient write + cal_valid activation +
   readback, creep/no-load mechanism test at provisional threshold
   `[P]` (compliance BLOCKED D-06).
3. **Meter-level calibration** (board+sensor): gain/phase vs reference
   standard, RTC trim, tamper/creep configuration; sensor phase/gain
   data is D-07 [X] — accuracy claim BLOCKED until real sensor data.
4. **Reliability/qualification**: HTOL/HAST/TC/ESD-latch-up sample plan
   — sample sizes, durations, levels all **[U]/TBD** (foundry + licensed
   standards + owner budget A7/A8). No numbers invented here.
5. **Traceability**: die coordinates → package lot → meter serial →
   cal coefficients → key provisioning record; retention/anti-cloning
   rules `[P]`, format owner decision. Field returns need failure
   analysis path that does not reopen locked test access (doc 2).

Test-time/cost model (formula only, inputs [U]):
`cost/unit = wafer_cost/(dies_per_wafer × sort_yield) + package +
test_seconds × tester_rate + cal_seconds × station_rate + scrap`.
Every input is [U] today; quoting a unit cost now would be invention.
PPA-relevant levers `[E]`: LCD 37 pads drives package size (doc 3);
test time dominated by analog settling/trim search iterations `[E]`;
parallel-site test and trim-search algorithm (binary vs linear) are
the cost levers to bound in proposal M3.

## 5. DFM / yield contract `[P]`
- DRC/LVS/PEX signoff credibility depends on KLayout/foundry deck
  (A3 blocked) — Magic-only labelled as such [M critical path].
- Antenna, density/fill, EM/IR (D-11 PSM), latch-up guard rules:
  checklist exists as prep [M]; pass evidence [U] until layout+PDN.
- SRAM macro PDN proof and pad-rail hookup not yet run with ring [M].
- Yield learning needs defect Pareto from sort — requires DFT
  observability (§3); functional-only sort gives pass/fail, not
  diagnosis `[E]`.

## 6. Acceptance gates `[P]` (owner freezes; none met today)
| Gate | Criterion | Status |
|---|---|---|
| DFT decision | scan/MBIST/analog-test scope chosen before freeze signing, or functional-only risk explicitly accepted by owner | BLOCKED owner |
| Trim sizing | σ_Vref/σ_TC MC reported; trim range ≥ distribution + guardband `[P]`, step ≤ budget/4 `[P]` | [U] MC not run |
| Cal integrity | cal write/readback + cal_valid + tamper-evidence; authenticated storage per doc 2 | Partial [M], auth FAIL |
| Sort coverage | stuck-at/SRAM/analog coverage % reported from ATPG/MBIST/analog list; target owner-set | [U] no DFT |
| Test cost | measured test/cal seconds on tester/station; unit-cost inputs quoted by vendors | [U] |
| Qual plan | foundry + licensed-standard sample/level table signed | BLOCKED A6/A7 |

## 7. Dependencies
- **Freeze**: DFT insertion, test-mode RTL, trim registers, POR/LDO
  interface, ROM/eFuse scope — all RTL-visible ⇒ decide before or
  explicitly after A2 signing with re-freeze cost stated.
- **Floorplan**: analog test mux routing in AFE strip; eFuse/ROM macro
  area (0.081 mm² eFuse [M C6] vs core); pad depopulation of 8 test
  pads vs retaining DFT access; package pin count (doc 3).
- **Analog**: A1 adoption (F5/REG), A4 flicker, D-27 switches, D-31
  PSRR — trim/test limits cannot freeze on a moving AFE.
- **External**: D-07 sensor data, D-06 licensed limits, foundry/
  assembly/test capacity+cost (A7/A8).
