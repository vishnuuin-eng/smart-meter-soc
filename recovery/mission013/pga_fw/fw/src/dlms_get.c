/* DLMS GET cluster (MISSION013 overlay relocation): see
 * dlms_get.h. Function bodies below are verbatim from the
 * pre-relocation fw/dlms_hdlc.c (get_one/desc_len/get_profile
 * non-buffer attributes + helpers), except: profile-buffer
 * attr 2 answers temporary-failure here because resident code
 * yields it to truncation/block streaming (which load the
 * block-phase overlay and therefore cannot run under a GET
 * overlay frame), and process_get becomes the resumable
 * dlms_get_main_step state machine. */
#include "dlms_get.h"
#include "dlms_block.h"  /* blk op codes for truncation yields */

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

uint16_t dlms_get_profile_nonbuffer(dlms_hdlc_t *h, const uint8_t *d,
                            uint16_t avail, uint8_t *out, uint16_t cap)
{
    const dlms_profile_t *p = h->profile;
    (void)avail;  /* buffer attr yielded resident, see dlms_get.h */
    uint8_t attr = d[8];
    uint16_t in_use = p ? p->in_use : 0u;
    if (attr == 2u)                      /* buffer: resident yield
                                            only; never served here */
        return put_err(out, cap, 2u);   /* temporary-failure */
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
uint16_t dlms_get_one(dlms_hdlc_t *h, const dlms_objects_t *o,
                        const uint8_t *d, uint16_t avail,
                        uint8_t *out, uint16_t cap)
{
    (void)avail;  /* profile buffer yielded by main step */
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
        else return put_err(out, cap, 2u);  /* profile yielded by main step */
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

/* Class 7 load-profile buffer descriptor (1.0.99.1.0.255 attr 2):
 * served resident (block streaming / truncation), never here. */
static int is_profile_obis(const uint8_t *d)
{
    return d[0] == 0u && d[1] == 7u && d[2] == 1u && d[3] == 0u &&
           d[4] == 99u && d[5] == 1u && d[6] == 0u && d[7] == 255u;
}
static int is_profile_buffer(const uint8_t *d)
{
    return d[0] == 0u && d[1] == 7u && d[2] == 1u && d[3] == 0u &&
           d[4] == 99u && d[5] == 1u && d[6] == 0u && d[7] == 255u &&
           d[8] == 2u;
}

int32_t dlms_get_main_step(dlms_hdlc_t *h, const dlms_objects_t *o,
                           const uint8_t *apdu, uint16_t alen,
                           uint8_t *resp, uint16_t cap,
                           dlms_get_state_t *st)
{
    (void)h; (void)o;
    if (!st->mode) {                     /* first step: dispatch */
        if (alen < 3u || apdu[0] != 0xC0u || cap < 8u)
            return DLMS_GET_DROP;
        if (apdu[1] == 0x01u) {          /* GET-normal */
            if (alen < 3u + 10u) return DLMS_GET_DROP;
            uint16_t dlen = desc_len(apdu + 3, (uint16_t)(alen - 3u));
            if (!dlen) return DLMS_GET_DROP;
            st->mode = 1u; st->off = 3u; st->dlen = dlen;
            if (is_profile_buffer(apdu + 3))
                return DLMS_GET_YIELD_PROFILE_BLK;
            resp[0] = 0xC4u; resp[1] = 0x01u; resp[2] = apdu[2];
            st->n = 3u; st->count = 1u; st->i = 0u;
            st->awaiting = 1u; st->t_phase = 0u;
            return is_profile_obis(apdu + 3)
                ? DLMS_GET_YIELD_PROFILE : DLMS_GET_YIELD_ONE;
        }
        if (apdu[1] != 0x03u)            /* next is resident-only */
            return DLMS_GET_DROP;
        if (alen < 4u || apdu[3] == 0u || apdu[3] > 8u)
            return DLMS_GET_DROP;
        resp[0] = 0xC4u; resp[1] = 0x03u; resp[2] = apdu[2];
        resp[3] = apdu[3];
        st->mode = 3u; st->n = 4u; st->off = 4u;
        st->count = apdu[3]; st->i = 0u;
    }
    for (;;) {
        if (st->awaiting) {              /* yielded phase finished */
            st->awaiting = 0u;
            if (!st->r) return DLMS_GET_DROP;
            st->n = (uint16_t)(st->n + st->r);
            st->off = (uint16_t)(st->off + st->dlen);
            st->i++;
            if (st->mode == 1u || st->i >= st->count) {
                st->mode = 0u;
                return DLMS_GET_DONE;
            }
        }
        if (st->off >= alen) return DLMS_GET_DROP;
        uint16_t dlen = desc_len(apdu + st->off,
                                 (uint16_t)(alen - st->off));
        if (!dlen) return DLMS_GET_DROP;
        st->dlen = dlen; st->awaiting = 1u; st->t_phase = 0u;
        if (is_profile_buffer(apdu + st->off))
            return DLMS_GET_YIELD_TRUNC;
        if (is_profile_obis(apdu + st->off))
            return DLMS_GET_YIELD_PROFILE;
        return DLMS_GET_YIELD_ONE;
    }
}

/* ---- with-list profile truncation (OP_TRUNC) ----
 * Verbatim logic from pre-relocation get_profile_truncated +
 * blk_parse (resident copies remain for block streaming), with
 * each blk_op yielded to resident code: a GET overlay frame
 * must not load a block-phase overlay under its return address.
 * Phases: 0 parse, 1 parse-range, 2 last4, 3 encode-plain,
 * 4 scan-init, 5 fetch, 6 encode-selective. */
static uint16_t trunc_esize(const dlms_hdlc_t *h)
{
    uint16_t s = 2u;
    for (uint8_t i = 0; i < h->blk_ncols; i++)
        s = (uint16_t)(s + (h->blk_cols[i] == 0u ? 14u : 5u));
    return s;
}
static int32_t trunc_yield_blk(dlms_get_state_t *st, uint8_t op,
                               int32_t arg, uint16_t resp_off,
                               uint8_t next_phase)
{
    st->blk_op = op; st->blk_arg = arg;
    st->blk_resp_off = resp_off; st->t_phase = next_phase;
    return DLMS_GET_YIELD_BLK_OP;
}
static int32_t trunc_done(dlms_get_state_t *st, uint8_t *out,
                          uint16_t r, int success)
{
    if (success) {                       /* array header */
        out[0] = 0x00u; out[1] = 1u; out[2] = st->t_count;
    }
    st->r = r; st->t_phase = 0u;
    return DLMS_GET_DONE;
}

int32_t dlms_get_trunc_step(dlms_hdlc_t *h, const uint8_t *apdu,
                            uint16_t alen, uint8_t *resp,
                            uint16_t cap, dlms_get_state_t *st)
{
    (void)alen;
    const uint8_t *d = apdu + st->off;
    uint8_t *out = resp + st->n;
    uint16_t capr = (uint16_t)(cap - st->n);
    int32_t err;
    switch (st->t_phase) {
    case 0: {                            /* blk_parse (overlay copy) */
        uint8_t selector = d[9];
        const uint8_t *par = d + 10;
        uint16_t plen = (uint16_t)(st->dlen - 10u);
        h->blk_selector = selector;
        h->blk_ncols = 5;
        for (uint8_t i = 0; i < 5u; i++) h->blk_cols[i] = i;
        h->blk_from = selector == 2u ? 1u : 0u;
        h->blk_to = selector == 1u ? 0xFFFFFFFFu : 0u;
        err = 0;
        if (selector != 0u) {
            if (plen < 2u || par[0] != 2u || par[1] != 4u) {
                err = 250;
            } else if (selector == 1u) {
                return trunc_yield_blk(st, DLMS_BLK_OP_PARSE_RANGE,
                                       0, 0xFFFFu, 1u);
            } else if (selector != 2u) {
                err = 250;
            } else {                     /* entry_descriptor */
                uint16_t off = 2u;
                uint32_t v[4];
                for (int i = 0; i < 4; i++) {
                    if (off + 5u > plen || par[off] != 6u) {
                        err = 250; break;
                    }
                    v[i] = ((uint32_t)par[off + 1u] << 24)
                         | ((uint32_t)par[off + 2u] << 16)
                         | ((uint32_t)par[off + 3u] << 8) | par[off + 4u];
                    off = (uint16_t)(off + 5u);
                }
                if (!err) {
                    h->blk_from = v[0] ? v[0] : 1u;
                    h->blk_to = v[1];
                    uint32_t from_sel = v[2] ? v[2] : 1u;
                    uint32_t to_sel = v[3] ? v[3] : 5u;
                    if (from_sel > to_sel || to_sel > 5u) {
                        err = 250;
                    } else {
                        h->blk_ncols = (uint8_t)(to_sel - from_sel + 1u);
                        for (uint8_t i = 0; i < h->blk_ncols; i++)
                            h->blk_cols[i] = (uint8_t)(from_sel - 1u + i);
                        err = off != plen ? 250 : 0;
                    }
                }
            }
        }
        goto parse_done;
    }
    case 1:                              /* parse-range result */
        err = st->blk_result;
        goto parse_done;
    case 2: {                            /* LAST4 result */
        int32_t seen = st->blk_result;
        if (seen < 0) return trunc_done(st, out, put_err(out, capr, 2u), 0);
        uint32_t n = seen > 4 ? 4u : (uint32_t)seen;
        uint32_t fit = (uint32_t)(capr - st->t_k) / st->t_esize;
        if (fit > n) fit = n;
        if (!fit) return trunc_done(st, out, st->t_k, 1);
        st->t_count = (uint8_t)fit;
        return trunc_yield_blk(st, DLMS_BLK_OP_ENCODE, (int32_t)fit,
                               (uint16_t)(st->n + st->t_k), 3u);
    }
    case 3:                              /* encode-plain result */
        if (st->blk_result < 0) {
            st->t_k = 0;
            return trunc_done(st, out, put_err(out, capr, 2u), 0);
        }
        st->t_k = (uint16_t)(st->t_k + st->blk_result);
        return trunc_done(st, out, st->t_k, 1);
    case 4:                              /* scan-init result */
        if (st->blk_result <= 0)
            return trunc_done(st, out, put_err(out, capr, 2u), 0);
        goto fetch_next;
    case 5: {                            /* fetch result */
        int32_t got = st->blk_result;
        if (got < 0) {
            st->t_k = 0;
            return trunc_done(st, out, put_err(out, capr, 2u), 0);
        }
        if (!got) return trunc_done(st, out, st->t_k, 1);
        st->blk_arg = got;
        return trunc_yield_blk(st, DLMS_BLK_OP_ENCODE, got,
                               (uint16_t)(st->n + st->t_k), 6u);
    }
    case 6: {                            /* encode-selective result */
        if (st->blk_result < 0) {
            st->t_k = 0;
            return trunc_done(st, out, put_err(out, capr, 2u), 0);
        }
        st->t_k = (uint16_t)(st->t_k + st->blk_result);
        st->t_count = (uint8_t)(st->t_count + st->blk_arg);
        if (st->blk_arg < st->t_want)
            return trunc_done(st, out, st->t_k, 1);
        goto fetch_next;
    }
    default:
        st->r = 0; st->t_phase = 0u;
        return DLMS_GET_DONE;
    }
parse_done:
    if (err < 0) return trunc_done(st, out, put_err(out, capr, 2u), 0);
    if (err) return trunc_done(st, out, put_err(out, capr, (uint8_t)err), 0);
    if (capr < 3u) { st->r = 0; st->t_phase = 0u; return DLMS_GET_DONE; }
    st->t_esize = trunc_esize(h);
    st->t_k = 3u; st->t_count = 0u;
    if (h->blk_selector == 0u)
        return trunc_yield_blk(st, DLMS_BLK_OP_LAST4, 0, 0xFFFFu, 2u);
    return trunc_yield_blk(st, DLMS_BLK_OP_SCAN_INIT, 0, 0xFFFFu, 4u);
fetch_next:
    if ((uint16_t)(st->t_k + st->t_esize) > capr)
        return trunc_done(st, out, st->t_k, 1);
    {
        uint16_t want = (uint16_t)((capr - st->t_k) / st->t_esize);
        if (want > 4u) want = 4u;
        st->t_want = want;
        return trunc_yield_blk(st, DLMS_BLK_OP_FETCH, want, 0xFFFFu, 5u);
    }
}


int32_t dlms_get_hook_direct(void *ctx, dlms_hdlc_t *h,
                             const dlms_objects_t *o, uint8_t op,
                             const uint8_t *apdu, uint16_t alen,
                             uint8_t *resp, uint16_t cap,
                             void *state)
{
    (void)ctx;
    if (op == DLMS_GET_OP_MAIN)
        return dlms_get_main_step(h, o, apdu, alen, resp, cap,
                                  (dlms_get_state_t *)state);
    if (op == DLMS_GET_OP_ONE)
        return (int32_t)dlms_get_one(h, o, apdu, alen, resp, cap);
    if (op == DLMS_GET_OP_PROFILE)
        return (int32_t)dlms_get_profile_nonbuffer(h, apdu, alen,
                                                   resp, cap);
    if (op == DLMS_GET_OP_TRUNC)
        return dlms_get_trunc_step(h, apdu, alen, resp, cap,
                                   (dlms_get_state_t *)state);
    return DLMS_GET_DROP;
}
