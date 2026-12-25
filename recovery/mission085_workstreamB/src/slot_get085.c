/* M085 GET-plain leaf slot. Production dlms_hdlc.c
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

static uint16_t get_profile(dlms_hdlc_t *h, const uint8_t *d,
                            uint16_t avail, uint8_t *out, uint16_t cap)
{
    const dlms_profile_t *p = h->profile;
    uint8_t attr = d[8];
    uint16_t in_use = p ? p->in_use : 0u;
    if (attr == 2u)                      /* buffer (with-list path;
                                            GET-normal streams, 5bf) */
        return put_err(out, cap, 2u); /* routed to PROFILE */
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
/* ---- A-XDR value encoding for one GET descriptor ---- */
/* Writes result (0x00 + data, or 0x01 + error) at out, returns bytes
 * written, or 0 if it would exceed cap. Descriptor d points at
 * class-id(2) obis(6) attr(1) access(1). */
static uint16_t get_one(dlms_hdlc_t *h, const dlms_objects_t *o,
                        const uint8_t *d, uint16_t avail,
                        uint8_t *out, uint16_t cap)
{
    uint16_t class_id = (uint16_t)((d[0] << 8) | d[1]);
    /* Pack OBIS C.D.E (A.B and F checked separately) for matching
     * without a table. */
    uint32_t cde = ((uint32_t)d[4] << 16) | ((uint32_t)d[5] << 8) | d[6];
    uint8_t attr = d[8];
    uint32_t value = 0;
    int8_t scaler = 0;
    uint8_t unit = 255u;      /* count */
    uint8_t err = 0;

    bool is_profile = d[2] == 1u && d[3] == 0u && cde == 0x630100u &&
                      d[7] == 255u;
    if (d[9] != 0u && !is_profile) err = 250u;     /* selective: profile only */
    else if (class_id == 8u && d[2] == 0u && d[3] == 0u &&
             cde == 0x010000u && d[7] == 255u) {   /* 0.0.1.0.0.255 clock */
        if (attr == 2u) {
            if (cap < 15u) return 0;
            out[0] = 0x00u; out[1] = 9u; out[2] = 12u;   /* octet-string */
            for (int i = 0; i < 12; i++) out[3 + i] = 0u;
            if (h->clock_fn) h->clock_fn(out + 3);
            return 15u;
        }
        if (attr != 1u) err = 3u;                  /* read-write-denied */
    } else if (is_profile) {             /* 1.0.99.1.0.255 load profile */
        if (class_id != 7u) err = 9u;
        else return get_profile(h, d, avail, out, cap);
    } else if (d[2] != 1u || d[3] != 0u || d[7] != 255u) {
        err = 4u;                                  /* object-undefined */
    } else if (class_id != 3u) {
        err = 9u;                                  /* object-class-inconsistent */
    } else {
        switch (cde) {
        case 0x010800u: value = (uint32_t)o->active_import;   scaler = 1;  unit = 30u; break;
        case 0x020800u: value = (uint32_t)o->active_export;   scaler = 1;  unit = 30u; break;
        case 0x030800u: value = (uint32_t)o->reactive_import; scaler = 1;  unit = 32u; break;
        case 0x040800u: value = (uint32_t)o->reactive_export; scaler = 1;  unit = 32u; break;
        case 0x0C0700u: case 0x200700u:            /* 12.7.0 / 32.7.0 Vrms */
            value = o->vrms_mv; scaler = -3; unit = 35u; break;
        case 0x0B0700u: case 0x1F0700u:            /* 11.7.0 / 31.7.0 Irms */
            value = o->irms_ma; scaler = -3; unit = 33u; break;
        case 0x0E0700u:                            /* 14.7.0 frequency */
            value = o->freq_cHz; scaler = -2; unit = 44u; break;
        case 0x600500u:  /* 96.5.0 CP004 manufacturer diagnostic:
                          * cal_valid | ms_status<<8. Not an
                          * IS 15959 object claim. */
            value = ((uint32_t)o->ms_status << 8) | o->cal_valid;
            break;
        default: err = 4u; break;
        }
    }

    if (!err && attr == 1u) {                      /* logical_name */
        if (cap < 10u) return 0;
        out[0] = 0x00u; out[1] = 9u; out[2] = 6u;
        for (int i = 0; i < 6; i++) out[3 + i] = d[2 + i];
        return 9u;
    }
    if (!err && class_id == 3u && attr == 3u) {    /* scaler_unit */
        if (cap < 8u) return 0;
        out[0] = 0x00u; out[1] = 2u; out[2] = 2u;  /* structure of 2 */
        out[3] = 15u; out[4] = (uint8_t)scaler;    /* integer */
        out[5] = 22u; out[6] = unit;               /* enum */
        return 7u;
    }
    if (!err && attr != 2u) err = 3u;
    if (err) {
        if (cap < 2u) return 0;
        out[0] = 0x01u; out[1] = err;              /* data-access-result */
        return 2u;
    }
    if (cap < 6u) return 0;
    out[0] = 0x00u; out[1] = 6u;                   /* double-long-unsigned */
    out[2] = (uint8_t)(value >> 24);
    out[3] = (uint8_t)(value >> 16);
    out[4] = (uint8_t)(value >> 8);
    out[5] = (uint8_t)value;
    return 6u;
}

/* Descriptor length: 10 fixed bytes, plus canonical access
 * parameters when a selector is present (range: struct hdr +
 * restricting object 18 B + from/to date-times + selected array;
 * entry: struct hdr + 4 double-long-unsigned). 0 = malformed
 * or unknown selector (its parameter length is unknowable, so
 * the frame is dropped rather than misparsed). */
static uint16_t desc_len(const uint8_t *d, uint16_t avail)
{
    if (avail < 10u) return 0;
    if (d[9] == 0u) return 10u;
    const uint8_t *par = d + 10;
    uint16_t plen = (uint16_t)(avail - 10u);
    if (plen < 2u || par[0] != 2u || par[1] != 4u) return 0;
    if (d[9] == 2u) return plen >= 22u ? 32u : 0;
    if (d[9] != 1u) return 0;
    uint16_t off = 20u;                  /* hdr + restricting object */
    for (int i = 0; i < 2; i++) {        /* from / to date-time */
        if (off >= plen) return 0;
        if (par[off] == 9u) off = (uint16_t)(off + 14u);
        else if (par[off] == 25u) off = (uint16_t)(off + 13u);
        else return 0;
    }
    if (off + 2u > plen || par[off] != 1u) return 0;
    uint16_t total = (uint16_t)(off + 2u + par[off + 1u] * 18u);
    return total <= plen ? (uint16_t)(10u + total) : 0;
}

/* ---- association + security (5aj): AARQ/AARE, HLS-GMAC, glo-GET ---- */

static uint16_t process_get(dlms_hdlc_t *h, const dlms_objects_t *o,
                            const uint8_t *apdu, uint16_t alen,
                            uint8_t *resp, uint16_t cap)
{
    uint16_t n = 0;
    if (alen < 3u || apdu[0] != 0xC0u || cap < 8u) return 0;
    if (apdu[1] == 0x02u) return 0;  /* routed to PROFILE */
    h->blk_next_no = 0;            /* a new GET abandons any long GET */
    resp[n++] = 0xC4u;
    if (apdu[1] == 0x01u) {                        /* normal */
        if (alen < 3u + 10u) return 0;
        uint16_t dlen = desc_len(apdu + 3, (uint16_t)(alen - 3u));
        if (!dlen) return 0;
        /* Profile buffer streams with block transfer (5bf). */
        const uint8_t *d = apdu + 3;
        if (d[0] == 0u && d[1] == 7u && d[2] == 1u && d[3] == 0u &&
            d[4] == 99u && d[5] == 1u && d[6] == 0u && d[7] == 255u &&
            d[8] == 2u)
            return 0;  /* routed to PROFILE by resident */
        resp[n++] = 0x01u;
        resp[n++] = apdu[2];
        uint16_t r = get_one(h, o, apdu + 3, dlen, resp + n,
                             (uint16_t)(cap - n));
        if (!r) return 0;
        n = (uint16_t)(n + r);
    } else if (apdu[1] == 0x03u) {                 /* with-list */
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
        }
        resp[n++] = 0x03u;
        resp[n++] = apdu[2];
        resp[n++] = apdu[3];
        uint16_t off = 4u;
        for (uint8_t i = 0; i < apdu[3]; i++) {
            if (off >= alen) return 0;
            uint16_t dlen = desc_len(apdu + off, (uint16_t)(alen - off));
            if (!dlen) return 0;
            uint16_t r = get_one(h, o, apdu + off, dlen,
                                 resp + n, (uint16_t)(cap - n));
            if (!r) return 0;
            n = (uint16_t)(n + r);
            off = (uint16_t)(off + dlen);
        }
    } else {
        return 0;
    }
    return n;
}

/* Wrap an APDU already at tx+19 with LLC at tx+16 and frame it. */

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
