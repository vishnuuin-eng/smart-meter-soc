/* See dlms_block.h. Moved verbatim from fw/dlms_hdlc.c
 * (capture_col, encode_entry, datetime_bound, put_axdr_len,
 * blk_scan_init, blk_next_match, plus a static
 * put_u32 copy -- the resident original still serves
 * get_profile) with phase wrappers added for the overlay
 * split. Behaviour is unchanged; dlms_host_test block checks
 * are the regression oracle. */
#include "dlms_block.h"

static uint16_t put_u32(uint8_t *out, uint32_t v)
{
    out[0] = 6u;                         /* double-long-unsigned */
    out[1] = (uint8_t)(v >> 24);
    out[2] = (uint8_t)(v >> 16);
    out[3] = (uint8_t)(v >> 8);
    out[4] = (uint8_t)v;
    return 5u;
}

/* Capture-object definition -> profile column 0..4, or -1.
 * Canonical encoding is 18 B (see put_capture_obj). */
static int capture_col(const uint8_t *p, uint16_t avail, uint16_t *used)
{
    *used = 18u;                         /* canonical encoding */
    if (avail < 18u || p[0] != 2u || p[1] != 4u || p[2] != 18u ||
        p[5] != 9u || p[6] != 6u || p[12] != 255u ||
        p[13] != 15u || p[14] != 2u || p[15] != 18u ||
        p[16] != 0u || p[17] != 0u)
        return -1;
    uint16_t class_id = (uint16_t)((p[3] << 8) | p[4]);
    uint32_t cde = ((uint32_t)p[9] << 16) | ((uint32_t)p[10] << 8) | p[11];
    if (class_id == 8u && p[7] == 0u && p[8] == 0u && cde == 0x010000u)
        return 0;                        /* clock */
    if (class_id != 3u || p[7] != 1u || p[8] != 0u) return -1;
    return cde == 0x010800u ? 1 : cde == 0x0C0700u ? 2
         : cde == 0x0B0700u ? 3 : cde == 0x0E0700u ? 4 : -1;
}

static uint16_t encode_entry(uint8_t *out, const dlms_profile_entry_t *e,
                             const uint8_t *cols, uint8_t ncols)
{
    uint16_t k = 0;
    out[k++] = 2u; out[k++] = ncols;     /* structure of ncols */
    for (uint8_t i = 0; i < ncols; i++) {
        if (cols[i] == 0u) {
            out[k++] = 9u; out[k++] = 12u;
            dlms_profile_entry_datetime(e, out + k);
            k = (uint16_t)(k + 12u);
        } else {
            uint32_t v = cols[i] == 1u ? e->energy
                : cols[i] == 2u ? (uint32_t)e->vrms_dv * 100u
                : cols[i] == 3u ? e->irms_ma : e->freq_chz;
            k = (uint16_t)(k + put_u32(out + k, v));
        }
    }
    return k;
}

/* from/to date-time (octet-string or date-time type) -> packed_ts
 * bound, inclusive. Unspecified fields (0xFF) widen the bound. */
static bool datetime_bound(const uint8_t *p, uint16_t avail, bool is_to,
                           uint16_t *used, uint32_t *bound)
{
    const uint8_t *dt;
    if (avail >= 14u && p[0] == 9u && p[1] == 12u) { dt = p + 2; *used = 14u; }
    else if (avail >= 13u && p[0] == 25u) { dt = p + 1; *used = 13u; }
    else return false;
    uint32_t year = ((uint32_t)dt[0] << 8) | dt[1];
    uint32_t mon = dt[2], day = dt[3], hour = dt[5], min = dt[6], sec = dt[7];
    if ((mon != 0xFFu && (mon < 1u || mon > 12u)) ||
        (day != 0xFFu && (day < 1u || day > 31u)) ||
        (hour != 0xFFu && hour > 23u) || (min != 0xFFu && min > 59u) ||
        (sec != 0xFFu && sec > 59u))
        return false;
    if (is_to && (year == 0xFFFFu || year > 2087u)) {
        *bound = 0xFFFFFFFFu; return true;
    }
    if (!is_to && year != 0xFFFFu && year > 2087u) {
        *bound = 0xFFFFFFFFu; return true;
    }
    uint32_t y = (year == 0xFFFFu || year < 2024u) ? 0u : year - 2024u;
    if (mon == 0xFFu) mon = is_to ? 12u : 1u;
    if (day == 0xFFu) day = is_to ? 31u : 1u;
    if (hour == 0xFFu) hour = is_to ? 23u : 0u;
    if (min == 0xFFu) min = is_to ? 59u : 0u;
    if (sec == 0xFFu) sec = is_to ? 59u : 0u;
    *bound = (y << 26) | (mon << 22) | (day << 17) | (hour << 12)
           | (min << 6) | sec;
    return true;
}

/* A-XDR length: <128 one byte, else 0x81/0x82 + big-endian. */
static uint16_t put_axdr_len(uint8_t *out, uint32_t v)
{
    if (v < 128u) { out[0] = (uint8_t)v; return 1u; }
    if (v < 256u) { out[0] = 0x81u; out[1] = (uint8_t)v; return 2u; }
    out[0] = 0x82u; out[1] = (uint8_t)(v >> 8); out[2] = (uint8_t)v;
    return 3u;
}

/* (Re)start the source scan: flash log if ready, else SRAM ring,
 * oldest first. False = flash iterator could not start. */
static bool blk_scan_init(dlms_hdlc_t *h)
{
    profile_flash_t *pf = h->profile_flash;
    h->blk_use_flash = (pf && pf->ready) ? 1u : 0u;
    h->blk_idx = 0;
    h->blk_done = 0;
    h->blk_has_pending = 0;
    return !h->blk_use_flash || pf_iter_init(&h->blk_it, pf);
}

/* Next entry matching the parsed selector, chronological. */
static bool blk_next_match(dlms_hdlc_t *h, dlms_profile_entry_t *out)
{
    uint16_t in_use = h->profile ? h->profile->in_use : 0u;
    while (!h->blk_done) {
        const dlms_profile_entry_t *e;
        dlms_profile_entry_t fe;
        if (h->blk_use_flash) {
            if (!pf_iter_next(&h->blk_it, &fe, 0)) break;
            e = &fe;
        } else {
            if (h->blk_idx >= in_use) break;
            e = dlms_profile_get(h->profile, (uint16_t)h->blk_idx);
        }
        h->blk_idx++;
        if (h->blk_selector == 1u) {
            if (e->packed_ts < h->blk_from) continue;
            if (e->packed_ts > h->blk_to) { h->blk_done = 1; break; }
        } else if (h->blk_selector == 2u) {
            if (h->blk_idx < h->blk_from) continue;
            if (h->blk_to && h->blk_idx > h->blk_to) {
                h->blk_done = 1; break;
            }
        }
        *out = *e;
        return true;
    }
    h->blk_done = 1;
    return false;
}

















/* Selector-1 (range_descriptor) half of the old blk_parse;
 * resident code set the defaults and validated the header.
 * The checks are repeated so the phase is safe standalone. */
int32_t dlms_blk_parse_range(dlms_hdlc_t *h, const uint8_t *d,
                             uint16_t avail)
{
    const uint8_t *par = d + 10;
    uint16_t plen = (uint16_t)(avail - 10u);
    if (plen < 2u || par[0] != 2u || par[1] != 4u) return 250;
    uint16_t off = 2u, used = 0;
    if (capture_col(par + off, (uint16_t)(plen - off), &used) != 0)
        return 250;                 /* restricting obj != clock */
    off = (uint16_t)(off + used);
    if (!datetime_bound(par + off, (uint16_t)(plen - off), false,
                        &used, &h->blk_from))
        return 250;
    off = (uint16_t)(off + used);
    if (!datetime_bound(par + off, (uint16_t)(plen - off), true,
                        &used, &h->blk_to))
        return 250;
    off = (uint16_t)(off + used);
    if (off + 2u > plen || par[off] != 1u) return 250;
    uint8_t nsel = par[off + 1u];
    off = (uint16_t)(off + 2u);
    if (nsel) {
        if (nsel > 5u) return 250;
        h->blk_ncols = nsel;
        for (uint8_t i = 0; i < nsel; i++) {
            int c = capture_col(par + off, (uint16_t)(plen - off),
                                &used);
            if (c < 0) return 4;
            h->blk_cols[i] = (uint8_t)c;
            off = (uint16_t)(off + used);
        }
    }
    return off != plen ? 250 : 0;
}

/* Count matching entries exactly (the A-XDR array header in
 * block 1 needs the exact total; pf_count can overstate by
 * torn slots), then reset the scan for the encode pass. */
int32_t dlms_blk_count(dlms_hdlc_t *h)
{
    if (!blk_scan_init(h)) return -2;
    uint32_t total = 0;
    dlms_profile_entry_t e;
    while (blk_next_match(h, &e)) total++;
    if (!blk_scan_init(h)) return -3;
    h->blk_remaining = total;
    return (int32_t)total;
}

int32_t dlms_blk_scan_init(dlms_hdlc_t *h)
{
    return blk_scan_init(h) ? 1 : 0;
}

int32_t dlms_blk_fetch(dlms_hdlc_t *h, dlms_profile_entry_t *staging,
                       uint16_t want)
{
    uint16_t got = 0;
    while (got < want && blk_next_match(h, &staging[got])) got++;
    return got;
}

/* Plain-buffer with-list view: newest <=4 matching entries.
 * Scans the whole source (flash log scan is seconds at full
 * log, as before relocation); one overlay load for the scan. */
int32_t dlms_blk_last4(dlms_hdlc_t *h, dlms_profile_entry_t *staging)
{
    if (!blk_scan_init(h)) return -2;
    dlms_profile_entry_t last[4], e;
    uint32_t seen = 0;
    while (blk_next_match(h, &e)) last[seen++ & 3u] = e;
    uint32_t n = seen > 4u ? 4u : seen;
    for (uint32_t i = 0; i < n; i++)
        staging[i] = last[(seen - n + i) & 3u];
    return (int32_t)seen;
}

/* Datablock header + first staged batch. Resident code
 * computed raw_len/n for the whole block (fixed entry size =>
 * exact fill) and appends further batches via ENCODE; it also
 * patches last-block and blk_next_no after the block is sent,
 * because last is decided by the exact counted remaining. */
int32_t dlms_blk_datablock(dlms_hdlc_t *h, uint8_t invoke,
                           int32_t first_total, int32_t raw_len,
                           const dlms_profile_entry_t *staging,
                           uint16_t fetched, uint8_t *resp,
                           uint16_t cap)
{
    (void)cap;                      /* resident checked the fit */
    uint32_t block_no = first_total >= 0 ? 1u : h->blk_next_no;
    uint16_t k = 0;
    resp[k++] = 0xC4u; resp[k++] = 0x02u; resp[k++] = invoke;
    resp[k++] = 0u;                      /* last-block, patched */
    resp[k++] = (uint8_t)(block_no >> 24);
    resp[k++] = (uint8_t)(block_no >> 16);
    resp[k++] = (uint8_t)(block_no >> 8);
    resp[k++] = (uint8_t)block_no;
    resp[k++] = 0x00u;                   /* raw-data choice */
    k = (uint16_t)(k + put_axdr_len(resp + k, (uint32_t)raw_len));
    if (first_total >= 0) {
        resp[k++] = 1u;                  /* array */
        k = (uint16_t)(k + put_axdr_len(resp + k,
                                        (uint32_t)first_total));
    }
    for (uint16_t i = 0; i < fetched; i++)
        k = (uint16_t)(k + encode_entry(resp + k, &staging[i],
                                        h->blk_cols, h->blk_ncols));
    return k;
}

int32_t dlms_blk_encode(dlms_hdlc_t *h,
                        const dlms_profile_entry_t *staging,
                        uint16_t n, uint8_t *resp)
{
    uint16_t k = 0;
    for (uint16_t i = 0; i < n; i++)
        k = (uint16_t)(k + encode_entry(resp + k, &staging[i],
                                        h->blk_cols, h->blk_ncols));
    return k;
}

int32_t dlms_blk_hook_direct(void *ctx, dlms_hdlc_t *h, uint8_t op,
                             const uint8_t *d, uint16_t avail,
                             uint8_t invoke, int32_t arg,
                             int32_t arg2, uint8_t *resp,
                             uint16_t cap,
                             dlms_profile_entry_t *staging)
{
    (void)ctx;
    switch (op) {
    case DLMS_BLK_OP_PARSE_RANGE:
        return dlms_blk_parse_range(h, d, avail);
    case DLMS_BLK_OP_COUNT:     return dlms_blk_count(h);
    case DLMS_BLK_OP_SCAN_INIT: return dlms_blk_scan_init(h);
    case DLMS_BLK_OP_FETCH:
        return dlms_blk_fetch(h, staging, (uint16_t)arg);
    case DLMS_BLK_OP_LAST4:     return dlms_blk_last4(h, staging);
    case DLMS_BLK_OP_DATABLOCK:
        return dlms_blk_datablock(h, invoke, arg, arg2, staging,
                                  avail, resp, cap);
    case DLMS_BLK_OP_ENCODE:
        return dlms_blk_encode(h, staging, (uint16_t)arg, resp);
    default:                    return -1;
    }
}
