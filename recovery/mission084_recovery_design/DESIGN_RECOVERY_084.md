# Mission 084 — recovery gaps before RTL

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype, not secure-boot pass.
Record unchanged: **"loader handshake fixed; signed gate
not yet in SoC; REQUIRE_MANIFEST off."** Design fixes to
Mission083; no soc_full8 RTL change. DLMS/HDLC + metrology
ISR deadlines still UNSPECIFIED [U].

## 1. Burn only the sec_version that actually booted

Problem (owner probe): rom_verifier burns the version
latched at its last start (Mission078 latch). Boot verifies
both manifests (083: max 2 signature checks, no third), so
the last start can be newer manifest B while fallback
actually booted A (B resident corrupt). boot_success would
raise the fused counter to B's sec_version and reject A at
next boot — B still corrupt, meter bricked. Model negative
control reproduces: A sec1 boots at counter 1, counter
forced to 2 -> nothing boots.

Rule: **burn target = sec_version of the manifest whose
complete set booted**, bound at boot-commit, never the
last verified / last started manifest.

RTL consequence (design, not yet RTL): rom_verifier must
not derive rollback target from its start latch when two
manifests are verified. Boot controller (ROM) passes an
explicit booted_sec_version + boot_commit strobe after the
winning set is resident-loaded and full-set checked (§2);
verifier accepts burn target only if it equals one of the
verified manifests' sec_versions and is >= fused counter,
latches it then, and boot_success burns only toward that
latched booted value. A second start (fallback re-verify)
must clear any prior pending burn target. Signature still
covers each manifest's own sec_version (078/083), so the
booted value is authenticated, not FW-asserted.

1b. After a successful security update, old set is
rejected forever (sec < fused) — no fallback exists until
FW writes the inactive side with a complete release at the
**same sec_version** as booted (same release repackaged or
newer routine, update_seq > booted seq, manifest-last
commit, 083 §2 order). Until that refresh commits, a
corrupt active set = fail-closed boot_fail, CPU held —
accepted window, minimise by refreshing promptly after
first successful boot at new sec, before declaring update
complete to the head-end. Model-tested: sec2 boot, burn 2,
B corrupt -> no boot; refresh A at sec2, B corrupt -> A
sec2 boots.

## 2. Bad overlay triggers fallback — boot full-set check

Problem (owner probe): one overlay corrupt in winner B,
083 model still selects B; that overlay fails every load,
no fallback ever.

Chosen design: **check all overlays at boot**. A candidate
set is declared booted only after resident AND every
overlay hash matches its signed manifest entry (streaming
flash hash, no SRAM load). Winner set fails any entry ->
try other verified set; both fail -> boot_fail fail-closed.
Rollback burn (§1) happens only after full-set check +
boot_success, so a set that cannot fully boot never raises
the counter.

Rejected alternative: runtime load failure marks set bad
in flash + reboot to other side. The mark is mutable
unauthenticated state: anyone with flash write access
forges it to force fallback — a downgrade lever (bounded
by fused sec, but routine-release downgrade on demand).
Protecting it needs a device-key MAC + monotonic state,
i.e. the unsolved DLMS/device-key storage problem.
Boot check needs no mutable state and no new key: fallback
derives only from signed hashes. Attacker corrupting the
winner's overlay after a security update gets fail-closed,
never the old sec (model-tested).

Runtime corruption after boot: overlay load hash-fails
(080/081 gate), FW reboots (bounded retries first for
transient SPI faults — retry count is FW policy, then
reboot, never MAC-only load), boot full-set check catches
it and falls back. No mark written.

Cost [E]: streaming hash of up to 8 overlays x 3 KB =
24 KB from flash. Direct SPI stream at sck=clk/2 (5 MHz
@10 MHz) = 16 cycles/byte, SHA-256 stream ~2 cycles/byte
overlapped (080) -> ~38 ms worst case, only for overlays
present in manifest; typical fewer. Via existing load path
(~17 ms/3 KB incl. MAC+SRAM) it would be ~136 ms — design
requires the direct stream-hash path, no AES/SRAM detour.
Adds to 083 boot recount: normal boot 49.5-129.5 ms ->
~88-168 ms worst case [E], signature still largest term
at high end. Boot-time requirement still unknown [U]
(owner/tender); if boot budget forbids full check, revisit
with protected-mark design + device-key decision — do not
silently drop to resident-only check.

## 3. update_seq restore: explicitly accepted residual

update_seq only orders what is in flash. An attacker with
flash write access can restore an older release with the
same sec_version (both sets, or whole flash image) and it
will boot — model test documents this as accepted
behaviour, not a hidden gap.

**Accepted explicitly**, because: (a) fused sec_version
still blocks restoring any release before the last
security fix — the rollback that matters is protected;
(b) preventing same-sec restore needs protected monotonic
state: eFuses are finite (cannot bump per routine
release), flash counters are restorable with the flash,
MAC'd counters need a device key whose storage is the
open DLMS-key decision (075: eFuses may be physically
readable). Signer discipline is the compensating control:
**any release fixing a security-relevant defect MUST bump
sec_version**, however small; routine seq-only releases
must contain no security-relevant change. Revisit if a
secure element is adopted for DLMS keys — its monotonic
counter then closes this residual at no extra hardware.

## 4. Prototype + tests

tools/recovery_model.py on 083 update_model (HMAC stub,
not crypto, not RTL) + test_recovery_model.py 9/9 PASS:
- owner probe 1: B sec2 resident corrupt, A sec1 boots,
  burn target 1, counter stays 1, next boot A; negative
  control counter=2 bricks (nothing boots).
- security update + same-sec refresh restores fallback.
- owner probe 2: bad overlay in winner -> fallback at
  boot; runtime corruption caught on reboot; both sets
  bad -> fail-closed; corrupting winner overlay at
  counter=2 -> fail-closed, never sec1 downgrade.
- flash restore older same-sec boots (accepted, §3);
  restore older sec rejected.

RTL test plan owed: booted_sec_version binding incl.
fallback-after-B-verify burn target; full-set boot check
fallback; refresh-after-security-update FW flow; stream
hash latency measured vs 38 ms estimate.

## 5. Enablement checklist delta (083 §6)

Add: booted-manifest burn binding in rom_verifier/boot
controller; boot full-set stream-hash check; FW same-sec
refresh after security update; signer sec-bump discipline
documented. Rest unchanged: signature selection + verify
latency, OTP qualification, DLMS/ISR deadlines, device
keys, licensed IS 16444/15959 + tender, independent
security/ROM review, 5+3 production ELF guards.
REQUIRE_MANIFEST stays off.
