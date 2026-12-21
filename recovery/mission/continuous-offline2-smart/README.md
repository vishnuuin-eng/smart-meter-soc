# Offline slice C — smart-meter manufacturing / security / ESD-pad backlog

**Status: OFFLINE PLANNING ONLY. CONDITIONAL_PASS as contracts/backlog;
production readiness FAIL/BLOCKED (unchanged).** No simulation, synthesis,
PnR, layout, RTL/firmware change, install, purchase, push, signing or
adoption was performed. Every bounded proposal in
`05_BOUNDED_PROPOSALS.md` is **NOT executed and NOT approved**.

Context as handed over: smart `f2a62ec`, AEIC `4f0782b`; REG cold and MC
campaigns **not approved** — nothing here spends, reuses or presumes them.
All existing gates unchanged: F5 preferred research / REG adoption HOLD,
fnoicor=1 FAIL, 20 mV FAIL, RTL freeze unsigned, A0 not launched, DRT not
converged (259 preserved, 231 UNVERIFIED — do not cite), KLayout install
blocked, AZ/CDS 60 and blind-holdout 18 pending, RD-012 HOLD, G0 pending,
3-hourly job paused, standards numeric limits BLOCKED on licensed texts
(D-06). **No standards limit is invented anywhere in this package**;
acceptance rows are internal/provisional `[P]` or explicitly TBD-licensed.

Sources read: `../verification-backlog.md`,
`../continuous-next-physical/SMART_CRITICAL_PATH.md`,
`../continuous-prep/C6_PSRR_CREEP_SECURITY_PLAN.md`, plus the files those
cite for this slice (`pnr/PAD_RESULTS.md`, `rtl/chip_top.v`,
`rtl/chip_pads.v`, `pnr/pad_plan.json`, `fw/SEC_STORE_RESULTS.md`,
`fw/BOOT_RESULTS.md`, C3 bandgap contract, CURRENT_STATE/APPROVAL_LEDGER).

Labels: **[M]** measured/file-verified · **[E]** estimate (arithmetic on
[M] inputs stated) · **[P]** provisional acceptance/proposal, owner to
freeze · **[U]** unknown — no number claimed. Cost/area/power figures
carry [E]/[P]/[U] as required; [M] is used only for pre-existing
measured/file facts, never for a new estimate.

## Contents
| # | Doc | Scope |
|---|---|---|
| 1 | `01_MANUFACTURING_TEST_TRIM.md` | DFT, wafer/package/final test, trim vs calibration, factory flow, yield/DFM, cost model |
| 2 | `02_SECURITY_ROOT_OF_TRUST.md` | Threat model, boot chain options, OTP/eFuse, provisioning, lifecycle/test-lock, DLMS key protection |
| 3 | `03_ESD_PAD_IO.md` | Pad-ring inventory reconciliation, IO electrical contracts, ESD/latch-up, package/pinout |
| 4 | `04_CRITICAL_PATH_UPDATE.md` | Dependency update vs freeze/floorplan; what must be decided before each freeze |
| 5 | `05_BOUNDED_PROPOSALS.md` | Exact-budget future proposals, none executed |

## Headline findings (evidence-first)
1. **Pad ring exists but is not a product IO signoff.** Generated ring:
   89 slots (69 signal + 20 power/break) [M, counted from
   `pad_plan.json`/`chip_pads.v` this task], sides S/W/N/E = 18/18/25/28
   [M]. `PAD_RESULTS.md` says 80 slots, sides 15/16/23/26, 1× brk5 —
   **stale vs the generated RTL (2× brk5)**; the RTL/JSON is the record
   until reconciled. Analog sense core nets dangle (AFE not laid out)
   [M]; LCD bias generation absent (board-level by default) [M];
   rtc_clk crystal oscillator absent (external oscillator assumed,
   unconfirmed) [M]; HBM/CDM/latch-up unclaimed [M].
2. **No manufacturing test access exists.** No scan/ATPG, MBIST, boundary
   scan, analog test mux, or test-mode pin/sequence found in RTL [M,
   grep this task — "scan" hits are LCD/flash-log scan engines]. The 8
   ADC-digital pads are rev-A observability, not DFT. Without a DFT
   decision before RTL freeze, stuck-at/SRAM/analog defect coverage at
   wafer sort is [U] and probably near-functional-only [E].
3. **Trim ≠ calibration, and only calibration exists.** Gain (Q14
   0.5–1.5 fence) / phase (±35 000 µrad) coefficients + cal_valid
   persistence in external NOR exist [M]. Analog trim (bandgap Vref/TC,
   OTA offset, bias) does not: bandgap R2/R1 = 9.4035 non-integer, exact
   unit common-centroid impossible at current trim, segmented option
   documented [M C3]. Servo-offset MC σ_Vref is [U], so trim range/step
   cannot yet be sized honestly.
4. **Root of trust is absent, by record.** CRC32-only A/B boot + 13 CRC
   overlays, keys/cal/energy in external NOR [M C6]; DLMS suite-0/
   HLS-GMAC link security verified [M] but ≠ boot authenticity.
   Ed25519 verify (3–6 KB [E]) does not fit resident imem reserve
   1 666 B / stack margin 212 B [M arithmetic C6]. eFuse 32×8 = 256 bit,
   0.081 mm², 5 V nominal vs 3.3 V die, unqualified [M C6].
5. **These three chains are floorplan/freeze-coupled, not late add-ons**
   (critical-path §4.4): DFT/test access, ROM/eFuse, POR/LDO interface
   and pad/package choices each either change RTL (freeze impact) or
   consume ring/core area (floorplan impact). Deciding them after
   freeze converts them into ECOs. See `04_CRITICAL_PATH_UPDATE.md`.

## Verdict
PASS (offline): contracts, inventories, dependency and proposal budgets
documented with [E/P/U] labelling and FAILs retained.
FAIL retained: production security (D-09/D-20/D-29), fnoicor=1, 20 mV,
REG ss+V3.0 row, DRT convergence.
BLOCKED: adoption, freeze/A0, cold/MC budgets, KLayout, standards
limits, foundry ESD/latch-up qualification data, package/foundry/test
capacity and cost at volume [U], headline CPA.
