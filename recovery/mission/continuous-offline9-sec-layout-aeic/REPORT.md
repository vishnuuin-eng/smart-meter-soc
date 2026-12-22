# Offline9-C — comparator registry priority contract, O1/O2 quantification, SEC comms-auth, DFT/POR decision sheets

**Offline only. 0 live/ngspice/MC/builds, no push, no registry/production/state
mutation. NO FIT CLAIM, NO ADOPTION CLAIM.** F5 preferred research, candB
fallback, adoption/architecture/freeze HOLD; fnoicor=1, 20 mV, REG C05 MC,
production-security FAIL retained. Labels [M]/[E]/[P]/[S]/[U] as prior slices.
Deliverables: this report · `analytic.py` → `results.json` ·
`test_offline9.py` **20/20 pass** · `proposal.json` · `MANIFEST.sha256`.
Units kµm² unless stated. Builds on offline8 (gap 66.89, reserve gap 99.89,
T-07 High under all RoT, comparator registry score 12 top) — cited, not re-derived.

## 0. New findings

1. **Comparator delay extrapolates benignly, but the fit has zero degrees of
   freedom [S].** Two-point τ from [M] 5/20 mV delays: tt 4.18, ss 11.69,
   ff 2.89 ns. Extrapolated ss delay at 0.1 mV = 299 ns, still inside the
   381 ns en budget [M]; ss margin at 5 mV = 127.7 ns (C3 rounds 128).
   Metastability suppression factor exp(−127.7/11.69) = 1.8×10⁻⁵ [S] — a
   factor, **not** an error rate (Vid distribution + Vmeta [U]). τ/A_pre/t_pre
   are not separable from 2 points; the C3 log sweep is what makes this a
   registry equation rather than arithmetic. Kickback ceiling at [P] 100 µV
   on Cf2=1 pF [M] is Q ≤ **0.1 fC** [S] — measured Qkick [U], so this is
   the tightest unmeasured comparator number. Energy 22 pJ [M] ⇒ 3-ch power
   0.26–4.22 µW over fs 4–64 kHz scenarios [S]; fs [U].
2. **Comparator-first registration is robust to scoring weights [P/S].**
   Criteria scoring (criticality/gap/readiness/blocker/evidence-cost):
   comparator 22 > switch-D27 20 > bandgap-bias/POR/Miller 17 > chop 14.
   One-at-a-time weight sweep 0.5–2×: comparator rank **[1,1]**, switch
   [2,2] in every case — the offline8 order (12/11/10) does not flip under
   plausible reweighting. Chop ranks last despite the flicker FAIL because
   readiness/evidence-cost are worst; that is a registration-order statement,
   not a flicker disposition.
3. **O1's headline saving cannot be booked against R0 as stated [E/S].**
   The 350 Ω/sq resistor pair (25–50) exceeds the *entire* bias_gen roll-up
   row (2/11/20): R0 cannot contain the full pair, so subtracting
   22.5–48.4 from R0 double-counts until D1 baseline is restated in writing.
   The 1k pair (4–8) fits inside the row. Net O1 (pair − 633 µm² gate delta
   [M] ×2.5–4 multiplier), total relief incl. ×1.25 routing: 1k cases
   1.8–8.0 (2.7–12.0% of gap); 350 cases 28.1–60.5 (42–90.5% of gap) —
   the latter unbookable for two independent reasons (baseline + REG
   adoption HOLD/MC FAIL). Breakeven pair = 1.58–2.53.
4. **O2 adjacency geometry delivers ~22% of the dummy pool, not 40% [S].**
   Implied uniform dummy-ring width from 154×156 µm array [M] and 16.93/ch
   dummy overhead [E] is ~35 µm; one shared side ≈ 5.52, so 3-channel row
   sharing (2 interfaces) ≈ **11.0** (21.7% of 50.8 pool), total relief
   13.8, residual gap 53.1. The prior 40% case (20.3) therefore requires
   the Int1+Int2 combined array (option b) or a narrower-ring redesign —
   not adjacency alone. And even **100% dummy deletion** (rejected: destroys
   matching basis) relieves only 63.5 < 66.89 gap. O2 alone cannot close
   the gap at any sharing fraction.
5. **O1+O2 stacks: only the unbookable branch reaches the gap [S].**
   O1-1k-mid + O2-50% (no haircut): relief 36.7, residual 30.2 (reserve
   residual 63.2). O1-350-mid + O2-40%: relief 69.7, residual −2.8 — but
   rests on the double-counted baseline + adoption HOLD + highest matching
   risk; with 20% overlap haircut residual is +11.1, and reserve target is
   missed by ≥23.8 in **every** combo. Residual ≤0 here is pool arithmetic,
   explicitly not fit ([U] rows excluded).
6. **T-07 is an authorization gap, not a crypto gap [M/P].** DLMS
   suite-0/HLS-GMAC is host+RTL verified [M offline2]; what is unscoped is
   role authorization at command dispatch, key-change SET wiring ([M] not
   wired), and counter/audit enforcement. Deny-by-default policy [P]
   (10 command classes × 5 roles × auth × counter-fresh × 4 lifecycles ×
   audit-ready = 1,600 combos) proven **0 violations** vs wired-through
   dispatch 1,383/1,600 [S]. Mutations require auth + min-role + fresh
   counter + audit-ready; factory/trim closed in LOCKED_FIELD at any role;
   DECOMMISSIONED allows nothing. Sizing [S]: 16-bit counter at 100
   mutations/day wraps in 1.79 yr (too short — counter width is a real
   pick); 32-bit is effectively unbounded. Audit log 1,024×32 B = 32 KB,
   retention 102 d @10 events/day, 10.2 d @100/day — NOR capacity/rate [U].
   Authz code size vs 1,666 B imem reserve [M] is [U]; licensed DLMS
   profile [U, D-06] may override role definitions.
7. **DFT/POR decision sheets (§4) convert 14 carried inputs + O8 items into
   signable rows** with default-if-blank, downstream blocker, and cost of
   deferral. POR window checker abstains on any [U] input (tested); the two
   [S] illustrations show slack +0.15 V (roomy) vs −0.05 V (tight) — the
   inequality, not the volts, is the deliverable.

## 1. Comparator registry priority contract [P — UNREGISTERED]

Candidate equations (forms exist per C3; registration needs owner order pick
+ separate live budget, prior C3 cap ≤30 decks cited not re-proposed):
CMP-E1 delay `t_pre + τ·ln(Vlogic/(A_pre·Vid))`, inputs Vid/τ/A_pre/t_pre,
fences Vid>0 (Vid=0 ⇒ abstain, metastable), τ>0; CMP-E2 metastability
`P(|Vid|<Vmeta)·exp(−t_res/τ)` abstains without Vid distribution; CMP-E3
probit `Φ((Vid−Vos)/σ_tot)`, σ_tot²=σ_off²+σ_noise² (σ_off 0.72 mV [M],
σ_noise [U] — never relabel); CMP-E4 kickback `Qkick/Cf2` (ceiling 0.1 fC
at [P] budget); CMP-E5 energy `E_dec·fs·3` (22 pJ tt [M], fs [U]).
Derivatives required at registration: ∂t/∂Vid = −τ/Vid, ∂t/∂τ, ∂P/∂t_res.
Holdout discipline: fit τ/A_pre on tt+ff sweep, predict ss before measuring
(blind), acceptance = prediction residual stated vs [P] bound owner freezes;
identical-condition vs Day-2 delay points [M]. Fence-guard envelope
(offline8) applies: no router use until owner freezes plausibility bounds.
Priority evidence: finding 2. Registration order proposal: comparator →
switch-D27 → bandgap-bias, each gated separately; RD-012 HOLD unchanged —
this contract is paperwork for a future RD slice, not registration.

## 2. Layout levers O1/O2 — quantified, none bookable

| Lever case | Net subtotal [E] | Total relief ×1.25 [S] | % gap | Bookable if |
|---|---:|---:|---:|---|
| O1 vs 1k pair 4 | 1.47–2.42 | 1.83–3.02 | 2.7–4.5 | D1 signed + REG adoption |
| O1 vs 1k pair 8 | 5.47–6.42 | 6.83–8.02 | 10.2–12.0 | same |
| O1 vs 350 pair 25 | 22.47–23.42 | 28.09–29.27 | 42.0–43.8 | same + baseline restated (finding 3) |
| O1 vs 350 pair 50 | 47.47–48.42 | 59.34–60.52 | 88.7–90.5 | same |
| O2 adjacency (a) geometry | 11.04 | 13.8 | 20.6 | shared-array A/B + ratio PEX + MC |
| O2 25/40/50% pool | 12.7/20.3/25.4 | 15.9/25.4/31.8 | 23.7/37.9/47.5 | 40%+ needs option (b)/ring redesign |
| O2 100% deletion | 50.8 | 63.5 | 94.9 | **rejected** (matching basis) |

Stacks [S]: see finding 5 / `results.json:stacks`. Interaction rules:
O1∩O2 disjoint pools (bias vs cap array) but both gated on owner decisions
that also gate freeze; O2∩L8 (cap scale) and O2∩L11 (overlap) share pools —
count once (offline8). Matching/noise costs unchanged from offline8 ranking
(O2 M5/N3/R2 highest matching cost; O1 M3/N1/R2). Height check: Int1 array
156 µm vs ~180 µm usable strip [E] — adjacency sharing saves width, not
height, so strip-height binding is unaffected [S].

## 3. SEC comms-auth contract [P] (closes T-07 scope, not T-07)

Role matrix (min role): read_energy 1 · read_log/set_time/tariff/relay 2 ·
cal/key-change/fw-update 3 · factory-provision/trim 4 (VIRGIN/
PROVISIONED only). Rules: deny-by-default; mutation ⇒ auth_ok ∧ role ∧
counter_fresh ∧ audit_ready; reads need auth+role only; DECOMMISSIONED
denies all; factory path closed in LOCKED_FIELD regardless of role.
Proof: finding 6 (policy logic only — no RTL/FW exists to verify against,
implementation [U]). Dependencies: key hierarchy + wrapped DLMS keys
(offline2 §4.3, NOR plaintext today [M]), key-change SET wiring, counter
persistence across power-fail (existing sec_store pattern [M], regress not
redesign), audit medium [U], RoT pick SEC-T2 (comms-auth needed under
**every** RoT — offline8), licensed profile D-06 [U]. Failure mode if
deferred past freeze: dispatch/role logic is FW+possibly RTL (counter/audit
storage) — retrofitting after freeze reopens imem budget (1,666 B reserve)
and D-29 provisioning design-once rule.

## 4. DFT / POR decision sheets [P forms; values owner]

### DFT sheet (DFT-1..7 + O8-SEC-1)
| ID | Decision | Default if blank | Blocks | Deferral cost |
|---|---|---|---|---|
| DFT-5 | SRAM macro test-interface doc exists? | MBIST BLOCKED, CPU-March fallback priced (0.82–3.28 s/die [S] vs MBIST 164 ms) | DFT-1 bundle | none today — document request, 0 live; **do first** |
| DFT-1 | Scope bundle / functional-only waiver | D0 waiver by silence; SRAM 28.6% die [M] functional-only, coverage null | freeze, scan area 51.9 [E] | post-freeze DFT = re-spin class |
| O8-SEC-1 | FA policy P1 hard-lock vs P2 auth+zeroize | P1 spec only (offline8) | interlock spec, T-03/04/15 | FA diagnosability vs fleet unlock custody |
| DFT-2 | Sort budget s/die + tester MHz | chain count unpickable (1.85/0.46/0.23 s [S]) | DFT-3 | test-cost model stays [S] |
| DFT-3 | DFT pin budget | 4/10/18 pins [P model] unpriced vs pad ring [U] | floorplan | pad-ring freeze |
| DFT-4 | Coverage target + setter, or waiver | coverage stays null (no ATPG) | DFT-1 acceptance | unquantified escape risk signed blind |
| DFT-6 | Analog observable list + leakage limit | no mux; trim observables [U] | AFE strip routing | trim/debug blind spots |
| DFT-7 | SRAM retention/pause requirement | CPU-March destructive-only (virgin/P2-zeroized) | field diagnostics | no live-meter SRAM test |

### POR sheet (POR-1..7 + O8-POR-1..3)
| ID | Decision | Default if blank | Blocks | Deferral cost |
|---|---|---|---|---|
| O8-POR-1 | Save record size + medium + bandwidth | warn–fall separation unsizable (0.032–25.6 ms span, offline8) | POR-3, holdup cap | cap/board design |
| O8-POR-3 | Relay type/coil/safe-state/restore | contract stays draft; safe-state fails opposite ways | freeze-visible behaviour | wrongful disconnect vs theft window |
| POR-3/4 | Save I×t + accept-loss; board cap ceiling + derating | 833 µF effective [M anchor] → 1,190/1,666 µF nominal at 0.7/0.5 derating [S] | PSU/board | board respin |
| POR-1/2 | vmin_op; ripple_pp + D-31 bypass register | window checker ABSTAIN (tested) | thresholds | threshold design |
| POR-5 | Divider Iq budget (+ leakage bound) | 1 µA class fragile: 60 mV err @100 nA tap leakage [S offline7] | POR accuracy | silent threshold shift |
| POR-6/O8-POR-2 | bias_valid V; RTC backup source/current/duration/invalid-time policy | supercap vs battery undecided (≤17.4 d vs 83 d+ [S offline8]) | RTC design | backup class is categorical, late pick = board change |
| POR-7 | Fixed vs programmable threshold (+eFuse bits) | fixed; bits charged to SEC-T4 ledger if programmable | freeze, eFuse budget | OTP bits cannot be reserved later |

Sequencing [P]: DFT-5 document + O8-POR-1 medium named first (both 0-live,
unblock the most rows); then DFT-1/O8-SEC-1 and O8-POR-3 (freeze-visible);
POR-1/2/5 numbers next (window checker reruns in minutes once stated).

## 5. Owner inputs / proposals (none approved, 0 spent)
See `proposal.json`: O9-CMP-REG (order pick, live budget separate),
O9-O1-BASELINE (D1 restatement incl. finding-3 double-count),
O9-O2-GEOM (option a vs b pick before any A/B layout), O9-COMMS-AUTH
(O8-SEC-3 scope: roles/counter width/audit medium), O9-DFT-POR-SHEETS
(sign §4 rows or accept defaults in writing). Unchanged gates: adoption/
architecture/freeze HOLD, B-v2 Phase B not authorised, policy A interim,
foundry query unsent, KLayout, RD-012, 3-hourly paused.
