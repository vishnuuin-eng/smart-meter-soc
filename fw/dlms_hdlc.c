/* DLMS HDLC + GET service (milestone 5y). See dlms_hdlc.h for scope.
 * No const tables anywhere: the SoC ROM is instruction-only, so a
 * const CRC/OBIS table would read back as garbage (5t lesson). */
#include "dlms_hdlc.h"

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

/* Build a frame into tx; info may be NULL (len 0). Returns total
 * length including both flags. */
static uint16_t build(uint8_t *tx, uint8_t dest, uint8_t src, uint8_t ctrl,
                      const uint8_t *info, uint16_t ilen)
{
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
        for (uint16_t i = 0; i < ilen; i++) tx[n++] = info[i];
    }
    uint16_t f = fcs(tx + 1, (uint16_t)(n - 1u));
    tx[n++] = (uint8_t)f;
    tx[n++] = (uint8_t)(f >> 8);
    tx[n++] = 0x7Eu;
    return n;
}

/* ---- A-XDR value encoding for one GET descriptor ---- */
/* Writes result (0x00 + data, or 0x01 + error) at out, returns bytes
 * written, or 0 if it would exceed cap. Descriptor d points at
 * class-id(2) obis(6) attr(1) access(1). */
static uint16_t get_one(const dlms_hdlc_t *h, const dlms_objects_t *o,
                        const uint8_t *d, uint8_t *out, uint16_t cap)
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

    if (d[9] != 0u) err = 250u;                    /* selective access: unsupported */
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
    if (alen < 3u || apdu[0] != 0xC0u) return 0;   /* GET-request only */

    /* Response APDU assembled in a scratch tail of tx, then framed
     * into the front. Info = LLC(3) + APDU; cap keeps frame inside
     * DLMS_MAX_FRAME. */
    uint8_t *resp = tx + 16;
    uint16_t cap = (uint16_t)(DLMS_MAX_FRAME - 16u - 12u);
    uint16_t n = 0;
    resp[n++] = 0xE6u; resp[n++] = 0xE7u; resp[n++] = 0x00u;
    resp[n++] = 0xC4u;                             /* GET-response */
    if (apdu[1] == 0x01u) {                        /* normal */
        if (alen < 3u + 10u) return 0;
        resp[n++] = 0x01u;
        resp[n++] = apdu[2];                       /* invoke-id-and-priority */
        uint16_t r = get_one(h, o, apdu + 3, resp + n, (uint16_t)(cap - n));
        if (!r) return 0;
        n = (uint16_t)(n + r);
    } else if (apdu[1] == 0x03u) {                 /* with-list */
        if (alen < 4u || apdu[3] == 0u || apdu[3] > 8u) return 0;
        if (alen < (uint16_t)(4u + apdu[3] * 10u)) return 0;
        resp[n++] = 0x03u;
        resp[n++] = apdu[2];
        resp[n++] = apdu[3];
        for (uint8_t i = 0; i < apdu[3]; i++) {
            uint16_t r = get_one(h, o, apdu + 4 + i * 10u,
                                 resp + n, (uint16_t)(cap - n));
            if (!r) return 0;
            n = (uint16_t)(n + r);
        }
    } else {
        return 0;                                  /* GET-next etc: unsupported */
    }
    uint8_t rctrl = (uint8_t)(((ctrl >> 1) + 1u) << 5)   /* N(R) = their N(S)+1 */
                  | 0x10u                                /* final */
                  | (uint8_t)(h->ns << 1);               /* our N(S) */
    h->ns = (uint8_t)((h->ns + 1u) & 7u);
    /* build() writes at tx[0..]; resp sits at tx+16 and build copies
     * info forward byte by byte, destination always behind source. */
    return build(tx, client, h->server_addr, rctrl, resp, n);
}

void dlms_hdlc_init(dlms_hdlc_t *h)
{
    h->len = 0;
    h->want = 0;
    h->in_frame = 0;
    h->server_addr = 0x03u;    /* logical device 1 */
    h->ns = 0;
    h->clock_fn = 0;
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
