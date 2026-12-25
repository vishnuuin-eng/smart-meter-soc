/* M085 CRYPTO leaf slot: ACTION HLS + glo decipher/cipher
 * stages. Split from ASSOC because AARQ+AARE+ACTION+glo+
 * crypto exceeded 3 KB (measured, evidence). Production
 * dlms_hdlc.c:548-605 assoc_clear/IC/ber_len verbatim;
 * action/glo are APDU-staged adaptations of 855-981. */
#include "dlms_hdlc.h"
#include "dlms_crypto.h"
#include "ctx085.h"
#define DLMS_CRYPTO_HW_AES
#include "dlms_crypto.c"
#include "lib.c"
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

/* ACTION APDU stage (production handle_action 855-927,
 * framing removed: resp is the APDU buffer). */
static uint16_t action_apdu(dlms_hdlc_t *h, const uint8_t *apdu,
                            uint16_t alen, uint8_t *resp,
                            uint16_t cap)
{
    uint16_t n = 0;
    if (alen < 13u || apdu[1] != 0x01u || cap < 16u) return 0;
    resp[n++] = 0xC7u; resp[n++] = 0x01u; resp[n++] = apdu[2];
    if (h->assoc_state != 1 || !h->assoc ||
        apdu[3] != 0x00u || apdu[4] != 0x0Fu ||
        apdu[5] != 0x00u || apdu[6] != 0x00u || apdu[7] != 0x28u ||
        apdu[8] != 0x00u || apdu[9] != 0x00u || apdu[10] != 0xFFu ||
        apdu[11] != 0x01u || apdu[12] != 0x01u || alen < 15u ||
        apdu[13] != 0x09u)
        goto fail;
    {
        uint16_t hdr;
        int flen = ber_len(apdu + 14, (uint16_t)(alen - 14u),
                           &hdr);
        const uint8_t *f;
        uint32_t ic = 0;
        int plen;
        if (flen < 0 || 14u + hdr + (uint16_t)flen > alen)
            goto fail;
        f = apdu + 14u + hdr;
        if (f[0] != DLMS_SC_AUTH) goto fail;
        plen = dlms_decipher(h->assoc->enc_key,
                             h->assoc->auth_key,
                             h->client_title, f, (uint16_t)flen,
                             (uint8_t *)f + 5,
                             (uint16_t)(flen - 5), &ic);
        if (plen < 0) goto fail;
        if (!ic_rx_accept(h, ic)) goto fail;
        if (plen != h->stoc_len) goto fail;
        uint8_t diff = 0;
        for (int i = 0; i < plen; i++)
            diff |= (uint8_t)(f[5 + i] ^ h->stoc[i]);
        if (diff) goto fail;
    }
    {
        /* cipher body straight after APDU header in resp;
         * ctos is in h, no aliasing with resp. */
        uint16_t blen = dlms_cipher(h->assoc->enc_key,
                                    h->assoc->auth_key,
                                    h->assoc->server_sys_title,
                                    ic_tx_next(h), DLMS_SC_AUTH,
                                    h->ctos, h->ctos_len,
                                    resp + 7,
                                    (uint16_t)(cap - 7u));
        if (!blen) goto fail;
        h->assoc_state = 2;
        resp[n++] = 0x00u; resp[n++] = 0x01u;
        resp[n++] = 0x09u; resp[n++] = (uint8_t)blen;
        return (uint16_t)(7u + blen);
    }
fail:
    assoc_clear(h);
    resp[n++] = 250u; resp[n++] = 0x00u;
    return n;
}

/* glo decipher stage (production handle_glo_get head,
 * 929-957): plaintext GET APDU copied to stage[]. */
static int glo_dec(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    const uint8_t *apdu = c->o.apdu;
    uint16_t alen = c->o.alen, hdr;
    int blen = ber_len(apdu + 1, (uint16_t)(alen - 1u), &hdr);
    const uint8_t *body;
    uint32_t ic = 0;
    int plen;
    if (h->assoc_state != 2 || !h->assoc_ciphering || !h->assoc ||
        !h->assoc->enc_key || !h->assoc->auth_key ||
        !h->assoc->server_sys_title)
        return 0;
    if (blen < 0 || 1u + hdr + (uint16_t)blen > alen) return 0;
    body = apdu + 1u + hdr;
    if (body[0] != (DLMS_SC_AUTH | DLMS_SC_ENC)) return 0;
    plen = dlms_decipher(h->assoc->enc_key, h->assoc->auth_key,
                         h->client_title, body, (uint16_t)blen,
                         (uint8_t *)body + 5,
                         (uint16_t)(blen - 5), &ic);
    if (plen < 0) return 0;
    if (!ic_rx_accept(h, ic)) return 0;
    if (plen > DLMS_MAX_FRAME) return 0;
    memcpy(c->stage, body + 5, (uint16_t)plen);
    c->stage_len = (uint16_t)plen;
    return plen;
}

/* glo cipher stage (production handle_glo_get tail):
 * GET-response APDU in o.apdu -> cipher body in stage[]. */
static int glo_enc(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    uint16_t clen = dlms_cipher(h->assoc->enc_key,
                                h->assoc->auth_key,
                                h->assoc->server_sys_title,
                                ic_tx_next(h),
                                DLMS_SC_AUTH | DLMS_SC_ENC,
                                c->o.apdu, c->o.alen,
                                c->stage, DLMS_MAX_FRAME);
    c->stage_len = clen;
    return (int)clen;
}


__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    switch (c->o.kind) {
    case KIND085_ACTION:
        return (int)action_apdu(c->o.hdlc, c->o.apdu, c->o.alen,
                                c->o.resp, c->o.cap);
    case KIND085_GLO_DEC: return glo_dec(c);
    case KIND085_GLO_ENC: return glo_enc(c);
    default: return -1;
    }
}
