/* DLMS HDLC + GET service (5y, selective 5af, association 5aj,
 * block transfer 5bf). See dlms_hdlc.h for scope.
 * No const tables anywhere: the SoC ROM is instruction-only, so a
 * const CRC/OBIS table would read back as garbage (5t lesson). */
#include "dlms_hdlc.h"
#include "dlms_crypto.h"
#include "dlms_block.h"  /* CP002-06: block cluster in overlay */
#include "dlms_get.h"    /* MISSION013: GET cluster in overlay */

/* CRC-16/X-25 (HDLC FCS): poly 0x1021 reflected, init/xorout 0xFFFF,
 * transmitted low byte first. Bitwise: at 9600 baud a byte arrives
 * every ~1 ms, so table speed buys nothing (PPA: ROM). */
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

static int32_t blk_op(dlms_hdlc_t *h, uint8_t op, const uint8_t *d,
                      uint16_t avail, uint8_t invoke, int32_t arg,
                      int32_t arg2, uint8_t *resp, uint16_t cap)
{
    return h->blk_hook
        ? h->blk_hook(h->blk_hook_ctx, h, op, d, avail, invoke,
                      arg, arg2, resp, cap, h->blk_staging)
        : -1;
}

/* Parse a profile-buffer descriptor into block state.
 * Returns 0, a data-access-result code, or -1 if the range
 * phase overlay is unavailable. Selector 1 (range) runs in
 * the overlay; plain/entry selectors parse resident. */
static int32_t blk_parse(dlms_hdlc_t *h, const uint8_t *d,
                         uint16_t avail)
{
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
    if (selector == 1u)
        return blk_op(h, DLMS_BLK_OP_PARSE_RANGE, d, avail,
                      0, 0, 0, 0, 0);
    if (selector != 2u) return 250;
    /* entry_descriptor */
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

/* Fetch+encode batches until `left` entries are written at
 * resp+k. Returns new k, or 0 on overlay/source failure
 * (caller drops the response). Bounded by the counted total:
 * a capture flushed mid-response cannot extend the array
 * past its header (tightens the pre-relocation loop). */
static uint16_t blk_encode_left(dlms_hdlc_t *h, uint32_t left,
                                uint8_t *resp, uint16_t k)
{
    while (left) {
        uint16_t want = left > 4u ? 4u : (uint16_t)left;
        int32_t got = blk_op(h, DLMS_BLK_OP_FETCH, 0, 0, 0,
                             want, 0, 0, 0);
        if (got <= 0) return 0;
        int32_t b = blk_op(h, DLMS_BLK_OP_ENCODE, 0, 0, 0,
                           got, 0, resp + k, 0);
        if (b < 0) return 0;
        k = (uint16_t)(k + b);
        left -= (uint32_t)got;
    }
    return k;
}

/* One datablock APDU (block_no >= 1). first_total >= 0
 * prepends the A-XDR array header. Entries are fixed-size,
 * so the block fill is exact arithmetic; batches of <=4 are
 * fetched/encoded through the overlay (a single-column block
 * holds up to ~20 entries). Any phase failure aborts the
 * transfer and drops the response (return 0). */
static uint16_t blk_datablock(dlms_hdlc_t *h, uint8_t invoke,
                              uint32_t block_no, int32_t first_total,
                              uint8_t *resp, uint16_t cap)
{
    uint16_t esize = blk_esize(h);
    uint16_t ahdr = first_total >= 0
        ? (uint16_t)(1u + (first_total < 128 ? 1u
                           : first_total < 256 ? 2u : 3u)) : 0u;
    uint32_t n = 0;
    for (uint16_t lenb = 2u; lenb >= 1u; lenb--) {
        uint16_t room = (uint16_t)(cap - 9u - lenb - ahdr);
        n = room / esize;
        if (n > h->blk_remaining) n = h->blk_remaining;
        if (ahdr + n * esize < 128u || lenb == 1u) break;
    }
    uint16_t raw = (uint16_t)(ahdr + n * esize);
    uint32_t sent = 0;
    uint16_t k = 0;
    do {
        uint16_t want = n - sent > 4u ? 4u
                        : (uint16_t)(n - sent);
        int32_t got = want
            ? blk_op(h, DLMS_BLK_OP_FETCH, 0, 0, 0, want, 0, 0, 0)
            : 0;
        int32_t b;
        if (got < 0 || (want && !got)) {
            h->blk_next_no = 0;          /* abort transfer */
            return 0;
        }
        b = sent == 0
            ? blk_op(h, DLMS_BLK_OP_DATABLOCK, 0, (uint16_t)got,
                     invoke, first_total, raw, resp, cap)
            : blk_op(h, DLMS_BLK_OP_ENCODE, 0, 0, 0,
                     got, 0, resp + k, 0);
        if (b < 0) {
            h->blk_next_no = 0;
            return 0;
        }
        k = (uint16_t)(k + b);
        sent += (uint32_t)got;
        if (got < want && sent < n) {
            h->blk_next_no = 0;   /* source shrank mid-block */
            return 0;
        }
    } while (sent < n);
    h->blk_remaining -= sent;
    /* Last is decided by the exact count, not the peek: a
     * capture flushed to flash between blocks (main loop) must
     * not extend the transfer past its array header. */
    bool last = h->blk_remaining == 0u;
    resp[3] = last ? 1u : 0u;
    h->blk_next_no = last ? 0u : block_no + 1u;
    return k;
}

/* GET-normal on the profile buffer (5bf): full APDU. Counts
 * the matching entries first (overlay COUNT phase), then
 * answers normal if it fits one APDU, else datablock 1 and
 * streams on GET-request-next. */
static uint16_t get_profile_block(dlms_hdlc_t *h, const uint8_t *d,
                                  uint16_t avail, uint8_t invoke,
                                  uint8_t *resp, uint16_t cap)
{
    int32_t err = blk_parse(h, d, avail);
    h->blk_next_no = 0;
    if (err != 0) {
        resp[0] = 0xC4u; resp[1] = 0x01u; resp[2] = invoke;
        return (uint16_t)(3u + put_err(resp + 3,
                                       (uint16_t)(cap - 3u),
                                       err < 0 ? 2u
                                               : (uint8_t)err));
    }
    int32_t total = blk_op(h, DLMS_BLK_OP_COUNT, 0, 0, 0,
                           0, 0, 0, 0);
    if (total == -1 || total == -2) {
        resp[0] = 0xC4u; resp[1] = 0x01u; resp[2] = invoke;
        return (uint16_t)(3u + put_err(resp + 3,
                                       (uint16_t)(cap - 3u),
                                       2u));  /* temporary-failure */
    }
    if (total < 0) return 0;    /* rescan failed: drop, as 5bf */
    uint16_t esize = blk_esize(h);
    uint16_t ahdr = (uint16_t)(1u + (total < 128 ? 1u
                                     : total < 256 ? 2u : 3u));
    if (3u + 1u + ahdr + (uint32_t)total * esize <= cap) {
        uint16_t k = 0;                  /* fits: normal response */
        resp[k++] = 0xC4u; resp[k++] = 0x01u; resp[k++] = invoke;
        resp[k++] = 0x00u;
        resp[k++] = 1u;
        k = (uint16_t)(k + put_axdr_len(resp + k, (uint32_t)total));
        return blk_encode_left(h, (uint32_t)total, resp, k);
    }
    return blk_datablock(h, invoke, 1u, total, resp, cap);
}

/* GET-request-next (C0 02 invoke block-no u32) -> datablock, or
 * a datablock carrying data-access-result 16 (no long GET in
 * progress) / 19 (data-block-number-invalid). A wrong number
 * does not abort the transfer: the client can retry the
 * expected number (e.g. after a lost frame). */
static uint16_t get_next_block(dlms_hdlc_t *h, const uint8_t *apdu,
                               uint16_t alen, uint8_t *resp, uint16_t cap)
{
    if (alen != 7u || cap < 11u) return 0;
    uint32_t want = ((uint32_t)apdu[3] << 24) | ((uint32_t)apdu[4] << 16)
                  | ((uint32_t)apdu[5] << 8) | apdu[6];
    uint8_t err = !h->blk_next_no ? 16u
                : want != h->blk_next_no ? 19u : 0u;
    if (err) {
        uint16_t k = 0;
        resp[k++] = 0xC4u; resp[k++] = 0x02u; resp[k++] = apdu[2];
        resp[k++] = 1u;                  /* last-block */
        resp[k++] = apdu[3]; resp[k++] = apdu[4];
        resp[k++] = apdu[5]; resp[k++] = apdu[6];
        resp[k++] = 0x01u; resp[k++] = err;
        return k;
    }
    return blk_datablock(h, apdu[2], want, -1, resp, cap);
}

/* ---- association + security (5aj): AARQ/AARE, HLS-GMAC, glo-GET ---- */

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
    return h->aare_hook ? h->aare_hook(h->aare_hook_ctx, h, resp,
                                       accepted, diag, context_id,
                                       include_stoc)
                        : 0u;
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
            !cfg->rng || !auth || auth_len < 8u || auth_len > 16u)
            return build_aare(h, resp, 0, 13, (uint8_t)context_id, 0);
        for (int i = 0; i < auth_len; i++) h->ctos[i] = auth[i];
        h->ctos_len = (uint8_t)auth_len;
        h->stoc_len = 16;
        cfg->rng(h->stoc, h->stoc_len);
        h->assoc_state = 1;              /* pending ACTION reply */
        h->assoc_mech = 5;
        h->assoc_ciphering = 1;
        return build_aare(h, resp, 1, 0, 3, 1);
    }
    return build_aare(h, resp, 0, 11, (uint8_t)context_id, 0);
}

/* GET-request (normal / with-list) -> GET-response APDU in resp
 * (no LLC). Returns APDU length or 0 if malformed/over cap.
 * MISSION013: the GET cluster (process state machine, get_one,
 * desc_len) lives in overlay slots (fw/dlms_get.h); resident
 * code here is orchestration only: GET-request-next and the
 * profile-buffer paths (block streaming / with-list truncation,
 * which load the block-phase overlay) stay resident, the state
 * machine yields to them per descriptor, and overlay state
 * offsets are bounds-checked before use. Overlay unavailable
 * (get_hook NULL or -1) answers temporary-failure (2)
 * fail-closed; metering and GET-next never depend on it. */

static uint16_t get_temp_failure(const uint8_t *apdu, uint16_t alen,
                                 uint8_t *resp, uint16_t cap)
{
    if (apdu[1] == 0x01u) {              /* GET-normal */
        if (cap < 5u) return 0;
        resp[0] = 0xC4u; resp[1] = 0x01u; resp[2] = apdu[2];
        resp[3] = 0x01u; resp[4] = 2u;   /* temporary-failure */
        return 5u;
    }
    if (apdu[1] == 0x03u && alen >= 4u && apdu[3] >= 1u &&
        apdu[3] <= 8u) {                 /* GET-with-list */
        uint16_t n = (uint16_t)(4u + 2u * apdu[3]);
        if (cap < n) return 0;
        resp[0] = 0xC4u; resp[1] = 0x03u; resp[2] = apdu[2];
        resp[3] = apdu[3];
        for (uint16_t k = 4u; k < n; k += 2u) {
            resp[k] = 0x01u; resp[k + 1u] = 2u;
        }
        return n;
    }
    return 0;
}

static uint16_t process_get(dlms_hdlc_t *h, const dlms_objects_t *o,
                            const uint8_t *apdu, uint16_t alen,
                            uint8_t *resp, uint16_t cap)
{
    if (alen < 3u || apdu[0] != 0xC0u || cap < 8u) return 0;
    if (apdu[1] == 0x02u)                          /* GET-request-next */
        return get_next_block(h, apdu, alen, resp, cap);
    h->blk_next_no = 0;            /* a new GET abandons any long GET */
    if (!h->get_hook)
        return get_temp_failure(apdu, alen, resp, cap);
    dlms_get_state_t st = {0};
    uint8_t phase = DLMS_GET_OP_MAIN;
    for (int iter = 0; iter < 64; iter++) {
        int32_t code = h->get_hook(h->get_hook_ctx, h, o, phase,
                                   apdu, alen, resp, cap, &st);
        if (code < 0)              /* overlay unavailable */
            return get_temp_failure(apdu, alen, resp, cap);
        if (phase == DLMS_GET_OP_TRUNC) {
            if (code == DLMS_GET_DONE) { phase = DLMS_GET_OP_MAIN; continue; }
            if (code != DLMS_GET_YIELD_BLK_OP) return 0;
            if (st.blk_op > DLMS_BLK_OP_ENCODE ||
                (st.blk_resp_off != 0xFFFFu && st.blk_resp_off > cap))
                return 0;
            st.blk_result = blk_op(h, st.blk_op, apdu + st.off,
                                   st.dlen, 0, st.blk_arg, 0,
                                   st.blk_resp_off == 0xFFFFu
                                       ? 0 : resp + st.blk_resp_off, 0);
            continue;
        }
        if (code == DLMS_GET_DROP) return 0;
        if (code == DLMS_GET_DONE)
            return st.n <= cap ? st.n : 0;
        /* Yield: bounds-check overlay-supplied offsets first. */
        if (st.off >= alen || st.dlen == 0u ||
            st.dlen > (uint16_t)(alen - st.off) || st.n > cap)
            return 0;
        if (code == DLMS_GET_YIELD_PROFILE_BLK) {
            if (st.off != 3u) return 0;
            return get_profile_block(h, apdu + 3, st.dlen,
                                     apdu[2], resp, cap);
        }
        if (code == DLMS_GET_YIELD_TRUNC) {
            st.t_phase = 0u;
            phase = DLMS_GET_OP_TRUNC;
            continue;
        }
        if (code == DLMS_GET_YIELD_ONE ||
            code == DLMS_GET_YIELD_PROFILE) {
            int32_t r = h->get_hook(h->get_hook_ctx, h, o,
                                    code == DLMS_GET_YIELD_ONE
                                        ? DLMS_GET_OP_ONE
                                        : DLMS_GET_OP_PROFILE,
                                    apdu + st.off, st.dlen,
                                    resp + st.n,
                                    (uint16_t)(cap - st.n), &st);
            if (r < 0)             /* overlay unavailable */
                return get_temp_failure(apdu, alen, resp, cap);
            if (r > (int32_t)(cap - st.n)) return 0;
            st.r = (uint16_t)r;
            continue;
        }
        return 0;                  /* unknown code: fail closed */
    }
    return 0;                      /* yield loop bound exceeded */
}

/* Wrap an APDU already at tx+19 with LLC at tx+16 and frame it. */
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

/* ACTION reply_to_hls_authentication (HLS pass 3/4). On success
 * the association completes and the response carries
 * f(CtoS) = SC 0x10 || IC || CtoS || GMAC tag as an
 * octet-string; the ciphered body is built in h->buf (request
 * already consumed) and framed behind the tx prefix. */
static uint16_t handle_action(dlms_hdlc_t *h, const uint8_t *apdu,
                              uint16_t alen, uint8_t *tx, uint8_t client,
                              uint8_t ctrl)
{
    uint8_t *resp = tx + 19;
    uint16_t n = 0;
    /* C3 01 invoke class(2) obis(6) method param-present [09 len f] */
    if (alen < 13u || apdu[1] != 0x01u) return 0;
    resp[n++] = 0xC7u; resp[n++] = 0x01u; resp[n++] = apdu[2];
    if (h->assoc_state != 1 || !h->assoc ||
        apdu[3] != 0x00u || apdu[4] != 0x0Fu ||          /* class 15 */
        apdu[5] != 0x00u || apdu[6] != 0x00u || apdu[7] != 0x28u ||
        apdu[8] != 0x00u || apdu[9] != 0x00u || apdu[10] != 0xFFu ||
        apdu[11] != 0x01u ||                             /* method 1 */
        apdu[12] != 0x01u || alen < 15u || apdu[13] != 0x09u)
        goto fail;
    {
        uint16_t hdr;
        int flen = ber_len(apdu + 14, (uint16_t)(alen - 14u), &hdr);
        const uint8_t *f;
        uint32_t ic = 0;
        int plen;
        if (flen < 0 || 14u + hdr + (uint16_t)flen > alen) goto fail;
        f = apdu + 14u + hdr;
        if (f[0] != DLMS_SC_AUTH) goto fail;             /* GMAC only */
        /* Decipher in place: plaintext lands at f+5 (exact alias,
         * verified tag first inside dlms_decipher). */
        plen = dlms_decipher(h->assoc->enc_key, h->assoc->auth_key,
                             h->client_title, f, (uint16_t)flen,
                             (uint8_t *)f + 5,
                             (uint16_t)(flen - 5), &ic);
        if (plen < 0) goto fail;
        if (!ic_rx_accept(h, ic)) goto fail;             /* replay */
        if (plen != h->stoc_len) goto fail;
        {
            uint8_t diff = 0;
            for (int i = 0; i < plen; i++)
                diff |= (uint8_t)(f[5 + i] ^ h->stoc[i]);
            if (diff) goto fail;
        }
    }
    /* Pass 4: f(CtoS) under the server title / tx counter. */
    {
        uint16_t blen = dlms_cipher(h->assoc->enc_key, h->assoc->auth_key,
                                    h->assoc->server_sys_title,
                                    ic_tx_next(h), DLMS_SC_AUTH,
                                    h->ctos, h->ctos_len,
                                    h->buf, DLMS_MAX_FRAME);
        uint8_t *prefix = tx + 16;
        uint16_t pn = 0;
        if (!blen) goto fail;
        h->assoc_state = 2;
        prefix[pn++] = 0xE6u; prefix[pn++] = 0xE7u; prefix[pn++] = 0x00u;
        prefix[pn++] = 0xC7u; prefix[pn++] = 0x01u; prefix[pn++] = apdu[2];
        prefix[pn++] = 0x00u;                            /* success */
        prefix[pn++] = 0x01u;                            /* return param */
        prefix[pn++] = 0x09u; prefix[pn++] = (uint8_t)blen;
        {
            uint8_t rctrl = (uint8_t)(((ctrl >> 1) + 1u) << 5)
                          | 0x10u | (uint8_t)(h->ns << 1);
            h->ns = (uint8_t)((h->ns + 1u) & 7u);
            return build2(tx, client, h->server_addr, rctrl,
                          prefix, pn, h->buf, blen);
        }
    }
fail:
    assoc_clear(h);
    resp[n++] = 250u;                                    /* other-reason */
    resp[n++] = 0x00u;                                   /* no return param */
    return frame_apdu(h, tx, client, ctrl, n);
}

/* glo-GET: C8 <len> SC||IC||ciphertext||tag, plaintext is a
 * GET-request; response CC <len> ciphered GET-response. */
static uint16_t handle_glo_get(dlms_hdlc_t *h, const dlms_objects_t *o,
                               const uint8_t *apdu, uint16_t alen,
                               uint8_t *tx, uint8_t client, uint8_t ctrl)
{
    uint16_t hdr;
    int blen = ber_len(apdu + 1, (uint16_t)(alen - 1u), &hdr);
    const uint8_t *body;
    uint32_t ic = 0;
    int plen;
    uint16_t rn, clen;
    uint8_t *resp = tx + 19;
    uint8_t *prefix = tx + 16;
    uint16_t pn = 0;

    if (h->assoc_state != 2 || !h->assoc_ciphering || !h->assoc ||
        !h->assoc->enc_key || !h->assoc->auth_key ||
        !h->assoc->server_sys_title)
        return 0;
    if (blen < 0 || 1u + hdr + (uint16_t)blen > alen) return 0;
    body = apdu + 1u + hdr;
    if (body[0] != (DLMS_SC_AUTH | DLMS_SC_ENC)) return 0;
    plen = dlms_decipher(h->assoc->enc_key, h->assoc->auth_key,
                         h->client_title, body, (uint16_t)blen,
                         (uint8_t *)body + 5, (uint16_t)(blen - 5), &ic);
    if (plen < 0) return 0;                              /* bad tag */
    if (!ic_rx_accept(h, ic)) return 0;                  /* replay */
    /* Response plaintext cap: ciphered body adds 17 B, plus
     * LLC/tag/length/frame overhead must stay in DLMS_MAX_FRAME. */
    rn = process_get(h, o, body + 5, (uint16_t)plen, resp,
                     (uint16_t)(DLMS_MAX_FRAME - 48u));
    if (!rn) return 0;
    clen = dlms_cipher(h->assoc->enc_key, h->assoc->auth_key,
                       h->assoc->server_sys_title, ic_tx_next(h),
                       DLMS_SC_AUTH | DLMS_SC_ENC, resp, rn,
                       h->buf, DLMS_MAX_FRAME);
    if (!clen) return 0;
    prefix[pn++] = 0xE6u; prefix[pn++] = 0xE7u; prefix[pn++] = 0x00u;
    prefix[pn++] = 0xCCu;                                /* glo-GET-resp */
    if (clen < 0x80u) {
        prefix[pn++] = (uint8_t)clen;
    } else {
        prefix[pn++] = 0x81u; prefix[pn++] = (uint8_t)clen;
    }
    {
        uint8_t rctrl = (uint8_t)(((ctrl >> 1) + 1u) << 5)
                      | 0x10u | (uint8_t)(h->ns << 1);
        h->ns = (uint8_t)((h->ns + 1u) & 7u);
        return build2(tx, client, h->server_addr, rctrl,
                      prefix, pn, h->buf, clen);
    }
}

/* Handle a complete, FCS-valid frame in h->buf[0..len). */
static uint16_t handle(dlms_hdlc_t *h, const dlms_objects_t *o, uint8_t *tx)
{
    const uint8_t *b = h->buf;
    uint16_t len = h->len;
    if (len < 7u) return 0;                        /* fmt+addr+ctrl+fcs min */
    if ((b[0] & 0xF0u) != 0xA0u) return 0;         /* format type */
    if (b[0] & 0x08u) return 0;                    /* segmented: unsupported */
    if (b[2] != h->server_addr) return 0;          /* not for us */
    uint16_t f = fcs(b, (uint16_t)(len - 2u));
    if ((uint8_t)f != b[len - 2u] || (uint8_t)(f >> 8) != b[len - 1u])
        return 0;                                  /* bad FCS: drop silently */
    uint8_t client = b[3];
    uint8_t ctrl = b[4];
    uint16_t ilen = (uint16_t)(len - 9u);          /* info bytes, if any */

    if ((ctrl & 0x03u) == 0x03u) {                 /* U-frame */
        uint8_t u = (uint8_t)(ctrl & ~0x10u);      /* strip P/F */
        if (u == 0x83u || u == 0x43u) {            /* SNRM / DISC -> UA */
            h->ns = 0;
            assoc_clear(h);                        /* link reset drops assoc */
            return build(tx, client, h->server_addr,
                         (uint8_t)(0x63u | (ctrl & 0x10u)), 0, 0);
        }
        return 0;
    }
    if (ctrl & 0x01u) return 0;                    /* S-frame: ignore */
    /* I-frame: needs HCS + LLC + APDU */
    if (len < 9u + 3u + 3u) return 0;
    uint16_t hc = fcs(b, 5);
    if ((uint8_t)hc != b[5] || (uint8_t)(hc >> 8) != b[6]) return 0;
    const uint8_t *info = b + 7;
    if (info[0] != 0xE6u || info[1] != 0xE6u || info[2] != 0x00u) return 0;
    const uint8_t *apdu = info + 3;
    uint16_t alen = (uint16_t)(ilen - 3u);
    if (alen < 3u) return 0;

    if (apdu[0] == 0x60u) {                        /* AARQ */
        uint16_t n = handle_aarq(h, apdu, alen, tx + 19);
        return n ? frame_apdu(h, tx, client, ctrl, n) : 0u;
    }
    if (apdu[0] == 0x62u) {                        /* RLRQ -> RLRE */
        uint8_t *resp = tx + 19;
        assoc_clear(h);
        resp[0] = 0x63u; resp[1] = 0x03u;
        resp[2] = 0x80u; resp[3] = 0x01u; resp[4] = 0x00u;
        return frame_apdu(h, tx, client, ctrl, 5);
    }
    if (apdu[0] == 0xC3u)                          /* ACTION (HLS reply) */
        return handle_action(h, apdu, alen, tx, client, ctrl);
    if (apdu[0] == 0xC8u)                          /* glo-GET */
        return handle_glo_get(h, o, apdu, alen, tx, client, ctrl);
    if (apdu[0] != 0xC0u && apdu[0] != 0xC1u) return 0; /* unsupported */
    /* Plain GET/SET: with association configured they need an
     * established non-ciphering association (ciphering
     * associations must use glo-GET/glo-SET). assoc==NULL is the
     * legacy public-client mode. SET-normal (5be) runs in the
     * overlay payload via set_hook; no hook = dropped. */
    if (h->assoc && (h->assoc_state != 2 || h->assoc_ciphering))
        return 0;
    {
        uint16_t n = apdu[0] == 0xC0u
            ? process_get(h, o, apdu, alen, tx + 19,
                          (uint16_t)(DLMS_MAX_FRAME - 19u))
            : h->set_hook ? h->set_hook(h->set_hook_ctx, apdu, alen,
                                        tx + 19,
                                        (uint16_t)(DLMS_MAX_FRAME - 19u))
                          : 0;
        if (!n) return 0;
        return frame_apdu(h, tx, client, ctrl, n);
    }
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
    h->get_hook = 0;
    h->get_hook_ctx = 0;
    h->ic_tx_i = 0;
    h->ic_rx_i = 0;
    h->ic_rx_valid = 0;
    h->blk_next_no = 0;
    h->blk_has_pending = 0;
    assoc_clear(h);
}

uint16_t dlms_hdlc_feed(dlms_hdlc_t *h, const dlms_objects_t *o,
                        uint8_t byte, uint8_t *tx)
{
    if (!h->in_frame) {
        if (byte == 0x7Eu) { h->in_frame = 1; h->len = 0; h->want = 0; }
        return 0;
    }
    if (h->want && h->len == h->want) {
        /* Closing flag expected. Anything else resynchronises: a
         * flag starts a fresh frame, other bytes are line noise. */
        h->in_frame = 0;
        if (byte != 0x7Eu) return 0;
        return handle(h, o, tx);
    }
    if (byte == 0x7Eu && h->len == 0u) return 0;   /* idle flags */
    if (h->len >= DLMS_MAX_FRAME) { h->in_frame = 0; return 0; }
    h->buf[h->len++] = byte;
    if (h->len == 2u) {
        h->want = (uint16_t)(((h->buf[0] & 0x07u) << 8) | h->buf[1]);
        if (h->want < 7u || h->want > DLMS_MAX_FRAME) h->in_frame = 0;
    }
    return 0;
}
