# CP006 prep — KLayout 0.30 restoration + security/standards recap
2026-12-20. Resume f590057 (per assignment; CP005 CONDITIONAL_PASS
content in recovery/RECOVERY_CHECKPOINT_005.md). **Preparation
only: no privileged installation was executed, no security RTL
written, no push.** KLayout foundry DRC remains BLOCKED (D-05
narrowed) until the owner approves and the install below is run
and verified. No production/compliance/tapeout claim.

## 1. VM state inspected read-only (2026-12-20 ~13:14 UTC)
- OS: Ubuntu 24.04.5 LTS (noble), amd64, kernel 7.0.0-58-generic.
  Root overlay 6.8G free; workspace volume 141G free.
- KLayout binary: `/usr/bin/klayout` **0.28.16**
  (apt `0.28.16-0ubuntu0.24.04.1`, noble-updates/universe).
  Known failure: gf180mcu DRC deck crashes at first rule V1.1,
  `Heap lost: DeepShapeStore`, exit 1 (CP005 log
  `cp005_eda/klayout028_drc_attempt.log`). pip klayout 0.30.14 in
  pnr-venv is module-only (db/rdb) and cannot run the Ruby deck.
- apt candidate for klayout is only 0.28.16 — **0.30 must come
  from the klayout.org Ubuntu-24 .deb**, as in
  `pnr/install_tools.sh` and `cp002/eda/scripts/restore_apt_layer.sh`.
- No held packages; `dpkg --audit` clean; `ldd /usr/bin/klayout`
  clean. Sources: azure + cogentco noble(-updates/-backports/
  -security) main/restricted/universe/multiverse. Cogentco mirror
  is known to hang through the proxy (CP002) — scripts here use a
  temporary azure-only sources file, never edit system sources.
- Already installed and relevant: libglu1-mesa 9.0.2-1.1build1
  (workspace Magic 8.3.715 runtime dep), ruby 1:3.2~ubuntu1 /
  ruby 3.2.3, python3 3.12.3, verilator 5.020-1, iverilog
  12.0-2build2, yosys 0.33-5build2.

## 2. Exact target package + dependencies (inspected, not installed)
Downloaded to `/tmp` for metadata inspection only (no install):
`https://www.klayout.org/downloads/Ubuntu-24/klayout_0.30.9-1_amd64.deb`
- Size 65,930,292 B; Installed-Size 220152 KiB (~215 MiB).
- SHA256 (observed 2026-12-20; install script pins and aborts on
  mismatch — re-inspect before ever updating the pin):
  `a5e50f194edc6893caa26b0b76764a9c2b3ab4a9f8fa5a9ca0fe471381d702eb`
- Package klayout, Version 0.30.9-1, Architecture amd64.
- Depends (verbatim from `dpkg-deb -f`): libqt5core5t64 (>= 5.15.13),
  libqt5designer5 (>= 5.15.13), libqt5gui5t64 (>= 5.15.13),
  libqt5multimedia5 (>= 5.15.13), libqt5multimediawidgets5
  (>= 5.15.13), libqt5network5t64 (>= 5.15.13), libqt5opengl5t64
  (>= 5.15.13), libqt5printsupport5t64 (>= 5.15.13), libqt5sql5t64
  (>= 5.15.13), libqt5svg5 (>= 5.15.13), libqt5widgets5t64
  (>= 5.15.13), libqt5xml5t64 (>= 5.15.13), libqt5xmlpatterns5
  (>= 5.15.13), zlib1g (>= 1.3), libgit2-1.7 (>= 1.7.2),
  libruby3.2 (>= 3.2.3), python3 (>= 3.12.3), libpython3.12
  (>= 3.12.3), libstdc++6 (>= 14), libc6 (>= 2.39).

Dependency check against this VM: **every Depends is already
satisfied** — Qt5 libs all 5.15.13, zlib1g 1:1.3.dfsg-3.1ubuntu2.3,
libgit2-1.7 1.7.2+ds-1ubuntu3.3, libruby3.2 3.2.3-1ubuntu0.24.04.9,
python3 3.12.3-0ubuntu2.1, libstdc++6 14.2.0, libc6 2.39.
`libpython3.12` is virtual: provided by installed
libpython3.12t64 3.12.3-1ubuntu0.17 (`Provides: libpython3.12
(= 3.12.3-1ubuntu0.17)`), which satisfies >= 3.12.3.
Proof: `apt-get -s install /tmp/klayout_0.30.9-1_amd64.deb`
(simulate only) → `1 upgraded, 0 newly installed, 0 to remove`
(klayout 0.28.16 → 0.30.9-1). So on today's VM the restore is a
single-package upgrade; no dependency cascade. After a VM
restart that wipes the apt layer this may not hold — the install
script re-simulates and aborts if apt wants anything beyond
klayout + its Depends closure, and the full apt-layer tier
remains `cp002/eda/scripts/restore_apt_layer.sh --i-approve-apt
--full` (libGLU/ruby/verilator/iverilog/yosys/dev libs + KLayout).

## 3. Scripts in this directory (none executed privileged)
- `install_klayout030.sh` — approval-gated (`--i-approve-apt`
  required, exit 3 without it). Preflight: noble/amd64 check,
  apt/dpkg lock probe (never kills a holder), pre-state snapshot
  to `logs/pre_install_state.txt`, download with resume, SHA256
  pin check, `dpkg-deb` metadata check, `apt-get -s` simulate
  gate, then install, then `verify_klayout030.sh`.
- `verify_klayout030.sh` — read-only. Version >= 0.30 gate
  (on 0.28 reports BLOCKED, does not re-run the crashing deck),
  `ldd` clean, foundry deck on `adc/layout/cap_array.gds`
  (bounded 180 s, requires exit 0, no ERROR/Heap lost, non-empty
  .lyrdb), `recovery/env_check.sh` full, and
  `cp005_eda/qualify_env.sh --klayout-deck`.
- `rollback_klayout.sh` — approval-gated. Downgrades to apt
  `klayout=0.28.16-0ubuntu0.24.04.1` via temporary azure-only
  sources (exact version pinned; `--allow-downgrades`), or
  `--remove` to uninstall. Verifies resulting version and states
  plainly that foundry DRC is BLOCKED again after rollback.
  Rollback never touches workspace tools/PDK/firmware.

## 4. Verification steps after an approved install (acceptance)
1. `klayout -v` → `KLayout 0.30.9`; `dpkg-query -W klayout` →
   `0.30.9-1`. 2. `bash recovery/cp006_env_security/verify_klayout030.sh`
   exit 0 (deck completes on cap_array, env_check FULL PASS,
   qualify_env PASS incl. klayout-drc-deck). 3. Only then may
   D-05 KLayout scope close and KLayout DRC evidence be cited;
   re-run cap-array/analog DRC under 0.30 before claiming it —
   Magic DRC PASS does not transfer. 4. Record log + .lyrdb in
   the checkpoint evidence; note apt layer is still wiped by VM
   restart, so this restore is per-restart, not permanent.

## 5. Security / standards recap
See `SECURITY_ROM_PREFERENCE_CP006.md`: ROM is the provisional
preferred root of trust, eFuse conditional complement, Ed25519
**not ready** (memory shortfall, unmeasured), production
security FAIL, standards clause trace BLOCKED on licensed text.
