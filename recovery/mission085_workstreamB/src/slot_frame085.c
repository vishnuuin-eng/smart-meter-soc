/* M085 FRAME leaf slot: HDLC frame parse + framing.
 * Production dlms_hdlc.c fcs/build2/build/assoc_clear/
 * frame_apdu verbatim; handle() head (982-1030) as PARSE
 * stage returning DROP/TX-ready/APDU dispatch info in ctx.
 * Resident orchestrates APDU slots between PARSE and
 * FRAME_APDU/FRAME_GLO. Extra 2 slot loads per DLMS frame
 * vs resident framing: latency tradeoff documented. */
#include "dlms_hdlc.h"
#include "ctx085.h"
#include "lib.c"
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

static int frame_parse(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    const uint8_t *b = h->buf;
    uint16_t len = h->len;
    c->frame_action = FRAME085_DROP;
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
    c->frame_client = client; c->frame_ctrl = ctrl;
    if ((ctrl & 0x03u) == 0x03u) {
        uint8_t u = (uint8_t)(ctrl & ~0x10u);
        if (u == 0x83u || u == 0x43u) {
            h->ns = 0;
            assoc_clear(h);
            c->frame_len = build(c->tx, client, h->server_addr,
                                 (uint8_t)(0x63u | (ctrl & 0x10u)),
                                 0, 0);
            c->frame_action = FRAME085_TX;
            return (int)c->frame_len;
        }
        return 0;
    }
    if (ctrl & 0x01u) return 0;
    if (len < 9u + 3u + 3u) return 0;
    uint16_t hc = fcs(b, 5);
    if ((uint8_t)hc != b[5] || (uint8_t)(hc >> 8) != b[6])
        return 0;
    const uint8_t *info = b + 7;
    if (info[0] != 0xE6u || info[1] != 0xE6u || info[2] != 0x00u)
        return 0;
    if ((uint16_t)(ilen - 3u) < 3u) return 0;
    if (info[3] == 0x62u) {  /* RLRQ -> RLRE, production */
        uint8_t *resp = c->tx + 19;
        assoc_clear(h);
        resp[0] = 0x63u; resp[1] = 0x03u;
        resp[2] = 0x80u; resp[3] = 0x01u; resp[4] = 0x00u;
        c->frame_len = frame_apdu(h, c->tx, client, ctrl, 5u);
        c->frame_action = FRAME085_TX;
        return (int)c->frame_len;
    }
    c->frame_apdu_off = 10u;  /* buf: hdr7 + LLC3 */
    c->frame_apdu_len = (uint16_t)(ilen - 3u);
    c->frame_action = FRAME085_APDU;
    return (int)c->frame_apdu_len;
}
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    dlms_hdlc_t *h = c->o.hdlc;
    if (c->o.kind == KIND085_FRAME_PARSE)
        return frame_parse(c);
    if (c->o.kind == KIND085_FRAME_APDU)
        return (int)frame_apdu(h, c->tx, c->frame_client,
                               c->frame_ctrl,
                               (uint16_t)c->o.blk_arg);
    if (c->o.kind == KIND085_FRAME_GLO) {
        /* production glo prefix + build2; cipher body in stage */
        uint8_t *prefix = c->tx + 16;
        uint16_t pn = 0;
        int clen = c->o.blk_arg;
        prefix[pn++] = 0xE6u; prefix[pn++] = 0xE7u;
        prefix[pn++] = 0x00u; prefix[pn++] = 0xCCu;
        if (clen < 0x80) prefix[pn++] = (uint8_t)clen;
        else { prefix[pn++] = 0x81u;
               prefix[pn++] = (uint8_t)clen; }
        uint8_t rctrl = (uint8_t)(((c->frame_ctrl >> 1) + 1u) << 5)
                      | 0x10u | (uint8_t)(h->ns << 1);
        h->ns = (uint8_t)((h->ns + 1u) & 7u);
        return (int)build2(c->tx, c->frame_client,
                           h->server_addr, rctrl, prefix, pn,
                           c->stage, (uint16_t)clen);
    }
    return -1;
}
