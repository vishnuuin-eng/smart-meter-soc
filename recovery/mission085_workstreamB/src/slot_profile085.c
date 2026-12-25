/* M085 PROFILE leaf slot: profile-buffer orchestration
 * (production get_profile_block/get_next_block/blk_datablock/
 * blk_encode_left/get_profile_truncated/blk_parse/get_profile)
 * as a resumable state machine. Each production blk_op() call
 * becomes RET085_BLK_REQ to resident, which runs the BLK phase
 * slot and re-enters with KIND085_PROFILE_RESUME + blk_result.
 * Order, error codes and state updates follow production;
 * locals that live across a blk_op are in ctx085 blk_* fields.
 * No dlms_block/pf_iter code in this slot. */
#include "dlms_hdlc.h"
#include "dlms_block.h"
#include "ctx085.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "profile_flash.c"  /* pf_count only survives gc */
#include "lib.c"
enum { ST_PARSE, ST_COUNT, ST_EL_FETCH, ST_EL_ENCODE,
       ST_DB_FETCH, ST_DB_ENCODE, ST_TR_LAST4, ST_TR_ENCODE,
       ST_TR_SCAN, ST_TR_FETCH, ST_TR_FENC };
static int req(ctx085_t *c, uint8_t stage, uint8_t op,
               int32_t arg, int32_t arg2, uint8_t invoke,
               uint8_t *resp)
{
    c->blk_stage = stage; c->blk_req_op = op;
    c->blk_req_arg = arg; c->blk_req_arg2 = arg2;
    c->blk_req_invoke = invoke; c->blk_req_resp = resp;
    return RET085_BLK_REQ;
}
static uint16_t put_u32(uint8_t *out, uint32_t v)
{
    out[0] = 6u;                         /* double-long-unsigned */
    out[1] = (uint8_t)(v >> 24);
    out[2] = (uint8_t)(v >> 16);
    out[3] = (uint8_t)(v >> 8);
    out[4] = (uint8_t)v;
    return 5u;
}

/* One capture-object descriptor: structure{long-unsigned class,
 * octet-string logical_name, integer attr, long-unsigned index}. */
static uint16_t put_capture_obj(uint8_t *out, uint16_t class_id,
                                uint8_t a, uint8_t b, uint8_t c,
                                uint8_t d, uint8_t e)
{
    out[0] = 2u; out[1] = 4u;            /* structure of 4 */
    out[2] = 18u;                        /* long-unsigned */
    out[3] = (uint8_t)(class_id >> 8);
    out[4] = (uint8_t)class_id;
    out[5] = 9u; out[6] = 6u;            /* octet-string, 6 B */
    out[7] = a; out[8] = b; out[9] = c; out[10] = d; out[11] = e;
    out[12] = 255u;
    out[13] = 15u; out[14] = 2u;         /* integer: attribute 2 */
    out[15] = 18u; out[16] = 0u; out[17] = 0u;  /* data_index 0 */
    return 18u;
}


/* ---- selective access (5af) ---- */
static uint16_t put_err(uint8_t *out, uint16_t cap, uint8_t err)
{
    if (cap < 2u) return 0;
    out[0] = 0x01u; out[1] = err;
    return 2u;
}

/* ---- block transfer (5bf), overlay-relocated CP002-06 ----
 * The cluster (range parse, scan/count/fetch, entry encode,
 * datablock header) lives in SPI-flash overlay slots
 * (fw/dlms_block.c, one phase per 1 KB window); resident code
 * below is orchestration only: descriptor defaults + entry
 * selector parse, block-fill arithmetic, error mapping and
 * blk_remaining/blk_next_no bookkeeping. Overlay unavailable
 * (blk_hook NULL or -1) degrades fail-closed: profile-buffer
 * GET / with-list answer temporary-failure (2), GET-next and
 * mid-block failures drop the response and abort the
 * transfer. Metering and non-profile GET never depend on it.
 * put_axdr_len/blk_esize are resident copies (the overlay has
 * its own) because fill arithmetic and the normal-response
 * header need them without an overlay load. */

/* A-XDR length: <128 one byte, else 0x81/0x82 + big-endian. */
static uint16_t put_axdr_len(uint8_t *out, uint32_t v)
{
    if (v < 128u) { out[0] = (uint8_t)v; return 1u; }
    if (v < 256u) { out[0] = 0x81u; out[1] = (uint8_t)v; return 2u; }
    out[0] = 0x82u; out[1] = (uint8_t)(v >> 8); out[2] = (uint8_t)v;
    return 3u;
}

static uint16_t blk_esize(const dlms_hdlc_t *h)
{
    uint16_t s = 2u;
    for (uint8_t i = 0; i < h->blk_ncols; i++)
        s = (uint16_t)(s + (h->blk_cols[i] == 0u ? 14u : 5u));
    return s;
}


/* Production blk_parse (146-189); selector 1 yields PARSE_RANGE
 * request (stage ST_PARSE, continuation by blk_mode). Returns
 * 0 / data-access-result / RET085_BLK_REQ. */
static int blk_parse085(ctx085_t *c, const uint8_t *d,
                        uint16_t avail)
{
    dlms_hdlc_t *h = c->o.hdlc;
    uint8_t selector = d[9];
    const uint8_t *par = d + 10;
    uint16_t plen = (uint16_t)(avail - 10u);
    h->blk_selector = selector;
    h->blk_ncols = 5;
    for (uint8_t i = 0; i < 5u; i++) h->blk_cols[i] = i;
    h->blk_from = selector == 2u ? 1u : 0u;
    h->blk_to = selector == 1u ? 0xFFFFFFFFu : 0u;
    if (selector == 0u) return 0;
    if (plen < 2u || par[0] != 2u || par[1] != 4u) return 250;
    if (selector == 1u) {
        c->blk_desc = d; c->blk_desc_len = avail;
        return req(c, ST_PARSE, DLMS_BLK_OP_PARSE_RANGE,
                   0, 0, 0, 0);
    }
    if (selector != 2u) return 250;
    {
        uint16_t off = 2u;
        uint32_t v[4];
        for (int i = 0; i < 4; i++) {
            if (off + 5u > plen || par[off] != 6u) return 250;
            v[i] = ((uint32_t)par[off + 1u] << 24)
                 | ((uint32_t)par[off + 2u] << 16)
                 | ((uint32_t)par[off + 3u] << 8) | par[off + 4u];
            off = (uint16_t)(off + 5u);
        }
        h->blk_from = v[0] ? v[0] : 1u;
        h->blk_to = v[1];
        uint32_t from_sel = v[2] ? v[2] : 1u;
        uint32_t to_sel = v[3] ? v[3] : 5u;
        if (from_sel > to_sel || to_sel > 5u) return 250;
        h->blk_ncols = (uint8_t)(to_sel - from_sel + 1u);
        for (uint8_t i = 0; i < h->blk_ncols; i++)
            h->blk_cols[i] = (uint8_t)(from_sel - 1u + i);
        return off != plen ? 250 : 0;
    }
}
static uint16_t get_profile(dlms_hdlc_t *h, const uint8_t *d,
                            uint16_t avail, uint8_t *out, uint16_t cap)
{
    const dlms_profile_t *p = h->profile;
    uint8_t attr = d[8];
    uint16_t in_use = p ? p->in_use : 0u;
    if (attr == 2u)                      /* buffer (with-list path;
                                            GET-normal streams, 5bf) */
        return put_err(out, cap, 2u); /* trunc via state machine */
    if (d[9] != 0u)                      /* selective access: buffer only */
        return put_err(out, cap, 250u);
    if (attr == 1u) {                    /* logical_name */
        if (cap < 10u) return 0;
        out[0] = 0x00u; out[1] = 9u; out[2] = 6u;
        for (int i = 0; i < 6; i++) out[3 + i] = d[2 + i];
        return 9u;
    }
    if (attr == 3u) {                    /* capture_objects */
        if (cap < 93u) return 0;
        uint16_t k = 0;
        out[k++] = 0x00u;
        out[k++] = 1u; out[k++] = 5u;    /* array of 5 */
        k = (uint16_t)(k + put_capture_obj(out + k, 8u, 0, 0, 1, 0, 0));
        k = (uint16_t)(k + put_capture_obj(out + k, 3u, 1, 0, 1, 8, 0));
        k = (uint16_t)(k + put_capture_obj(out + k, 3u, 1, 0, 12, 7, 0));
        k = (uint16_t)(k + put_capture_obj(out + k, 3u, 1, 0, 11, 7, 0));
        k = (uint16_t)(k + put_capture_obj(out + k, 3u, 1, 0, 14, 7, 0));
        return k;
    }
    if (attr == 4u || attr == 7u || attr == 8u) {
        profile_flash_t *pf = h->profile_flash;
        bool flash = pf && pf->ready;
        uint32_t v = attr == 4u
            ? (p ? p->period_s : DLMS_PROFILE_DEFAULT_PERIOD_S)
            : attr == 7u ? (flash ? pf_count(pf) : in_use)
            : flash ? (uint32_t)pf->nsectors * PF_RECS_PER_SECTOR
                    : DLMS_PROFILE_ENTRIES;
        if (cap < 6u) return 0;
        out[0] = 0x00u;
        return (uint16_t)(1u + put_u32(out + 1, v));
    }
    return put_err(out, cap, 3u);        /* read-write-denied */
}

/* --- datablock (production blk_datablock 268-325) --- */
static int db_start(ctx085_t *c, uint8_t invoke,
                    uint32_t block_no, int32_t first_total);
static int db_loop(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    if (c->blk_sent >= c->blk_n) goto finish;
    {
        uint32_t want = c->blk_n - c->blk_sent > 4u
                        ? 4u : c->blk_n - c->blk_sent;
        c->blk_want = (int32_t)want;
        if (want)
            return req(c, ST_DB_FETCH, DLMS_BLK_OP_FETCH,
                       (int32_t)want, 0, 0, 0);
        c->blk_got = 0;
        return req(c, ST_DB_ENCODE,
                   c->blk_sent == 0 ? DLMS_BLK_OP_DATABLOCK
                                    : DLMS_BLK_OP_ENCODE,
                   c->blk_sent == 0 ? c->blk_first_total : 0,
                   c->blk_raw, c->blk_invoke,
                   c->blk_sent == 0 ? c->blk_resp_base
                                    : c->blk_resp_base + c->blk_k);
    }
finish:
    h->blk_remaining -= c->blk_sent;
    {
        bool last = h->blk_remaining == 0u;
        c->blk_resp_base[3] = last ? 1u : 0u;
        h->blk_next_no = last ? 0u : c->blk_block_no + 1u;
    }
    return (int)c->blk_k;
}
static int db_start(ctx085_t *c, uint8_t invoke,
                    uint32_t block_no, int32_t first_total)
{
    dlms_hdlc_t *h = c->o.hdlc;
    uint16_t esize = blk_esize(h);
    uint16_t ahdr = first_total >= 0
        ? (uint16_t)(1u + (first_total < 128 ? 1u
                           : first_total < 256 ? 2u : 3u)) : 0u;
    uint32_t n = 0;
    for (uint16_t lenb = 2u; lenb >= 1u; lenb--) {
        uint16_t room = (uint16_t)(c->blk_cap - 9u - lenb - ahdr);
        n = room / esize;
        if (n > h->blk_remaining) n = h->blk_remaining;
        if (ahdr + n * esize < 128u || lenb == 1u) break;
    }
    c->blk_ahdr = ahdr; c->blk_n = n;
    c->blk_raw = (uint16_t)(ahdr + n * esize);
    c->blk_sent = 0; c->blk_k = 0;
    c->blk_invoke = invoke; c->blk_block_no = block_no;
    c->blk_first_total = first_total;
    return db_loop(c);
}
/* --- encode_left (production 191-209) --- */
static int el_loop(ctx085_t *c)
{
    if (!c->blk_left) return (int)c->blk_k;
    uint32_t want = c->blk_left > 4u ? 4u : c->blk_left;
    c->blk_want = (int32_t)want;
    return req(c, ST_EL_FETCH, DLMS_BLK_OP_FETCH,
               (int32_t)want, 0, 0, 0);
}
/* --- truncated (production 211-266) --- */
static int trunc_after_parse(ctx085_t *c, int32_t err)
{
    dlms_hdlc_t *h = c->o.hdlc;
    uint8_t *out = c->blk_resp_base;
    if (err < 0) return put_err(out, c->blk_cap, 2u);
    if (err) return put_err(out, c->blk_cap, (uint8_t)err);
    if (c->blk_cap < 3u) return 0;
    c->blk_esize = blk_esize(h); c->blk_k = 3; c->blk_count = 0;
    if (h->blk_selector == 0u)
        return req(c, ST_TR_LAST4, DLMS_BLK_OP_LAST4, 0, 0, 0, 0);
    return req(c, ST_TR_SCAN, DLMS_BLK_OP_SCAN_INIT, 0, 0, 0, 0);
}
static int trunc_loop(ctx085_t *c)
{
    if ((uint16_t)(c->blk_k + c->blk_esize) > c->blk_cap)
        goto done;
    {
        uint32_t want = (uint32_t)(c->blk_cap - c->blk_k)
                        / c->blk_esize;
        if (want > 4u) want = 4u;
        c->blk_want = (int32_t)want;
        return req(c, ST_TR_FETCH, DLMS_BLK_OP_FETCH,
                   (int32_t)want, 0, 0, 0);
    }
done:
    c->blk_resp_base[0] = 0x00u; c->blk_resp_base[1] = 1u;
    c->blk_resp_base[2] = (uint8_t)c->blk_count;
    return (int)c->blk_k;
}
/* --- profile block normal (production 327-366) --- */
static int block_after_parse(ctx085_t *c, int32_t err)
{
    dlms_hdlc_t *h = c->o.hdlc;
    uint8_t *resp = c->blk_resp_base;
    h->blk_next_no = 0;
    if (err != 0) {
        resp[0] = 0xC4u; resp[1] = 0x01u;
        resp[2] = c->blk_invoke;
        return (int)(3u + put_err(resp + 3,
                                  (uint16_t)(c->blk_cap - 3u),
                                  err < 0 ? 2u : (uint8_t)err));
    }
    return req(c, ST_COUNT, DLMS_BLK_OP_COUNT, 0, 0, 0, 0);
}
static int block_after_count(ctx085_t *c, int32_t total)
{
    dlms_hdlc_t *h = c->o.hdlc;
    uint8_t *resp = c->blk_resp_base;
    if (total == -1 || total == -2) {
        resp[0] = 0xC4u; resp[1] = 0x01u;
        resp[2] = c->blk_invoke;
        return (int)(3u + put_err(resp + 3,
                                  (uint16_t)(c->blk_cap - 3u),
                                  2u));
    }
    if (total < 0) return 0;
    uint16_t esize = blk_esize(h);
    uint16_t ahdr = (uint16_t)(1u + (total < 128 ? 1u
                                     : total < 256 ? 2u : 3u));
    if (3u + 1u + ahdr + (uint32_t)total * esize <= c->blk_cap) {
        uint16_t k = 0;
        resp[k++] = 0xC4u; resp[k++] = 0x01u;
        resp[k++] = c->blk_invoke;
        resp[k++] = 0x00u; resp[k++] = 1u;
        k = (uint16_t)(k + put_axdr_len(resp + k,
                                        (uint32_t)total));
        c->blk_k = k; c->blk_left = (uint32_t)total;
        return el_loop(c);
    }
    return db_start(c, c->blk_invoke, 1u, total);
}
static int profile_start(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    c->blk_resp_base = c->o.resp; c->blk_cap = c->o.cap;
    if (c->blk_mode == MODE085_PROFILE_NEXT) {
        /* production get_next_block 368-386 */
        const uint8_t *apdu = c->o.apdu;
        uint8_t *resp = c->blk_resp_base;
        if (c->o.alen != 7u || c->blk_cap < 11u) return 0;
        uint32_t want = ((uint32_t)apdu[3] << 24)
                      | ((uint32_t)apdu[4] << 16)
                      | ((uint32_t)apdu[5] << 8) | apdu[6];
        uint8_t err = !h->blk_next_no ? 16u
                    : want != h->blk_next_no ? 19u : 0u;
        if (err) {
            uint16_t k = 0;
            resp[k++] = 0xC4u; resp[k++] = 0x02u;
            resp[k++] = apdu[2]; resp[k++] = 1u;
            resp[k++] = apdu[3]; resp[k++] = apdu[4];
            resp[k++] = apdu[5]; resp[k++] = apdu[6];
            resp[k++] = 0x01u; resp[k++] = err;
            return (int)k;
        }
        return db_start(c, apdu[2], want, -1);
    }
    if (c->blk_mode == MODE085_PROFILE_TRUNC) {
        /* descriptor in o.apdu; attr!=2 -> get_profile small */
        if (c->o.alen < 10u) return 0;
        if (c->o.apdu[8] != 2u)
            return get_profile(h, c->o.apdu, c->o.alen,
                               c->blk_resp_base, c->blk_cap);
        int r = blk_parse085(c, c->o.apdu, c->o.alen);
        if (r == RET085_BLK_REQ) return r;
        return trunc_after_parse(c, r);
    }
    /* MODE_BLOCK: descriptor = apdu+3, invoke = apdu[2];
     * production process_get profile branch + desc_len check
     * done by resident routing length guard. */
    if (c->o.alen < 13u) return 0;
    c->blk_invoke = c->o.apdu[2];
    {
        /* descriptor length: production desc_len(apdu+3) */
        const uint8_t *d = c->o.apdu + 3;
        uint16_t avail = (uint16_t)(c->o.alen - 3u);
        uint16_t dlen;
        if (avail < 10u) return 0;
        if (d[9] == 0u) dlen = 10u;
        else {
            /* selective: reuse blk_parse bounds; dlen=avail
             * (production desc_len validates structure;
             * blk_parse revalidates selector params) */
            dlen = avail;
        }
        int r = blk_parse085(c, d, dlen);
        if (r == RET085_BLK_REQ) return r;
        return block_after_parse(c, r);
    }
}
static int profile_resume(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    int32_t r = c->blk_result;
    switch (c->blk_stage) {
    case ST_PARSE:
        return c->blk_mode == MODE085_PROFILE_TRUNC
               ? trunc_after_parse(c, r)
               : block_after_parse(c, r);
    case ST_COUNT: return block_after_count(c, r);
    case ST_EL_FETCH:
        if (r <= 0) return 0;
        c->blk_got = r;
        return req(c, ST_EL_ENCODE, DLMS_BLK_OP_ENCODE, r, 0, 0,
                   c->blk_resp_base + c->blk_k);
    case ST_EL_ENCODE:
        if (r < 0) return 0;
        c->blk_k = (uint16_t)(c->blk_k + r);
        c->blk_left -= (uint32_t)c->blk_got;
        return el_loop(c);
    case ST_DB_FETCH: {
        c->blk_got = r;
        if (r < 0 || (c->blk_want && !r)) {
            h->blk_next_no = 0; return 0;
        }
        return req(c, ST_DB_ENCODE,
                   c->blk_sent == 0 ? DLMS_BLK_OP_DATABLOCK
                                    : DLMS_BLK_OP_ENCODE,
                   c->blk_sent == 0 ? c->blk_first_total : r,
                   c->blk_raw, c->blk_invoke,
                   c->blk_sent == 0 ? c->blk_resp_base
                                    : c->blk_resp_base + c->blk_k);
    }
    case ST_DB_ENCODE:
        if (r < 0) { h->blk_next_no = 0; return 0; }
        c->blk_k = (uint16_t)(c->blk_k + r);
        c->blk_sent += (uint32_t)c->blk_got;
        if (c->blk_got < c->blk_want && c->blk_sent < c->blk_n) {
            h->blk_next_no = 0; return 0;
        }
        return db_loop(c);
    case ST_TR_LAST4: {
        if (r < 0) return put_err(c->blk_resp_base, c->blk_cap, 2u);
        uint32_t n = r > 4 ? 4u : (uint32_t)r;
        uint32_t fit = (uint32_t)(c->blk_cap - c->blk_k)
                       / c->blk_esize;
        if (fit > n) fit = n;
        if (!fit) goto trunc_done;
        c->blk_got = (int32_t)fit;
        return req(c, ST_TR_ENCODE, DLMS_BLK_OP_ENCODE,
                   (int32_t)fit, 0, 0,
                   c->blk_resp_base + c->blk_k);
    }
    case ST_TR_ENCODE:
        if (r < 0) return put_err(c->blk_resp_base, c->blk_cap, 2u);
        c->blk_k = (uint16_t)(c->blk_k + r);
        c->blk_count = (uint16_t)c->blk_got;
        goto trunc_done;
    case ST_TR_SCAN:
        if (r <= 0) return put_err(c->blk_resp_base, c->blk_cap, 2u);
        return trunc_loop(c);
    case ST_TR_FETCH:
        if (r < 0) return put_err(c->blk_resp_base, c->blk_cap, 2u);
        if (!r) goto trunc_done;
        c->blk_got = r;
        return req(c, ST_TR_FENC, DLMS_BLK_OP_ENCODE, r, 0, 0,
                   c->blk_resp_base + c->blk_k);
    case ST_TR_FENC:
        if (r < 0) return put_err(c->blk_resp_base, c->blk_cap, 2u);
        c->blk_k = (uint16_t)(c->blk_k + r);
        c->blk_count = (uint16_t)(c->blk_count + c->blk_got);
        if (c->blk_got < c->blk_want) goto trunc_done;
        return trunc_loop(c);
    default: return 0;
    }
trunc_done:
    c->blk_resp_base[0] = 0x00u; c->blk_resp_base[1] = 1u;
    c->blk_resp_base[2] = (uint8_t)c->blk_count;
    return (int)c->blk_k;
}
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind == KIND085_PROFILE_START)
        return profile_start(c);
    if (c->o.kind == KIND085_PROFILE_RESUME)
        return profile_resume(c);
    return -1;
}
