#!/usr/bin/env python3
"""Generate GET-plain + PROFILE (staged blk) + BLK phase slots.
Production ranges verbatim except noted adaptations."""
import pathlib
B = pathlib.Path(__file__).resolve().parents[3]
D = pathlib.Path(__file__).resolve().parents[1]
FW, SRC = B / "fw", D / "src"
def lines(name, a, b):
    return "".join((FW / name).read_text().splitlines(True)[a-1:b])
def w(name, text):
    (SRC / name).write_text(text); print("wrote", name, len(text))

# ---------- GET plain ----------
get = """/* M085 GET-plain leaf slot. Production dlms_hdlc.c
 * put helpers, get_profile small attrs, get_one, desc_len, process_get
 * verbatim except: profile-buffer GET-normal and with-list
 * containing a class-7 profile descriptor are routed by
 * resident to PROFILE slot (process_get returns
 * RET085_NEED_LIST with descriptor offsets in stage[] for
 * resident per-descriptor reassembly; profile truncated path
 * unreachable here by routing invariant, fail-closed put_err).
 * No blk phases, no pf_iter in this slot. */
#include "dlms_hdlc.h"
#include "ctx085.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "profile_flash.c"  /* pf_count only survives gc */
#include "lib.c"
static ctx085_t *g_c085; /* replaced: see entry, no .bss use */
"""
# avoid .bss: stage pointer passed via h->blk_hook_ctx
get = get.replace("static ctx085_t *g_c085; /* replaced: see entry, no .bss use */\n", "")
get += lines("dlms_hdlc.c", 63, 123)      # put_u32..put_axdr_len
# get_profile 388-430, truncated branch -> fail-closed
gp = lines("dlms_hdlc.c", 388, 430)
gp = gp.replace("return get_profile_truncated(h, d, avail, out, cap);",
                "return put_err(out, cap, 2u); /* routed to PROFILE */")
get += gp
get += lines("dlms_hdlc.c", 432, 547)     # get_one + desc_len
pg = lines("dlms_hdlc.c", 788, 836)       # process_get
pg = pg.replace("""    if (apdu[1] == 0x02u)                          /* GET-request-next */
        return get_next_block(h, apdu, alen, resp, cap);""",
"""    if (apdu[1] == 0x02u) return 0;  /* routed to PROFILE */""")
pg = pg.replace("""        if (d[0] == 0u && d[1] == 7u && d[2] == 1u && d[3] == 0u &&
            d[4] == 99u && d[5] == 1u && d[6] == 0u && d[7] == 255u &&
            d[8] == 2u)
            return get_profile_block(h, d, dlen, apdu[2], resp, cap);""",
"""        if (d[0] == 0u && d[1] == 7u && d[2] == 1u && d[3] == 0u &&
            d[4] == 99u && d[5] == 1u && d[6] == 0u && d[7] == 255u &&
            d[8] == 2u)
            return 0;  /* routed to PROFILE by resident */""")
# with-list: scan first for class-7 profile descriptor
pg = pg.replace("""    } else if (apdu[1] == 0x03u) {                 /* with-list */
        if (alen < 4u || apdu[3] == 0u || apdu[3] > 8u) return 0;""",
"""    } else if (apdu[1] == 0x03u) {                 /* with-list */
        if (alen < 4u || apdu[3] == 0u || apdu[3] > 8u) return 0;
        {   /* M085 scan: profile descriptor -> resident split.
             * Offsets in stage[] (blk_hook_ctx = ctx085_t*):
             * stage[0]=count, stage[1+i]=descriptor offset. */
            ctx085_t *c = (ctx085_t *)h->blk_hook_ctx;
            uint16_t off = 4u; int need = 0;
            for (uint8_t i = 0; i < apdu[3]; i++) {
                if (off >= alen) return 0;
                uint16_t dlen = desc_len(apdu + off,
                                         (uint16_t)(alen - off));
                if (!dlen) return 0;
                const uint8_t *d = apdu + off;
                if (dlen >= 10u && d[0] == 0u && d[1] == 7u &&
                    d[2] == 1u && d[3] == 0u && d[4] == 99u &&
                    d[5] == 1u && d[6] == 0u && d[7] == 255u)
                    need = 1;
                if (c) c->stage[1u + i] = (uint8_t)off;
                off = (uint16_t)(off + dlen);
            }
            if (need) {
                if (c) c->stage[0] = apdu[3];
                return RET085_NEED_LIST;
            }
        }""")
get += pg
get += r"""
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    c->o.hdlc->blk_hook_ctx = c;
    if (c->o.kind == KIND085_GET)
        return (int)process_get(c->o.hdlc, c->o.dlms, c->o.apdu,
                                c->o.alen, c->o.resp, c->o.cap);
    if (c->o.kind == KIND085_GET_ONE)
        return (int)get_one(c->o.hdlc, c->o.dlms, c->o.apdu,
                            c->o.alen, c->o.resp, c->o.cap);
    return -1;
}
"""
w("slot_get085.c", get)

# ---------- PROFILE staged ----------
prof = """/* M085 PROFILE leaf slot: profile-buffer orchestration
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
"""
prof += lines("dlms_hdlc.c", 63, 123)     # put_*
prof += lines("dlms_hdlc.c", 124, 131)    # blk_esize
# blk_parse inline part (146-189) adapted: selector1 -> req
prof += r"""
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
"""
prof += lines("dlms_hdlc.c", 388, 430).replace(
    "return get_profile_truncated(h, d, avail, out, cap);",
    "return put_err(out, cap, 2u); /* trunc via state machine */")
prof += r"""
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
"""
w("slot_profile085.c", prof)

# ---------- BLK phase slots (production payloads adapted) ----------
phases = {
 "parse":  ("OVERLAY_KIND_BLK_PARSE_RANGE",
            "return (int)dlms_blk_parse_range(c->o.hdlc, c->blk_desc, c->blk_desc_len);", False),
 "count":  ("OVERLAY_KIND_BLK_COUNT",
            "return (int)dlms_blk_count(c->o.hdlc);", True),
 "fetch":  ("OVERLAY_KIND_BLK_FETCH",
            "return (int)dlms_blk_fetch(c->o.hdlc, c->o.blk_staging, (uint16_t)c->blk_req_arg);", True),
 "last4":  ("OVERLAY_KIND_BLK_LAST4",
            "return (int)dlms_blk_last4(c->o.hdlc, c->o.blk_staging);", True),
 "encode": ("OVERLAY_KIND_BLK_ENCODE",
            "return (int)dlms_blk_encode(c->o.hdlc, c->o.blk_staging, (uint16_t)c->blk_req_arg, c->blk_req_resp);", False),
}
for name, (kind, body, spi) in phases.items():
    extra = ""
    if name == "fetch":
        extra = """
    if (c->o.kind == OVERLAY_KIND_BLK_SCAN_INIT)
        return (int)dlms_blk_scan_init(c->o.hdlc);"""
    if name == "encode":
        extra = """
    if (c->o.kind == OVERLAY_KIND_BLK_DATABLOCK)
        return (int)dlms_blk_datablock(c->o.hdlc, c->blk_req_invoke,
            c->blk_req_arg, c->blk_req_arg2, c->o.blk_staging,
            (uint16_t)c->blk_got, c->blk_req_resp, c->blk_cap);"""
    spi_inc = '#include "spi_flash.c"\n' if spi else ""
    spi_init = "    spi_flash_ops_init((pf_ops_t *)c->o.ops);\n" if spi else ""
    w(f"slot_blk_{name}085.c", f"""/* M085 BLK {name} phase slot: production overlay_blk_{name}.c
 * payload adapted to ctx085 staged request fields.
 * dlms_block.c phase code verbatim via include + gc. */
#include "ctx085.h"
#include "dlms_block.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "dlms_block.c"
#include "dlms_profile.c"
#include "profile_flash.c"
{spi_inc}#include "lib.c"
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{{
    ctx085_t *c = (ctx085_t *)ctx_;
{spi_init}    if (c->o.kind == {kind})
        {body}{extra}
    return -1;
}}
""")
print("done")

# ---------- FRAME slot ----------
frame = """/* M085 FRAME leaf slot: HDLC frame parse + framing.
 * Production dlms_hdlc.c fcs/build2/build/assoc_clear/
 * frame_apdu verbatim; handle() head (982-1030) as PARSE
 * stage returning DROP/TX-ready/APDU dispatch info in ctx.
 * Resident orchestrates APDU slots between PARSE and
 * FRAME_APDU/FRAME_GLO. Extra 2 slot loads per DLMS frame
 * vs resident framing: latency tradeoff documented. */
#include "dlms_hdlc.h"
#include "ctx085.h"
#include "lib.c"
"""
frame += lines("dlms_hdlc.c", 12, 62)
frame += lines("dlms_hdlc.c", 548, 559)
frame += lines("dlms_hdlc.c", 837, 848)
frame += r"""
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
"""
w("slot_frame085.c", frame)

# ---------- BOOT slot ----------
boot = """/* M085 BOOT leaf slot: early init + relay/IRQ enable.
 * Production main.c boot_init head verbatim semantics.
 * Resident fallback (metering-only, fail-closed assoc) runs
 * if this slot cannot load; see SUMMARY degradation note. */
#include "ctx085.h"
#include "meter_regs.h"
#include "rtc_regs.h"
#include "uart_regs.h"
#include "spi_regs.h"
#include "relay_regs.h"
#include "dlms_model.c"
#include "dlms_profile.c"
#include "lib.c"
"""
boot += lines("dlms_hdlc.c", 548, 559)
boot += lines("dlms_hdlc.c", 1054, 1077)
boot += r"""
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind == KIND085_BOOT_EARLY) {
        dlms_init(c->o.dlms);
        dlms_hdlc_init(c->o.hdlc);
        c->o.hdlc->clock_fn = c->clock_fn;
        c->o.hdlc->profile = c->o.profile;
        c->o.hdlc->profile_flash = c->o.pf;
        dlms_profile_init(c->o.profile,
                          DLMS_PROFILE_DEFAULT_PERIOD_S);
        REG32(M_GAIN_Q14) = 16384u;
        REG32(M_CREEP_TH_LO) = 0u;
        REG32(M_CREEP_TH_HI) = 0u;
        REG32(M_TAMPER_TH_LO) = 0u;
        REG32(M_TAMPER_TH_HI) = 0u;
        REG32(M_CTRL) = M_CTRL_ENABLE | M_CTRL_HPF_EN;
        rtc_init();
        uart_config(9600u, U_CTRL_PAR_NONE);
        spi_init();
        uint32_t id = spi_flash_jedec_id(0);
        uint32_t mfr = id >> 16, cap = id & 0xFFu;
        return (mfr != 0u && mfr != 0xFFu && cap >= 0x14u &&
                cap <= 0x20u) ? 1 : 0;
    }
    if (c->o.kind == KIND085_BOOT_IRQ) {
        relay_init();
        __asm__ volatile("csrs mie, %0" :: "r"((1u << 16) |
                         (1u << 18) | (1u << 20) | (1u << 23)));
        __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
        return 1;
    }
    return -1;
}
"""
w("slot_boot085.c", boot)
