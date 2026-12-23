# Mission028 part1 — bias only (offline, 0 sims, no push)

**Verdict: Mission027 `trim_bias_gen027` is electrically impossible as
drawn (KCL at `nt`, plus a pb_mir compliance error, circular tail bias,
and an unshutoff seed worth up to +9.77% of the 4.096 µA contract), and
its checker false-passes removal of any servo device (reproduced 4/4).
`trim_bias_gen028` corrects the topology on paper: high-side PMOS tail
source from an independent resistor-fed bias diode, two-stage servo
(PMOS pair + NMOS mirror load → NMOS CS driving pb_mir), seed deleted.
Nominal generator 8.448 µA / 30.4128 µW shared @3.6 V [E], footprint
≈12,597 µm² shared [E/U] (AFE fit FAIL retained, worsened vs the
impossible 027 estimate). Contract 4.096 µA ±10%, |ΔI/I|≤5%
−40..125 °C preserved and UNVERIFIED [U]. 0 sims, NOT adopted,
production NOT approved.**
Labels: [M] measured/file · [E] estimate · [P] proposal · [U] unverified.

Files: `trim_bias_gen028.spice`, `check_bias028_direction.py`
(+`checker028_output.txt`, 18/18 mutations REJECTED, valid control
PASS), `reproduce027_falsepass.py` (+`reproduce027_output.txt`),
`power_area028.py` (+`power_area028_output.txt`,
`power_area028_summary.json`).

## 1. Mission027 failure proof [M netlist + hand analysis]

**False passes reproduced.** Original checker copied unchanged
(sha256 verified, disposable temp dirs, 027 files untouched) and run
on copies with one device removed: `Xmp_inp`, `Xmp_inn`, `Xmn_mir_d`,
`Xmn_mir_o` each still print `base: PASS … ALL PASS`, exit 0
(`reproduce027_output.txt`). Root cause: its `need()` list covers
Xpd_nb/Xpd_vx/Xpu_pb/Xseed/Xnb_diode/Xmp_ref/Xmp_out/Xmtail only; the
servo pair and mirror load are never required and no current-direction
check exists.

**KCL impossibility at nt.** 027: `Xmp_inp pb_mir vref nt nt`,
`Xmp_inn nd_d vx nt nt` (PMOS sources on nt), `Xmtail nt nb_trim_i
vss vss` (NMOS drain on nt). Conventional current leaves nt into
every connected channel terminal (PMOS s→d, NMOS d→s); no device
supplies nt. The only DC solutions have zero pair current with nt
collapsed toward vss/junction conduction — the claimed servo
operating point (tail 2.048 µA, nt≈2.0 V) cannot exist.

**pb_mir compliance error (independent).** Single-stage output was
pb_mir≈vdd−Vsg_mir≈2.6 V @3.6 V [E], above the pair source node
nt≈vref+Vsg_pair≈2.0 V [E/U]: the vref-side PMOS drain would sit
above its source (reverse operation). That stage cannot drive
pb_mir to 2.6 V even with a correct tail.

**Circular bias + seed.** Tail gate was nb_trim_i, the node the servo
creates (all-off degenerate state). `Xseed` (gate en_b) injected its
whole current into the nb_trim_i diode whenever enabled: at the
0.40 µA window top [P, actual U] that is +9.77% on the 4.096 µA
diode and on Xref_sink current [E] — nearly the entire ±10% budget,
corner/temp unbounded in the netlist, no shutoff.

## 2. Corrected subcircuit `trim_bias_gen028` [P, values E/U]

Same pins `vdd vss vref nb_trim_i dis_trim_b`. Servo forces
vx=vref, I_ref=Vref/Rset=1.024 µA [E], PMOS legs m4→m16 feed the
nb_trim_i diode (Xref_sink geometry w2.2u l7.9u m2 [M026]) at
nominal 4.096 µA. Changes vs 027:

- **High-side PMOS tail source** `Xmp_tail nt pb_tail vdd vdd`
  (m4, 1.024 µA nominal [E]) supplies nt from vdd: KCL at nt is
  tail-in, pair-sources-out.
- **Independent bias, no circular servo:** pb_tail is a resistor-fed
  PMOS diode (Xmp_bias_diode m8 = 2.048 µA [E]; XRbias 1269.5 sq
  ppolyf_u_1k = 1.2695 MΩ, (3.6−Vsg≈1.0)/2.048 µA [E]; enable
  switch Xmn_bias_en cuts it in reset) — same anti-circularity
  pattern as bandgap XRpb/bias_gen_lp [M `adc/bandgap.spice`].
  Ratios diode:tail:csload = m8:m4:m1 = 2.048:1.024:0.256 µA at
  equal unit density (w0.6u l6u unit = 256 nA, Vsg≈1.0 V,
  Vov≈0.32 V [E mission025]). No bias node depends on nb_trim_i,
  vx or pb_mir; no all-off degenerate state; **seed deleted**
  (seed error 0 by construction [P], §4 startup).
- **Two-stage servo for pb_mir compliance:** stage 1 PMOS pair +
  NMOS mirror load, diode side under vref input (→nd_d), output
  under vx input (→nd_out≈nd_d≈0.85 V target [E/U], set by
  Xmn_cs W/L=1.1/31.6 = 1/16 of diode W/L at 1/16 diode current);
  stage 2 NMOS CS Xmn_cs sinks pb_mir against PMOS load
  Xmp_csload (m1, 256 nA [E]), so pb_mir≈2.6/2.0 V @3.6/3.0 V [E]
  is inside stage-2 compliance and nd_out inside stage-1.
- **Feedback sign** [E hand, U sim]: vx↑ → Xmp_inn conducts less,
  mirror sink (set by vref side) pulls nd_out↓ → Xmn_cs sinks
  less → pb_mir↑ → legs conduct less → vx↓. Negative. (027's sign
  argument does not carry over; stage 2 inverts, so diode/output
  sides swap.) Checker derives (−1)(−1)(−1)=−1 from wiring.
- Bodies: all PFET body=vdd, NFET body=vss (no nt body tie).
  Compensation placeholders Xccomp (pb_mir→vdd) + Xccomp2
  (nd_out→vss) [P/U stability].

### Terminal / current table (enabled steady state, nominal [P/E])

Gate DC current = 0 [E]; caps transient only. Currents @3.6 V tt.

| Device | d | g | s | b | Nominal current |
|---|---|---|---|---|---|
| Xinv_p / Xinv_n | en_b | dis_trim_b | vdd/vss | vdd/vss | leakage (en_b=0) [E/U] |
| Xmp_ref (m4) | vx | pb_mir | vdd | vdd | 1.024 µA vdd→vx |
| Xmp_out (m16) | nb_trim_i | pb_mir | vdd | vdd | 4.096 µA vdd→nb_trim_i |
| XRset 1187.5 sq | vx | vss (b-term) | vdd (sub) | – | 1.024 µA vx→vss |
| Xnb_diode | nb_trim_i | nb_trim_i | vss | vss | 4.096 µA nb→vss |
| Xmp_bias_diode (m8) | pb_tail | pb_tail | vdd | vdd | 2.048 µA vdd→pb_tail |
| XRbias 1269.5 sq | pb_tail | nbias_r (b-term) | vdd (sub) | – | 2.048 µA pb_tail→nbias_r |
| Xmn_bias_en | nbias_r | dis_trim_b | vss | vss | 2.048 µA nbias_r→vss |
| Xmp_tail (m4) | nt | pb_tail | vdd | vdd | 1.024 µA vdd→nt |
| Xmp_inp (m2) | nd_d | vref | nt | vdd | 0.512 µA nt→nd_d |
| Xmp_inn (m2) | nd_out | vx | nt | vdd | 0.512 µA nt→nd_out |
| Xmn_mir_d (m2) | nd_d | nd_d | vss | vss | 0.512 µA nd_d→vss |
| Xmn_mir_o (m2) | nd_out | nd_d | vss | vss | 0.512 µA nd_out→vss |
| Xmp_csload (m1) | pb_mir | pb_tail | vdd | vdd | 0.256 µA vdd→pb_mir |
| Xmn_cs | pb_mir | nd_out | vss | vss | 0.256 µA pb_mir→vss |
| Xccomp / Xccomp2 | vdd/nd_out | pb_mir/vss | vdd/vss | vdd/vss | 0 DC [E] |
| Xpd_* / Xpu_* (×6) | nb/vx/nd_d/nd_out/pb_mir/pb_tail | en_b/dis | vss/vdd | vss/vdd | off, leakage [E/U] |

Supply sum: 1.024+4.096+2.048+1.024+0.256 = **8.448 µA =
30.4128 µW @3.6 V shared** [E] (`power_area028.py` asserts).
@3.0 V, pb_tail≈2.0 V [E] scales bias/tail/csload to ≈0.79×
(1.575/0.788/0.197 µA [E/U]); ref/out legs unchanged if servo
locks, total ≈6.893 µA ≈20.68 µW [E/U]. DC accuracy is first-order
insensitive to tail current; gain/BW/offset move [E/U].

### Node voltages, headroom, mirror compliance [E/U]

| Node | @3.6 V | @3.0 V | Check |
|---|---|---|---|
| vx = vref | 1.216 [M tt] | 1.216 | Xmp_ref Vsd 2.384/1.784 ≫ Vov 0.32 |
| nb_trim_i | ≈0.85 [U] | ≈0.85 | Xmp_out Vsd 2.75/2.15 ≫ 0.32 |
| pb_mir | ≈2.6 | ≈2.0 | csload Vsd≈1.0 (margin 0.68 over Vov); Xmn_cs Vds=pb_mir, Vov≈0.2 [U]; required pb_mir inside [≈0.2, vdd−0.32] ✓ |
| pb_tail | ≈2.6 | ≈2.0 | diode Vsd=Vsg≈1.0; XRbias drop ≈2.6/2.0 minus switch drop [U] |
| nt | ≈1.97–2.17 [U Vsg_pair] | same | tail Vsd 1.43–1.63 / 0.83–1.03 vs Vov 0.32, margin ≥0.51 |
| nd_d | ≈0.7–0.9 [U] | same | pair Vsd≈1.1–1.4; mirror Vds=nd_d vs Vov_n [U] |
| nd_out | ≈0.85 target | same | pair Vsd≈1.12–1.32; mirror-out Vds≈0.85; nd_out≈nd_d minimises mirror λ systematic [E] |

λ systematics [E, λ≈0.03/V assumed U]: leg Vsd mismatch
(out−ref = vx−nb ≈0.366 V) → ratio error ≈+1.1%; Xref_sink
Vds=pb_trim_p≈2.6 V vs diode Vds≈0.85 V (Δ1.75 V) → sink/unit
current ≈+5.3% at that λ — this hits the trim unit, downstream of
the diode contract point; both need measured λ [U]. Cascode legs /
sink are the fallback [P], headroom cost [U].

**Junction risk** [E/U]: PFET bodies vdd, drains ≤2.6 V nominal →
drain-body reverse; sources vdd/nt (nt<vdd) → source-body reverse/
zero. NFET bodies vss, drains ≥0 → reverse/zero. No node is driven
outside [vss, vdd] in reset/steady/enable-before-lock paths below;
transient overshoot (pb_mir undershoot at enable, vref overshoot
2.32–2.73 V recorded [M via CHV26]) and oxide |Vgd| up to full rail
(Xmp_out reset: gate vdd, drain 0 — same as Xref_off practice [M])
are simulation checks [U], not proven here.

## 3. Reset / enable-before-lock / steady / disable paths [P/E/U]

- **Reset** dis_trim_b=0, en_b=1: Xpd_nb/vx/ndd/ndout pull
  nb_trim_i, vx, nd_d, nd_out→vss (Xmn_cs off); Xpu_pb/pbtail pull
  pb_mir, pb_tail→vdd (legs, tail, csload off); Xmn_bias_en off
  opens XRbias (no fight with Xpu_pbtail). nt floats to ≈Vsg_pair
  above the pulled-down drains, leakage only. Supply = leakage
  [E/U]. No fight with trim_ref_shared Xref_off (pb_trim_p→vdd).
- **Enable** dis 0→1 (vref valid): bias switch on → XRbias sinks
  pb_tail → diode/tail/csload on (self-starting, no seed, no
  degenerate state). Initial vx=0: Xmp_inn conducts strongly,
  mirror sink small, nd_out rises, Xmn_cs pulls pb_mir down, legs
  turn on, vx→vref, nb_trim_i→≈0.85 V. Possible pb_mir undershoot
  / leg overcurrent transient [U]; settle ≥100 µs placeholder
  [P/U] before conversions/relay/code-valid.
- **Enable-before-lock** dis=1, vref=0: live servo forces vx≈0,
  legs off, nb_trim_i≈0 — defined safe state [E]. vref overshoot
  (above) demands vx≈2.3–2.7 V: ref leg up to ≈2.3 µA, out leg
  ≈9.2 µA into the diode [E], pair CM approaches nt and may cut
  off. Interlock dis=0 until bias_valid still required [P/U POR].
- **Steady:** table §2. **Disable:** pulldowns/pullups re-assert;
  brief fights Xpu_pb vs Xmn_cs and Xpd_nb vs Xmp_out while nodes
  slew, sized w2u/l0.5u vs µA legs [E/U transient].

## 4. Seed bound/shutoff

027 seed: up to 0.40 µA into the 4.096 µA diode = **+9.77%** [E],
no shutoff. 028: seed **deleted** — startup needs none (§3), so
seed error is 0 by construction [P] and nb_trim_i contributors are
exactly {Xmp_out in, Xnb_diode out, Xpd_nb out}, enforced by the
checker (reintroduced-seed mutation m2 REJECTED). Any future seed
must shut off after lock and be bounded ≪0.41 µA (10% of diode)
with corner evidence [P/U].

## 5. Power / footprint recomputed from corrected netlist [E/U]

`power_area028.py` parses the netlist: 24 devices, gate area
517.82 µm², resistor strips XRset 4750 + XRbias 5078 = 9828 µm².
Footprint with 027 factors (gates ×2.75, serpentine ×1.1368 [E]):
**≈12,597 µm² shared** [E/U] — vs 027's ≈6.5k µm² for a circuit
that cannot operate. AFE fit FAIL (027: x3 usable margin
−30,536 µm²) is retained and worsened; no fit claim. Bias-diode
trade [E]: Ibias 1.024 µA → XRbias strip 10,156 µm², gen
7.424 µA; 2.048 µA (chosen) → 5078 µm², 8.448 µA; 4.096 µA →
2539 µm², 10.496 µA. Owner PPA pick [U]; trim switches/decoder
area excluded [U].

Product accounting [E/U, decoder + bandgap core excluded, bank
7.936 µA/OTA and shared ref branch 4.096 µA from 027 [M]]:

| Config | µA @3.6 V | µW |
|---|---|---|
| generator shared | 8.448 | 30.4128 |
| x1 OTA total | 20.480 | 73.7280 |
| **x3 OTA total** | **36.352** | **130.8672** |
| x6 OTA total | 60.160 | 216.5760 |

(027 product x3 was 126.4–127.7 µW [E/U] for the impossible
generator; the 60 µW Gate2 screen is a deck-delta screen, not a
product budget — unchanged rule from 027.)

## 6. Rset error / trim and contract status [E/U]

I_diode = 4·(vref+Vos)/Rset·(1+λ/mismatch terms). Error budget:
Vref corner 1.2162/1.2203/1.2179 V tt/ss/ff [M] = +0/+0.34/+0.14%;
**Rset corner ≈−17/+25% [E from M ibp ss/ff] → current
+20.48%/−20.00%** — exceeds ±10% alone; leg λ ≈+1.1% [E/U];
servo offset Vos/1.216 V (10 mV → 0.82%) [E, Vos U]; pair/mirror
mismatch MC [U]; seed 0 [P]. **±10% absolute NOT claimed without
trim.** Trim proposal [P/U, not in netlist]: programmable Rset
covering at least −20%/+20.5% resistance adjustment, propose
±25% range, step ≤2% (≥26 settings, 5-bit class), residual ≤1%
before other errors; series-segment switches add Ron/leakage/area
[U]. Mirror-ratio trim alone (1/16 = 6.25% steps) is too coarse.
Fuse vs register trim is an owner decision [U].

Tempco [E/U]: Vref bow ±29 ppm/K −40..85 °C, ss +60 ppm/K @125 °C
[M]; Rset TC assumed ≈ppolyf_u −9e-5/K (ppolyf_u_1k TC [U]) →
|ΔI/I| ≲1.5% −40..125 °C estimate carried from 027, plus λ/offset
drift [U]. Inside ≤5% *if* assumptions hold. **Contract
4.096 µA ±10% / |ΔI/I|≤5% −40..125 °C: preserved, UNVERIFIED.**

## 7. Checker (failure-first)

`check_bias028_direction.py`: allowlist + exact wiring, KCL
current-direction at nt/nd_d/nd_out/pb_mir/pb_tail/vx/nb_trim_i/
nbias_r/en_b, nb_trim_i contributor set, gate-dependency audit
(no circular servo), bias-feed path, mirror-diode side, feedback
sign derived from wiring, pb_mir compliance, ratios/geometry/
squares, body ties, labels. Mutations printed before valid
control, all REJECTED (`checker028_output.txt`): r1–r4 remove
Xmp_inp/Xmp_inn/Xmn_mir_d/Xmn_mir_o (the 027 false passes);
r5 original tail topology (KCL impossible at nt: all contributors
'out'); r6 wrong mirror diode; r7 feedback sign reversal; r8/r9
missing bias feed (XRbias / bias diode); r10 remove tail; r11
remove stage-2 CS; r12 single-stage pb_mir; r13 pair body=nt;
original five from 027 mapped — m1 remove Xpd_nb, m2 seed
reintroduced into nb_trim_i (027 m2 was remove-seed; seed is now
deleted by design), m3 mirror m16→m8, m4 diode w2.2→4.4,
m5 ideal source. Valid control PASS, 24 devices, gate 517.82 µm².
Static checker proves direction/topology only — not saturation,
gain, stability, offset or accuracy [U].

## 8. Future test plan (separately authorised; 0 sims here)

Pre-register before any launch; each row is a falsifier:
1. DC OP tt/ss/ff × −40/27/125 °C × vdd 3.0/3.6 V: I_diode vs
   4.096 µA ±10%, |ΔI/I|≤5% temp, vx−vref (offset), all node
   voltages + saturation margins (Vds−Vov) incl. pb_mir/nt/nd_out,
   supply vs 8.448 µA nominal, disabled leakage hot.
2. Tran startup: POR sequence dis=0→bias_valid→dis=1 with vref
   ramp + overshoot profile; enable-before-lock (vref=0 and
   overshoot); disable; settle time to ±1% of final I_diode,
   pb_mir undershoot, nb_trim_i overshoot, no latch/degenerate
   state from multiple initial conditions.
3. AC loop stability (loop-break/stb): gain/PM over corners,
   propose PM ≥45° [P]; Xccomp/Xccomp2 sizing from result.
4. Mismatch MC (pair, mirror load, legs, diode/sink): Vos and
   I_diode σ, sink/unit current incl. λ Vds term; Rset trim-code
   sweep over corner range, residual after trim.
5. Junction/oxide audit: max forward junction bias and |Vgs|/|Vgd|
   over all above transients; XRbias/XRset TC from PDK model
   (ppolyf_u_1k) replacing the assumed TC.

## Gaps / not claimed
0 sims: every current/voltage nominal [P] or estimate [E/U];
stability, offset, mismatch, λ, startup transient, POR interlock,
trim implementation, layout/DRC/LVS and AFE fit all open [U];
generator not integrated into any deck; fixture disposition and
Gate0 unchanged. No push, no zip.
