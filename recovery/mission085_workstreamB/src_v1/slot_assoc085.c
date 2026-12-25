/* M085 ASSOC leaf slot: AARQ/ACTION/glo cipher stages.
 * Production dlms_hdlc.c:548-564 assoc_clear, 566-591 IC,
 * 592-696 BER/AARQ parse, 697-787 handle_aarq verbatim except
 * build_aare -> dlms_build_aare direct (was aare_hook overlay)
 * and cfg->rng -> sec_rng_ctx(c->o.sec) (was resident sec_rng
 * via g_rng_store; explicit store, no slot .bss).
 * handle_action/glo are APDU-staged adaptations of
 * 855-981: framing stays resident, crypto order unchanged. */
#include "dlms_hdlc.h"
#include "dlms_crypto.h"
#include "ctx085.h"
#define DLMS_CRYPTO_HW_AES
#include "dlms_crypto.c"
#include "dlms_aare.c"
#include "lib.c"
/* sec_rng with explicit store (production sec_store.c
 * sec_rng body, g_rng_store replaced by parameter). */
static void sec_rng_ctx(sec_store_t *s, uint8_t *out, uint8_t len)
{
    if (!s || !s->ready) { memset(out, 0, len); return; }
    while (len) {
        if (s->drbg_used >= 16u) {
            uint32_t ctr[4];
            ctr[0] = s->boot_count;
            ctr[1] = s->drbg_block++;
            ctr[2] = 0x54454D53u;
            ctr[3] = 0x31305245u;
            dlms_aes128_encrypt(s->drbg_rk,
                                (const uint8_t *)ctr,
                                s->drbg_buf);
            s->drbg_used = 0;
        }
        uint8_t take = (uint8_t)(16u - s->drbg_used);
        if (take > len) take = len;
        memcpy(out, s->drbg_buf + s->drbg_used, take);
        s->drbg_used = (uint8_t)(s->drbg_used + take);
        out += take; len = (uint8_t)(len - take);
    }
}
static void assoc_clear(dlms_hdlc_t *h)
{
    volatile uint8_t *v;
    h->assoc_state = 0;
    h->blk_next_no = 0;            /* link/assoc reset ends long GET */
    h->assoc_ciphering = 0;
    h->assoc_mech = 0;
    h->ctos_len = 0;
    h->stoc_len = 0;
    v = h->ctos; for (int i = 0; i < 16; i++) v[i] = 0;
    v = h->stoc; for (int i = 0; i < 16; i++) v[i] = 0;
}

/* Invocation counters. Persistent storage (cfg pointers) holds
 * tx = next value to use, rx = last accepted (0xFFFFFFFF =
 * none seen yet, provisioned by caller). The tx counter is
 * advanced in storage before the frame is sent, so a crash can
 * only waste values, never reuse a (key, IV) pair. */
static uint32_t ic_tx_next(dlms_hdlc_t *h)
{
    if (h->assoc && h->assoc->tx_ic) {
        uint32_t v = *h->assoc->tx_ic;
        *h->assoc->tx_ic = v + 1u;
        return v;
    }
    return h->ic_tx_i++;
}

static int ic_rx_accept(dlms_hdlc_t *h, uint32_t ic)
{
    if (h->assoc && h->assoc->rx_ic_last) {
        uint32_t last = *h->assoc->rx_ic_last;
        if (last != 0xFFFFFFFFu && ic <= last) return 0;
        *h->assoc->rx_ic_last = ic;
        return 1;
    }
    if (h->ic_rx_valid && ic <= h->ic_rx_i) return 0;
    h->ic_rx_i = ic;
    h->ic_rx_valid = 1;
    return 1;
}

/* BER length at p[0..avail): returns value length, *hdr = bytes
 * consumed, or -1 if malformed / overruns avail. */
static int ber_len(const uint8_t *p, uint16_t avail, uint16_t *hdr)
{
    if (avail < 1u) return -1;
    if (p[0] < 0x80u) { *hdr = 1; return p[0]; }
    if (p[0] == 0x81u && avail >= 2u) { *hdr = 2; return p[1]; }
    if (p[0] == 0x82u && avail >= 3u) {
        *hdr = 3;
        return (int)(((uint16_t)p[1] << 8) | p[2]);
    }
    return -1;
}

/* Find a top-level field tag inside an AARQ body (fields after
 * the outer 0x60 + length). Returns value pointer/length. */
static const uint8_t *aarq_field(const uint8_t *apdu, uint16_t alen,
                                 uint8_t tag, uint16_t *vlen)
{
    uint16_t hdr;
    int outer = ber_len(apdu + 1, (uint16_t)(alen - 1u), &hdr);
    if (outer < 0 || (uint16_t)(1u + hdr + outer) > alen) return 0;
    uint16_t off = (uint16_t)(1u + hdr);
    uint16_t end = (uint16_t)(off + outer);
    while (off + 2u <= end) {
        uint16_t lh;
        int l = ber_len(apdu + off + 1, (uint16_t)(end - off - 1u), &lh);
        if (l < 0 || off + 1u + lh + (uint16_t)l > end) return 0;
        if (apdu[off] == tag) {
            *vlen = (uint16_t)l;
            return apdu + off + 1u + lh;
        }
        off = (uint16_t)(off + 1u + lh + (uint16_t)l);
    }
    return 0;
}

/* Inner primitive (tag + short length) inside a constructed
 * field value, e.g. [12] AC .. 80 .. or [30] BE .. 04 ... */
static const uint8_t *inner_prim(const uint8_t *v, uint16_t vlen,
                                 uint8_t tag, uint16_t *plen)
{
    uint16_t hdr;
    int l;
    if (!v || vlen < 2u || v[0] != tag) return 0;
    l = ber_len(v + 1, (uint16_t)(vlen - 1u), &hdr);
    if (l < 0 || 1u + hdr + (uint16_t)l > vlen) return 0;
    *plen = (uint16_t)l;
    return v + 1u + hdr;
}

/* DLMS OID 2.16.756.5.8.<kind>.<id> as encoded in AARQ fields
 * [1]/[11]: 06 07 60 85 74 05 08 <kind> <id>. Returns id or -1;
 * kind: 1 = application context, 2 = authentication mechanism. */
static int dlms_oid_id(const uint8_t *v, uint16_t vlen, uint8_t kind)
{
    if (!v || vlen != 9u || v[0] != 0x06u || v[1] != 0x07u ||
        v[2] != 0x60u || v[3] != 0x85u || v[4] != 0x74u ||
        v[5] != 0x05u || v[6] != 0x08u || v[7] != kind)
        return -1;
    return v[8];
}

/* Validate the xDLMS InitiateRequest inside user-information:
 * 01, three optional fields (dedicated-key / response-allowed /
 * quality-of-service, presence byte each), version 06,
 * conformance 5F 1F 04 .., client-max-receive-pdu-size (2 B).
 * We negotiate our own conformance/PDU size in the AARE
 * regardless; this only rejects garbage early. */
static int initiate_ok(const uint8_t *p, uint16_t n)
{
    uint16_t off = 1;
    if (n < 12u || p[0] != 0x01u) return 0;
    for (int i = 0; i < 3; i++) {
        if (off >= n) return 0;
        if (p[off] == 0u) { off++; continue; }
        if (p[off] != 1u) return 0;
        off++;
        if (i == 0) {                    /* dedicated key: len + bytes */
            if (off >= n) return 0;
            off = (uint16_t)(off + 1u + p[off]);
        } else {
            off++;                       /* boolean / integer8 value */
        }
        if (off > n) return 0;
    }
    if (off + 9u > n || p[off] != 0x06u) return 0;      /* version 6 */
    if (p[off + 1u] != 0x5Fu || p[off + 2u] != 0x1Fu ||
        p[off + 3u] != 0x04u)
        return 0;                                        /* conformance */
    return 1;
}

/* AARE construction lives in the AARE overlay slot on target
 * (5bf, fw/dlms_aare.c); aare_hook is the trampoline. No hook
 * (overlay absent) drops the AARQ: association unavailable,
 * fail-closed, metering/plain legacy GET unaffected. */
static uint16_t build_aare(dlms_hdlc_t *h, uint8_t *resp, int accepted,
                           uint8_t diag, uint8_t context_id,
                           int include_stoc)
{
    return dlms_build_aare(h, resp, accepted, diag, context_id,
                           include_stoc);
}

static uint16_t handle_aarq(dlms_hdlc_t *h, const uint8_t *apdu,
                            uint16_t alen, uint8_t *resp)
{
    const dlms_assoc_cfg_t *cfg = h->assoc;
    uint16_t vlen = 0, plen = 0;
    const uint8_t *v;
    int context_id, mech = 0;
    const uint8_t *auth = 0;
    uint16_t auth_len = 0;
    const uint8_t *title = 0;

    assoc_clear(h);
    v = aarq_field(apdu, alen, 0xA1u, &vlen);
    context_id = dlms_oid_id(v, vlen, 1u);
    if (context_id != 1 && context_id != 3)
        return build_aare(h, resp, 0, 2, 1, 0);
    v = aarq_field(apdu, alen, 0x8Bu, &vlen);
    if (v) {
        /* mechanism-name [11] is IMPLICIT: OID content bytes only,
         * no 06 07 tag/length (unlike explicit application-context). */
        if (vlen != 7u || v[0] != 0x60u || v[1] != 0x85u ||
            v[2] != 0x74u || v[3] != 0x05u || v[4] != 0x08u ||
            v[5] != 0x02u)
            return build_aare(h, resp, 0, 11, (uint8_t)context_id, 0);
        mech = v[6];
    }
    v = aarq_field(apdu, alen, 0xACu, &vlen);
    if (v) auth = inner_prim(v, vlen, 0x80u, &auth_len);
    v = aarq_field(apdu, alen, 0xA6u, &vlen);
    if (v) {
        const uint8_t *t = inner_prim(v, vlen, 0x80u, &plen);
        if (t && plen == 8u) title = t;
    }
    v = aarq_field(apdu, alen, 0xBEu, &vlen);
    {
        const uint8_t *init = inner_prim(v, vlen, 0x04u, &plen);
        if (!init || !initiate_ok(init, plen))
            return build_aare(h, resp, 0, 1, (uint8_t)context_id, 0);
    }
    if (title) {
        for (int i = 0; i < 8; i++) h->client_title[i] = title[i];
    } else if (cfg && cfg->client_sys_title) {
        for (int i = 0; i < 8; i++) h->client_title[i] = cfg->client_sys_title[i];
    } else {
        for (int i = 0; i < 8; i++) h->client_title[i] = 0;
    }

    if (mech == 0) {
        if (context_id != 1 || (cfg && !cfg->allow_no_auth))
            return build_aare(h, resp, 0, cfg ? 14 : 11,
                              (uint8_t)context_id, 0);
        h->assoc_state = 2;
        h->assoc_mech = 0;
        return build_aare(h, resp, 1, 0, 1, 0);
    }
    if (mech == 1) {                     /* LLS password */
        uint8_t diff = 0;
        if (!cfg || !cfg->lls_password || !auth ||
            auth_len != cfg->lls_len)
            return build_aare(h, resp, 0, 13, (uint8_t)context_id, 0);
        for (int i = 0; i < auth_len; i++)
            diff |= (uint8_t)(auth[i] ^ cfg->lls_password[i]);
        if (diff)
            return build_aare(h, resp, 0, 13, (uint8_t)context_id, 0);
        if (context_id == 3 &&
            (!cfg->enc_key || !cfg->auth_key || !cfg->server_sys_title))
            return build_aare(h, resp, 0, 13, 3, 0);
        h->assoc_state = 2;
        h->assoc_mech = 1;
        h->assoc_ciphering = (uint8_t)(context_id == 3);
        return build_aare(h, resp, 1, 0, (uint8_t)context_id, 0);
    }
    if (mech == 5) {                     /* HLS-GMAC, suite 0 */
        if (!cfg || !cfg->allow_hls_gmac || context_id != 3 ||
            !cfg->enc_key || !cfg->auth_key || !cfg->server_sys_title ||
            !auth || auth_len < 8u || auth_len > 16u)
            return build_aare(h, resp, 0, 13, (uint8_t)context_id, 0);
        for (int i = 0; i < auth_len; i++) h->ctos[i] = auth[i];
        h->ctos_len = (uint8_t)auth_len;
        h->stoc_len = 16;
        sec_rng_ctx((sec_store_t *)h->blk_hook_ctx,
                    h->stoc, h->stoc_len);
        h->assoc_state = 1;              /* pending ACTION reply */
        h->assoc_mech = 5;
        h->assoc_ciphering = 1;
        return build_aare(h, resp, 1, 0, 3, 1);
    }
    return build_aare(h, resp, 0, 11, (uint8_t)context_id, 0);
}

/* GET-request (normal / with-list) -> GET-response APDU in resp
 * (no LLC). Returns APDU length or 0 if malformed/over cap. */

__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind != KIND085_AARQ) return -1;
    c->o.hdlc->blk_hook_ctx = c->o.sec;  /* HLS rng store */
    return (int)handle_aarq(c->o.hdlc, c->o.apdu, c->o.alen,
                            c->o.resp);
}
