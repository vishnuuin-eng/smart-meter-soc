# CP007 — Digital freeze decision prep + EDA (KLayout/Magic) review

2026-12-20. Inputs: `cp006_freeze_a0/` (candidate aggregate
`7ed375ae…b166f`, 33 files, `OWNER_CONFIRMATION_FORM.md` unsigned,
A0 plan 240 min cap / DRT iters 2 / early-stop) and
`cp006_env_security/` (KLayout 0.30.9 .deb pinned SHA `a5e50f19…`,
approval-gated install/verify/rollback scripts).
Scope honoured: **form NOT signed, A0 NOT launched, no privileged
install, no RTL modified, no git push.** Recommendations below are
unsigned advice for the owner decision; nothing here is signoff,
production, compliance or tapeout evidence. Logs in `logs/`.

## 1. Verdict table

| # | Item | Verdict |
|---|---|---|
| 1 | Freeze hashes still match (33/33 + CP005 manifest 67/67, aggregate recomputed) | **PASS** (measured CP007) |
| 2 | Owner confirmation form state | **BLOCKED — unsigned** (no `OWNER DECISION: CONFIRM` line; A0 launch prohibited) |
| 3 | A0 preflight dry-run (240 min cap, DRT 12→2, early-stop) | **PASS dry-run; launch BLOCKED** on owner gate |
| 4 | Security disposition recommendation | **Prepared** (§2.1) — owner decision pending |
| 5 | ADC-interface disposition recommendation | **Prepared** (§2.2) — owner decision pending |
| 6 | Switch-interface disposition recommendation | **Prepared** (§2.3) — owner decision pending |
| 7 | KLayout pinned package re-verified (fresh download to /tmp, SHA, metadata) | **PASS** |
| 8 | KLayout install simulate (`apt-get -s`, no install) | **PASS** — 1 upgraded, 0 new, 0 removed |
| 9 | Install/verify/rollback script gates (syntax, no-approval refusal) | **PASS** with review notes (§3.3) |
| 10 | KLayout foundry DRC (D-05) | **BLOCKED** — still 0.28.16; install approval-gated, not executed |
| 11 | Magic functionality preserved (workspace 8.3.715, functional DRC+extract) | **PASS** (measured CP007) |
| 12 | PD evidence preserved (cap_array artifacts hashed, untouched) | **PASS** |
| 13 | Routing convergence (D-02/D-25) | **FAIL/NOT_STARTED** unchanged (259@iter4 stale netlist; 231 UNVERIFIED, neither cited) |
| 14 | Production security (D-09/D-20/D-29) | **FAIL** unchanged |
| 15 | ADC SNDR ≥85 dB incl. flicker (D-30) | **FAIL** unchanged (80.5 dB median predicted @201 mV; 20 mV FAIL retained) |

## 2. RTL freeze decision — recommended dispositions (unsigned)

Overall recommendation: **the candidate is confirm-ready if the owner
accepts the three dispositions below as written** (integrity-only
security scope, analog-only ADC mitigation, frozen switch-interface
contract). If any one is rejected — production-intent silicon,
worst-case flicker-corner guarantee, or a switch topology needing new
clock phases — the correct decision is **DEFER / new candidate**, not
signing with exceptions. Signing still ≠ signoff: D-02, D-05, D-11,
D-30, D-06 and production-security FAIL remain open either way, and
the 85 dB SNDR spec is not relaxed by signing.

### 2.1 Security (D-09/D-20/D-29) — recommend: explicit "integrity-only" scope for this freeze

- **Recommendation:** tick *"first silicon explicitly integrity-only,
  production security FAIL accepted for this freeze"*; ROM root-of-trust
  remains the provisional production preference for the **next**
  candidate/respin, eFuse stays a conditional complement, Ed25519
  stays not-ready (3–6 KB est. vs 1,666 B reserve, shortfall
  1,334–4,334 B). Interim firmware-only AES-CMAC state authentication
  (HW AES already in RTL, ~0.3–0.6 KB imem [estimate]) may proceed
  without invalidating the freeze; CRC32 boot/overlay must be
  documented as corruption detection, never authentication.
- **Rationale:** A0's purpose is first current-netlist routing
  evidence (D-02 is on the critical path and the netlist is already
  stale, D-25). The security path is not yet scoped enough to freeze
  against: no mask-ROM macro exists in the open PDK libraries
  (custom ROM layout feasibility TBD), eFuse is 5 V vs the 3.3 V die
  and unqualified, and either changes RTL/macro set/floorplan —
  waiting for them blocks routing evidence indefinitely, while
  routing geography learned now largely transfers to a respin.
- **Flip condition:** if this candidate is intended as production
  tapeout rather than engineering/first silicon, do **not** sign —
  ROM feasibility + provisioning design (D-29, 13 overlay images)
  must come first and will create a new candidate. Integrity-only
  silicon must not be sold/deployed as authenticated metering.

### 2.2 ADC interface (D-30/D-01 residual/D-31) — recommend: analog-only mitigation, digital interface frozen

- **Recommendation:** tick *"analog-only mitigation (no RTL change;
  keepout/power impact accepted)"* with the CP006 candidate (NMOS fold
  W&L×4, 50/2→200/8 per side) taken into analog re-qualification, and
  record the flicker-corner policy explicitly: **size/qualify against
  the PDK as-extracted corner (`fnoicor=0`) with margin, pursue
  PDK/silicon correlation, and carry the `fnoicor=1` worst case as a
  recorded residual risk** — not as a guaranteed corner. No chopping,
  auto-zero or other RTL-changing mitigation in this freeze; the
  digital ADC interface (`adc_timing` phases, comp clocks, latch_en,
  dither, CIC/droop) is frozen as-is.
- **Rationale:** fold×4 predicts 87.4 dB median, 32/32 @201 mV tt
  (87.1 dB, 29/32 ss), SC settling unchanged, +0.024 mW/OTA, OTA gate
  area 2,240→5,240 µm² — small against the 0.33 mm² south keepout
  [estimate; layout not yet done] and zero digital RTL impact, so it
  does not invalidate the candidate or A0. Conversely **no sizing
  variant tested reaches 85 dB at `fnoicor=1`** (fold×4: 78.5 dB;
  best variant 81.5 dB with settling error), so demanding a
  worst-case-corner guarantee today forces an architecture/re-spec
  decision, not a resize. The 20 mV FAIL and the ~102 mV descriptive
  85 dB crossing (dynamic-range/amplitude freeze) and unquantified
  supply noise (D-31) remain open analog/product items; none requires
  an RTL interface change unless the DAC-reference redesign grows
  digital control — that would be a new candidate.
- **Flip condition:** if the owner requires `fnoicor=1` compliance or
  chooses chopping/auto-zero, defer signing; both change the design
  basis (chopping changes RTL clocking/demod).

### 2.3 Switch interface (D-27) — recommend: freeze the timing contract, design switches inside it

- **Recommendation:** tick *"analog interface freeze accepted"* against
  this explicit contract from `rtl/adc_timing.v` (mclk = 16·fs,
  slot 76.29 ns @ fs 819.2 kHz): phi1 slots 0–6, phi2 slots 8–14
  (534 ns each, 1-slot/76 ns dead time each side, registered
  glitch-free decode), `comp_clk1n = ~phi2`, comp_clk2 slots 9–13,
  latch_en slot 13, bit_valid slot 15, park state
  phi1=phi2=clk2=en=0/clk1n=1 on disable/reset. Sampling-switch +
  level-shifter design (currently NOT_STARTED; sims used ideal
  ron=20 Ω) must fit inside these phases and margins (ss comparator
  decision 226 ns vs latch_en at +381 ns, 155 ns margin; latch falls
  a full slot before phi2/clk2, tolerating level-shifter skew).
  Before signing, analog confirms the chosen switch topology
  (e.g. transmission-gate vs bootstrapped) needs **no** complementary,
  early or boosted clock phases beyond phi1/phi2 as generated.
- **Rationale:** phase widths and stagger margins are generous
  relative to switch/level-shifter delays in this node [estimate —
  to be replaced by extracted switch sims at block qualification],
  and the staggered-edge scheme was chosen precisely so no two edges
  coincide except phi2 rise / clk1n fall. Freezing the contract lets
  A0 proceed while switch design/qualification continues as an
  analog block task inside the keepout.
- **Flip condition:** any need for extra phases, non-overlap retiming
  or clock boosting generated digitally = RTL change = new candidate;
  defer signing until the topology check above is answered.

### 2.4 Non-blocking item and A0 terms (unchanged)

- Creep-Q (D-28): recommend applying the firmware symmetric-gate
  patch + test-oracle update; firmware-only, does not block freeze
  either way.
- A0 terms kept exactly as planned: **240 min hard wall-clock cap**
  (15/105/60/45/15 stage caps), single recorded diff
  `DRT_OPT_ITERS 12→2`, early-stop on hash/env failure, GRT
  congestion ≠0, iter1 ≥ iter0, cap exceeded, crash/restart (no
  auto-resume), disk guard; evidence.json per template. **A1–A4
  remain conditional on A0 geography and separately authorized** —
  signing the freeze/A0 does not authorize them. A0 was not launched
  in CP007.

## 3. EDA review — KLayout 0.30 package/scripts (dry-run/simulate only)

### 3.1 Package re-verification (measured CP007, /tmp inspection only)

Fresh download of `klayout_0.30.9-1_amd64.deb` from klayout.org to
`/tmp` (first transfer closed early, resumed with `curl -C -`;
65,930,292 B, matching CP006): **SHA256 pin
`a5e50f194edc6893caa26b0b76764a9c2b3ab4a9f8fa5a9ca0fe471381d702eb`
verified OK**. Metadata: Package klayout, Version 0.30.9-1, amd64,
Installed-Size 220152 KiB (~215 MiB vs current 175247 KiB),
Depends exactly as recorded in CP006 (Qt5 5.15.13 set, zlib1g,
libgit2-1.7, libruby3.2, python3/libpython3.12 ≥3.12.3,
libstdc++6 ≥14, libc6 ≥2.39). Contents: 320 entries, only
`/usr/bin` (klayout + 12 `strm*` tools), `/usr/lib/klayout`
(versioned plugin .so), `/usr/share`; **no /etc files, no systemd
units, no setuid binaries, no conffiles**; maintainer scripts are
only the dh_installmenu `update-menus` stanza (postinst/postrm,
no-op if update-menus absent). Trust anchor is the pinned SHA over
HTTPS (no package signature); pin provenance is the CP006
first download — on any future mismatch, stop and re-inspect, never
update the pin blindly (script already aborts on mismatch).

### 3.2 System effects (simulated, not executed)

`apt-get -s install --no-install-recommends <deb>` on today's VM
(Ubuntu 24.04.5 noble, amd64): **`1 upgraded, 0 newly installed,
0 to remove`, 192 not upgraded** — every Depends already satisfied,
so the approved install would be a single-package upgrade
0.28.16-0ubuntu0.24.04.1 → 0.30.9-1, replacing `/usr/bin/klayout`,
the `strm*` tools and `/usr/lib/klayout` plugins; root overlay has
6.8 GB free vs ~215 MiB installed size. No dependency, libGLU, ruby
or python changes, so **workspace Magic, the PDK, firmware and all
workspace tools are untouched** by construction. Caveats: (i) after a
VM restart wipes the apt layer this simulate result may not hold —
the script re-simulates and the full-tier restore remains
`cp002/eda/scripts/restore_apt_layer.sh --full`; (ii) the apt layer
is non-persistent, so this is a per-restart restore, not permanent;
(iii) rollback simulate from current state is a no-op (already
0.28.16) and `apt-get -s remove klayout` removes only klayout —
the true 0.30→0.28 downgrade path is therefore **untested until
0.30 is installed**, though absence of conffiles makes it low-risk.

### 3.3 Script review (gates measured; code read)

Measured: `bash -n` PASS ×3; install/rollback without
`--i-approve-apt` exit 3 (BLOCKED) incl. `--remove`; unknown arg
exit 2; `verify_klayout030.sh` on 0.28.16 reports BLOCKED and exits
1 without re-running the crashing deck. No privileged command was
executed in CP007. Review notes (none blocking approval; fix
opportunistically, do not silently edit approval-gated scripts):

1. Install simulate gate enforces only "no removals"; the header
   claim "aborts beyond klayout + Depends closure" is not coded —
   if deps were missing, apt would install the closure from system
   sources (incl. the cogentco mirror known to hang via proxy;
   bounded by `timeout 600`). Acceptable, but the comment overstates
   the gate.
2. Download reliability: `curl --retry 3 -C -` on a fresh file did
   not survive the transfer-closed failure observed in CP007 manual
   download (needed a resumed second invocation). Failure mode is
   safe (set -e abort, SHA check), but a resume-retry loop would
   make the approved run one-shot.
3. If post-install verify fails, the package stays installed
   (script exits nonzero); recovery is the approval-gated rollback
   — stated behaviour, owner should expect it.
4. Rollback uses a temporary azure-only sources file (system sources
   never edited) but apt lists land in the default
   `/var/lib/apt/lists`, so later apt operations see azure-only
   lists until the next update — benign and reversible. Rollback
   has no simulate gate or pre-state snapshot (install has both).
5. Verify's version gate (`*" 0.3"*`) and single-cell deck test
   (cap_array, 180 s, non-empty .lyrdb) are adequate for D-05
   closure of the deck-runs question; analog DRC must still be
   re-run under 0.30 before citing KLayout evidence — Magic PASS
   does not transfer.

**Verdict: package + scripts PASS review; install remains BLOCKED
on explicit owner approval** (`install_klayout030.sh
--i-approve-apt`), after which acceptance is `klayout -v` →
0.30.9 plus `verify_klayout030.sh` exit 0.

## 4. Magic / PD evidence preservation (measured CP007)

- Workspace Magic resolved `/home/hatch/workspace/tools/magic/bin/magic`,
  **version 8.3.715** (system 8.3.105 present but NOT qualified, never
  selected); `tclmagic.so` ldd clean (libGLU.so.1 present — apt-layer
  dep, re-check after every VM restart).
- `cp005_eda/qualify_env.sh`: **CONDITIONAL_PASS** — PDK gf180mcuD
  rev `354ca965…` symlink+SOURCES verified, Magic functional
  DRC+extract primitive PASS (Total DRC errors: 0), netgen LVS
  functional PASS, pip klayout-db 0.30.14 import PASS (geometry
  only), KLayout foundry deck BLOCKED on 0.28.16; embedded
  `env_check.sh` full: all PASS except klayout-drc FAIL as expected.
- PD evidence untouched and hashed for the record:
  `adc/layout/cap_array.gds` sha256 `a583ef4a…b548f`,
  `cap_array.mag` `073ce141…ff29fe1c`,
  `cap_array_extracted.spice` `647b4bd0…467d`,
  `cp005_eda/klayout028_drc_attempt.log` `88ba7836…aea9`.
  No layout, GDS or extracted file was modified in CP007.

## 5. Freeze verification detail (measured CP007)

`verify_freeze.py` exit 0: candidate `CP005-FREEZE-CANDIDATE-1`,
**33/33 entries OK** (21 rtl_in_pnr_config + 6 legacy + 5 PnR
config/constraints + fw image not-in-netlist, 14,718 B),
aggregate recomputed
`7ed375ae2e6b651b436ae0aad8c34db0b257fd69b939fad5a867ad1f800b166f`
= expected; CP005 manifest **67/67 OK**; RTL inventory 27/27
manifested; frozen config values unchanged (die 3.3×3.3 mm, core
[380,380]–[2920,2920], density 35, fanout 20, CTS root_only, GRT
adj [0,0.5,0.5,0,0], DRT_OPT_ITERS 12, 20 SRAM macros, PDK
gf180mcuD). Form sha256 `8d417424…9cb5`, still UNSIGNED.
A0 dry-run exit 0, launch BLOCKED on owner gate, disk free
150.8 GB, LibreLane v3.0.17 present.

## 6. Owner gates after CP007

1. **Freeze decision:** sign `OWNER_CONFIRMATION_FORM.md` with the
   §2 dispositions (or record DEFER/REJECT + reason). Signing
   authorizes A0 only (240 min cap, early-stop, qualify_env PASS
   immediately before launch); A1–A4 need later separate
   authorization.
2. **KLayout:** approve `install_klayout030.sh --i-approve-apt`
   (single-package upgrade per §3.2 simulate) or leave D-05
   KLayout scope BLOCKED with Magic as the qualified DRC path.
3. Analog confirmations feeding §2.2/§2.3 (fold×4 re-qualification,
   flicker-corner policy, switch-topology phase check) — parallel
   workstream, not decided here.

## 7. Files

`CP007_DIGITAL_EDA_REPORT.md` (this),
`logs/verify_freeze_cp007.log`, `logs/a0_preflight_dryrun_cp007.log`,
`logs/magic_qualify_cp007.log`, `logs/klayout_script_gates_cp007.log`,
`logs/klayout_package_review_cp007.log`, `cp007_manifest.sha256`.
The inspected .deb remains in `/tmp/cp007_kl/` only (ephemeral,
not evidence); its SHA/metadata/simulate output are in the log.
