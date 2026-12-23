# Mission021 child B — future live-run readiness (read-only inspection)

Status: **NOT READY / BLOCKED for any live run. Zero simulations run
in this inspection; ngspice was not executed. PDK/tool provenance
below is `ls`-only, as instructed.** Frozen 016–020 files were not
edited. This document grants no live authority.

## Exact blockers (open)

1. **No owner authorization.** `mission020/feasibility/
   BASELINE_REQUEST020.md` is staged and explicitly NOT authorized.
   A live run needs its own explicit owner approval naming exactly
   the 4 launches (one attempt each, no retries/perturbations). No
   earlier budget carries over.
2. **Raw-write isolation is not established.** Each frozen deck's
   `.control` writes its raw to an absolute path inside the frozen
   `autonomy016/circuit/decks/` tree (below). Running a deck
   byte-identical therefore creates files inside the frozen tree.
   The four raw targets are currently absent (`ls`: No such file),
   so nothing existing would be overwritten — but the tree would
   still be altered by addition, which the frozen/untouched
   constraint forbids without an owner decision. No isolation
   mechanism has been approved or proven (options below).
3. **Tool/PDK provenance incomplete under ls-only scope.** The
   ngspice binary and PDK files exist at the expected absolute
   paths (below), but no ngspice version string, binary hash, PDK
   file hash, or transitive `.include`/`.lib` chain inside
   `design.ngspice`/`sm141064.ngspice` was obtained: obtaining the
   version requires executing ngspice and enumerating transitive
   deps requires reading PDK file contents, both outside this
   inspection's ls-only / no-run scope. A future live receipt must
   record ngspice version + deck/raw/log hashes (BASELINE_REQUEST020
   acceptance); that recording step is still open.

Blockers 1–2 are hard gates. Blocker 3 must close before or as part
of any approved launch preparation (read-only hashing/version
capture, still 0 sims).

## Frozen decks and absolute paths (verified read-only)

Deck sha256 (recomputed this inspection, match POLARITY.md §7 /
BASELINE_REQUEST020 table), each 6,920 bytes:

| Deck | sha256 |
|---|---|
| `autonomy016/circuit/decks/pair_core125_s105_ff125.spice` | `00d018712c1eba50bf5558950d325e31f6840fde4307d022fda99b165c743444` |
| `autonomy016/circuit/decks/pair_core125_s109_ff125.spice` | `dcca34dd23d0be243756edaf2647539fcb4f3c649a95ec2fdec11140bb6840b3` |
| `autonomy016/circuit/decks/pair_core125_s105_ffm40.spice` | `cd21457aeef34b8366a2c400896383420dabb818b73cf2646734fc28c6746f15` |
| `autonomy016/circuit/decks/pair_core125_s109_ffm40.spice` | `470dc05f57a113701ffd263f44f16547b8bda1d86cdfea7c89b9135eb0030ae6` |

All four decks contain the same absolute PDK paths:

```
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice ff
```

and a per-deck absolute raw write (22 variables, `i(vdd)` first,
`v(out)` second — see test_measurement021 full-deck-order test):

```
write /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/autonomy016/circuit/decks/pair_core125_s<seed>_<corner>.raw i(vdd) v(out) ...
```

Deck dir `autonomy016/circuit/decks/` exists (`drwxrws---`); the
four `.raw` targets do not exist today.

## PDK / tool provenance (ls only)

- `/home/hatch/workspace/pdk/gf180mcuD` is a symlink to
  `ciel/gf180mcu/versions/354ca965b3ea7bc881dc849e27f00d1e1d7a2376/gf180mcuD`
  (ciel version directory present). The absolute deck paths
  therefore resolve today; PDK location is not itself a blocker,
  but the symlink target is part of the effective identity and
  must be recorded in any live receipt — a ciel version change
  would silently change the PDK under identical deck bytes.
- `libs.tech/ngspice/` listing: `design.ngspice` 3,167 B,
  `sm141064.ngspice` 755,400 B, plus same-size `.spice` twins and
  siblings `sm141064_mim.ngspice` 14,425 B, `smbb000149.ngspice`
  19,748 B (all Dec 17 11:36). Whether `design.ngspice` /
  `sm141064.ngspice` pull in the mim/smbb siblings transitively
  was **not** determined (contents not read, ls-only scope).
- Tool: `/home/hatch/workspace/tools/ngspice/bin/ngspice` exists,
  8,300,800 B, Dec 19 09:11, with `lib/` and `share/` siblings;
  it is the argv0 hard-coded in Mission020 `fourdeck_fake.py`.
  `ngspice` is **not** on PATH (`command -v ngspice` empty), so a
  live invocation must use the absolute binary path. Version
  unknown — not executed in this inspection.

## Isolation options (none approved/proven)

- **(a) Run unchanged in place.** Deck identity preserved, PDK
  paths resolve, but raw files are created inside frozen
  `autonomy016/`. Acceptable only if the owner explicitly approves
  altering the frozen tree by addition (then copy/hash raws into
  the mission evidence area and preserve originals). Violates
  "frozen untouched" as currently instructed.
- **(b) Copy deck to an isolated dir, repoint only the raw-write
  line.** PDK absolute paths still resolve, so a one-line change
  suffices mechanically — but deck bytes/hash change, so it is no
  longer the byte-identical reproduction BASELINE_REQUEST020
  pre-registered. Needs owner approval plus pre-registration of
  the new deck hashes and a diff proof that only the raw path
  changed.
- **(c) Mount-namespace bind redirection** (e.g. `bwrap`/`unshare`,
  both present at `/usr/bin` by `ls`; `fakechroot` absent): bind an
  isolated directory over the absolute raw target path so the
  unchanged deck writes outside the original tree. In principle
  this preserves deck bytes and the original tree, but it is
  **unproven here** (not attempted; would need a no-sim proof:
  deck hash unchanged, raw lands isolated, original tree
  byte-identical before/after, PDK symlink resolution unchanged
  inside the namespace) and it changes the execution environment,
  so it needs explicit owner approval as part of the launch
  definition.
- Rejected as isolation: pre-creating the raw targets as symlinks
  (alters the frozen tree), making the deck dir read-only (raw
  write fails, run invalid), editing PDK paths (voids identity).

## What closes readiness

Owner decision naming: (i) the 4 launches, (ii) isolation option
(a)/(b)/(c) above, (iii) acceptance that reproduction ≠ circuit
acceptance/qualification (hot rows are expected to FAIL
`|D| <= 500` µV while reproducing). Plus, before launch, read-only
provenance capture: ngspice version, binary + PDK file hashes,
ciel version target, transitive PDK include/lib list, deck hashes
re-verified, extractor/reader hashes frozen (Mission021:
extractor020 `4b7e2f8d…d828`, reader `9c4ab5f5…2d31`, verified in
`reference021.verify_frozen()`).
