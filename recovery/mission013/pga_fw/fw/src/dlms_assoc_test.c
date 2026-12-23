/* Host test for DLMS association + security (milestone 5aj):
 * AARQ/AARE (no-auth / LLS / HLS-GMAC), ACTION
 * reply_to_hls_authentication, glo-GET, invocation-counter
 * replay and tag-tamper rejection, plain-GET gating.
 * Client-side ciphering uses dlms_crypto (verified against
 * FIPS-197 / SP 800-38D vectors in dlms_crypto_test, 5ah).
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -o /tmp/dlms_assoc_test \
 *       fw/dlms_assoc_test.c fw/dlms_hdlc.c fw/dlms_block.c \
 *       fw/dlms_aare.c \
 *       fw/dlms_model.c \
 *       fw/dlms_profile.c fw/profile_flash.c fw/dlms_crypto.c
 *   /tmp/dlms_assoc_test */
#include <stdio.h>
#include <string.h>
#include "dlms_hdlc.h"
#include "dlms_crypto.h"
#include "dlms_aare.h"
#include "dlms_block.h"
#include "dlms_get.h"  /* MISSION013: direct GET hook */  /* CP002-06 */

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s\n", msg); errors++; } } while (0)

static uint16_t tcrc(const uint8_t *p, int n)
{
    uint16_t c = 0xFFFFu;
    while (n--) {
        c ^= *p++;
        for (int i = 0; i < 8; i++)
            c = (c & 1u) ? (uint16_t)((c >> 1) ^ 0x8408u) : (uint16_t)(c >> 1);
    }
    return (uint16_t)~c;
}

static dlms_objects_t obj;
static dlms_hdlc_t h;
static uint8_t tx[DLMS_MAX_FRAME];
static uint8_t cns;

static int send_apdu(const uint8_t *apdu, int alen)
{
    uint8_t frame[DLMS_MAX_FRAME + 16];
    int ilen = 3 + alen;
    int flen = 5 + 2 + ilen + 2, n = 0, r = 0;
    frame[n++] = 0x7E; frame[n++] = (uint8_t)(0xA0 | (flen >> 8));
    frame[n++] = (uint8_t)flen; frame[n++] = 0x03; frame[n++] = 0x21;
    frame[n++] = (uint8_t)((cns << 1) | 0x10);
    cns = (uint8_t)((cns + 1) & 7);
    uint16_t hc = tcrc(frame + 1, 5);
    frame[n++] = (uint8_t)hc; frame[n++] = (uint8_t)(hc >> 8);
    frame[n++] = 0xE6; frame[n++] = 0xE6; frame[n++] = 0x00;
    memcpy(frame + n, apdu, alen); n += alen;
    uint16_t f = tcrc(frame + 1, n - 1);
    frame[n++] = (uint8_t)f; frame[n++] = (uint8_t)(f >> 8);
    frame[n++] = 0x7E;
    for (int i = 0; i < n; i++) {
        int k = dlms_hdlc_feed(&h, &obj, frame[i], tx);
        if (k) r = k;
    }
    return r;
}

/* Response APDU pointer/length inside tx (after LLC). */
static const uint8_t *resp_apdu(int rlen, int *alen)
{
    *alen = rlen - 14;
    return tx + 11;
}

static const uint8_t ENC[16] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
static const uint8_t AUTH[16] = {16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31};
static const uint8_t STITLE[8] = {'S','E','R','V','E','R','0','1'};
static const uint8_t CTITLE[8] = {'C','L','I','E','N','T','0','1'};
static const uint8_t PW[8] = {'p','a','s','s','w','o','r','d'};
static uint32_t tx_ic_store, rx_ic_store;

static void test_rng(uint8_t *out, uint8_t len)
{
    for (int i = 0; i < len; i++) out[i] = (uint8_t)(0xA0 + i);
}

static dlms_assoc_cfg_t cfg;

/* Build an AARQ; auth may be NULL. Returns APDU length. */
static int build_aarq(uint8_t *out, int context, int mech,
                      const uint8_t *auth, int auth_len)
{
    int n = 0;
    out[n++] = 0x60; out[n++] = 0;              /* length patched */
    out[n++] = 0xA1; out[n++] = 0x09; out[n++] = 0x06; out[n++] = 0x07;
    out[n++] = 0x60; out[n++] = 0x85; out[n++] = 0x74; out[n++] = 0x05;
    out[n++] = 0x08; out[n++] = 0x01; out[n++] = (uint8_t)context;
    out[n++] = 0xA6; out[n++] = 0x0A; out[n++] = 0x80; out[n++] = 0x08;
    memcpy(out + n, CTITLE, 8); n += 8;
    if (mech) {
        out[n++] = 0x8A; out[n++] = 0x02; out[n++] = 0x07; out[n++] = 0x80;
        out[n++] = 0x8B; out[n++] = 0x07; out[n++] = 0x60; out[n++] = 0x85;
        out[n++] = 0x74; out[n++] = 0x05; out[n++] = 0x08; out[n++] = 0x02;
        out[n++] = (uint8_t)mech;
    }
    if (auth) {
        out[n++] = 0xAC; out[n++] = (uint8_t)(2 + auth_len);
        out[n++] = 0x80; out[n++] = (uint8_t)auth_len;
        memcpy(out + n, auth, auth_len); n += auth_len;
    }
    out[n++] = 0xBE; out[n++] = 0x10; out[n++] = 0x04; out[n++] = 0x0E;
    out[n++] = 0x01; out[n++] = 0x00; out[n++] = 0x00; out[n++] = 0x00;
    out[n++] = 0x06; out[n++] = 0x5F; out[n++] = 0x1F; out[n++] = 0x04;
    out[n++] = 0x00; out[n++] = 0x00; out[n++] = 0x7E; out[n++] = 0x1F;
    out[n++] = 0x04; out[n++] = 0xB0;
    out[1] = (uint8_t)(n - 2);
    return n;
}

static const uint8_t GET_ENERGY[13] = {
    0xC0, 0x01, 0x41, 0x00, 0x03, 0x01, 0x00, 0x01, 0x08, 0x00, 0xFF,
    0x02, 0x00
};

/* AARE result byte: scan for A2 03 02 01 xx. -1 if absent. */
static int aare_result(const uint8_t *a, int n)
{
    for (int i = 0; i + 4 < n; i++)
        if (a[i] == 0xA2 && a[i+1] == 0x03 && a[i+2] == 0x02 &&
            a[i+3] == 0x01)
            return a[i+4];
    return -1;
}

/* 5bf: on target build_aare runs from the AARE overlay slot;
 * host test calls it directly through the same hook. */
static uint16_t aare_hook_host(void *ctx, dlms_hdlc_t *h, uint8_t *resp,
                               int accepted, uint8_t diag,
                               uint8_t context_id, int include_stoc)
{
    (void)ctx;
    return dlms_build_aare(h, resp, accepted, diag, context_id,
                           include_stoc);
}

int main(void)
{
    uint8_t apdu[160];
    int r, alen;
    const uint8_t *ra;

    dlms_init(&obj);
    memset(&cfg, 0, sizeof cfg);
    cfg.lls_password = PW; cfg.lls_len = 8;
    cfg.allow_hls_gmac = 1;
    cfg.enc_key = ENC; cfg.auth_key = AUTH;
    cfg.server_sys_title = STITLE;
    cfg.rng = test_rng;
    tx_ic_store = 100; rx_ic_store = 0xFFFFFFFFu;
    cfg.tx_ic = &tx_ic_store; cfg.rx_ic_last = &rx_ic_store;
    dlms_hdlc_init(&h);
    h.aare_hook = aare_hook_host; /* 5bf: overlay slot on target */
    h.blk_hook = dlms_blk_hook_direct;
    h.get_hook = dlms_get_hook_direct;  /* MISSION013 overlay slots */
    h.aare_hook_ctx = 0;
    h.assoc = &cfg;
    cns = 0;

    /* Plain GET before association is gated. */
    r = send_apdu(GET_ENERGY, 13);
    CHECK(r == 0, "plain GET before association dropped");

    /* LLS wrong password -> AARE rejected, still gated. */
    r = send_apdu(apdu, build_aarq(apdu, 1, 1,
                                   (const uint8_t *)"wrongpwd", 8));
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && ra[0] == 0x61 && aare_result(ra, alen) == 1,
          "LLS wrong password AARE rejected");
    r = send_apdu(GET_ENERGY, 13);
    CHECK(r == 0, "plain GET after failed LLS still dropped");

    /* LLS correct -> accepted, plain GET works. */
    r = send_apdu(apdu, build_aarq(apdu, 1, 1, PW, 8));
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && ra[0] == 0x61 && aare_result(ra, alen) == 0,
          "LLS correct password AARE accepted");
    r = send_apdu(GET_ENERGY, 13);
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && ra[0] == 0xC4 && ra[1] == 0x01,
          "plain GET works in LLS association");

    /* RLRQ -> RLRE, GET gated again. */
    {
        static const uint8_t rlq[5] = {0x62, 0x03, 0x80, 0x01, 0x00};
        r = send_apdu(rlq, 5);
        ra = resp_apdu(r, &alen);
        CHECK(r > 0 && ra[0] == 0x63, "RLRQ answered with RLRE");
    }
    r = send_apdu(GET_ENERGY, 13);
    CHECK(r == 0, "plain GET after RLRQ dropped");

    /* HLS-GMAC: AARQ with CtoS challenge -> AARE + StoC. */
    uint8_t ctos[16], stoc[16];
    for (int i = 0; i < 16; i++) ctos[i] = (uint8_t)(0x50 + i);
    r = send_apdu(apdu, build_aarq(apdu, 3, 5, ctos, 16));
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && ra[0] == 0x61 && aare_result(ra, alen) == 0,
          "HLS AARQ AARE accepted (pending)");
    /* StoC is the deterministic RNG output; also verify it is
     * present in the AARE responding-authentication-value. */
    test_rng(stoc, 16);
    {
        int found = 0;
        for (int i = 0; i + 16 <= alen; i++)
            if (!memcmp(ra + i, stoc, 16)) found = 1;
        CHECK(found, "AARE carries StoC challenge");
    }
    r = send_apdu(GET_ENERGY, 13);
    CHECK(r == 0, "plain GET while HLS pending dropped");

    /* ACTION with f(wrong challenge) -> 250, association dropped. */
    {
        uint8_t f[64], act[96];
        uint8_t wrong[16];
        memset(wrong, 0x11, 16);
        uint16_t fl = dlms_cipher(ENC, AUTH, CTITLE, 10, DLMS_SC_AUTH,
                                  wrong, 16, f, sizeof f);
        int n = 0;
        act[n++] = 0xC3; act[n++] = 0x01; act[n++] = 0x42;
        act[n++] = 0x00; act[n++] = 0x0F;
        act[n++] = 0x00; act[n++] = 0x00; act[n++] = 0x28;
        act[n++] = 0x00; act[n++] = 0x00; act[n++] = 0xFF;
        act[n++] = 0x01; act[n++] = 0x01; act[n++] = 0x09;
        act[n++] = (uint8_t)fl;
        memcpy(act + n, f, fl); n += fl;
        r = send_apdu(act, n);
        ra = resp_apdu(r, &alen);
        CHECK(r > 0 && ra[0] == 0xC7 && ra[3] == 250,
              "HLS wrong f(StoC) ACTION result 250");
    }
    CHECK(h.assoc_state == 0, "failed HLS drops association");
    CHECK(rx_ic_store == 10, "rx IC consumed even on HLS failure");

    /* HLS again, correct f(StoC) with fresh IC -> success +
     * f(CtoS) verifiable under server title. */
    r = send_apdu(apdu, build_aarq(apdu, 3, 5, ctos, 16));
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && aare_result(ra, alen) == 0, "HLS re-AARQ accepted");
    {
        uint8_t f[64], act[96];
        uint16_t fl = dlms_cipher(ENC, AUTH, CTITLE, 11, DLMS_SC_AUTH,
                                  stoc, 16, f, sizeof f);
        int n = 0;
        act[n++] = 0xC3; act[n++] = 0x01; act[n++] = 0x42;
        act[n++] = 0x00; act[n++] = 0x0F;
        act[n++] = 0x00; act[n++] = 0x00; act[n++] = 0x28;
        act[n++] = 0x00; act[n++] = 0x00; act[n++] = 0xFF;
        act[n++] = 0x01; act[n++] = 0x01; act[n++] = 0x09;
        act[n++] = (uint8_t)fl;
        memcpy(act + n, f, fl); n += fl;
        r = send_apdu(act, n);
        ra = resp_apdu(r, &alen);
        CHECK(r > 0 && ra[0] == 0xC7 && ra[3] == 0,
              "HLS correct f(StoC) ACTION success");
        /* return param: 01 09 len f(CtoS) at ra[4..] */
        uint8_t plain[32];
        uint32_t sic = 0;
        int pl = (alen > 7 && ra[4] == 0x01 && ra[5] == 0x09)
            ? dlms_decipher(ENC, AUTH, STITLE, ra + 7, ra[6],
                            plain, sizeof plain, &sic)
            : -1;
        CHECK(pl == 16 && !memcmp(plain, ctos, 16),
              "ACTION return f(CtoS) verifies");
        CHECK(sic == 100 && tx_ic_store == 101,
              "server tx IC used + advanced in storage");
    }
    CHECK(h.assoc_state == 2 && h.assoc_ciphering,
          "HLS association established (ciphering)");

    /* Plain GET in ciphering association is gated. */
    r = send_apdu(GET_ENERGY, 13);
    CHECK(r == 0, "plain GET in ciphering association dropped");

    /* glo-GET -> glo-GET-response deciphering to GET-response. */
    uint8_t glo[96];
    int glo_len;
    {
        uint8_t body[64];
        uint16_t bl = dlms_cipher(ENC, AUTH, CTITLE, 12,
                                  DLMS_SC_AUTH | DLMS_SC_ENC,
                                  GET_ENERGY, 13, body, sizeof body);
        glo[0] = 0xC8; glo[1] = (uint8_t)bl;
        memcpy(glo + 2, body, bl);
        glo_len = 2 + bl;
    }
    r = send_apdu(glo, glo_len);
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && ra[0] == 0xCC, "glo-GET answered glo-GET-response");
    {
        uint8_t plain[64];
        uint32_t sic = 0;
        int pl = dlms_decipher(ENC, AUTH, STITLE, ra + 2, ra[1],
                               plain, sizeof plain, &sic);
        CHECK(pl > 3 && plain[0] == 0xC4 && plain[1] == 0x01 &&
              plain[2] == 0x41, "glo response deciphers to GET-response");
        CHECK(sic == 101 && tx_ic_store == 102, "glo tx IC advanced");
    }
    /* Replay of the same glo frame (IC 12) dropped. */
    r = send_apdu(glo, glo_len);
    CHECK(r == 0, "replayed glo-GET (same IC) dropped");

    /* Tampered tag dropped; same IC then accepted untampered
     * (tag failure must not consume the counter). */
    {
        uint8_t body[64];
        uint16_t bl = dlms_cipher(ENC, AUTH, CTITLE, 13,
                                  DLMS_SC_AUTH | DLMS_SC_ENC,
                                  GET_ENERGY, 13, body, sizeof body);
        glo[0] = 0xC8; glo[1] = (uint8_t)bl;
        memcpy(glo + 2, body, bl);
        glo_len = 2 + bl;
        glo[glo_len - 1] ^= 0x01;
        r = send_apdu(glo, glo_len);
        CHECK(r == 0, "tampered glo-GET tag dropped");
        glo[glo_len - 1] ^= 0x01;
        r = send_apdu(glo, glo_len);
        ra = resp_apdu(r, &alen);
        CHECK(r > 0 && ra[0] == 0xCC,
              "untampered glo-GET same IC accepted after tamper");
        CHECK(rx_ic_store == 13, "rx IC storage tracks last accepted");
    }

    /* No-auth mechanism rejected when not allowed... */
    r = send_apdu(apdu, build_aarq(apdu, 1, 0, 0, 0));
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && aare_result(ra, alen) == 1,
          "no-auth AARQ rejected when not allowed");
    /* ...and accepted (plain GET works) when allowed. */
    cfg.allow_no_auth = 1;
    r = send_apdu(apdu, build_aarq(apdu, 1, 0, 0, 0));
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && aare_result(ra, alen) == 0,
          "no-auth AARQ accepted when allowed");
    r = send_apdu(GET_ENERGY, 13);
    ra = resp_apdu(r, &alen);
    CHECK(r > 0 && ra[0] == 0xC4, "plain GET in no-auth association");

    printf(errors ? "dlms_assoc_test FAIL (%d)\n"
                  : "dlms_assoc_test PASS\n", errors);
    return errors ? 1 : 0;
}
