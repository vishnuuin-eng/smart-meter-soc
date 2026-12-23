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
 * Selective access (5af) on the load-profile buffer: selector 1
 * range_descriptor (clock restricting object, from/to date-time,
 * selected_values column subset) and selector 2 entry_descriptor
 * (from/to entry, from/to selected value), scanned over the
 * flash log when ready, else the SRAM ring. Other
 * selectors/objects -> error 250.
 * Block transfer (5bf, overlay-relocated CP002-06): a
 * GET-normal on the profile buffer
 * (plain = whole buffer chronological, or selective access)
 * whose A-XDR array does not fit one APDU answers
 * GET-response-with-datablock (C4 02) block 1 and streams the
 * rest on GET-request-next (C0 02, block-number u32); raw-data
 * fragments concatenate to the array encoding, split at entry
 * boundaries. Small results still answer GET-response-normal.
 * GET-with-list keeps the old one-frame truncation (the with-
 * list form has no datablock variant). Wrong block number ->
 * data-access-result 19, GET-next with none in progress -> 16.
 * A new GET, SNRM/DISC or RLRQ abandons a transfer in progress.
 * Association (5aj): AARQ/AARE + RLRQ/RLRE, mechanisms 0 (none),
 * 1 (LLS password) and 5 (HLS-GMAC, suite 0) on application
 * contexts LN (2.16.756.5.8.1.1) and LN-with-ciphering (.1.3);
 * HLS pass 3/4 via ACTION reply_to_hls_authentication on
 * Association LN 0.0.40.0.0.255; glo-GET (0xC8 -> 0xCC) with
 * invocation-counter replay rejection. Active only when
 * h->assoc is set; NULL keeps the legacy public-client plain
 * GET behaviour. With assoc set, plain GET requires an
 * established non-ciphering association and ciphering
 * associations must use glo-GET.
 * SET (5be): SET-request normal (C1 01) is dispatched to the
 * set_hook callback (overlay payload in main firmware: clock +
 * capture_period writable); plain SET needs the same association
 * state as plain GET. glo-SET / SET-with-list not yet.
 * Not yet: SET/ACTION block transfer, general block transfer,
 * dedicated-key (ded-*) APDUs, segmented frames, RR/RNR
 * supervision beyond ignoring them.
 *
 * Objects served (class 3 Register unless noted):
 *   1.0.1.8.0.255 / 2.8.0 / 3.8.0 / 4.8.0  energy A+/A-/R+/R-
 *       uint32, value in 1e-2 kWh (scaler +1, unit Wh/varh)
 *   1.0.12.7.0.255 (alias 32.7.0)  Vrms mV  (scaler -3, unit V)
 *   1.0.11.7.0.255 (alias 31.7.0)  Irms mA  (scaler -3, unit A)
 *   1.0.14.7.0.255                 freq cHz (scaler -2, unit Hz)
 *   0.0.1.0.0.255 class 8          clock, 12-byte date-time
 *   1.0.99.1.0.255 class 7 (5ad)   load profile: attr 2 buffer
 *       (whole buffer / selective-access scan, block transfer
 *       5bf when it exceeds one APDU; with-list truncates),
 *       3 capture_objects, 4 capture_period, 7 entries_in_use,
 *       8 profile_entries (flash totals when the log is ready)
 * Attribute 1 = logical_name (octet-string), 2 = value,
 * 3 = scaler_unit (class 3 only).
 */
#ifndef DLMS_HDLC_H
#define DLMS_HDLC_H
#include <stdint.h>
#include "dlms_model.h"
#include "profile_flash.h"

#define DLMS_MAX_FRAME 176u   /* incl. flags; GET-list of 8 fits */

/* Association/security provisioning (5aj). All pointers are
 * borrowed; keys/password/titles must outlive the association.
 * tx_ic / rx_ic_last point at caller-owned persistent storage
 * (flash/FRAM) so invocation counters survive reboot -- reusing
 * (key, IV) or accepting a replayed counter breaks suite 0.
 * Either may be NULL, in which case an internal counter starting
 * at 0 is used (host tests only; NOT reboot-safe). rng fills
 * the HLS server challenge and must be a real entropy source on
 * target (never a fixed/LCG value in production). */
typedef struct {
    const uint8_t *lls_password;   /* NULL = LLS not offered */
    uint8_t  lls_len;
    uint8_t  allow_no_auth;        /* mechanism 0, context .1.1 */
    uint8_t  allow_hls_gmac;       /* mechanism 5, context .1.3 */
    const uint8_t *enc_key;        /* 16 B suite-0 keys, or NULL */
    const uint8_t *auth_key;       /* 16 B */
    const uint8_t *server_sys_title; /* 8 B, sent in AARE */
    const uint8_t *client_sys_title; /* 8 B fallback if AARQ
                                        carries no calling-AP-title */
    void (*rng)(uint8_t *out, uint8_t len);
    uint32_t *tx_ic;               /* next server invocation ctr */
    uint32_t *rx_ic_last;          /* last accepted client IC */
} dlms_assoc_cfg_t;

typedef struct dlms_hdlc_s dlms_hdlc_t;
struct dlms_hdlc_s {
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
    /* Load profile served as 1.0.99.1.0.255 class 7 (5ad).
     * May be NULL (profile then reads as empty, period default). */
    const dlms_profile_t *profile;
    /* Flash profile log (5ae/5af). May be NULL or not ready
     * (selective access then scans the SRAM ring). Non-const:
     * the scan cursor reads through the transport ops. */
    profile_flash_t *profile_flash;
    /* Association (5aj). Set assoc after dlms_hdlc_init; the
     * remaining fields are state, zeroed by init. assoc_state:
     * 0 none, 1 HLS challenge pending, 2 associated. */
    const dlms_assoc_cfg_t *assoc;
    uint8_t  assoc_state;
    uint8_t  assoc_ciphering;      /* context .1.3 negotiated */
    uint8_t  assoc_mech;           /* 0 / 1 / 5 */
    uint8_t  client_title[8];
    uint8_t  ctos[16], stoc[16];  /* HLS challenges */
    uint8_t  ctos_len, stoc_len;
    /* SET-normal handler (5be): receives the xDLMS APDU, writes
     * the SET-response APDU, returns its length or 0 to drop.
     * NULL = SET unsupported (frame dropped). Set after init. */
    uint16_t (*set_hook)(void *ctx, const uint8_t *apdu, uint16_t alen,
                         uint8_t *resp, uint16_t cap);
    void *set_hook_ctx;
    /* AARE builder hook (5bf): build_aare runs from the AARE
     * overlay slot on target; NULL drops AARQ (fail-closed).
     * Set after init. Host tests install dlms_build_aare. */
    uint16_t (*aare_hook)(void *ctx, dlms_hdlc_t *h, uint8_t *resp,
                          int accepted, uint8_t diag,
                          uint8_t context_id, int include_stoc);
    void *aare_hook_ctx;
    uint32_t ic_tx_i, ic_rx_i;     /* fallback counters */
    uint8_t  ic_rx_valid;          /* fallback rx counter set */
    /* Block-transfer state (5bf): one long GET at a time.
     * blk_next_no = block number the next GET-request-next must
     * carry, 0 = no transfer in progress. The iterator + one
     * peeked entry stream the result without buffering it
     * (SRAM PPA: ~56 B state vs a whole profile array). */
    pf_iter_t blk_it;
    dlms_profile_entry_t blk_pending;
    uint32_t blk_next_no;
    uint32_t blk_remaining;        /* entries unsent, incl. pending */
    uint32_t blk_idx;              /* entries examined, 1-based count */
    uint32_t blk_from, blk_to;     /* ts bounds (sel 1) or entry
                                      bounds (sel 2; to 0 = last) */
    uint8_t  blk_cols[5];
    uint8_t  blk_ncols;
    uint8_t  blk_selector;         /* 0 plain, 1 range, 2 entry */
    uint8_t  blk_use_flash;
    uint8_t  blk_has_pending;
    uint8_t  blk_done;             /* source exhausted / past range */
    /* Block-transfer phase hook (CP002-06): the cluster lives
     * in SPI-flash overlay slots (fw/dlms_block.h ops); this
     * hook runs one phase. NULL or a -1 return = overlay
     * unavailable: profile-buffer GET answers temporary-
     * failure, GET-next drops and aborts the transfer;
     * metering and other GETs never depend on it. Host tests
     * install dlms_blk_hook_direct. Staging holds one fetched
     * batch of <=4 entries between FETCH and ENCODE phases
     * (bss, so overlay loads cannot clobber it). */
    int32_t (*blk_hook)(void *ctx, dlms_hdlc_t *h, uint8_t op,
                        const uint8_t *d, uint16_t avail,
                        uint8_t invoke, int32_t arg, int32_t arg2,
                        uint8_t *resp, uint16_t cap,
                        dlms_profile_entry_t *staging);
    void *blk_hook_ctx;
    dlms_profile_entry_t blk_staging[4];
    /* GET phase hook (MISSION013): GET cluster (process_get state
     * machine + get_one + desc_len) lives in SPI-flash overlay
     * slots (fw/dlms_get.h ops); this hook runs one phase. NULL
     * or a -1 return = overlay unavailable: GET-normal/with-list
     * answer temporary-failure (2), GET-request-next stays
     * resident, metering never depends on it. Host tests install
     * dlms_get_hook_direct. state is caller-owned
     * dlms_get_state_t (fw/dlms_get.h), passed as void* here to
     * avoid a header cycle. */
    int32_t (*get_hook)(void *ctx, dlms_hdlc_t *h,
                        const dlms_objects_t *o, uint8_t op,
                        const uint8_t *apdu, uint16_t alen,
                        uint8_t *resp, uint16_t cap, void *state);
    void *get_hook_ctx;
};

void dlms_hdlc_init(dlms_hdlc_t *h);

/* Feed one received byte. Returns the number of response bytes
 * written to tx[] (0 = no response yet / frame dropped). tx must
 * hold DLMS_MAX_FRAME bytes. Call from main-loop context, not ISR:
 * the response is transmitted by the caller. */
uint16_t dlms_hdlc_feed(dlms_hdlc_t *h, const dlms_objects_t *o,
                        uint8_t byte, uint8_t *tx);

#endif /* DLMS_HDLC_H */
