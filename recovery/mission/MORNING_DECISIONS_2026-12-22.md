# Morning decisions — Tue 22 Dec 2026 (AEIC + smart meter)

Consolidated overnight sheet. Local only: nothing pushed, sent, or run live
while you slept after offline10. Adoption / architecture / RTL freeze HOLD.
F5 = preferred research candidate, candB = fallback, REG C05 conditional.
Policy A interim for flicker. 3-hourly job remains paused.

## What happened overnight (verified, no repetition)
- **B v2 Phase A FAIL** (27/177 spent, Phase B 0/147 not authorised, unspent
  expires): extraction fences failed on candB_tt parity 6.21%>5%, F5_hot
  7.30%>5%, F5_hot midpoint 62.6 µV>50 µV. Controls behaved correctly:
  cold MUST-PASS 33–36 µV, hot gain-collapse MUST-FAIL (F5 Q676 µV,
  candB Q2100 µV), D≤67 µV. FAIL is retained permanently — no retroactive pass.
- **Flicker policy C CONDITIONAL_PASS** (44/50 + 8/8 behavioural, 6 expire):
  f1/f0 noise ratio 3.371 uniform across PVT, SNDR f0 87.8 dB PASS /
  f1 78.7 dB FAIL, breakeven multiplier 1.52×. Foundry query pack corrected
  (F1–F6) but **NOT sent, not send-ready** — OWNER_FILL fields remain.
  One prior chop projection (89.8 dB) was retired as a deck error; ~87.0 dB
  estimate stands, estimate only.
- **Offline9/10 (0 live):** B fence redesign proposal, foundry send sheet,
  SEC/DFT/POR implementation-ready specs (T-07 unauthenticated DLMS mutation
  is High under every root-of-trust — comms-auth is mandatory), layout ledger
  corrected (O1 double-count removed; REG total ~399–400k µm² vs 330k keepout,
  best stack still 45–54k over — **no fit claim**), comparator kickback
  contract (Q≤0.1 fC ceiling, measured Q unknown).
- PPA unchanged: die 3.3×3.3 mm, logic 1.037 mm², SRAM 3.109 mm²,
  AFE 4.77 mW tt, FW 14,718 B / 1,666 B reserve, CPA unknown.
- Local staged work (offline8 successors + offline9/10) awaits your push
  approval when awake; last pushed smart `0cdb311`, AEIC `e6a4afb`.

## Fails retained (not hidden, not weakened)
fnoicor=1 SNDR ~78.7 dB · 20 mV ~67.9 dB · tt offset σ 0.720>0.70 mV ·
REG C05 MC FAIL · AFE layout fit unproven · DRT 259 violations, freeze
unsigned · security production FAIL until comms-auth · RD-012 HOLD.

## Decisions, in unlock order (recommended first)

### 1. B extraction qualification — approve R cap159, or stop
Recommended wording: *"Approve B fence redesign R: Phase A′ cap12
error-budget fences F1–F6 pre-registered, Phase B cap147 conditional on
A′ PASS; cold purpose=energy/HPF, σ_cold≤0.93 legacy, cal=(i) HPF-only,
Vos scale=legacy, tt MC report-only, seeds tt20261225001-060 /
cold20261225101-160, B amendment adopted; limits 500/500/0.70 unchanged,
adoption HOLD."*
Honest odds: extraction is not the risk, σ is — if true σ equals observed,
P(both σ gates pass) ≈17%. Cap159 may buy extraction qualification plus
another σ FAIL; it does not buy adoption. Alternatives: A stop cap0
(MC FAIL retained, adoption blocked on this row) · L relax fences cap147
(labelled weakening, NOT recommended).

### 2. Flicker foundry query — fill + send decision
Pick channel S1 private foundry/aggregator (recommended) and supply:
recipient, sender identity, NDA status/marking, deadline, volume disclosure,
PDK-rev wording, disposition owner, attachments (corrected pack + annex only).
Also decide: approve a separate small live OP-extraction budget to fill
branch currents/Vgs−Vth, or send with Q2 partly unanswerable.
If you do nothing: policy A interim continues, f1 FAIL retained, no
freeze/adoption claim may cite f0 alone. Silence never closes f1.

### 3. Push staged local work
Approve pushing staged offline8-successor + offline9/10 text files to
smart-meter-soc and ai-analog-engineer-research (local ZIPs already exist:
offline8/9/10). No push happened overnight per your instruction.

### 4. Batch picks (can answer in one message, defaults exist)
- SEC/DFT/POR: O10-SEC-1 is DLMS the only mutation path? · O10-SEC-2
  audit-full deny vs overwrite + MAC custody · O10-SEC-3 lockout params ·
  O10-MMIO-1 decode widen vs squat · O10-POR-1 fail-closed save defaults;
  carried DFT-1..7 / POR-1..7 sheets (blank = stated default).
- Layout: sign D1/D2 inclusion flags (now only scopes ≤6.42k µm² relief
  booking; gap remains) · freeze kickback ΔV allocation/Cf2/Q definition
  before any comparator live deck (C3 ≤30 decks separate approval).
- AEIC: adopt L1–L5 lesson/regression spec for future evaluators;
  comparator-first registry order (no registry mutation without RD slice).

### 5. Standing gates (unchanged, no urgency invented)
RTL freeze signing → bounded A0 routing 240 min only · KLayout 0.30.9
privileged install · licensed standards procurement (numeric limits TBD) ·
your PC Python 3.13 rerun → RD-011B sign-off, RD-012 HOLD until then +
separate authorization · resume 3-hourly job only on your word ·
20 mV amplitude: is 85 dB mandatory there, or is 201 mVpk the qual point?

## Recommended morning sequence
1) Approve B-R cap159 (or A stop) → 2) foundry S1 + OWNER_FILL →
3) approve push. Everything else can batch later; offline work continues
locally on SEC/DFT/POR/layout/AEIC prep without new live budgets.
