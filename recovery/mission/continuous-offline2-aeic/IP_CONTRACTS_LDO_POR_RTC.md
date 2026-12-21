# Product IP contracts — LDO / POR / RTC oscillator (prioritized, offline)

**Prep only. No design, no live deck, no registry entry, nothing pushed.**
Context: smart `f2a62ec`, AEIC `4f0782b` (per task); cold/MC not approved.
Sources: `../continuous-c7c8/IP_BACKLOG.md` P1 items 8/10,
`../continuous-c7c8/P5_REUSABLE_IP_CONTRACTS.md`,
`../continuous-prep/C3_BANDGAP_CONTRACT.md` (POR interaction NOT_STARTED),
`../continuous-prep/C6_PSRR_CREEP_SECURITY_PLAN.md` (D-24/D-31).
Labels [M]/[E]/[P]/[U] as in continuous-prep. PPA first.

## Priority order and why

| # | IP | Why here | Blocks / blocked by |
|---|---|---|---|
| 1 | POR / brown-out | Cheapest block, highest product risk if absent: bandgap startup <30 µs [M] and switch gates-default-OFF [P] both assume a defined reset/sequencing state that does not exist yet; D-24 power-fail save trigger needs its threshold/hysteresis interface frozen before firmware/freeze decisions | Blocks: startup sequencing contract, D-24 interface, freeze scope. Blocked by: supply spec [U] |
| 2 | LDO / PSU interface | Owns the supply spectrum that D-31 PSRR rolls up (DAC divider ~1.0× input-referred [M]); without a regulator/PSU transfer, C6 cannot close a system limit. Larger PPA/area risk than POR, and its spec depends on the external PSU decision [U/owner] | Blocks: D-31 system PSRR, AVDD/DVDD domain plan. Blocked by: PSU/supply spec [U], load-current inventory |
| 3 | RTC 32.768 kHz oscillator + backup domain | Product-completion (timekeeping/billing timestamps), but no AFE error term depends on it; crystal + backup-supply are external/BOM decisions. Longest external lead time, so contract early, design last | Blocks: RTC accuracy claim, backup-domain floorplan. Blocked by: crystal choice [U], backup supply [U/owner], temp-compensation scope (item 8 pairs temp sensor) |

None of these outranks P0 switches/comparator/bandgap-PSRR (largest
unmodelled AFE error terms); this ordering is *within* the P1 set.

---

## 1. POR / brown-out + supply supervision

- **Interface [P]:** `por_n` (async assert, sync release), `brownout_warn`
  (early warning for D-24 save), thresholds on AVDD 3.3 V nom / corners
  3.0–3.6 V [M stress range]; gates default OFF with either rail absent
  [P, switches contract]; interaction with bandgap startup <30 µs [M]
  and bias_gen/bias_gen_lp sequencing stated explicitly — reset must not
  release before Vref/bias valid, and must re-assert on brown-out dip
  that invalidates bias, not only on full power loss.
- **Equations (unregistered candidates):** threshold Vth_rise/Vth_fall
  from reference + divider ratio; hysteresis ΔV = Vth_rise − Vth_fall;
  deglitch time vs supply ramp rate; warn-to-reset lead time
  t_lead ≈ C_hold·ΔV_warn/I_load (hold-up arithmetic [E], inputs [U]).
- **Acceptance [P, owner freezes]:** assert below min operating VDD at
  ss/hot; hysteresis > supply ripple assumption (C6 register input);
  no chatter on slow ramp (slow-ramp case already in bandgap contract);
  D-24 lead time reported vs firmware save-time budget [U].
- **Failing-first holdout:** predict assert/release voltages + lead time
  from divider/reference model before ramp/dip transient decks; holdout
  = slow ramp + brown-out dip profiles not used in fit. MC threshold
  σ reported (N/seeds per D-08 discipline) — MC budget not approved.
- **PPA:** quiescent current budget [P] vs always-on domain; area [E/U].
- **Open [U]:** supply spec/PSU, D-24 save-time + energy budget,
  backup-domain interaction (does POR supervise RTC rail separately?).

## 2. LDO / PSU interface

- **Interface [P]:** input range from PSU decision [U]; outputs AVDD
  3.3 V / DVDD 1.8 V domains [M domains exist]; load inventory: AFE
  4.77 mW tt 3ch [M] + divider 105 µA [M] + digital/SRAM [U roll-up];
  enable sequencing vs POR (§1); output cap/decap contract (90/45 pF
  reference decap [M] is not LDO compensation).
- **Equations (unregistered candidates):** dropout Vdo(Iload,T);
  PSRR_LDO(f) cascaded with bandgap/divider path for D-31 — the
  cascade, not the LDO alone, is the registrable transfer;
  load/line transient ΔV ≈ ΔI·(ESR + 1/(2π·BW·Cout))-class [E form];
  stability PM vs Cout/ESR/load corner matrix.
- **Acceptance [P]:** PSRR(f) 10 Hz–10 MHz reported [P range, matches
  bandgap contract] into C6 roll-up — system limit set in C6, not here;
  dropout at max load ss/hot; transient recovery vs SC sampling phase
  (supply step must not land in phi2+530 ns residual window [M harness]);
  Iq + area in PPA table vs external-regulator alternative (BOM cost is
  a product decision, owner).
- **Failing-first holdout:** predict PSRR pole structure + dropout from
  tt model; holdout ss/ff + load-step transient; identical-condition
  A/B vs ideal-supply AFE baseline (F5 SC 11/11/11 µV [M]) so supply
  degradation is itemised, never hidden.
- **Open [U]:** PSU voltage/spectrum, on-chip vs external LDO decision
  [owner], Cout external vs on-chip (pin/BOM), relay-driver supply
  sharing/creepage interface (P1 item 9).

## 3. RTC crystal oscillator (32.768 kHz) + backup domain

- **Interface [P]:** crystal pins + load caps (trim range), 32.768 kHz
  to RTC counter [M backlog], backup supply domain switchover,
  temperature-sensor pairing for compensation (P1 item 8) — accuracy
  claim is oscillator + crystal + compensation as a system.
- **Equations (unregistered candidates):** f vs CL (pulling sensitivity
  ppm/pF); startup time vs gm margin (negative-resistance criterion
  |Rneg| ≥ 5× ESR-class [P]); amplitude limiting vs drive level
  (crystal max drive [U from chosen part]); current vs amplitude/AGC;
  frequency TC parabola −k(T−T0)² with k from crystal datasheet [U],
  compensation residual after temp-sensor correction.
- **Acceptance [P]:** startup at ss/cold with max-ESR crystal corner;
  steady current in always-on budget [P — dominates battery/backup
  life, PPA-critical]; ppm error over −40..85 °C reported with and
  without compensation; switchover glitch must not corrupt RTC count
  or assert POR spuriously (§1 coupling).
- **Failing-first holdout:** predict startup time + pulling from
  gm/CL model; holdout = second crystal ESR/CL corner; long-run
  frequency counted in behavioural sim, transistor tran only for
  startup/amplitude (deck budget not approved).
- **Open [U]:** crystal part/ESR/CL/drive, backup source (battery/
  supercap/none) [owner], accuracy target from metering spec
  (licensed text, D-06 class — do not invent), temp-sensor accuracy.

## Sequencing note

Freeze POR interface (thresholds, D-24 lead-time contract) before any
freeze-confirmation decision; LDO spec follows the PSU decision and
feeds C6/D-31; RTC contract can be written now but design waits on
crystal/backup decisions. Each IP ships per P5 reuse rules: parameterized
cell + unregistered-then-registered equation set with fences/abstention
+ blind holdout + DRC/LVS/PEX + PPA table, owner gate before adoption.
