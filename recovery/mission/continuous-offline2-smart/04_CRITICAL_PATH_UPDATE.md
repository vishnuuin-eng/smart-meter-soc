# 4 — Critical-path update (slice C delta)

Delta to `../continuous-next-physical/SMART_CRITICAL_PATH.md` §2/§4.4/§5.
That document remains the record; this is a proposed update, not an
edit to it. No gate status changes: cold/MC not approved, adoption
HOLD, freeze unsigned, FAILs retained.

## 1. What slice C adds to the graph
```
MANUFACTURING / TEST / TRIM  (new detail under MFG)
[O] DFT scope (scan/MBIST/analog-test/none) ─> RTL/netlist change
        └─> must precede or explicitly re-open A2 freeze signing
bandgap servo MC sigma [L, C3 <=36 decks prop.] ─> trim range/step
        ─> trim storage (OTP/eFuse = SEC node) ─> sort program
cal integrity (auth storage) ─> meter cal flow ─> accuracy claim
        └─ feeders: D-07 sensor data [X], D-06 limits [X]
test/trim access ─> wafer sort + final test ─> yield learning/DFM
        └─ no DFT => functional-only sort, coverage [U]

SECURITY ROOT OF TRUST  (SEC node expanded)
[O] threat model + option A/B/C/D ─> ROM/eFuse/SE scope
        ├─> boot/overlay format freeze (OVL2 once) ─> D-29 rewrite
        ├─> imem size / verify fit (S1 measurement first)
        ├─> provisioning + lifecycle lock ─> DFT lock ordering
        └─> cal/key wrapping ─> production security signoff
POR/brown-out + D-24 holdup ─> data-integrity claim (unchanged)

ESD / PAD / IO  (MFG node expanded; ring exists, signoff does not)
pad inventory truth (89 slots [M]) ─> pinout variants 61 vs 69 signal
sensor/isolation [O/X] ─> analog pad contract ─> AFE floorplan
LCD bias board-vs-chip [O] ─> glass/pin count ─> package [X quote]
crystal ext-osc vs on-chip [O] ─> pad type/count ─> floorplan
foundry ESD/latch-up data [X] + PDN/EM-IR ─> ESD evidence table
package choice [O/X, A7/A8] ─> bond diagram ─> final-test continuity
```

## 2. Freeze / floorplan coupling matrix
| Decision | RTL freeze (A2) impact | Floorplan impact | Latest cheap point |
|---|---|---|---|
| DFT scan/MBIST/test-mode | **Invalidates candidate** if after signing | Routing/area [E] | Before A2 |
| ROM/eFuse RoT (B/C) | Boot RTL + overlay format change | Macro 0.081–0.17 mm² class [M/E] | Before A2 + floorplan freeze |
| Integrity-only scope (A) | None, if written | None | Before A2 (explicit) |
| Analog test mux / trim regs | MMIO/RTL-visible | AFE strip routing vs 0.33 keepout | Before AFE layout |
| Pad depopulate 8 test pads | None (wrapper) [E] | Ring slots 89→81 [E], package | Pinout freeze |
| LCD bias on-chip | Analog block (+maybe RTL) | AFE/keepout area [U] | Before floorplan freeze |
| RTC crystal on-chip | Analog osc block | South pads/area [U] | Before floorplan freeze |
| POR/LDO on-chip vs board | Reset sequencing RTL-visible | Analog area [U] | Before A2 |
| Package selection | None | Bond/thermal/EM-IR | After pinout, before PDN signoff |
| Factory cal/provisioning flow | None if formats frozen | None | After SEC format freeze |

Sequencing consequence: A2 signing is no longer only gated by flicker
sequencing (A4) — DFT + SEC scope + POR decisions are equally
freeze-visible. Signing first and deciding these after = paid re-freeze
+ resynthesis + DRT restart on a netlist that already has not converged
(259 preserved [M]). That cost is [E] qualitative; do not quantify
without an A0 baseline.

## 3. Updated owner-decision rows (proposed additions to §5 table)
| # | Decision | Unblocks | Cost of deciding late |
|---|---|---|---|
| DFT | Scan/MBIST/analog-test scope or explicit functional-only acceptance | sort coverage, yield learning | re-freeze + ECO, or unscreenable defects |
| SEC-T | Threat model scope (physical attack in/out) + RoT option A/B/C/D | boot format, provisioning, lock | overlay/provisioning designed twice; imem overflow |
| TRIM | Trim storage (OTP/eFuse/NOR-auth) + trim-before-lock ordering | sort program, cal flow | untrimmable Vref distribution at sort |
| IO-1 | Sensor/isolation (CT vs shunt) + analog pad contract | AFE floorplan, safety design | south-strip rework |
| IO-2 | LCD bias board vs chip; glass/pin-count target | package, pinout | package oversized by 37 LCD pads |
| IO-3 | RTC external osc vs on-chip crystal | pad plan | pad-ring rework |
| MFG-X | Foundry/assembly/test engagement + quotes (A7/A8) | unit cost, ESD qual data, capacity | longest external lead after A6 |

Existing rows A1/A4/A5/REG-R/A6/A2/A3/SEC/MFG/AREA unchanged; SEC and
MFG rows are refined by SEC-T/TRIM/DFT/IO-1..3 above, not replaced.

## 4. Ready now within existing authorization (offline only)
This package; PAD_RESULTS reconciliation draft (edit itself needs
scope approval since it lives outside this directory); proposal
definitions in doc 5. Nothing live: no decks, synthesis, PnR, installs,
purchases, or budget spend — cold/MC/AZ/blind-holdout budgets untouched.
