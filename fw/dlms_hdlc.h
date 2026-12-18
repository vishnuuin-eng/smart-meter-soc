/* DLMS/COSEM HDLC transport + GET service (milestone 5y, IS 15959 /
 * IEC 62056-46 HDLC profile, IEC 62056-53 xDLMS APDUs).
 *
 * Scope (deliberately small, PPA: bitwise CRC, no const tables --
 * ROM is not
 * data-readable on this SoC):
 *  - HDLC framing: 0x7E flags, format type 0xA, 1-byte addresses
 *    (wire byte = (addr<<1)|1; server 1 -> 0x03, public client
 *    16 -> 0x21), HCS + FCS = CRC-16/X-25, length-field parsing
 *    (0x7E may appear inside the information field).
 *  - U-frames: SNRM -> UA, DISC -> UA (no parameter negotiation;
 *    default max information field length applies).
 *  - I-frames: LLC E6 E6 00 + GET-request (normal C0 01 and
 *    with-list C0 03, up to 8 descriptors) -> GET-response
 *    (C4 01 / C4 03) with A-XDR data or data-access-result errors.
 * Not yet: AARQ/AARE association, SET/ACTION, selective access,
 * block transfer, security (AES-GCM), segmented frames, RR/RNR
 * supervision beyond ignoring them. Those need the association /
 * security product decisions recorded in SUCCESS_PLAN.md.
 *
 * Objects served (class 3 Register unless noted):
 *   1.0.1.8.0.255 / 2.8.0 / 3.8.0 / 4.8.0  energy A+/A-/R+/R-
 *       uint32, value in 1e-2 kWh (scaler +1, unit Wh/varh)
 *   1.0.12.7.0.255 (alias 32.7.0)  Vrms mV  (scaler -3, unit V)
 *   1.0.11.7.0.255 (alias 31.7.0)  Irms mA  (scaler -3, unit A)
 *   1.0.14.7.0.255                 freq cHz (scaler -2, unit Hz)
 *   0.0.1.0.0.255 class 8          clock, 12-byte date-time
 * Attribute 1 = logical_name (octet-string), 2 = value,
 * 3 = scaler_unit (class 3 only).
 */
#ifndef DLMS_HDLC_H
#define DLMS_HDLC_H
#include <stdint.h>
#include "dlms_model.h"

#define DLMS_MAX_FRAME 176u   /* incl. flags; GET-list of 8 fits */

typedef struct {
    uint8_t  buf[DLMS_MAX_FRAME];
    uint16_t len;             /* bytes collected between flags */
    uint16_t want;            /* frame-length field, 0 = unknown */
    uint8_t  in_frame;
    uint8_t  server_addr;     /* wire byte, default 0x03 (addr 1) */
    uint8_t  ns;              /* our I-frame send sequence */
    /* Fill out[12] with COSEM date-time (year hi/lo, month, day,
     * weekday, hour, min, sec, hundredths, deviation hi/lo, status).
     * May be NULL (clock then reads as all-zero). */
    void (*clock_fn)(uint8_t out[12]);
} dlms_hdlc_t;

void dlms_hdlc_init(dlms_hdlc_t *h);

/* Feed one received byte. Returns the number of response bytes
 * written to tx[] (0 = no response yet / frame dropped). tx must
 * hold DLMS_MAX_FRAME bytes. Call from main-loop context, not ISR:
 * the response is transmitted by the caller. */
uint16_t dlms_hdlc_feed(dlms_hdlc_t *h, const dlms_objects_t *o,
                        uint8_t byte, uint8_t *tx);

#endif /* DLMS_HDLC_H */
