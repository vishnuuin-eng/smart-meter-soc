# Offline5-IP — LDO regulator contract v0.1 + RTC oscillator contract v0.1

**Offline only. 0 live/ngspice/MC, no layout drawn, no DRC/LVS/PEX,
no install, no freeze signing, no push, no registration claim, no
adoption claim. B177 / chop170+32 NOT approved — untouched here.**
Inputs: `../continuous-offline4/REPORT.md` + `por_contract.py`
(POR v0.2), `../continuous-offline2-aeic/IP_CONTRACTS_LDO_POR_RTC.md`
(priority POR>LDO>RTC), `../continuous-c7c8/P5_REUSABLE_IP_CONTRACTS.md`,
`../continuous-offline3-smart/01_D31_SUPPLY_NOISE_REGISTER.md`.
Labels: [M] measured/file-verified · [E] estimate/candidate form ·
[P] proposal/owner-to-freeze · [U] unknown · [S] synthetic arithmetic.
Deliverables: this report · `ldo_contract.py` · `rtc_contract.py` ·
`test_offline5_ip.py` (12 tests, all pass, plain python3) ·
`run_offline5_ip.py` → `results.json` (generated, deterministic) ·
`MANIFEST.sha256`.

**FAILs retained, unchanged:** REG C05 MC FAIL; fnoicor=1 SNDR
≈78.8 dB FAIL; 20 mV FAIL; chV overshoot; DRT not converged; AFE
fit unproven (offline4: no stack reaches 297 reserve, keepout only
at 350-baseline optimistic corners); F5 preferred research, candB
fallback, adoption HOLD; flicker/RTL-freeze/KLayout/RD-012/3-hourly
gates untouched. CPA unknown — no CPA number stated.

**Prioritization:** LDO first (priority 2: owns the supply spectrum
D-31 rolls up; blocks AVDD/DVDD domain plan), RTC second and compact
(priority 3: product completion, no AFE error term depends on it,
but longest external lead time so contract now, design last).
POR/LDO/RTC inside-vs-outside the 0.33 mm² AFE keepout remains the
offline4 [U] row — neither contract books area.

## 1. LDO contract v0.1

### 1.1 Known [M] vs unknown [U] — no spec invented
[M]: AVDD 3.3 V nom, 3.0–3.6 V stress corners **at the die rail**;
DVDD 1.8 V domain exists; AFE 4.77 mW tt 3ch; DAC divider 105 µA;
bandgap Vref 1.216 V, startup <30 µs; reference decap 90/45 pF is
**not** LDO compensation; F5 SC error 11/11/11 µV (ideal-supply
baseline for A/B). [U]/owner: Vin range + spectrum (PSU decision),
on-chip vs external LDO (BOM/PPA decision), Vout tolerance per rail,
load inventory (min/max/step/rate — digital/SRAM roll-up [U]),
Iq budget, dropout/PSRR/transient targets (system limit lives in
D-31/C6, not here), Cout/ESR contract (pin/BOM), compensation
topology, current-limit/foldback/thermal policy, relay-driver
supply sharing/creepage. **Trap fenced in code:** the 3.0–3.6 V
stress corners must not be read as Vin range or Vout tolerance;
every voltage argument's rail is declared (`rail=`), undeclared
abstains. Code returns `None` for PSRR/Iq/transient/stability rows.

### 1.2 Interface + sequencing [P]
Pins (contract, not schematic): `vin, vout_avdd, vout_dvdd` (one
cell, two parameterizations — variant = parameter change + re-verify,
never silent fork, per P5), `en, power_good, dropout_warn`, sense
(Kelvin) if external Cout, test/trim access. State contract in
code: `OFF→STARTUP→REGULATED ⇄ DROPOUT/LIMIT →FAULT`; dropout and
current-limit **warn and block POR release**, never silently droop;
POR v0.2 coupling: `por_n` release requires LDO `power_good` AND
`bias_valid` (WAIT_BIAS); fault/retry policy [U/owner].

### 1.3 Equations — UNREGISTERED candidates [E], dimensional, fenced
| Eq | Form | Fence / abstention |
|---|---|---|
| Setpoint | `Vout=(Vref+Vos)(1+Rtop/Rbot)` | same algebra as POR ≠ shared qualification |
| Divider Iq | `Vout/(Rtop+Rbot)` | trades Iq vs noise/area/leakage |
| Accuracy | RSS (only if independence declared) + worst-case | undeclared independence → RSS `None` |
| Dropout | `Vdo=Iload·Rds,eff`; headroom `Vin,min−Vout−Vdo` | negative = dropout, stated not hidden |
| Pass W/L | saturation `Id=½µCox(W/L)Vov²(1+λVds)`; triode `Id=µCox(W/L)[Vov·Vds−Vds²/2]` | **regime declaration mandatory**, Vds fence each way; µCox/Vth PDK [U], never defaulted |
| Efficiency/dissipation | `η=Vout·Iload/(Vin(Iload+Iq))`; `Pdiss=(Vin−Vout)Iload+Vin·Iq` | `Vout≥Vin` abstains (spec error); ΔT needs θ [U] |
| Regulation | `Rout≈ro,pass/(1+T0)`, `ΔV=Rout·ΔI` | T0 at declared load/corner; collapses in dropout |
| **PSRR cascade** | sequential dB add; parallel bypass = phasor bound `|a|−|b|…|a|+|b|` | phase unknown → bound only |
| Transient | `ΔV≈ΔI·ESR+ΔI·t_resp/Cout`; inverse Cout | t_resp [U]; ESR excluded in inverse, stated |
| Poles/zero | `f=1/(2πRC)` output/gate/ESR-zero | **arithmetic only, no PM claim** without topology+loop model [U] |
| Slew | `Ipass,max/Cout` | — |

**Key quantified result [S]: the D-31 bypass trap.** Sequential
40+30 dB → 70 dB cascade; but with a 0 dB bypass path (DAC divider
~1.0× input-referred [M] if it stays on the raw rail), a 60+30 dB
chain caps at ≈0.0003 dB worst-bound, and improving LDO PSRR
60→90 dB moves it by <0.001 dB. Conclusion: **LDO PSRR spend is
worthless until every parallel rail path is inventoried** — the
registrable quantity is the cascade-with-bypass bound, and the
first D-31 deliverable is a bypass-path register, not an LDO spec.
Other synthetic vectors [S] (`results.json`): 1.2 V ref ratio 1.75
→ 3.3 V, divider 330 kΩ → 10 µA; accuracy terms 1/0.5/0.4% → RSS
39.2 mV, worst-case 62.7 mV; Vdo 100 mA×2 Ω = 0.2 V; η(3.6→3.3,
100 mA, 1 mA Iq) = 90.8%; load step 50 mA → ΔV 15 mV
(ESR 5 + charge 10), Cout for 10 mV = 10 µF class (external-cap
territory — on-chip Cout cannot be assumed). None is a spec/sizing.

### 1.4 Sizing method [P, executes only under future approved budget]
1. Freeze inputs first: Vin range/spectrum, load inventory, Cout/ESR
   contract, targets from D-31 — sizing before these is rework.
2. Pass device from dropout corner (ss/hot, max load) in **triode**
   form + saturation check at min load; gm/ID for error amp (AEIC
   LUT reuse, regime uncertainty declared); divider Iq vs noise.
3. Compensation chosen against Cout/ESR/load **matrix**, PM target
   owner-[P] with guardband (OTA precedent: 2°); light-load and
   dropout stability are separate rows, not extrapolated.
4. Current limit/foldback + thermal shutdown thresholds vs relay/
   short-circuit fault cases [U]; startup into max Cout + load.
5. AEIC router use: equations above enter as UNREGISTERED candidates
   with fences; registration needs blind holdout (§1.5), RD-012 HOLD
   unaffected.

### 1.5 Verification contract [P, no budget approved/proposed as approved]
Matrix: DC accuracy/dropout/load+line regulation over PVT×load×Vin;
PSRR(f) 10 Hz–10 MHz [P range, bandgap-contract precedent] into D-31
roll-up **including bypass paths**; load/line transient vs SC phase
(step must not land in phi2+530 ns residual window [M harness]);
stability PM/gain-margin over Cout/ESR/load matrix incl. light load
+ dropout; startup/shutdown/current-limit/thermal; noise density
into AFE budget; MC accuracy/offset (n/seeds, sample-vs-CI policy
pre-stated, MC-contract precedent). **Failing-first holdout:**
predict dropout + PSRR pole structure + transient ΔV from tt model,
hash before decks; holdout = ss/ff + load-step + bypass-path case
disjoint from fit. **Identical-condition A/B:** AFE on LDO supply vs
ideal-supply F5 baseline (11 µV SC [M]) so supply degradation is
itemised, never hidden. Acceptance numbers owner-frozen [P]; until
then verdicts are `PASS_PARAMETRIC_*_ONLY` / `None` rows.

### 1.6 Layout constraints [P]
Pass device: multi-finger, EM-checked metal width at max+limit
current, guard ring, thermal gradient away from bandgap/AFE input
pair (Pdiss hotspot vs TC/offset), Kelvin sense at load/Cout pad.
Divider: matched unit resistors, common-centroid, away from pass
device heat. Error amp input pair matching (Vos → accuracy row).
Decap: placement vs Cout contract; 90/45 pF reference decap not
reused as compensation. Star ground / separate AVDD-DVDD returns;
substrate noise injection into AFE keepout assessed before any
inside-keepout placement (area [U], §header). Latch-up/ESD at
vin/vout pads per P1 item 11. No area number stated [U].

## 2. RTC oscillator contract v0.1 (compact)

[M]: 32.768 kHz counter; temp-sensor pairing P1-8. [U]/owner:
crystal part (ESR/CL/Cm/C0/max drive), backup source
(battery/supercap/none), ppm target (licensed metering spec — not
invented), temp-compensation scope, always-on current budget
(dominates backup life, PPA-critical), trim range/step.
Interface [P]: crystal pins + load-cap trim, 32.768 kHz to counter,
backup switchover, `time_valid` flag. State contract in code:
`MAIN⇄SWITCHOVER⇄BACKUP→STOPPED`; switchover keeps counting and
**must not assert POR spuriously** (POR coupling); exhausted backup
sets `time_valid=0` — silent wrong time is the failure mode fenced.

Equations UNREGISTERED [E], Pierce-fenced (other topology abstains):
`fL=fs(1+Cm/(2(C0+CL)))` (fence Cm≪C0+CL); pulling
`−Cm/(2(C0+CL)²)` ppm/pF (sets trim step); TC parabola `−k(T−T0)²`
(k,T0 datasheet [U]; compensation residual never netted against
temp-sensor accuracy [U] silently); `|Rneg|=gm/((2πf)²C1C2)`,
`gm,crit` for margin×ESR (5× class [P] offline2, caller-passed);
startup `τ≈2Lm/(|Rneg|−ESR)`, Lm from Cm — **abstains at
|Rneg|≤ESR: no-start ≠ slow-start**; drive `P=Irms²·ESR` vs part
limit [U]; backup life `Q/Iavg` (self-discharge excluded, stated).
Synthetic [S]: Cm 2 fF/C0 1 pF/CL 12.5 pF → fL 32770.43 Hz,
pulling −5.49 ppm/pF; k=0.035, 85 °C → −126 ppm; 20 ppm =
1.728 s/day; ESR 50 kΩ/C 25 pF/margin 5 → gm,crit 6.62 µS,
τ≈0.118 s. Crystal-class placeholders, **not a chosen part**.

Sizing/verification/layout [P]: gm sized at ss/cold + max-ESR corner
with AGC/amplitude limiting vs drive limit; current vs amplitude
trade is the PPA row. Holdout: predict startup τ + pulling from
gm/CL model, holdout = second ESR/CL corner; long-run frequency in
behavioural sim, transistor tran only startup/amplitude (budget not
approved). Acceptance: startup corner, steady current vs budget
[U], ppm −40..85 °C with/without compensation, switchover glitch.
Layout: crystal pins guarded, no digital routing over/near, load
caps matched/trimmed, leakage at pins (always-on), backup-domain
isolation/well rules, keepout placement [U] as §1.6.

## 3. Regression benchmark
`test_offline5_ip.py` (12 tests) + `results.json` golden vectors
are the benchmark: setpoint/divider/accuracy, dropout/headroom/η,
pass-W/L regime fences both ways, PSRR bypass-cap (incl. 60→90 dB
futility), transient/Cout inverse, pole arithmetic, window `None`
rows + rail-declaration abstention, both state machines, RTC
pulling vs numeric derivative (small-step; 1 pF step has ~7%
curvature error — caught in test), TC/ppm, startup margin/τ +
no-start abstention, drive/backup. Any vector drift requires a
contract version bump, not a silent test edit. Two defects found
and fixed during this slice: pulling finite-difference step, and
float margin 4.999…<5 (1e-9 equality tolerance, documented).

## 4. What this does / does not settle
Settled (paperwork/arithmetic): LDO + RTC contracts at POR-v0.2
rigour — interface, state machines, fenced UNREGISTERED equations,
sizing method, verification/holdout contract, layout constraints,
synthetic regression benchmark; bypass-cap quantified (bypass
register before LDO PSRR spec); rail-conflation and dropout-regime
traps fenced in code. Not settled: every numeric spec ([U] list in
`results.json`), on-chip-vs-external LDO, crystal/backup choices,
keepout placement/area, registration (blind holdouts, owner
budgets), adoption. Owner queue additions: PSU/LDO decision +
bypass-path register (unblocks D-31), load inventory, crystal/
backup decisions. No live budget spent or proposed as approved.
