# Mission094-B — bias_valid FSM: por AND brownout_ok AND dwell

2026-12-26, GF180MCU 3.3 V smart meter AFE, **RTL candidate only,
schematic/layout gated, no push, production HOLD/frozen, ≤105 °C,
POR42 NOT executed (owner-reserved)**. Labels: [M-sim] RTL simulation
here (Icarus Verilog 12.0), [M] measured ngspice in cited mission,
[E] arithmetic/model on [M], [P] proposal, [U] unqualified.
**Verdict: FSM candidate PASS in RTL sim — 32/32 directed checks,
200k-cycle randomised invariant run, 0 monitor errors; 2 characterised
LIMITs retained (below). This retires the "dwell FSM/RTL owed" item at
candidate level only; it does not close BG/POR, and bias_valid is only
as good as por091 + brownout093 + a qualified clock.**

## 1. Problem, from 090/091/092/093 [M]

- `bo_valid` (brownout093, trip_up 3.024–3.036 V, trip_dn 2.882–2.922 V,
  hyst 102–155 mV, MC σ_trip 5–7 mV) **asserts spuriously at vdd
  0.69–0.89 V** before vref rises; slow ramp r1000 it deasserts at
  vdd 1.82 V and reasserts at 3.012 V, **fast ramp r50 it never
  deasserts** (vdiv > vref throughout). Masked variant rejected in 093.
- `por_started` (por091, trip Δ 239–458 mV, hyst 25–30 mV) asserts
  mid-ramp: t_por 0.6 µs (ss−40 r1), 31.9 µs (ff−40 r50, vdd≈2.1 V),
  500.9 µs (ff−40 r1000), 2943 µs (ff−40 r5000, vdd≈1.94 V). Started
  flag only. Brownout dip: BG stays alive at 1.8 V, por does not drop
  (091) — bo is the brownout detector, por is not.
- A plain `por & bo` AND therefore asserts at t_por on fast ramps
  (vdd≈2.1 V, vref unsettled) and briefly mid-ramp on slow ramps.
- Dwell sizing (090/091): accuracy settle t_acc 44–71 µs (r1) /
  178–189 µs (r200); 20 µs dwell releases at vref err −49.1 mV
  (ss−40 r1); **300 µs dwell err ≤0.077 mV (090) / ≤0.111 mV (091)**.
  300 µs retained as candidate; cost is boot/recovery latency [E].
  092/093 startup MC settle max 133 µs (ss−40 r50, excl. seed312
  anomaly) is inside 300 µs with >2× margin [E].

## 2. Design (`src/bias_valid_fsm.v`) [P]

`bias_valid = (state==VALID) & por_started & bo_valid`, states
IDLE→DWELL→VALID, parameter `DWELL_CYCLES=300` (300 µs at nominal
1 MHz clk [P]; clock source/accuracy before bias_valid is [U], §4).

Fail-safe mechanisms, each targeted at a measured hazard:
1. **Async kill, no deglitch on deassert.** `ok_raw = por & bo`
   asynchronously resets state/counter/synchroniser and combinationally
   gates the output. Brownout, por loss, or a sub-clock glitch drops
   bias_valid with gate delay only — including with clk stopped
   (clock may die in a brownout). Assert is the deglitched direction.
2. **Continuous dwell, no partial credit.** Assert requires ok_raw
   continuously high for DWELL_CYCLES cycles (+2 synchroniser cycles;
   measured assert 302.1 µs after final ok rise at 1 MHz [M-sim]).
   Any interruption — chatter, glitch at 299 µs into dwell, brownout
   recovery — restarts the full dwell. No fast revalidate.
3. **Reset-release synchroniser** (2FF, D=1, async clear by !ok_raw):
   async comparator outputs are never sampled directly for counting.
4. **Illegal state** (2'b11) decodes bias_valid=0, recovers via
   IDLE + full dwell. Counter 9 bit + state 2 + sync 2 = 13 flops [E,
   no synthesis run]; area/power not measured [U].

## 3. Verification (`tb/tb_bias_valid_fsm.v`, `scripts/run094_fsm.py`)

Self-checking TB, stimulus timings from 091 t_por / 093 bo behaviour;
continuous invariant monitor: bias_valid=1 ⇒ ok_raw=1 and ok_raw
continuously high ≥299 µs. **32 PASS / 0 FAIL / 2 LIMIT / 0 monitor
errors** [M-sim], incl. 200,000 randomised cycles with sub-clock
glitches (seed 0x094B0001).

| scenario | naive AND asserts | FSM asserts | result |
|---|---|---|---|
| r1 ss−40, por 0.6 µs | 0.6 µs | ≥300 µs after ok | PASS T04 |
| r50 ff−40, bo never drops, por 31.9 µs | 31.9 µs (vdd≈2.1 V) | 302.1 µs after ok (334.0 abs) | PASS T01 |
| r1000, bo early/drop 552/reassert 912 µs | 500.9 µs briefly | 1214.1 µs abs | PASS T02 |
| r5000, por 2943, bo reassert 4564 µs | — (bo low at por) | 4866.1 µs abs | PASS T03 |
| brownout dip (bo 0 for 100 µs, por stays) | — | kill <0.1 µs; revalid 302 µs after recovery, invalid at +200 µs | PASS T05 |
| dip to 2.95 V (above trip_dn 2.90) | bo holds | valid holds (hysteresis by design) | PASS T06 |
| deep dip 1.8 V, por also drops | — | invalid throughout; full dwell on recovery either input order | PASS T07 |
| 20 ns glitch in VALID / at 299 µs of DWELL | — | killed, no self-restore, counter from zero | PASS T08/T09 |
| chatter 100 µs on / 10 µs off ×5 | — | never valid; clean ok then validates | PASS T10 |
| clk stopped in VALID + brownout | — | async kill <0.1 µs | PASS T11 |
| clk stopped mid-DWELL 500 µs | — | no assert; completes 202.5 µs after resume | PASS T12 |
| stall, spurious ok 200 µs then bo corrects | 0 µs | never valid | PASS T13 |
| por never (degenerate BG) / bo never | — | never valid | PASS T14/T15 |
| illegal state, DWELL_CYCLES=10 instance | — | safe + recovers; param scales | PASS T16/T17 |

Analytic early-assert prevented vs naive AND [E on M]: 303 µs (r1/r50),
386 µs (r200), 714 µs (r1000), 1924 µs (r5000) — see
`results/results094_fsm.json`. Clock sensitivity [E]: dwell =
600/375/300/240/150 µs at f_clk 0.5/0.8/1.0/1.25/2.0 MHz; even 2×
fast clock leaves 150 µs, >3× the r1 settle gap (t_acc−t_inband
≈45 µs, 090) and >133 µs worst 093 settle — dwell is clock-tolerant,
but a much faster/wrong clock would erode this (§4).

## 4. Honest limits / owed [U]

- **L01 hysteresis-band stall (characterised in TB):** if vdd stalls
  in the bo band 2.90–3.03 V entered from below with spurious bo=1
  held > dwell (and por=1), FSM validates — indistinguishable from a
  legitimate hysteresis hold (T06). Needs upstream fix/decision:
  bo trip placement, sequence qualification, or owner acceptance that
  ≥2.90 V is a valid operating point (LDO/loads at 2.90 V unproven).
- **L02 seed312 alternate vref (093, 1.178 V, 1/48 decks):** por and
  bo both assert; FSM has no vref-window input and validates. Needs
  seed312 root-cause and/or vref window comparator upstream. FSM
  cannot catch wrong-but-plausible vref.
- **Clock [U]:** source, start-up, and accuracy of clk before
  bias_valid are unqualified (oscillator may itself need bias).
  Integration requirement: clk running and ok_raw held low ≥1 clk
  edge before ok_raw first rises (normal sequence gives this: por is
  low until BG starts), so flops exit power-up state via async reset;
  power-up with ok_raw already high and no clock is not covered.
  Async-reset recovery/removal and comparator-output metastability
  need STA/CDC review at integration; no synthesis/STA/CDC run here.
- **Consumers:** bias_valid must gate conversion/relay/DLMS/cal;
  ungated nb consumers remain exposed to raw nb overshoot (093:
  ≤34.7 mV MC-bounded; containment ≠ cure). Soft-start load switch
  (090 candidate) not integrated/tested here.
- No transistor-level co-simulation with por091/brownout093/BG decks,
  no PVT/MC (RTL is corner-independent; comparator trips are not),
  no layout/PEX, no formal proof (random+directed+invariant only).
  POR42 execution and its owner fills remain owner-reserved;
  nothing here executes or pre-empts POR42.

## 5. Files / rerun

`src/bias_valid_fsm.v`, `tb/tb_bias_valid_fsm.v`,
`scripts/run094_fsm.py`, `results/results094_fsm.json`,
`logs/{compile,tb}.log`, `MANIFEST.sha256`.
Rerun: `cd mission094_fsm && python3 scripts/run094_fsm.py`
(exit 0, TB_OVERALL PASS). Next: owner POR42 decision; clock-source
qualification; L01/L02 upstream decisions; transistor co-sim of
por091+brownout093+FSM (mixed-signal) at integration. No push.
