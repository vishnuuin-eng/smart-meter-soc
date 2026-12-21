# P1 — Regulated/replica bias: APPROVAL REQUEST ONLY (not approved)

**Status: NOT APPROVED. This document requests approval; it does not
grant or assume it. No live experiment run, no sizing adopted, nothing
pushed. F5 preferred research / production HOLD, candB fallback,
85 dB retained, fnoicor=1 + 20 mV FAIL retained (bias fix addresses
neither). Source proposal: ../day2-prep/REGULATED_BIAS_PROPOSAL.md.**

## Requested decision (owner, one of)
A. Approve bounded execution below (Phase 0 + R1 replica, R3 servo
   only if R1 misses acceptance within budget), pb_cascp in scope.
B. Defer pending F5 adoption decision (A1).
C. Reject / redirect (e.g. R2 wide-swing, or accept resistor bias
   with stated tolerance risk — not recommended, see evidence).

## Why (measured evidence)
- nb_cascn = VDD − I·Rnb (I≈12 µA): F5 R140k → nb≈1.624 V tt,
  SC err 11/11/11 µV, stress max 210 µV ff+V3.6. [M]
- Resistor ±20% ⇒ nb ∓~335 mV [E]; Day2 Rnb−20% stress FAIL
  (762/1992 µV). Nominal pass ≠ tolerance pass. [M/E]
- Supply tracking 1:1 drove pre-F5 SC err ~1.9 mV at V3.6 all
  candidates. [M] Provisional nb window [1.50,1.74] V tt-equiv
  [E, Phase 0 must map it]; design target ±50 mV [P].
- Symmetric pb_cascp (Rpb 162 kΩ) same risk class; consumers
  unaudited [U]. One bias_gen feeds all six AFE OTAs (blast radius).

## Bounded scope if approved (hard caps, stop = report to owner)
| Phase | Work | Cap |
|---|---|---|
| 0 | Ideal-nb window sweep tt/ss/ff×T−40/125×V3.0/3.6; pb_cascp consumer audit; resistor PDK corner/TC extraction | 24 decks, 45 min |
| 1 | R1 replica sizing, one centring knob (router or manual); R3 sketch only if triggered | ≤60 solver evals, 90 min |
| 2 | Independent ngspice verify: full F5 matrix + nb rows (VDD, startup ramps ×3, nb PSRR/noise, Int2+comparator OP, 3-ch AFE OP) | 1 matrix, 90 min |
| **Total** | | **≤84 solver evals + 1 verify matrix, ≤4 h wall** |

Acceptance (all must pass): nb in Phase-0 window every PVT row with
≥50 mV margin, 3σ MC in-window; SC ≤500 µV all rows (target ≤250);
PM ≥28° tt/ss/ff; SNDR f0 ≥85 dB est. tt/ss/ff; power ≤F5+0.02 mW/
OTA-equiv shared; area fully accounted incl. resistors/decap;
startup in-window all ramps; Int2/comparator OP in-spec.
Stop conditions: cap reached; window <±50 mV (escalate pre-design);
R1 miss + R3 over budget; any contradiction of F5 headlines.
Optimizer never certifies own output; independent decks decide.
No adoption/freeze/tapeout claim at any outcome — A1 unchanged.
CPA: headline unknown; caps are cost bounds, not CPA figures.
Telemetry per cpa_telemetry.py schema from attempt start.

## Also requested with A
Confirm pb_cascp in scope (recommended) or scope out with audit
evidence; confirm ±50 mV / ≤250 µV margins or amend.
**Until owner replies A: no Phase 0/1/2 work starts.**
