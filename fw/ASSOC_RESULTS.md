# DLMS association + glo-GET (milestone 5aj, 2026-12-19)

Implemented the association layer queued since 5y, on top of the
suite-0 crypto (5ah) and HW AES (5ai). This completes the DLMS
security stack in firmware: a client can now associate with
authentication and read objects over ciphered APDUs, which is
what IS 15959 / Indian utility profiles actually require (plain
public GET alone is not a shippable meter interface).

## What was built (`fw/dlms_hdlc.c/h`, association section)

- AARQ/AARE + RLRQ/RLRE. Application contexts LN
  (2.16.756.5.8.1.1) and LN-with-ciphering (.1.3); mechanisms
  0 (none), 1 (LLS password, constant-time compare) and
  5 (HLS-GMAC suite 0). BER field walk, explicit-vs-implicit
  OID handling (mechanism-name [11] is implicit -- no 06 07
  prefix; measured bug, fixed), InitiateRequest validation
  (version 6, conformance present), AARE with result +
  ACSE diagnostic (2 context / 11 mechanism / 13 auth failure /
  14 auth required), responding-AP-title (server system title),
  responding-authentication-value (StoC), InitiateResponse
  advertising GET + selective-access + multiple-references +
  ACTION conformance and 176 B max receive PDU.
- HLS pass 3/4: ACTION reply_to_hls_authentication on
  Association LN 0.0.40.0.0.255 class 15 method 1. Server
  challenge StoC is 16 B from a caller-supplied RNG callback;
  f(StoC) verified as auth-only GMAC under the client title;
  success returns f(CtoS) under the server title; failure
  returns ACTION result 250 and drops the association.
- glo-GET (0xC8 -> 0xCC): auth+enc decipher, GET processing on
  the plaintext, ciphered GET-response. Decipher in place in
  the RX buffer, ciphered body built in the same buffer behind
  a tx prefix (build2) -- no second frame buffer in SRAM.
- Invocation counters: caller-owned persistent storage
  pointers (tx = next value, advanced in storage before
  sending so a crash wastes values but never reuses a
  (key, IV); rx = last accepted, 0xFFFFFFFF = none seen).
  Replay (IC <= last) dropped; tag failure does not consume
  the counter; a tag-valid HLS failure does.
- Gating: active only when `h->assoc` is set (NULL = legacy
  public plain GET, unchanged). With assoc set, plain GET
  needs an established non-ciphering association; ciphering
  associations must use glo-GET; SNRM/DISC/RLRQ drop the
  association. No-auth AARQ is accepted only if explicitly
  allowed in config (public-client nameplate association).
- `fw/build_soc_fw.sh` now links `dlms_crypto.c` with
  `-DDLMS_CRYPTO_HW_AES` (hdlc references the cipher layer).

## Verification (`fw/dlms_assoc_test.c`, 28 checks PASS)

Plain GET gated before association / after failed LLS / after
RLRQ / while HLS pending / in ciphering association; LLS wrong
password AARE rejected, correct accepted + GET works; HLS
AARQ -> StoC in AARE, wrong f(StoC) -> 250 + association
dropped + rx IC consumed, correct f(StoC) -> success +
f(CtoS) verifies under server title; glo-GET response
deciphers to the GET-response; replayed glo frame dropped;
tampered tag dropped and the same IC then accepted
untampered; tx/rx counter storage advanced as specified;
no-auth rejected/accepted per config. Client-side ciphering
in the test uses dlms_crypto (FIPS-197 / SP 800-38D verified
in 5ah), so this is an interop-shaped loopback, not a
conformance-suite result.
Regressions PASS: dlms_host_test, dlms_crypto_test,
profile_flash_test.

## PPA (firmware size is the PPA axis here)

- dlms_hdlc.o text (clang rv32imc -Oz): 4,171 -> 7,657 B.
- Whole firmware (clang -Oz -flto, HW AES, 16 KB map):
  **text 14,667 B, bss 1,580 B**. Association adds ~2.6 KB
  over the 5ai estimate (~12.0 KB). It fits 16 KB imem with
  ~1.7 KB headroom; gcc is typically ~5% larger (~15.4 KB),
  still inside but tight. 8 KB imem is definitively dead for
  a secure DLMS meter; even the 16 KB option now has little
  room for SET/block-transfer/event objects, so firmware
  slimming (or dropping LLS/no-auth paths if the target
  profile is HLS-only) joins the die decision.
- SRAM: association state ~64 B in dlms_hdlc_t; no extra frame
  buffer (in-place decipher + build2). Stack: crypto rk[176]
  dominates, unchanged from 5ah.
- No RTL/area change this step: logic stays 0.934 mm2
  (5ai), SRAM macros 1.865 mm2, AFE ~1.71 mW (5x).

## Not yet / decisions needed

- main.c does not yet wire an assoc config: key/password
  provisioning, a real entropy source for StoC (none designed
  yet -- needs an RNG decision), IC persistence backing
  (flash log vs FRAM wear), and client system-title policy
  are product decisions. No dummy keys were wired in.
- SET / ACTION (other methods) / block transfer / ded-* APDUs
  still unsupported; conformance bits advertised match that.
- Die + imem decision (5af/5ag) still needed from Vishnuu;
  this step sharpens it: 16 KB imem + HW AES is now the only
  option that holds secure DLMS, with ~1.7 KB to spare.
- Next: that decision, then pad-ring PnR / DRT convergence,
  post-route STA/DRC/LVS, EM/IR+DFM; RNG + key provisioning
  design can proceed in parallel.
