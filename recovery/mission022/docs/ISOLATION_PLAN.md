# Mission022 workstream B — raw-write isolation plan (NOT approved, NOT proven)

**Status: PLAN ONLY. Zero simulations. ngspice was not executed
and no version probe was run in Mission022 workstream B.**
Provenance below is read-only metadata + file hashing (reading
bytes to hash them; the binary was never invoked). This plan
authorizes no launch, spends no budget, and carries over no
earlier budget. Baselines remain **HOLD**; the corrected owner
request remains **WITHHELD** until the owner decides isolation +
authorization (see `READINESS.md`).

## Problem (unchanged from Mission021 READINESS)

Each frozen deck is byte-identical only if run unchanged, but its
`.control` writes raw to an absolute path inside the frozen
`autonomy016/circuit/decks/` tree. Running it therefore alters the
frozen tree by addition. The four raw targets are still absent
(verified read-only 2026-12-23), so nothing would be overwritten —
but "frozen untouched" forbids the addition without an owner
decision. Deck hashes re-verified read-only, each 6,920 B:

| Deck | sha256 |
|---|---|
| `pair_core125_s105_ff125.spice` | `00d018712c1eba50bf5558950d325e31f6840fde4307d022fda99b165c743444` |
| `pair_core125_s109_ff125.spice` | `dcca34dd23d0be243756edaf2647539fcb4f3c649a95ec2fdec11140bb6840b3` |
| `pair_core125_s105_ffm40.spice` | `cd21457aeef34b8366a2c400896383420dabb818b73cf2646734fc28c6746f15` |
| `pair_core125_s109_ffm40.spice` | `470dc05f57a113701ffd263f44f16547b8bda1d86cdfea7c89b9135eb0030ae6` |

All four share: `.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice`,
`.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice ff`,
`.tran 0.5n 1.46484e-05 0 0.5n uic`, `set filetype=ascii`, and a
22-variable write (`i(vdd) v(out) … v(xota.clb0)`; +`time` = the
23-column format gated by `../measurement/format022.py`).

## Read-only provenance captured in Mission022 (new vs ls-only)

- **PDK symlink identity:** `/home/hatch/workspace/pdk/gf180mcuD`
  → `ciel/gf180mcu/versions/354ca965b3ea7bc881dc849e27f00d1e1d7a2376/gf180mcuD`
  (symlink mtime 2026-12-18). The ciel version is part of the
  effective PDK identity: a version change would silently change
  the PDK under identical deck bytes, so any future receipt must
  record symlink target + the hashes below, re-verified
  immediately before launch; any change = stop, do not launch.
- **PDK file hashes (sha256, read-only):**
  - `libs.tech/ngspice/design.ngspice` (3,167 B, mode 660):
    `7e222f050318388f37543a64fbd0be55cc15e4b93f57501a09f7c159c4c9e561`
    (`.spice` twin byte-identical). Contents read: global
    switches only (`sw_stat_*`, `mc_skew`, `fnoicor=0` defaults);
    no `.include`/`.lib` of its own.
  - `libs.tech/ngspice/sm141064.ngspice` (755,400 B, mode 660):
    `69a7ab877344a6d477fdd11440457f64e7ad88a624504a737a161da463de8bc8`
    (`.spice` twin byte-identical, same hash).
  - Transitive chain (contents read, closing the Mission021
    ls-only gap): the `ff` section of `sm141064.ngspice`
    `.lib`-includes sections of the **relative** file
    `'sm141064.spice'` (`nfet_03v3_f`, `pfet_03v3_f`,
    `nfet_06v0_t`, `pfet_06v0_t`, `nfet_06v0_nvt_t`,
    `noise_corner`, `fets_mm`). Because the twin is
    byte-identical to the `.ngspice` file, whichever of the two
    the simulator resolves, the model bytes are the hash above —
    but the *resolution path* (cwd / library search) is still
    part of the launch definition and must be pinned and
    recorded (see plan step 3). Neither `design.ngspice` nor the
    deck references `sm141064_mim` / `smbb000149` (hashes for the
    record: mim `9b85cd00…6666f`, smbb `8a8d44d5…9363`, twins
    identical); they are not in this deck's chain as read.
- **Tool binary metadata + hash (not executed, no version
  probe):** `/home/hatch/workspace/tools/ngspice/bin/ngspice`,
  8,300,800 B, mode 750, mtime 2026-12-19, sha256
  `820658317b0b54035208da41936fd6871ce924036e5ea4113a4168b821b7fc45`.
  `ngspice` is not on PATH, so any launch must use this absolute
  path. **Version string remains UNKNOWN** — obtaining it
  requires executing the binary, which this mission forbids.
  The binary hash pins identity for planning; a future approved
  launch receipt must still capture the version string as part
  of that approval (a version probe is an execution, needs its
  own explicit owner go-ahead, and is not a simulation).
- **Namespace tools (metadata only):** `/usr/bin/bwrap`
  (72,160 B) and `/usr/bin/unshare` (43,624 B) present,
  executable. Neither was run in this workstream; presence is
  not proof the bind-redirection works in this environment.

## Options (owner decision required; none approved/proven)

- **(a) Run unchanged in place.** Preserves deck/PDK identity;
  creates raws inside frozen `autonomy016/`. Only acceptable if
  the owner explicitly approves altering the frozen tree by
  addition, with raws then copied/hashed into mission evidence
  and originals preserved. Violates "frozen untouched" as
  currently instructed.
- **(b) Copy deck to isolated dir, repoint only the raw-write
  line.** Mechanically one line (PDK absolute paths still
  resolve), but deck bytes/hash change: no longer the
  byte-identical reproduction pre-registered. Needs owner
  approval + pre-registered new deck hashes + diff proof that
  only the raw path changed. Weakest identity claim.
- **(c) Mount-namespace bind redirection (recommended to
  *prove*, not yet approved to use):** bind an isolated
  evidence directory/file over the absolute raw target path
  inside a `bwrap`/`unshare` mount namespace so the unchanged
  deck writes outside the original tree. In principle preserves
  deck bytes, PDK resolution and the frozen tree; changes the
  execution environment, so it is part of the launch definition
  and needs explicit owner approval.

Rejected as isolation (unchanged): pre-creating raw targets as
symlinks (alters frozen tree), read-only deck dir (write fails,
run invalid), editing PDK paths (voids identity).

## Proof plan for option (c) — no-sim steps, in order

Each step is a gate; any failure stops the sequence with evidence
preserved and nothing launched. Steps 1–4 are no-sim proofs that
themselves need owner approval to run (they execute namespace
tooling, though not ngspice and not a simulation):

1. **Pre-state manifest:** hash the four decks, extractor/reader
   (`4b7e2f8d…d828` / `9c4ab5f5…2d31`), PDK symlink target +
   file hashes and binary hash above; list `autonomy016/` tree
   (names+sizes+hashes) and confirm the four raw targets absent.
2. **Namespace write proof without ngspice:** inside the
   namespace, bind the isolated target over the absolute raw
   path and write a sentinel file *as a plain shell write to
   that path* (not via ngspice, not a deck run). Prove: sentinel
   lands in the isolated dir, original tree manifest is
   byte-identical after namespace exit, deck hash unchanged,
   PDK symlink resolves to the same ciel version inside the
   namespace. If bind-over-absent-file needs a mount point that
   would alter the original tree, stop — option (c) as defined
   has failed; do not improvise (e.g. do not create the raw
   file/symlink in the frozen tree to make the bind work).
3. **Launch-definition pinning (document, owner-approved):**
   absolute binary path + hash, cwd (pins relative
   `'sm141064.spice'` resolution), environment, argv, deck
   order, one attempt each, first-failure stop, receipt fields
   (deck/raw/log hashes, binary hash + version string captured
   under that approval, PDK symlink+hashes, extractor/reader
   hashes, full-23 format result, 12/8/4/D intermediates,
   single-rule stored-target decision). No retries,
   perturbations or substitute decks; a failed attempt is
   preserved and creates no replacement launch.
4. **Dry receipt rehearsal on synthetic raw:** run the
   format→extract→decide chain on a synthetic full-23 raw
   (Mission022 fixture) through the receipt writer; confirm
   `qualified=False` handling and that hot reproduction PASS +
   circuit FAIL is recorded as such. Still 0 sims.
5. **Only then** may a corrected owner request be sent, naming
   exactly: the 4 launches, isolation option (c) as proven,
   acceptance = single-rule stored target (see `READINESS.md`
   supersession), hot |D| > 500 µV must reproduce, and
   reproduction ≠ acceptance/qualification.

## What this plan does not do

No launch, no version probe, no namespace execution, no frozen
edit, no budget carryover (autonomy016 / Mission018 max-12 /
Mission019–020 proposals / pending 12-launch proposal all remain
separate and unauthorized), no blocker retirement (12 open /
0 retired), no production approval. Reserved gates unchanged:
AFE keepout, sensor freeze, foundry rating/fnoicor, POR42,
Phase B, screen14, adoption/freeze/tapeout.
