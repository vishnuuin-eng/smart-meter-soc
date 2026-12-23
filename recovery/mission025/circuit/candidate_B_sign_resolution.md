# Mission025 Candidate B — sign resolution (offline, 0 sims)

Labels [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
**Verdict: mission024 Candidate B3 as drawn is RETIRED — it contains three sign/polarity
errors that do not cancel reliably. A corrected variant B′ (PTAT sink, re-centred,
source-type guard) is specified, but it is gated on measuring dD/dnb first: the required
slope is negative (≈−5 µV/mV), opposite to mission024's predicted positive slope. If the
measured slope is ≥ −3.2 µV/mV, B′ is rejected and mechanism (2) swing tracking is promoted.
Candidate A does not depend on B; B/B′ only shrink the systematic span A must centre.**

## B1. Deck trace: nb_cascn network [M autonomy016 pair_core125_s105_ff125.spice]

Top level (deck lines 76–80, verbatim in `integration_wrapper_patch.spice`):

```
Xbg vdd 0 pb_tail pb_fold nb_dummy pb_cascp bias_x
Xsrcnb nb_cascn pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Rnb nb_cascn nx 45k
Xdnb nx nx 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2
Cnb nb_cascn 0 10p
```

- `pb_tail`: inside bias_x, diode Xmbpr pfet w10u l2u m1 with top-level sink
  `Ipb pb_tail 0 12u`. Xsrcnb is the same geometry (w10u l2u m1) gated by pb_tail, so it
  **sources ≈12 µA into nb_cascn** [E, λ Vsd difference aside].
- KCL at nb_cascn: Xmnc1/2 gates draw no DC, Cnb no DC, so the full ≈12 µA flows through
  Rnb (45 kΩ) into diode Xdnb. Hence **nb_cascn = Vgs_Xdnb(≈12 µA) + 12 µA·45 kΩ
  = Vgs_Xdnb + 0.54 V**. With nb tt27 1.441 V, ff125 1.285 V, ff−40 1.353 V [M mission024],
  V(nx)=Vgs_Xdnb ≈ 0.90 / 0.745 / 0.813 V respectively [E from M] — plausible diode Vgs.
- Incremental resistance at nb: R_eq = Rnb + 1/(gm_Xdnb+gmb) ∥ ro_Xsrcnb.
  gm_Xdnb [E]: Id≈12 µA, W/L=2·11/7.9=2.78, Vov≈0.23 V, gm≈107 µS ⇒ 1/gm≈9.3 kΩ;
  ro_Xsrcnb ≈ 1/(λ·12 µA) ≳ 1 MΩ, negligible in parallel. **R_eq ≈ 54 kΩ [E]**,
  not mission024's 20–40 kΩ (which paralleled Rnb with diode impedance incorrectly —
  they are in series in the sink-current path). All B sink sizing below uses 54 kΩ.
- `nb_dummy` / bias_x nb stack: bias_x pin nb_cascn is tied to nb_dummy at top level —
  **the OTA does not use it** [M]. Inside bias_x, Xsrcn pfet w2.5u l2u m1 (≈3 µA) feeds
  cascode diode Xmbncs nfet w10u l4u m36 over Xmbnref diode w11u l7.9u m6: a completely
  different nb voltage/current operating point. Likewise bias_x pb_fold (Inb 12 µA) only
  drives Xsrcp for pb_cascp (unused by ota_chop), and the OTA's real biases are separate
  top-level diodes pb_tail_in (24 µA) / pb_fold_in (20.73 µA) [M deck].
  **Disposition [P]: retire/label the bias_x nb stack as dummy; do NOT "fix" the deck by
  reconnecting bias_x nb_cascn to the OTA** — that is an unqualified bias change, not a
  repair. Any future bias consolidation requalifies nb from scratch.
- `Cnb 10p` vs ledger 2 pF [U discrepancy, mission024]: deck has 10 pF on the single-OTA
  nb node; nb ripple 15–19 mV pk-pk [M paired] is with 10 pF. If the real AFE shares
  2 pF total across 6 OTAs, ripple/coupling worsen ≈5× [E linear-cap scaling] with unknown
  D effect; if 10 pF/OTA, cap area (60 pF total) is unledgered [U density]. **Freeze
  Cnb total/per-OTA and re-ledger before any B′ layout**; B′ guard-amp stability also
  depends on this capacitance (B4).

## B2. Slope-sign arithmetic: required dD/dnb is negative

Paired MC [M mission024 B1]: D ff−40 mean +192.49 µV, ff125 mean −437.44 µV,
hot−cold span −629.93 µV. To shrink span, hot D must move **up**: ΔD_hot−cold ≈ +300 µV
for span ≈330 µV (design target ≤350), +280 µV for 350, minimum +194 µV for span ≤436
(the |mean|+3σ≤500 requirement at σ≈94 [M/E mission024]).

Mission024 B3 proposed Δnb_hot−cold ≈ −60 mV (lower nb hot, holding fold plateau
≈0.63 V: baseline fold ff−40 0.628 → ff125 0.688 V [M], Δfold≈Δnb first-order).
Required slope: **dD/dnb = ΔD/Δnb = +300 µV / −60 mV = −5.0 µV/mV**
(minimum −3.2 µV/mV for +194 µV; −4.7 µV/mV for the ≤350 µV target).

Mission024 B4 P1 predicted "dD/dnb ≈ +5…+10 µV/mV (lowering nb hot moves D up)" —
**sign error**: with a positive slope, lowering nb (Δnb<0) moves D **down**, making hot D
more negative and growing the span to ≈930–1230 µV. The magnitude estimate may still be
right; the sign is unmeasured [U] and is now the gating question. Corrected falsifier:
**B′ (lower-nb-hot) works only if measured dD/dnb ≤ −3.2 µV/mV, ideally ≈−5.**
If dD/dnb ≥ −3.2 (including any positive value), B′ is rejected — do not flip to
raise-nb-hot without re-examining ss cold: raising nb hot by +60 mV differential
(re-centred at 27 °C: cold −24 mV, hot +36 mV) drives ss−40 fold 0.319→≈0.295 V,
below the 0.30 V starvation edge [M/E], and diverges the fold plateau instead of
equalising it. Positive slope ⇒ mechanism (1) is falsified as a D lever; promote
mechanism (2) temperature-tracked branch swing (mission024 B2.2).

## B3. Sink-tempco polarity: weaker sink hot raises nb (mission024 B3 inverted)

Mission024 B3: Xnb_ctat NMOS sink nb_cascn→vss, Isink 2.8 µA @−40 °C → 0.82 µA @125 °C
(weaker hot, "CTAT"). KCL at nb: Xsrcnb sources ≈12 µA fixed [E]; sinks are the
Rnb/Xdnb branch plus Xnb_ctat. Weaker shunt sink hot ⇒ **more** current through
Rnb/Xdnb hot ⇒ larger Rnb drop and Vgs_Xdnb ⇒ **nb rises hot**, opposite to the stated
Δnb≈−60 mV intent. Magnitude [E]: ΔIsink_hot−cold = −1.98 µA ⇒ ΔI_Rnb = +1.98 µA ⇒
Δnb ≈ +1.98 µA × 54 kΩ ≈ **+107 mV** hot−cold. Additionally the sink's absolute current
lowers nb at all temperatures (≈−108 mV at 27 °C for 2.0 µA, −151 mV at −40 °C for
2.8 µA [E]) with no re-centring: ss−40 fold 0.319 V would fall to ≈0.17 V — starvation,
guard or no guard (B4). So B3 as drawn: wrong differential sign, ≈1.8× oversized
differential, and an uncentred absolute shift that breaks ss cold. (If dD/dnb were
positive as mission024 predicted, B3's accidental nb rise would move D the right way but
overshoot and still break ss−40 — two sign errors cancelling directionally is not a design.)

**Correction B′ [P]: PTAT sink — stronger sink hot.** Isink increasing with T pulls nb
down hot: ΔIsink_hot−cold = +60 mV / 54 kΩ ≈ **+1.11 µA over 165 K, slope ≈ +6.7 nA/K**
(bounded Δnb −30…−70 mV ⇒ ΔIsink +0.56…+1.30 µA, slope +3.4…+7.9 nA/K). Example
centring [P]: Isink −40/27/125 °C = 0.20/0.65/1.31 µA, **plus re-centring**: increase
Xsrcnb current by Isink(27 °C)=0.65 µA equivalent (width/current trim [P]) so nb(27 °C)
equals baseline. Then Δnb vs baseline: −40 °C **+24 mV**, 27 °C 0, 125 °C **−36 mV**
(differential −60 mV, pivot at cal temperature). Fold consequences [E from M]:
ff−40 0.628→0.652 V, ff125 0.688→0.652 V (plateau equalised, the mechanism intent);
ss−40 0.319→0.343 V (improved); ss125 0.354→0.318 V (margin to 0.30 V edge only 18 mV —
guard or Δnb cap required, B4); tt27 unchanged by construction.
Sink device [P]: Xnb_ptat nfet_03v3 w4u l4u m2, d=nb_cascn g=pb_ptat s=b=vss (mission024
geometry retained; at 1.31 µA Vov≈0.12 V [E], saturated at nb≈1.25–1.55 V).
pb_ptat from a ΔVbe/R PTAT current generator + mirror (shared, external to this doc):
slope accuracy spec ±10% [P] (⇒ Δnb differential ±6 mV ⇒ ΔD ±30 µV at −5 µV/mV [E]);
absolute accuracy absorbed by re-centring trim. Generator tempco/corner behaviour [U].

## B4. Guard lower-bound: mission024 guard is wrong polarity; corrected options

Mission024 B3 guard: diode stack nb_cascn→nrep→Rguard→vss. That branch only **sinks**
current from nb (more when nb is high, less when low) — it is an upper clamp/extra sink
and **cannot hold nb up** against the PTAT sink pulling it down. Wrong polarity for a
lower-bound (fold-starvation) guard. Retired.

Corrected options [P], choose after dD/dnb measurement:

- **B′-G1 source-type clamp (full −60 mV differential).** Replica: Xmnc_rep
  nfet_03v3 w11.1803u l4.4721u m1 (¼ of Xmnc m4 [M deck]), d=g=nb_rep, s=b=nfold_rep;
  nfold_rep held at 0.30 V by Rrep to vss at replica current Irep=I_mnc/4
  (I_mnc [U, est. ≈18 µA ⇒ Irep≈4.5 µA, Rrep≈67 kΩ [E]]); PFET source feeds nb_rep at
  Irep, so nb_rep = 0.30 + Vgs_mnc_rep = nb floor. Error amp (diff pair: M1 gate=nb_cascn,
  M2 gate=nb_rep, PFET mirror load, output pguard at M2 drain) drives PFET guard source
  Xguard s=b=vdd d=nb_cascn g=pguard: nb falls below floor ⇒ pguard falls ⇒ Xguard
  sources current into nb (negative feedback, LDO-like). Shared ×1 if nb trunk is shared
  [U architecture]; per-OTA replica only if nb is per-channel. Guard current needed at
  ss125 ≈ (36−18) mV/54 kΩ ≈ 0.3 µA [E] to hold fold at 0.30 V; amp+replica bias
  ≈6–7 µA shared [E]. Stability into Cnb (10 pF deck vs 2 pF ledger [U]) must be
  simulated — compensation [U]. Area/power re-ledger required; mission024 B cost
  (0.40k µm²) is superseded, B′+G1 is larger [E, unquantified until sized].
- **B′-G2 Δnb cap, no guard amp (partial compensation).** Limit differential to
  −40 mV (slope +4.5 nA/K, ΔIsink +0.74 µA): ss125 Δnb=−24 mV, fold ≈0.330 V
  (30 mV margin [E]); span reduction at −5 µV/mV = +200 µV ⇒ span ≈430 µV, meets the
  ≤436 minimum barely, misses ≤350 target. Simpler, no amp/stability risk; combined
  with Candidate A centring the residual systematic half-span ≈215 µV [E]. Process/
  voltage variation of ss fold margin still [U].

Either way ss125 is the binding corner for lower-nb-hot (fold 0.354 V baseline [M]),
ss−40 improves. Excursion/ripple falsifiers from mission024 B4 P4 retained.

## B5. Corrected B′ summary and falsifiers (future bounded sims, none run)

B′ = shared PTAT sink (stronger hot, +6.7 nA/K nominal) on nb_cascn + Xsrcnb re-centring
at 27 °C + guard G1 or Δnb cap G2 + bias_x nb stack retired as dummy + Cnb freeze.
All-six-OTA impact: shared sink/generator/guard if nb trunk shared [U]; power [E]
sink ≤1.31 µA + generator + guard ≈6–7 µA (G1) shared, ≈30 µW total worst case;
interaction with A: recompute D_tgt from B′-active nominals before calibrating.

Falsifiers, in order (stop at first failure):
1. **Slope sign/magnitude (gating):** nominal nb-forcing sweep Δnb ∈ {−60,−30,+30} mV
   at ff125 and ff−40 (ideal source offset, few decks): require dD/dnb ≤ −3.2 µV/mV
   consistent at both corners. Wrong sign/small ⇒ B′ rejected, promote swing tracking.
2. ss125/ss−40 with B′ active (G1 or G2): fold plateau ≥0.30 V, |D| not worse than
   core125 ss nominals by >100 µV; tt27 D shift ≤±60 µV (re-centring works).
3. Excursion ≤1.87 V, nb ripple and ripple pk ≤ base +10% at frozen Cnb.
4. Only then paired MC n≥11 ff125/ff−40 (with A trim if adopted): |mean|+3σ≤500 both;
   B′ alone must show span ≤436 µV to justify its area/power if A passes alone.
