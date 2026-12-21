# Offline6 — freeze-blocker decision preparation (SEC / DFT / POR + layout/IP/AEIC)

**Offline only. 0 live/ngspice/MC/synthesis, no adoption, no freeze signing,
no push/ZIP/state edit. B177 and branch-chop execution handled separately —
not duplicated, not spent here.** Baseline as handed over: smart `467ccd9`,
AEIC `94beada`, later reports in mission dir (offline5 is latest on disk).
Inputs: `CONTINUOUS_OFFLINE5_REPORT_2026-12-22.md`,
`continuous-offline5-aeic-smart/` (backlog graph, imported not copied),
`continuous-offline2-smart/` docs 1/2/5, `continuous-offline4/` POR v0.2,
`continuous-offline5-ip/` LDO/RTC. Labels: [M] file-verified · [E] estimate ·
[P] proposal/owner-to-freeze · [U] unknown · [S] synthetic arithmetic.
Deliverables: this report · `freeze_prep.py` · `test_freeze_prep.py`
(**12/12 pass**, stdlib python3) · `results.json` (generated) ·
`MANIFEST.sha256`.

**FAILs retained:** production security FAIL (CRC ≠ authentication),
fnoicor=1 FAIL, 20 mV FAIL, REG C05 MC FAIL, DRT not converged (259),
AFE fit unproven, CPA unknown. PPA anchors unchanged: die 3.3×3.3 mm,
logic 1.037 mm² / 37,030 cells, SRAM 3.109 mm², AFE 4.77 mW tt,
FW 14,718 B / 1,666 B reserve, stack margin 212 B [M].

## 0. New findings in one page

1. **A full 256-bit pubkey hash cannot live in the 32×8 eFuse with anything
   else.** 256 b hash + 32 b rollback + 4 b lifecycle + 2 b lock + 32 b trim
   reserve [P] = **326 b > 256 b, over by 70 b** [E arithmetic on M capacity].
   Option B therefore forces a choice the earlier matrix left implicit:
   hash pinned in mask ROM (eFuse use 70 b, 186 b spare), truncated hash
   128 b (198 b, 58 spare) or 160 b (230 b, 26 spare), or the 128×8 eFuse
   class (~0.170 mm² [E]). Truncation strength is a security-policy pick
   [P/U], not an arithmetic one — this slice does not recommend a length.
2. **Anti-rollback in eFuse is unary, and update cadence is a bit budget.**
   OTP bits program one way, so a monotonic counter costs 1 bit per
   permitted version step [E mechanism]. 32 b = 2.67 yr monthly / 8 yr
   quarterly [S]. Monthly updates for 10 yr (120 b) **breaks option C**
   (128 b key + 120 + 38 = 286 b, over by 30) but fits ROM-pinned B
   (158 b, 98 spare). The owner must state update cadence × service life
   as part of SEC-T; without it the eFuse size is undecidable.
3. **SEC-T is the highest-leverage freeze blocker by graph computation:**
   14 descendants in the offline5 backlog graph, vs SEC-PROV 6, DFT-SCOPE 5,
   SEC-FIT 4, SEC-BOOT/POR/CHOP 3 each [M graph]. Every week SEC-T stays
   open, provisioning, DFT-lock ordering, cal storage and boot format stay
   undesigned — not merely unsigned.
4. **DFT area is eFuse-class, not negligible, and not yet measured.** Scan
   overhead scenarios 3/5/8/12% of logic [E] = 31.1/51.9/83.0/124.4 kµm²;
   eFuse is 81 kµm² [M]. eFuse + scan-5% = **132.9 kµm² = 12.8% of logic,
   1.22% of die** [E]. Whether the die absorbs this is [U] — pads/ring/
   routing remainder is unbooked, so no die-slack claim is made (validator
   returns `die_slack_claim: null`). M2 (4 synth runs) converts the [E]
   band into [M] deltas; until then freeze signing prices DFT blind.
5. **MBIST time is not the DFT cost driver; the macro interface is.**
   SRAM = 163,840 bit [M sizes], 28.6% of die area. March-class 6/10/14
   ops/bit at 1 op/cycle, 10 MHz [S] = 98/164/229 ms — trivial vs sort
   handling [E]. The blocker is whether OCD SRAM macros expose a test
   mode at all [U, M2 stop rule]. Without MBIST, 28.6% of die area is
   screened only functionally [E].
6. **POR warn cannot save D-24 data on-chip, and the warn–fall separation
   is the real spec.** Holdup for 50 mA × 5 ms over ΔV 0.3 V [S] = 833 µF
   (external-cap class); even 10 mA × 1 ms = 33 µF. Inverted: with a
   100 µF board cap [S], saving 50 mA for 5 ms needs Vwarn−Vfall ≥ 2.5 V —
   impossible on a 3.3 V rail, so either save current/time shrinks, the cap
   grows (470 µF → 0.53 V [S]), or D-24 accepts loss. This is a board/FW
   budget decision that must precede POR threshold numbers, not follow.
7. **Hysteresis floor is set by unknowns, quantified:** ΔV > ripple +
   2·err [P inequality, offline4]. Ripple 25 mV / err 25 mV [S] ⇒ ΔV >
   75 mV; 50/50 ⇒ >150 mV. Comparator Vos gain at a synthetic Vth 2.7 V
   is ×2.22 [S], so 3 mV Vos → 6.7 mV threshold error before divider/ref
   terms. PSU ripple (D-31/LDO decision) therefore sizes POR hysteresis —
   POR numbers before PSU/LDO + bypass register = rework [E].

## 1. SEC — decision-ready options (SEC-T/FIT/BOOT/PROV)

FW fit [E ranges, M reserve]: Ed25519 verify 3–6 KB vs 1,666 B reserve =
deficit 1,334–4,334 B, stack deficit 788–1,788 B vs 212 B margin ⇒ resident
verify FAIL (unchanged). AES-CMAC 0.3–0.6 KB fits with 1,066–1,366 B margin
— but OVL2 parser/format code is [U] and eats that margin; S1 must measure
parser+CMAC together, not CMAC alone (refinement of S1 acceptance).
Overlay signatures 80 B × 13 = 1,040 B live in NOR, **not** imem — do not
charge them to the reserve. Hash-verify latency [S]: 14,718 B at
10/30/100 cycles/B, 10 MHz = 14.7/44.2/147 ms — boot-time budget is an
owner [P] row; cycles/B is [U] until S1.

| Option | eFuse bits [E/P] | Area [M/E] | FW [E] | Update life | Residual risk |
|---|---|---|---|---|---|
| A integrity-only | 0 | 0 | 0 | n/a | production claim BLOCKED; needs written waiver scope |
| B ROM-pinned hash | 70 (32 rb) / 158 (120 rb) | ROM macro [U] + 0.081 mm² eFuse | Ed25519 deficit ⇒ ROM-resident verify or bigger imem [U] | 10 yr monthly fits | ROM bug unpatchable; mask content freeze |
| B truncated hash 128/160 | 198 / 230 | 0.081 mm², no ROM | same Ed25519 deficit in imem | monthly-10y breaks 160 (318 b) | truncation policy [P/U] |
| C CMAC key128 | 198 (32 rb); 286 ✗ (120 rb) | 0.081 mm² | fits, 1,066–1,366 B margin | ≤58 rb bits spare ⇒ ≤4.8 yr monthly | factory key injection = cloning risk; verify key = sign key |
| D external SE | 70 | die 0.081 (rollback/lock) or 0 if SE holds all [P]; BOM [U] | driver code [U] | SE-dependent [U] | bus snooping w/o secure channel |

Trim reserve 32 b above is a [P] placeholder: σ_Vref is [U], trim unsized.
If trim needs >58 b, option C and B-128 both break at 32 rb — trim storage
(MFG-TRIM-STORE) and SEC-T must be decided as one bit budget, not two.
5 V eFuse program rail on a 3.3 V die remains [U] (S2 paper study).

**Lifecycle ordering (contract [P], drill proposal O6-LIFECYCLE-DRILL):**
wafer sort (DFT open, test keys) → analog trim program/verify → package
final test → meter cal (gain/phase, cal_valid) → production key
provisioning → **DFT/provisioning lock (one-way)** → field signed update
only → decommission. Two orderings are forbidden and must be fenced in the
drill: lock before trim/cal (untrimmable parts), production keys before
final test (key exposure at test house). FA return path must not reopen
fleet keys — define before lock design, not after first return.

**Owner decisions SEC:** (i) threat scope: board-access in/out, invasive/
side-channel explicitly out or in; (ii) option A/B/C/D + hash location/
truncation if B; (iii) update cadence × service life (sizes rollback);
(iv) trim-bit ceiling shared with SEC budget; (v) boot-time budget [P].

## 2. DFT — scope options with priced consequences (DFT-SCOPE)

Scan shift time [S]: flop fraction is [U]; at 10% flops (3,703) and
5,000 patterns, 1/4/8 chains at 10 MHz = 1.85/0.46/0.23 s; at 1 MHz and
20,000 patterns single-chain = 74 s — chain count and tester clock, both
[P/U], swing sort time by >100×, so test-cost claims before M2 + tester
choice are invention. Coverage % remains [U]: no ATPG tool has run, code
returns `coverage_pct: null`, and no % is stated anywhere in this package.
Analog test mux: observable list is the deliverable (Vref/Vcm/Vdac/bias/
comparator per offline2); leakage limit into sense path is [U] (ND budget),
mux routing enters the AFE strip whose fit is already unproven — analog
DFT is therefore coupled to baseline D1–D4, not a free add-on.

| Scope | Adder [E] | Freeze impact | Screening consequence |
|---|---|---|---|
| none (functional-only) | 0 | none, if waiver written | stuck-at/SRAM coverage [U]; no diagnosis, yield learning blind |
| scan only | 31–124 kµm² band | RTL/netlist change | logic screened; SRAM (28.6% die) functional-only |
| scan + MBIST | + controller [U] | + macro interface risk [U] | SRAM screened if macro test mode exists |
| + analog mux | strip routing [U] | AFE floorplan coupling | trim observables at sort; leakage [U] |

Recommendation as preparation (not adoption): approve M2 study before
signing freeze, because it is the only step that turns the 31–124 kµm²
band and MBIST-interface [U] into evidence; signing first converts DFT
into an ECO on a netlist whose DRT has not converged (259 [M]).

## 3. POR — numbers the owner must supply, inequalities ready (POR)

Contract form is done (v0.2 state machine, offline4); what blocks freeze
is six [U] inputs: `vmin_op`, ripple_pp (PSU/LDO), bias_valid voltage,
D-24 save current×time, Iq budget, RTC-rail supervision scope. Divider
Iq scenarios [P] at 3.3 V: 1/2/5/10 µA ⇒ R_total 3.3 MΩ/1.65 MΩ/660 kΩ/
330 kΩ, 3.3–33 µW — Iq vs resistor area/noise/leakage is the trade, area
per MΩ on GF180 poly is layout [U] here (not invented). Sequencing
contract across IP [P]: `por_n` release requires LDO `power_good` AND
`bias_valid`; RTC backup switchover must not assert POR (offline5-ip);
gates default OFF while `por_n=0`; brown-out lands in ASSERTED (D-24
distinguishable), warn precedes fall by the §0.6 separation budget.
Freeze-visible minimum: interface + inequality set + who supplies each
[U]; threshold values can post-date freeze only if divider ratio is
trim/register-programmable — that programmability is itself a freeze
decision [P] (register bits cost trim-budget bits, §1).

## 4. Layout / IP / AEIC coupling

Area ledger [E/P]: A-waiver 0; eFuse only 81 kµm² (7.8% logic); eFuse +
scan-5% 132.9; + POR/LDO/RTC at 10 kµm² placeholder each 162.9 kµm²
(15.7% logic, 1.50% die); 128×8 eFuse class + scan-5% 221.9. Excluded
[U] ≠ zero: ROM macro, MBIST controller, analog mux strip routing,
real POR/LDO/RTC area, 5 V rail/ESD domain, package. eFuse inside the
AFE keepout would consume 24.5% of it — placement must be outside the
strip [P constraint for physical-constraints v1.2: `efuse_outside_afe`,
`dft_adder_booked_mm2`, `por_programmable_ratio` fields, fit_claim still
forbidden]. IP: POR/LDO/RTC equations stay UNREGISTERED; D-31 bypass
register still precedes LDO PSRR spec (offline5-ip). AEIC: SEC/DFT are
not analog-sizing problems — no sensitivity/router claim transfers; the
transferable AEIC assets are the abstention-fence pattern (this script:
null coverage, null die-slack, [U] rows), CPA telemetry emit on the next
approved run (CPA still unknown), and equation registration only via
blind holdout under a future approved budget. RD-012 HOLD unchanged.

## 5. Freeze entry checklist (exit evidence per blocker)

| Blocker | Exit evidence | Cheapest next step | Waiver possible? |
|---|---|---|---|
| SEC-T | signed threat scope + option + cadence×life | owner decision, 0 live | A-scope waiver in writing |
| SEC-FIT | measured code/stack/cycles (parser+verify) | O6-SEC-FIT 6+3 | no (arithmetic FAIL today for Ed) |
| SEC-BOOT | OVL2 format frozen once | after SEC-T/FIT, paper | CRC scope = A waiver |
| SEC-PROV | lifecycle ordering + drill record | O6-LIFECYCLE-DRILL 16 cases | no for production claim |
| DFT-SCOPE | scope pick + M2 deltas or waiver | O6-DFT-FEAS 4 runs/120 min | functional-only waiver |
| POR | six [U] inputs + inequality check | O6-POR-NUMBERS 0 live + 12 host | interface-only freeze if ratio programmable [P] |
| CHOP | handled separately | — | — |

## 6. Bounded proposals (all NOT APPROVED, unspent expires)

O6-SEC-FIT (=S1) 6 builds + 3 host suites, acceptance refined to
parser+verify together; O6-EFUSE-PAPER (=S2) 8 PDK checks, 0 decks;
O6-DFT-FEAS (=M2) 4 synth runs/120 min, no PnR/ATPG install;
O6-POR-NUMBERS 0 live owner sheet + 12 host state cases;
O6-LIFECYCLE-DRILL 16 host/paper cases, test keys only;
O6-ANALOG-TEST-MUX 0 live matrix + leakage budget sheet.
Caps/stops/prereqs in `results.json`. None spends B177/chop budgets.

## 7. Decisions needed from owner (in leverage order)

1. **SEC-T**: threat scope + A/B/C/D + hash location/truncation + update
   cadence×life + trim-bit ceiling (unblocks 14 graph nodes).
2. **DFT-SCOPE**: scan/MBIST/analog/none-waiver + approve M2 study or sign
   freeze pricing DFT blind.
3. **POR/PSU**: PSU/LDO + bypass register, D-24 save budget (current×time,
   board cap), Iq budget — then POR numbers follow by inequality.
4. Approve/refuse O6 proposals above (each separately; none approved here).
Unchanged gates: flicker policy/B177/chop (separate), baseline D1–D4,
KLayout, RD-012, 3-hourly paused, adoption HOLD, freeze unsigned.
