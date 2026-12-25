# Mission055 layout redo, real schematics — CONDITIONAL_PASS (local only, production HOLD)

2026-12-25 overnight local-only. No push, no ZIP. Mission053 assumed
schematic superseded, its sizing NOT reused (no mission053 dir on disk).
Real sources: OTA I_merge_GH core = 049 `ota_I` plain core (tail24/L1,
in8/L2, fold8/L6, ncasc6/L3, pmir6/L2, pcas8/L2 per side, Wunit10);
comparator comp_latch **t2x2** (050 pick, stage2 tail m=2, all else
048 sizing); bandgap **casc22** (052: ota_big_hdrm servo in48/L2 +
bias_gen_lp2 + cascoded mirrors); **bias049** MOS (049). GF180MCU,
-40..+105C gates unchanged, none relaxed.

## Tools restored/checked
KLayout 0.30.14 binary restored (apt-download debs extracted to
/tmp/syslibs, no install: libgit2/ruby3.2/pulse/http-parser/ssh2/mbedtls;
Qt5 from ~/workspace/tools/klayout030-venv, python klayout.db OK).
Magic 8.3.715 restored (libGLU/OpenGL debs to /tmp/syslibs, headless
-dnull). netgen 1.5.336 available. ngspice-42 present. Foundry decks:
gf180mcuD variant D deep DRC + LVS (11K/5LM, mim B/2, poly_res 1k).

## Layout drawn (gen055.py, unit finger W10, ABBA paired rows, end
dummies, per-row tap/guard rails, M2 stubs/M3 buses/M4 trunks)
| block | bbox um | area um2 | fingers | DRC core | DRC fill | LVS |
|---|---|---:|---:|---|---|---|
| OTA I core | 128.7x139.2 | 17,915 | 110 | 7 density-only | 1x M1.4 | PASS |
| Comparator t2x2 | 82.5x125.2 | 10,329 | 47 | 9 density-only | **0 SUCCESS** | PASS |
| bias049 MOS | 53.0x76.2 | 4,039 | 16 | 7 density-only | **0 SUCCESS** | PASS |
| BG casc22 MOS | 229.8x301.3 | 69,239 | 268 | 10 density-only | **0 SUCCESS** | PASS |

Zero geometry/via/contact/well violations in every core DRC; all
violations are die-level density (DCF/M*.4/MT.3/PL.8 poly-min) cured
by fill except OTA M1 density 29.57% (M1.4 retained; DM1 pitch 6.6
attempt gave 505x DM1.2b, reverted — evidence in checkpoint only).
LVS PASS = vs as-laid augmented schematic (dummies incl., bulk as
laid), interconnect proof only, NOT manufacturability of the
as-simulated schematic. Netgen cross-check comparator: "Netlists
match uniquely", property errors AS/AD/PS/PD only.
Areas are drawn row/trunk geometry, NOT optimised floorplan: comp/bias
are sparse (row pitch + east trunk street dominate); do not cite as
block PPA. OTA 17,915 vs 042 core 17,310 (row pitch by net count).

## Bulk discrepancies retained (layout bulk != schematic bulk)
OTA NCASC bulk=vss (schem nd1c/nd2c, as 042-044); comp T2/NB/NA
bulk=vss (schem nsw2/nt2/nt2 — DNWELL isolation not drawn); BG servo
NCASC bulk=vss (schem s_nd1/s_nd2); BG cascode-mirror row shared
nwell tap=vdd (schem bulk=d1/d2/d3/d6/d7/d8/nbref per device).
Electrical rerun under as-laid bulk NOT done except OTA AC below
(schematic bulk). Adoption needs bulk decision + rerun (042 §4 path).

## NOT drawn (labelled, area bounds)
- OTA chop/trim/Cnb10pF/bias-R: as 044 (aux geometry drawn there,
  unrouted; bias-R+Cnb do not fit 18.7k keepout — decision retained).
- bias049 Rnb 90k, Cnb 10pF, master-current fixtures (bandgap-fed).
- BG PNP 10x pnp_10x10, all resistors, Cpg50pF, Cvref100pF, trim.
  Resistor lengths total ~53,095um incl R2 1,269um (XRseed 40,000um
  alone): serpentine bound ~138k um2 @pitch2.6 (~34k excl. seed).
  **casc22 as-schematised is not floorplannable compactly** — seed
  resistor + servo in48 pair dominate; pseudo-R/seed redesign and
  Cpg/Cvref area are P0 before any BG floorplan claim. BG MOS-only
  69,239 um2 is a lower bound, not BG area.

## Cap-PEX (Magic, cthresh 0.1, named-net both-sides) + post-layout subset
Magic totals: OTA 734fF/834 caps, comp 410/411, bias 153/120,
BG 2,001/2,081 (pex_caps.json). No RC extraction (044 BLOCKED stands).
- OTA follower AC, Cl3p, caps-to-vss: tt27 gain106.7dB UGB10.35MHz
  PM55.5 base=PEX (grid-limited, dec50); ss105 105.9dB, UGB
  9.01->8.60MHz (-4.5%), PM55.0->56.2 with PEX. PASS vs pref
  PM>=35/UGB>=8, margin thin ss105.
- Comparator ss-40 Vid1mV delay base 220ns (050 t2x2: 240ns, deck
  timing differs). Caps-to-vss PEX gives 138ns — **artefact, method
  invalid for latch/tail nodes, NOT_QUALIFIED**; real coupling-cap
  extraction needed. Correct decision both.
- BG/bias post-layout sim NOT_RUN (caps reported only).

## Retained FAIL / NOT_QUALIFIED
OTA fill M1.4; bulk discrepancies above; BG resistor/PNP/Cpg/Cvref
not drawn + area bound; comp post-layout delay; RC PEX; EM/IR
(0.6um trunks connectivity-proof only); guard rings beyond tap rails;
matching verification beyond ABBA placement; window/CMP + die
density; aux routing/LVS (044); all schematic FAILs from
044/048/049/050/052 unchanged (PSRR ss, ripple, BG noise/ripple/
trim-TC, Int2 ff offset, LDO, 20mV referral). Production HOLD.

## Files
gen055.py, klayout055.sh, run_verify055.sh, postlayout055.py,
{ota,comp,bias,bg}055{,_fill}.gds, *_schem_augmented.spice,
info_*.json, drc_*.lyrdb, lvs_*.lvsdb, extracted_*.cir,
magic_pex/, pex_caps.json, postlayout_results.json, decks/ logs/
raw/, src/ (real schematic copies), MANIFEST.sha256.
Next: (1) bulk decisions + as-laid-bulk electrical rerun;
(2) BG seed-R/Cpg/Cvref redesign before floorplan; (3) comp coupling
PEX; (4) OTA aux routing vs frozen aux schematic; (5) compaction
pass comp/bias. No push/ZIP (parent).
