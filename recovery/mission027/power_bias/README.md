# Mission027 part3 — power + bias (offline, 0 sims, no push/zip)

**Verdict: nominal deck-as-built trim delta is 58.0608 µW vs the 60 µW
Gate2 screen — margin only 1.9392 µW (3.34%); a +5% current deviation
FAILs the screen. The 43.3152 µW excl-fixture figure is not the deck
observable and must not be substituted retrospectively; the fixture is
not product. A real bandgap exists in-project but its outputs are PTAT
and cannot meet the ≤5% temp contract by direct mirroring; a separate
Vref/Rset servo generator proposal (`trim_bias_variant.spice`, static
checker ALL PASS, 5/5 mutations rejected) costs ≈26–27.2 µW shared
[E/U] and ≈6.5k µm² [E/U], with absolute accuracy Rset-corner-limited
[U]. Nothing simulated, adopted, or qualified; production NOT approved.**
Labels: [M] file/measured · [E] estimate · [P] proposal · [U] unknown.

Base: mission026 circuit decks + experiment + `nb_trim_i_trace.md`,
mission025 Candidate A. Files: `power027.py` (+`power027_output.txt`,
`power027_summary.json`), `trim_bias_variant.spice`,
`check_power_bias_static.py` (+`checker_output.txt`, ALL PASS).

## 1. Power reproduction (Vdd=3.6 V [M decks], nominal currents [P])

| Item | µA | µW | Note |
|---|---:|---:|---|
| Bank /OTA | 7.936 | 28.5696 | 31×256 nA dummy-steered, code-independent |
| Shared ref branch | 4.096 | 14.7456 | Xref_p→Xref_sink, once per AFE |
| Ideal fixture | 4.096 | 14.7456 | `Inb_trim_fixture`, INELIGIBLE, not product |
| **RAW deck delta** | **16.128** | **58.0608** | bank+ref+fixture = Gate2 code0-vs-prior observable |
| Excl fixture | 12.032 | 43.3152 | bank+ref only; assumes generator free/external |

Cross-checked vs mission026 `gate_plan.json` power expectations [M];
`power027.py` asserts all values and re-verifies deck facts (Vdd, fixture,
Xtrimref call, `i(vdd)` saved, tran 14.6484 µs) in all 4 decks.

**Margin / deviation budget.** Screen P(code0)−prior ≤60 µW [M026]:
margin **1.9392 µW = 0.538667 µA = 3.34% of raw nominal**. Consumed by
e.g. +17.38 nA/unit bank-only (+6.79% unit current), +6.58% on
ref+fixture only, or +3.34% on all currents. **+5% sensitivity:** raw
60.9638 µW (**FAIL by 0.9638 µW**); excl-fixture 45.481 µW; bank-only
+5% (the λ systematic class estimated in mission025 A2 [E/U]) gives raw
59.4893 µW, margin left 0.5107 µW — before any ref-branch λ error
(Xref_sink Vds≈2.6 V vs fixture diode Vds=Vgs [E/U]), mismatch, or
temperature drift. Nominal arithmetic is therefore not a pass prediction.

**Rules (pre-registered here, before any launch):**
1. **No retrospective subtraction.** The Gate2 observable is the raw
   deck delta including fixture. 43.3152 µW may not be reported as the
   measured delta after seeing raw approach/exceed 60 µW; the Gate0
   in-deck-vs-external declaration (mission026) must match the deck
   actually run (fixture in-deck ⇒ expected +58.0608 nominal, not 43.32).
2. **Fixture is not product.** Product accounting replaces the fixture
   with a real generator (§3): excl-fixture + generator ≈69.3–70.6 µW
   for 1 OTA [E/U], ×3 banks 126.4–127.7 µW, ×6 212.2–213.4 µW
   (decoder/register [U] excluded; bandgap core already powered for
   ADC [M], not incremental). The 60 µW screen is a deck-delta screen,
   not a product power budget — do not conflate, do not move goalposts.
3. **+14−0 is separate.** Bank delta 0 by steering; output sink
   224 nA = 0.8064 µW [P] vs its own ≤10 µW screen. It cancels
   bank/ref/fixture and validates none of them.

## 2. Extractor supply sign/window trace [M files]

Power observable is **not** in the mission020 D extractor
(`extractor020.py` has no power output). Traced definition:
`mission016/chopper/scripts/run016.py:chop_extract` —
`idd_tran_mean_uA = -mean(i(vdd))*1e6` over mask `4T<t<11T`,
T=1220.7031 ns (4.8828–13.4277 µs, 7 cycles, **sample-mean**, not
time-weighted integral; ngspice `i(vdd)` negative when sourcing, hence
the minus sign); `autonomy015/.../run015.py`: `power_tran_mW =
idd_uA·vdd/1000`. Prior nominals: ff125 271.49 µA/0.9774 mW, ffm40
271.60 µA/0.9778 mW [M autonomy015 results]. Deck tran 0–14.6484 µs
contains the window; deck `print i(vdd)` (OP) is not the observable.
Caveats: sample-mean weights dense-timestep regions — identical
sign/window for prior and Gate2 rows is mandatory and must be frozen
before launch; 97 ideal control sources draw no vdd current (decoder
power absent [U]); parent ideal bias sources are inside `i(vdd)` and
cancel in the delta only if unchanged.

## 3. Real bandgap trace + generator proposal

**Real source found [M]:** `project/meter/adc/bandgap.spice`,
`.subckt bandgap vdd vss vref ibp ibn icp1 icn2` — opamp-servoed Brokaw
core, Icore=6.0 µA **PTAT by construction** (Vt·ln8/R1), outputs
12/12/24/18 µA PTAT, Vref≈1.216 V. Measured [M `BANDGAP_LP_RESULTS.md`]:
Vref 1.2162/1.2203/1.2179 V tt/ss/ff @25 °C, tempco ±29 ppm/K
−40…85 °C (125 °C: tt/ff −24/−39, ss +60 ppm/K); ibp 9.45 µA @−40 °C
→14.23 µA @85 °C tt, corner ss 9.96/ff 14.98 µA @25 °C
(resistor-corner dominated). **Direct PTAT mirror tap FAILS the
preserved contract** (4.096 µA ±10%, |ΔI/I|≤5% −40…125 °C [P/U]):
PTAT alone is −21.8% @−40 °C / +33.5% @125 °C vs 25 °C [E]. It is also
absent from the mission026 parent decks (all biases ideal sources,
`nb_trim_i_trace.md` [M]) — tapping it is a deck/product change, not
a fixture relabel.

**Proposal `trim_bias_variant.spice`** (`trim_bias_gen027 vdd vss vref
nb_trim_i dis_trim_b`, separate file, unverified inputs labelled):
micropower servo OTA forces vx=vref (gate load only on hi-Z vref [M/E]),
I_ref=Vref/Rset=1.024 µA [E] (Rset 1187.5 sq ppolyf_u_1k =1.1875 MΩ
tt [E]), PMOS mirror m4→m16 feeds nb_trim_i diode identical to
Xref_sink geometry (w2.2u l7.9u m2) at nominal 4.096 µA [P/E, λ
mismatch U]. Self-biased tail 2.048 µA [E] + weak long-L seed
(current [U], acceptance window 0.05–0.40 µA [P]) breaks all-off state.
Enable/reset: dis_trim_b=0 ⇒ en_b=1 pulls nb_trim_i→vss (no fight with
Xref_off), pb_mir→vdd (legs off), vx→vss (defined state), seed/tail
off, leakage only [E/U]. Startup [P/U]: POR dis=0 until vref valid
(existing POR overshoot retained) → dis=1 → seed/servo lock → ≥100 µs
settle placeholder [P/U] before conversions/relay. Headroom [E/U]:
Xmp_ref Vsd 2.384 V @3.6/1.784 V @3.0, pb_mir≈2.6 V, pair CM 1.216 V;
mirror-load λ systematic [E/U], cascode fallback [P].
Power [E/U]: 7.218–7.568 µA = **25.98–27.24 µW shared** enabled.
Area [E/U]: gate 385.14 µm² (checker) + Rset serpentine ≈5.4k µm²
footprint (scaled from ref_buf 660 sq≈0.003 mm² @w2u [M/E]) ⇒
≈6.5k µm² shared layout [E/U]; Rset dominates, AFE fit already FAILs,
no fit claim. I_ref 2.048/4.096 µA alternatives halve/quarter Rset
area for +1.024/+3.072 µA [E] — owner pick [U].

**Contract status [P/U, preserved unchanged]:** tempco estimate
|ΔI/I|≲1.5% [E: Vref bow + R TC, ppolyf_u_1k TC assumed ~ppolyf_u
−9e-5/K, U] inside 5% *if* assumptions hold; **absolute ±10% NOT
claimed** — Rset corner spread implied by ibp ss/ff ≈−17/+25% [E from
M] needs Rset trim or contract/LSB-range re-derivation [U]. Servo
offset/stability, seed current, λ errors, startup/POR interlock,
mismatch/MC: all [U], falsifiers for a future bounded sim campaign
(separately authorised): (i) I(nb diode) 4.096 µA ±10% and tempco
≤5% tt/ss/ff −40/27/125 °C; (ii) disable: nb_trim_i<50 mV, supply
leakage budget [P]; (iii) startup from POR sequence, no uncontrolled
leg current, settle time; (iv) loop stability/offset; (v) seed window.

## Gaps / not claimed
0 sims: every current above nominal [P] or estimate [E/U]; Gate2 power
screen outcome unmeasured and margin is thin (3.34%); generator is a
proposal, not integrated into any deck (checker fixture expectation
unchanged); decoder power/area [U]; AFE fit, flicker, 20 mV, POR,
foundry DRC retained FAIL/BLOCKED. No push, no zip.
