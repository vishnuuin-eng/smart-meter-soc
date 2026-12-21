# Chop cold-swap hypotheses + flicker policy (offline prep only)

**No live/ngspice/MC spent (0/0/0), no push, nothing adopted. Adoption/
freeze/RTL HOLD. fnoicor=1 FAIL (~78.8 dB), 20 mV FAIL, AZ IOS FAIL,
CDS/ping-pong FAIL retained dual-reported.**
Labels: [M] recorded ngspice (continuous-branch-chop-exec) · [D] derived
in `analytic.py` · [D-raw] recomputed offline from existing `.raw`
(out/n1/nb_cascn only — nd nodes were not saved) · [E] estimate ·
[S] synthetic. Tests: `test_analytic.py` ALL_PASS (synthetic/offline).

Context [M]: Phase0 G0 PASS — C05 f1 PSD input 54.2 / fold 34.4 /
mirror-src 11.4% (method1; method2 area×4 51.9/33.5/4.0), flicker ND
f0 4.80 / f1 16.21 µVrms. Phase1a chop G1 FAIL — cold (ss, 3.0 V,
−40 °C) pair-avg 5,411/4,954/3,873 µV at ron 20/100/300 Ω (gate ≤500,
i.e. 7.7–10.8× [D]); tt/ss/ff/hot pass at all ron (≤106 µV); ripple
≤1.916 mVpk (gate 5); no-chop cold control 430 µV PASS; fs/4,fs/8 cold
2,358/2,245 µV (swap-cycle ≈−4.0 mV, non-swap ≈−0.44 mV). CDS
ping-pong FAIL dx 0.52–1.13 V, CDS-embedded ~0.20 V — state
destruction/non-integration, not re-proposed here.

## 1. Chop cold-swap failure hypotheses, ranked

New offline evidence [D-raw], post-swap excursion in 500 ns after each
swap (rel. pre-swap mean, ron100): **cold out −46.6/+5.4 mV, n1
−37.4/+5.3 mV, nb_cascn −23.4/+36.7 mV; tt/ss/ff/hot all ≤0.2 mV
(out/n1) and ≤0.4 mV (nb); no-chop cold exactly 0.** The swap kick
itself is ~100× larger cold — this is not merely slow recovery of a
corner-independent kick. nb_cascn OP [M log]: cold 1.791 V, ss 1.683,
tt 1.458, ff 1.233, hot 1.074 V. Deck facts [M]: ideal `sw` switches
(vt=0.5, vh=0.05, ron as swept, roff=1e10), complementary 2 ns ramps,
swap in phi dead-time (38 ns before phi1), separate switches for input
drains (nd1a/nd2a), fold drains (nd1b/nd2b) and input gates (g1/g2);
chop clocks 3.3 V even at Vdd=3.0 V cold.

| # | hypothesis | for / against from existing evidence |
|---|---|---|
| H1 | **Headroom / NMOS-cascode triode at cold ⇒ nd1c≠nd2c voltage asymmetry; swap short redistributes that charge.** nb=1.791 V cold (+333 mV vs tt) is the known diode-stack tempco/gain-collapse class (REG/F5 record); no-chop cold already 430 µV vs tt 9.8 µV [M] = quasi-static margin nearly consumed. Saturated cascodes (tt/ss/ff/hot) isolate nd nodes from na/out asymmetry so swap is a near-no-op (≤0.2 mV kick [D-raw]); triode cascodes expose the asymmetry, swap becomes a large charge-redistribution event with incomplete recovery in the phase. | Strongly for: cold-only, threshold-like (ss at nb 1.683 V kicks ≤0.4 mV, cold at 1.791 V kicks ~60 mVpp nb), kick magnitude itself corner-dependent, fs/4 dilution arithmetic matches per-swap-event error [D]. Against: nd voltages not in raw — asymmetry inferred, not directly seen. |
| H2 | **nb bias-node interaction sustains/amplifies H1.** nb kicks −23/+37 mV cold vs ≤0.4 mV elsewhere [D-raw]; bias network is high-impedance (diode stack), so cascode-gate modulation during recovery further moves nd operating points. | For: measured nb excursion, cold-only. Against as *initiator*: nb kick must be driven by cascode current/Cgd surge from the swap — consequence first, amplifier second. Discriminated by ideal-nb / decoupling decks (below). |
| H3 | **Make-before-break overlap shorts nodes during the 2 ns ramp.** vt=0.5/vh=0.05 with 0↔3.3 V complementary ramps ⇒ both switch sets on for most of the ramp [D from deck]: nd1a↔nd2a and nd1b↔nd2b shorted via nd_c nodes, and g1/g2 overlap shorts inp (vcm) to inn (n1, the integrator virtual node) through 2·ron. | For: n1 dips −37 mV cold [D-raw]; larger ron ⇒ *smaller* cold error (5,411→3,873 µV, ron 20→300 [M]) = current-limited redistribution, exactly overlap-short behaviour. Against as sole cause: overlap exists at tt too with ≤0.2 mV kick — overlap is the coupling path, H1 asymmetry is the energy source. |
| H4 | **Input-gate swap alone dumps integrator charge** (g1/g2 overlap, H3 subset; gate-cap charge sharing between vcm side and n1 side). | For: n1 excursion is the largest node kick. Against: cannot explain nb 60 mVpp or out −47 mV without nd-path involvement. Ablation (gate-only vs nd-only) separates H4 from H1/H3. |
| H5 | **Switch ron / ron·C settling / IR drop.** | **Against as cause:** cold error *falls* as ron rises 20→300 Ω [M]; ron·Cnd ≈0.02–0.3 ns [D, prior proposal] vs 610 ns half-cycle. At tt the trend reverses (0.2→20→101 µV [M]) = ron pole/IR is the tt term. Real MOS switches at ss/−40 °C/low Vgs will have *higher* ron than nominal — directionally helpful cold, harmful tt: D-27 contract is an ron **window** (both bounds), not a minimum. Untested: ron >300 Ω cold (does error keep falling toward gate?). |
| H6 | **Clock feedthrough (Cov).** | **Ruled out as decked:** Cov 0/2/5 fF cold pair-avg 4,954/4,949/4,663 µV [M] — inert-to-slightly-helpful, tt unchanged. Caveats: decked Cov is symmetric (both clocks to both nd_c nodes, differential cancellation by construction) and gate nodes g1/g2 carry no Cov. Real ΔCov mismatch + gate-node feedthrough remain unmeasured, second-order until H1 is fixed. |
| H7 | **Charge injection.** | **Cannot explain the measured FAIL:** ideal `sw` model has no channel charge — injection is identically zero in every Phase1a deck. It is an *additive unmeasured risk* for real D-27 switches: ΔQ/Cf bound 250 µV/fC [D], periodic ⇒ ripple/rejection-class, needs ΔQ ceiling in D-27 contract. Do not cite Phase1a as injection evidence either way. |

Ranking: **H1 (headroom/asymmetry) > H2 (nb sustain) > H3 (overlap
path) > H4 (gate-swap subset) ≫ H6/H7 (excluded as decked) ; H5
inverted — ron is mitigation cold, cost tt.** CDS failure is a
different class (state destruction) and gives no evidence on H1–H7.

Discriminating tests (contingent on policy (b), §2; **not run, cap
48 ngspice in `proposal.json`**): ablation gate-only/nd-only/both
cold+tt (6) — H4 vs H1; break-before-make dead-time {0,5,20,50} ns
cold (5) — H3 (if BBM fixes cold, overlap path dominates; if not, H1
asymmetry persists through any swap); swap placement dead-time
start/mid/end + phi1-mid cold (4); nb ideal source {1.458,1.683,
1.791} V + nb decoupling {1,10} pF cold (5) — H2 (ideal-nb at 1.791 V
still fails ⇒ H1; decoupling fixes ⇒ H2); corner decomposition
ss{−40,0,27 °C}×Vdd{3.0,3.3}+tt−40 °C (7) — threshold in T/Vdd/nb;
ron {100,300,1000,3000} cold+tt (8) — H5 window; clock ramp
{0.2,2,10} ns + vt {0.5,1.65} cold (5) — overlap duration; ΔCov
mismatch + gate-node Cov (4) — H6 residual; controls no-chop cold /
candB-hot gain-collapse / F5-hot (3); contingency 1. All decks must
save nd1a/b/c, nd2a/b/c, na, nb, g1, g2 (Phase1a raw omission).
Acceptance unchanged: pair-avg ≤500 µV all corners, ripple ≤5 mVpk,
gain-collapse control must still FAIL. Stop: ablation+BBM+ideal-nb
(16 decks) all fail cold ⇒ swap disturbance is intrinsic to this OTA
at cold headroom; stop, do not spend MC/behavioural.

## 2. Flicker policy options

Common arithmetic [D]: total ND (non-flicker 3.25 µVrms [E]) f0
5.80 µV ⇒ **87.8 dB PASS**; f1 16.53 µV ⇒ **78.7 dB FAIL** @201 mVpk;
20 mV 67.7/58.6 dB FAIL both. Breakeven: f0-sized design passes 85 dB
iff true flicker ND ≤ **1.52×** the f0 value (f1 assumes 3.38×).

| | (a) design to f0, accept f1 risk | (b) design to f1 via chop | (c) foundry/model validation first |
|---|---|---|---|
| PPA | Zero delta: C05 0.494 mW Int1 [M: 149.8 µA×3.3 V], no switches/clock/RTL change, freeze candidate intact | Switches 1–3 kµm² Int1×3, clock 1.8–7.1 µW/OTA [E prior]; Int2/all-6 scope open; AFE fit vs 0.33 mm² keepout unproven; adc_timing change invalidates freeze candidate | Zero PPA delta; cost is query latency + bounded decks (§3) |
| Performance | f0 87.8 dB (+2.8 margin); f1 78.7 dB (−6.3) if f1 is the true corner | Projected f1 **87.0 dB [E]** (mirror residual 5.47 µV method1 + harmonic 0.34 + non-flicker 3.25) *iff* cold swap fixed; method2 mirror ⇒ 89.8 dB [E]. Margin only ~2 dB, mirror-dominated | No performance change; converts unknown percentile into evidence |
| Evidence today | f0 PASS measured; f1 semantics: PDK says "worst case", no percentile/lots/geometry/temp qualification in open PDK, identical n/p as-extracted NOIA (placeholder suspicion) [M flicker report] | G0 PASS (mirror 11.4% ≤21.1% ceiling) but G1 FAIL cold 7.7–10.8× gate; MC/intermod/behavioural unspent; real-switch injection/feedthrough unmodelled (H6/H7); CDS arm dead | Cheapest evidence; breakeven k*=1.52 is far below f1's 3.38×, so even a loose foundry bound may close (a) |
| Risk | If f1 ≈ required corner, production SNDR spec fails (energy accuracy HPF-protected per flicker report — spec risk ≠ metering-accuracy risk, keep distinct) | Cold fix may require bias/headroom redesign (H1) touching all six OTAs + requalification; 2 dB projected margin vs unmeasured intermod/MC σ | Foundry may not answer / answer may mandate f1; model decks alone cannot create silicon percentile (honesty bound, §3) |

**Recommendation: (c) now, (a) as the interim design point, (b) only
if (c) mandates f1-by-design or owner overrides.** Rationale: (b)'s
binding defect is H1 headroom, not chop topology — spending on chop
before knowing whether f1 is a design corner risks a bias redesign
for a corner that may not exist; (c) is zero-PPA and its breakeven
(1.52×) is undemanding. Sizing-only f1 closure remains rejected
(×5.3 PSD, PPA-implausible [M/E flicker report]).

## 3. Bounded live proposal if policy (c) — exact, not approved

Cap **50 ngspice noise decks + 8 behavioural, wall 3 h**, contingency
6 *inside* cap, unspent expires, no carry-over (`proposal.json`):

| phase | decks | content |
|---|---:|---|
| C0 foundry query | 0 | fnoicor=1 percentile/σ, lots, geometry/bias/temp qualification; as-extracted mean-vs-median; identical n/p NOIA explanation; flicker test-structure data at C05 geometries; recommended design-corner policy |
| C1 PVT ratio | 18 | C05 noise f0/f1 × {tt,ss,ff} × {−40,27,125 °C}: is f1/f0 ND ratio (3.38 tt [D]) a uniform multiplier? |
| C2 share stability | 16 | const-W/L area×4 {input,fold,mirror-src,mirror-casc} × f0/f1 × {tt,cold} |
| C3 device scaling | 10 | isolated nfet/pfet_03v3 area {×1,×4} × bias {0.5×,1×} f1 + f0 refs: NOIA area/bias law consistency |
| C4 sensitivity [S] | 8 behav. | SNDR vs assumed multiplier k∈{1,1.25,1.52,1.75,2,2.5,3,3.37} @201 mV |
| contingency | 6 | infra/extraction rerun only, ledger-disclosed |

Stops: C0 defines percentile ≤ breakeven-equivalent (k≤1.52) ⇒ stop
C1–C3, (a) evidence-closed · C0 mandates f1 corner ⇒ stop, owner
chooses (b)/spec disposition · C1 ratio spread >10% or C2 share shift
>10 pt ⇒ stop, model is not a uniform corner, auditor review · any
C05 headline contradicted ⇒ stop · cap/wall ⇒ stop partial.
Acceptance: evidence product only (semantics + ratio/share stability);
**this proposal cannot by itself close f1 SNDR or convert fnoicor to
yield** — only foundry data/test structures can. Dual-report f0/f1,
20 mV FAIL retained, independent verification from raw at 0 decks.

Owner wording (c): *"Approve flicker model/foundry validation max 50
ngspice noise decks + 8 behavioural, acceptance unchanged, f1/20 mV
FAIL retained, adoption HOLD."* Contingent (b) wording in
`proposal.json` (48-deck discriminating matrix, §1).

Files: `REPORT.md`, `proposal.json`, `analytic.py`, `test_analytic.py`.
