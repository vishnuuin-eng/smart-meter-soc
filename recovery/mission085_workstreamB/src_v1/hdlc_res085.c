/* M085 resident HDLC: byte collector + frame dispatch only.
 * fcs/build2/build/assoc_clear/frame_apdu/dlms_hdlc_init are
 * verbatim production fw/dlms_hdlc.c (ranges noted); handle()
 * is the production skeleton with process_get/handle_aarq/
 * handle_action/handle_glo_get/set_hook replaced by leaf-slot
 * calls orchestrated here (APDU staging in ctx->stage).
 * Association gating, FCS/HCS/LLC checks, U/RLRQ handling and
 * fail-closed degradation are production semantics unchanged. */
#include "dlms_hdlc.h"
#include "ctx085.h"
#include "../../mission069_rtlfw/fw/overlay2.h"
extern ctx085_t g_ctx085;
extern int res_overlay_run(uint32_t slot, uint8_t kind);
static uint16_t fcs(const uint8_t *p, uint16_t n)
{
    uint16_t c = 0xFFFFu;
    while (n--) {
        c ^= *p++;
        for (int i = 0; i < 8; i++)
            c = (c & 1u) ? (uint16_t)((c >> 1) ^ 0x8408u) : (uint16_t)(c >> 1);
    }
    return (uint16_t)~c;
}

/* Build a frame into tx; info is prefix||body (either may be
 * empty). Returns total length including both flags. The split
 * lets ciphered bodies live in h->buf while the LLC/APDU-tag
 * prefix sits in the tx scratch, avoiding a second frame buffer
 * (SRAM PPA). */
static uint16_t build2(uint8_t *tx, uint8_t dest, uint8_t src, uint8_t ctrl,
                       const uint8_t *prefix, uint16_t plen,
                       const uint8_t *body, uint16_t blen)
{
    uint16_t ilen = (uint16_t)(plen + blen);
    uint16_t flen = (uint16_t)(5u + (ilen ? 2u : 0u) + ilen + 2u);
    uint16_t n = 0;
    tx[n++] = 0x7Eu;
    tx[n++] = (uint8_t)(0xA0u | (flen >> 8));
    tx[n++] = (uint8_t)flen;
    tx[n++] = dest;
    tx[n++] = src;
    tx[n++] = ctrl;
    if (ilen) {
        uint16_t h = fcs(tx + 1, 5);
        tx[n++] = (uint8_t)h;
        tx[n++] = (uint8_t)(h >> 8);
        for (uint16_t i = 0; i < plen; i++) tx[n++] = prefix[i];
        for (uint16_t i = 0; i < blen; i++) tx[n++] = body[i];
    }
    uint16_t f = fcs(tx + 1, (uint16_t)(n - 1u));
    tx[n++] = (uint8_t)f;
    tx[n++] = (uint8_t)(f >> 8);
    tx[n++] = 0x7Eu;
    return n;
}

static uint16_t build(uint8_t *tx, uint8_t dest, uint8_t src, uint8_t ctrl,
                      const uint8_t *info, uint16_t ilen)
{
    return build2(tx, dest, src, ctrl, info, ilen, 0, 0);
}


/* ---- load profile (class 7, 1.0.99.1.0.255, milestone 5ad) ---- */
void assoc_clear085(dlms_hdlc_t *h)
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
static uint16_t frame_apdu(dlms_hdlc_t *h, uint8_t *tx, uint8_t client,
                           uint8_t ctrl, uint16_t apdu_len)
{
    uint8_t *resp = tx + 16;
    resp[0] = 0xE6u; resp[1] = 0xE7u; resp[2] = 0x00u;
    uint8_t rctrl = (uint8_t)(((ctrl >> 1) + 1u) << 5)
                  | 0x10u
                  | (uint8_t)(h->ns << 1);
    h->ns = (uint8_t)((h->ns + 1u) & 7u);
    return build(tx, client, h->server_addr, rctrl, resp,
                 (uint16_t)(3u + apdu_len));
}
void dlms_hdlc_init(dlms_hdlc_t *h)
{
    h->len = 0;
    h->want = 0;
    h->in_frame = 0;
    h->server_addr = 0x03u;    /* logical device 1 */
    h->ns = 0;
    h->clock_fn = 0;
    h->profile = 0;
    h->profile_flash = 0;
    h->assoc = 0;
    h->set_hook = 0;
    h->set_hook_ctx = 0;
    h->aare_hook = 0;
    h->aare_hook_ctx = 0;
    h->blk_hook = 0;
    h->blk_hook_ctx = 0;
    h->ic_tx_i = 0;
    h->ic_rx_i = 0;
    h->ic_rx_valid = 0;
    h->blk_next_no = 0;
    h->blk_has_pending = 0;
    assoc_clear085(h);
}

/* M085: run one APDU slot; apdu/resp/cap set by caller.
 * Returns APDU length, 0 = drop, -1 = slot unavailable. */
static int run_apdu(uint32_t slot, uint8_t kind,
                    const uint8_t *apdu, uint16_t alen,
                    uint8_t *resp, uint16_t cap)
{
    g_ctx085.o.apdu = apdu; g_ctx085.o.alen = alen;
    g_ctx085.o.resp = resp; g_ctx085.o.cap = cap;
    return res_overlay_run(slot, kind);
}

/* Production handle() skeleton (dlms_hdlc.c:982-1052). */
static uint16_t handle085(dlms_hdlc_t *h, const dlms_objects_t *o,
                          uint8_t *tx)
{
    const uint8_t *b = h->buf;
    uint16_t len = h->len;
    if (len < 7u) return 0;
    if ((b[0] & 0xF0u) != 0xA0u) return 0;
    if (b[0] & 0x08u) return 0;
    if (b[2] != h->server_addr) return 0;
    uint16_t f = fcs(b, (uint16_t)(len - 2u));
    if ((uint8_t)f != b[len - 2u] || (uint8_t)(f >> 8) != b[len - 1u])
        return 0;
    uint8_t client = b[3];
    uint8_t ctrl = b[4];
    uint16_t ilen = (uint16_t)(len - 9u);
    if ((ctrl & 0x03u) == 0x03u) {
        uint8_t u = (uint8_t)(ctrl & ~0x10u);
        if (u == 0x83u || u == 0x43u) {
            h->ns = 0;
            assoc_clear085(h);
            return build(tx, client, h->server_addr,
                         (uint8_t)(0x63u | (ctrl & 0x10u)), 0, 0);
        }
        return 0;
    }
    if (ctrl & 0x01u) return 0;
    if (len < 9u + 3u + 3u) return 0;
    uint16_t hc = fcs(b, 5);
    if ((uint8_t)hc != b[5] || (uint8_t)(hc >> 8) != b[6]) return 0;
    const uint8_t *info = b + 7;
    if (info[0] != 0xE6u || info[1] != 0xE6u || info[2] != 0x00u)
        return 0;
    const uint8_t *apdu = info + 3;
    uint16_t alen = (uint16_t)(ilen - 3u);
    if (alen < 3u) return 0;
    uint8_t *resp = tx + 19;
    uint16_t cap = (uint16_t)(DLMS_MAX_FRAME - 19u);
    int n;
    if (apdu[0] == 0x60u) {                    /* AARQ -> ASSOC */
        n = run_apdu(SLOT085_ASSOC, KIND085_AARQ, apdu, alen,
                     resp, cap);
        return n > 0 ? frame_apdu(h, tx, client, ctrl,
                                  (uint16_t)n) : 0u;
    }
    if (apdu[0] == 0x62u) {                    /* RLRQ -> RLRE */
        assoc_clear085(h);
        resp[0] = 0x63u; resp[1] = 0x03u;
        resp[2] = 0x80u; resp[3] = 0x01u; resp[4] = 0x00u;
        return frame_apdu(h, tx, client, ctrl, 5);
    }
    if (apdu[0] == 0xC3u) {                    /* ACTION -> ASSOC */
        n = run_apdu(SLOT085_CRYPTO, KIND085_ACTION, apdu, alen,
                     resp, cap);
        return n > 0 ? frame_apdu(h, tx, client, ctrl,
                                  (uint16_t)n) : 0u;
    }
    if (apdu[0] == 0xC8u) {                    /* glo-GET staged */
        /* 1: ASSOC decipher -> plaintext GET APDU in stage[].
         *    Tag verify + IC replay check inside slot, exactly
         *    production handle_glo_get order. */
        n = run_apdu(SLOT085_CRYPTO, KIND085_GLO_DEC, apdu, alen,
                     resp, cap);
        if (n <= 0) return 0;
        /* 2: GET slot on staged plaintext, response cap as
         *    production (MAX_FRAME-48) into resp. stage[] holds
         *    the request, so resp must not alias it. */
        int rn = run_apdu(SLOT085_GET, KIND085_GET,
                          g_ctx085.stage, (uint16_t)n, resp,
                          (uint16_t)(DLMS_MAX_FRAME - 48u));
        if (rn <= 0) return 0;
        /* 3: ASSOC cipher resp -> cipher body in stage[]. */
        int clen = run_apdu(SLOT085_CRYPTO, KIND085_GLO_ENC,
                            resp, (uint16_t)rn, resp, cap);
        if (clen <= 0) return 0;
        uint8_t *prefix = tx + 16;
        uint16_t pn = 0;
        prefix[pn++] = 0xE6u; prefix[pn++] = 0xE7u;
        prefix[pn++] = 0x00u; prefix[pn++] = 0xCCu;
        if (clen < 0x80) prefix[pn++] = (uint8_t)clen;
        else { prefix[pn++] = 0x81u;
               prefix[pn++] = (uint8_t)clen; }
        uint8_t rctrl = (uint8_t)(((ctrl >> 1) + 1u) << 5)
                      | 0x10u | (uint8_t)(h->ns << 1);
        h->ns = (uint8_t)((h->ns + 1u) & 7u);
        return build2(tx, client, h->server_addr, rctrl,
                      prefix, pn, g_ctx085.stage,
                      (uint16_t)clen);
    }
    if (apdu[0] != 0xC0u && apdu[0] != 0xC1u) return 0;
    if (h->assoc && (h->assoc_state != 2 || h->assoc_ciphering))
        return 0;
    if (apdu[0] == 0xC0u) {                    /* GET -> GET slot */
        n = run_apdu(SLOT085_GET, KIND085_GET, apdu, alen,
                     resp, cap);
        return n > 0 ? frame_apdu(h, tx, client, ctrl,
                                  (uint16_t)n) : 0u;
    }
    /* SET -> SET slot; unavailable = temporary-failure (2),
     * production set_hook semantics (main.c:257-273). */
    g_ctx085.o.clock_set = g_ctx085.o.clock_set; /* set at boot */
    g_ctx085.o.profile = h->profile;
    n = run_apdu(SLOT085_SET, OVERLAY_KIND_SET, apdu, alen,
                 resp, cap);
    if (n > 0) return frame_apdu(h, tx, client, ctrl,
                                 (uint16_t)n);
    if (n == 0) return 0;
    if (cap < 4u || alen < 3u) return 0;
    resp[0] = 0xC5u; resp[1] = 0x01u; resp[2] = apdu[2];
    resp[3] = 2u;
    return frame_apdu(h, tx, client, ctrl, 4u);
}

/* Production dlms_hdlc_feed collector (1079-1101), handle
 * target replaced by handle085. */
uint16_t dlms_hdlc_feed(dlms_hdlc_t *h, const dlms_objects_t *o,
                        uint8_t byte, uint8_t *tx)
{
    if (!h->in_frame) {
        if (byte == 0x7Eu) { h->in_frame = 1; h->len = 0;
                             h->want = 0; }
        return 0;
    }
    if (h->want && h->len == h->want) {
        h->in_frame = 0;
        if (byte != 0x7Eu) return 0;
        return handle085(h, o, tx);
    }
    if (byte == 0x7Eu && h->len == 0u) return 0;
    if (h->len >= DLMS_MAX_FRAME) { h->in_frame = 0; return 0; }
    h->buf[h->len++] = byte;
    if (h->len == 2u) {
        h->want = (uint16_t)(((h->buf[0] & 0x07u) << 8)
                             | h->buf[1]);
        if (h->want < 7u || h->want > DLMS_MAX_FRAME)
            h->in_frame = 0;
    }
    return 0;
}
