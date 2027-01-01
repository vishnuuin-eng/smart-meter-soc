# Mission167 sub-task B — Density-fill candidate design (prep only)

Date: 2027-01-01. Scope: research/prep only. No GDS edited, no DRC run,
no push. Input: `mission166_lvs_audit/analog166_routed.gds`, top
`ANALOG166`, DRC 146 = DCF 110 (DCF.1a 109 + DCF.1b 1) + 36 other,
antenna 0, LVS match. Candidate only — production HOLD, 0 blocks fully
qualified, staged local.

**Plain verdict:** reuse the Mission141 cautious policy, but generate
once at assembly level (routing is now frozen, so routed metal itself
is the keepout; no routing reserve). That should clear DCF.1b and
PL.8 over the assembly envelope and cut DCF.1a hard, but it cannot —
and should not try to — clear M1.4–M5.4/MT.3 inside the analog
assembly: even placing *every* cautious metal tile reaches only
M1 9.5 / M2 7.4 / M3 11.2 / M4 20.8 / M5 18.6% of the envelope
(estimate below). Those are die-global rules; the balance must come
from aggressive fill outside analog/clock at die integration, exactly
as Mission141 concluded. Note the 36 "geometry/other" in Mission166
includes 7 global-density items (PL.8, M1.4–M5.4, MT.3); true
geometry is 29. Broad density-class total is 117, not 110.

## 1. What the GF180 deck actually checks (read from source)

Deck: `~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc`
loads `rule_decks/*.rb`; density logic is in `rule_decks/density.rb`,
dummy spacing in `dummy_comp.rb` / `dummy_poly2.rb` / `dummy_metal.rb` /
`dummy_exclude.rb`, layer/datatype mapping in `generic_layers.rb`.
Mission166 ran `variant=D` = 5LM, metal_top 11K, MIM option B
(`options.rb`), so M5 is the top metal.

### No sliding window
There is **no window/local density rule** in this open deck. Density is:
(a) one local COMP-gap rule (DCF.1a), and (b) global ratios over
`chip_area = extent.sized(0).area`, i.e. the bounding-box rectangle of
everything in the top cell. For ANALOG166 that is
2448.5 × 860.52 µm = 2,106,983 µm² (matches `drc166.log` "Total area").
Consequences: fill must stay inside the current bbox or it enlarges
the denominator; at die level the denominator becomes the die extent
(3.3 × 3.3 mm = 10.89 mm²), so assembly-envelope ratios are a proxy,
not the signoff number. Foundry DRM dummy guidelines (deck comments
cite DRM §10.3/13.0 and drm_10_08) are not in this deck — local-window
density and dummy size limits may exist there; do not claim signoff
from this deck alone.

### Global targets (density.rb; drawn + dummy both count)
`generic_layers.rb` defines each counted layer as drawn (datatype 0)
+ dummy (datatype 4): COMP 22/0+22/4, POLY2 30/0+30/4,
M1 34, M2 36, M3 42, M4 46, M5 81 (all /0 + /4). BLK datatype 5 and
labels datatype 10 do **not** count.

| Rule | Layer counted | Requirement (code) | ANALOG166 now |
|---|---|---|---|
| DCF.1b | COMP+dummy COMP | ≥ 25% | 13.59% |
| DCF.1d | COMP+dummy COMP | ≤ 70% | 13.59% (no risk) |
| PL.8 | POLY2+dummy POLY2 | ≥ 14% (flags if <14) | 9.48% |
| M1.4–M5.4 | each metal+its dummy | > 30% text; flags if <30 | 5.77 / 2.74 / 5.10 / 14.14 / 12.93% |
| MT.3 | top metal = M5 at 5LM | > 30%; flags if <30 | 12.94% — exact duplicate of M5.4 (same ratio in log) |

### DCF.1a — the local rule (109 of the 110)
```
keepout = NDMY(111/5) + RES_MK(110/5) + PAD(37/0) + IND_MK(151/5)
        + NWELL ring ±1µm + DNWELL ring ±2µm + LVPWELL ring ±1µm
        + DUALGATE ring ±1µm
violation = (extent − (COMP + dummy COMP) − keepout).sized(−10µm).sized(+10µm)
```
i.e. any COMP-free void that still contains a point ≥10 µm from all
COMP/dummy-COMP/keepout (roughly, a >20 µm-wide gap) is flagged as one
polygon. RES_MK areas are exempt; **CAP_MK areas are not** — this
matters below. 109 polygons in Mission166 (103 inside block bboxes,
6 in channels per its classifier).

### Dummy spacing rules the fill must obey
- Dummy COMP (22/4): DCF.2b dummy–dummy ≥1.9; DCF.4 to circuit COMP
  ≥3.5; DCF.5 to drawn POLY2 ≥1.5; DCF.6a/b/c/d to NWELL/DNWELL/
  LVPWELL/DUALGATE boundary ≥1.3/4.0/1.3/1.3; DCF.8a to RES_MK ≥3.5;
  DCF.11a to NDMY ≥3.5; DCF.12 to IND_MK ≥3.0. (µm, euclidian)
- Dummy POLY2 (30/4): DPF.1 must cover a dummy COMP
  (`poly2_dummy.not_covering(comp_dummy)` flags); DPF.2b ≥1.1;
  DPF.4 to COMP ≥3.2; DPF.5 to drawn POLY2 ≥5.0; DPF.6a–d well
  boundaries ≥1/2/1/1; DPF.8 to RES_MK ≥19.7; DPF.9 to PAD ≥6.7;
  DPF.11 to NDMY ≥29.7; DPF.14 IND_MK ≥3; DPF.16 MTPMARK ≥3;
  DPF.19 PMNDMY ≥8.
- Dummy metal Mx/4: DMx.2b dummy–dummy ≥0.98; DMx.3 to same-layer
  circuit metal ≥2.0; DMx.8 ≥6.0 to FuseTop(75/0)/POLYFUSE/
  FUSEWINDOW_D/PMNDMY(152/5)/MTPMARK/OTP_MK. Adjacent-layer dummy
  rules (DM.4–7, DPF.12/13) are **commented out** in the deck —
  Mission141's 0.5 µm adjacent keepout is our own stricter policy.
- No minimum/maximum dummy tile size rule exists in this deck
  (no DCF.2a/DM.2a/DPF.2a). Keep Mission141's proven tile sizes anyway.
- Exclusion markers: NDMY 111/5 exempts DCF.1a but DE.2 min size
  0.8 µm, DE.3 max 15,000 µm² (if larger, no two sides >80 µm),
  DE.4 NDMY–NDMY space ≥20 µm, plus DCF.11a/DPF.11 above — so NDMY
  over a whole block is not legal/practical; small sensitive patches
  only. PMNDMY 152/5 pushes metal dummy ≥6 / poly dummy ≥8 away but
  does not exempt DCF.1a and its area still counts in global ratios.

## 2. Mission141 policy (found: `recovery/mission141_density_fill/`)

`fill141.py` + `REPORT.md`. Per-block candidate fill on pre-150 block
versions (PGA134/BIAS134/LDO140, CLK unrotated) — reuse parameters,
not its GDS. Policy: dummy datatype 4 only (COMP 22/4, POLY 30/4,
M1–M5 34/36/42/46/81 /4), no circuit geometry changed, LVS 9/9.
Metal dummy 2.6×2.6 µm, pitch 4.2, skew 0.9, per-layer origin offset
0.9·i; ≥2.5 µm to same-layer circuit metal (CLK ≥3.5), ≥0.5 µm to
adjacent-layer circuit metal (zero vertical overlap, verified 0 µm²
all blocks), ≥6 µm FuseTop, ≥2 µm CAP_MK/RES_MK, M1 also ≥1.5 µm
POLY. COMP dummy 4×4, pitch 6.8, skew 1.45, not subsampled; ≥4 µm
circuit COMP, ≥2 µm POLY, well-boundary ring ±2 µm excluded,
≥4 µm RES_MK, ≥3 µm CAP_MK/BJT/diode markers. POLY dummy 6×6 centred
on a selected 4×4 COMP dummy (DPF.1), ≥4.5 COMP / ≥6.5 POLY /
≥21 RES_MK / ≥6 CAP_MK / ≥3 M1,M2, dummy–dummy pitch enforced ≥7.2
in one axis. No fill within 10 µm of clock labels, 7 µm of sensitive
labels. Proxy targets COMP ≥27 / POLY ≥15.5 / metals ≥32% with
even subsampling above target. Routing reserve (12 µm perimeter,
15 µm CLK, 8/10 µm pin-escape corridors, BLK datatype-5 markers) —
**drop this at assembly**: routing is done (Mission166), reserve
would only recreate DCF.1a voids. Gaps in 141 vs deck, to fix in 167:
no DNWELL handling (absent in ANALOG166 — verified, also no DUALGATE,
NDMY, PMNDMY, PAD, IND_MK, MTP/OTP markers, and no existing datatype-4
dummy anywhere), no DM.8 markers beyond FuseTop, CAP_MK keepout is
own-policy (no deck rule for dummy COMP vs CAP_MK). 141 residuals were
all density-class except pre-existing BIAS MT.2a; per-block DCF.1a
after fill: BG 36, LDO 12, CLK 11, PGA 9, INT2 4, INT1 2, others 1
(total 77, with routing reserve excluded from fill). Magic PEX is
blind to datatype-4 dummy — no fill-coupling PEX claim; mitigation is
zero adjacent overlap + spacing, signoff dummy-aware RC still owed.

## 3. Proposed Mission167 candidate generation parameters

Generate once in top cell `ANALOG166` (do not modify block cells;
keeps LVS hierarchy/pins untouched), on a copy of the Mission166 GDS.
Deterministic origins; floating dummy only — no vias/contacts, no
implant layers over dummy COMP (as 141; flag for foundry-fill review).

**Frame:** envelope inset 3 µm, south stub strip excluded:
x ∈ [3, 2445.5], y ∈ [2, 842.2] µm. This includes the empty east
strip (x≈2346–2445, east of BG) and north strip (y≈720–842 over
AFE/BG) — least sensitive, big DCF.1a/coverage win, but **assumption
to confirm**: if those strips are reserved for die-level
routing/pads/digital, fill there is candidate-only and must be
regenerated at die integration; excluding them will drop COMP below
the estimate and possibly below 25%.

**Label keepouts (all dummy layers):** boxes around ANALOG166 top
labels (159 labels): clock nets ±10 µm (regex CLK|PHI|CHBR|CHN|CHI|
CHV|_CH|CH_|BG_ck|BG_ph|BG_bch|BG_sch|COMP_CLK — 46 label points),
sensitive ±7 µm (VREF|VCM|VIN|INP|_PAD|NB_|PB_|POR_|BO_VALID|
BG_ib|BG_ic — 32 points). Keepout area in frame ≈10.2k µm² (0.5%).

**Clock zone (extra metal caution):** CLK134 bbox
(1037.1, 330.1)–(1430.0, 422.6) expanded 10 µm, plus fanout channel
x 1430–1465, y 330–430 (PHI1/1B/2/2B, CHBR, COMP_CLK labels there):
metal dummy same-layer keepout 3.5 µm (vs 2.5) and adjacent-layer
1.0 µm (vs 0.5) inside zone. BG interior keeps 141 parameters
(BG shield/AVSS routing is circuit metal, already a keepout).

| Layer | Tile / pitch / skew (µm) | Keepouts (µm) | Selection |
|---|---|---|---|
| DCOMP 22/4 | 4.0 / 6.8 / 1.45, origin (3,2) | COMP 4.0, POLY 2.0, RES_MK 4.0, CAP_MK 3.0*, DIODE/BJT/LVS_BJT markers 3.0, NWELL/LVPWELL ring ±2, labels; add DNWELL ring ±4, NDMY 3.5, IND_MK 3.0 for die reuse | all tiles, no subsample |
| DPOLY 30/4 | 6.0 centred on DCOMP tile (offset −1,−1), pitch ≥7.2 one axis | COMP 4.5, POLY 6.5, RES_MK 21, CAP_MK 6, M1/M2 3.0, well ring ±2, labels; add PAD 6.7, NDMY 29.7, PMNDMY 8 | subsample evenly to 15.5% envelope |
| DM1–DM5 /4 | 2.6 / 4.2 / 0.9, origin offset 0.9·i per layer | same-layer 2.5 (clock zone 3.5), adjacent-layer 0.5 (clock zone 1.0), FuseTop 6.0, CAP_MK 2.0, RES_MK 2.0, labels; DM1 also POLY 1.5; add PMNDMY/MTP/OTP 6.0 | all tiles (candidates ≪ 32% cap; keep cap as guard) |

Dummy–dummy gaps by construction: COMP 2.8 (>1.9), POLY ≥1.2 (>1.1),
metal 1.6 (>0.98). No BLK markers (routing frozen; BLK does not count
toward density). No fill outside frame — bbox/denominator unchanged.

\* CAP_MK decision (see §5): 3.0 µm is own-policy, not deck.

## 4. In-memory estimate (tile counting only — no GDS, no DRC)

Adapted 141 geometry run over ANALOG166 regions in memory
(clock-zone 3.5/1.0 not applied, so metal counts are a slight
overestimate; CLK zone is 1.7% of envelope):

| Layer | Now | Tiles placed | After (envelope) | Deck target | Verdict |
|---|---|---|---|---|---|
| COMP | 13.59% | 15,163 DCOMP | **25.10%** | ≥25 (DCF.1b) | pass, thin margin |
| COMP alt: CAP_MK keepout 0 | 13.59% | 19,900 DCOMP | 28.70% | ≥25 | pass with margin |
| POLY | 9.48% | 3,520 DPOLY (all candidates) | **15.50%** | ≥14 (PL.8) | pass |
| M1 | 5.77% | 11,509 | 9.46% | >30 | die-level |
| M2 | 2.74% | 14,400 | 7.36% | >30 | die-level |
| M3 | 5.10% | 18,896 | 11.16% | >30 | die-level |
| M4 | 14.14% | 20,806 | 20.82% | >30 | die-level |
| M5/MT | 12.94% | 17,670 | 18.61% | >30 | die-level |

Allowed area after keepouts is only 43–64% of envelope per layer and
the 2.6/4.2 tile array covers ≈40% of allowed area, so cautious metal
fill mathematically cannot reach 30% in the assembly. Do not relax
analog/clock keepouts chasing M1.4–M5.4 here.

**Die-level balance** (die 10.89 mm², assembly envelope 2.107 mm² =
19.3%, rest 8.783 mm²): with assembly at the estimate above, the rest
of die (digital/SRAM/pads/empty) must average COMP 25.0%, POLY 13.6%,
M1 34.9%, M2 35.4%, M3 34.5%, M4 32.2%, M5 32.7% to hit deck minima
(add ≈2.5 pts each for a 32% metal proxy target). Whether routed
digital + SRAM macros + aggressive outside-analog fill (deck-minimum
keepouts: same-layer 2.0, no adjacent keepout; larger tiles only if
DRM dummy guidelines allow) can average ~35% M1/M2 is **unproven** —
needs a die-level density audit; Mission141 estimated a similar
33–34% requirement. This is the real density-closure risk, not the
analog assembly.

## 5. DCF.1a residual expectation and two-pass plan

Pass 1 (parameters above) fills channels and empty strips that 141
reserved, so DCF.1a should fall well below both 109 and 141's
per-block total of 77 — but zero is not expected: voids >20 µm remain
where own-policy keepouts exclude DCOMP over large MIM cap arrays
(CAP_MK = 11.3% of envelope, FuseTop 10.7%; CAP_MK is not DCF.1a-
exempt), merged label-keepout boxes, and well-ring crossings.
Recommended: **pass 2 targeted only inside residual DCF.1a polygons**
(from the parent's DRC run), relaxing own-policy keepouts toward —
never below — deck minima, in this order: (1) CAP_MK 3.0→0 for DCOMP
only (no deck rule; FEOL dummy under M4/FUSETOP MIM plate — coupling/
matching review owed, keep metal-dummy FuseTop 6.0 untouched);
(2) second DCOMP grid offset half-pitch (3.4, 3.4) in residual voids;
(3) COMP 4.0→3.5, POLY 2.0→1.5, RES_MK 4.0→3.5, well ring ±2→±1
(deck exemption width), BJT/diode marker 3.0→1.5; (4) label keepout
shrink 10/7→5/3.5 µm only where residual touches it and net is not
PGA-input/VREF/VCM. If a residual sits over a spot where fill is
genuinely unacceptable (e.g. PGA input pair), use a small NDMY patch
within DE.2/3/4 limits instead of fill. COMP margin: pass 1 alone
gives 25.10% — too thin vs frame-strip assumption; pass 2 / CAP_MK
relaxation should target ≥27% envelope (141 proxy) before calling
DCF.1b closed at assembly level.

## 6. Acceptance checks for the generated candidate (parent to run)

1. Coverage ratios from DRC log vs §4 estimate; DCF.1b and PL.8 pass
   over envelope, COMP ≥27% after pass 2.
2. DCF.1a count reported honestly (target 0 after pass 2; any residual
   listed by location/cause). M1.4–M5.4/MT.3 expected to remain 1
   each at assembly level — die-global, not a fill failure.
3. No new dummy-spacing violations (DCF.2b/4/5/6a–d/8a/11a/12,
   DPF.1/2b/4/5/6/8, DM1–5.2b/3/8); true geometry 29 unchanged;
   antenna 0; polygon short check 0; LVS still match (datatype 4
   ignored by extraction, per 141 9/9 — verify, don't assume).
4. Adjacent-layer dummy/circuit overlap audit = 0 µm² per metal layer
   (141 method); tile counts vs estimate; bbox unchanged.
5. Honest limits retained: fill coupling not PEX-measured (Magic blind
   to datatype 4), dummy-aware signoff RC/EM/IR owed, DRM window/size
   rules unverified, east/north strip fill regenerable at die
   integration, rail/mapping decisions unchanged. No push without
   owner direction.
