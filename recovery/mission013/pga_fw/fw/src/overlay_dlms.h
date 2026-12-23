/* Overlay payload context (5be): one flash overlay image
 * (fw/overlay_dlms.c, linked at OVERLAY_BASE) carries the rare
 * firmware paths that no longer fit imem (11 B spare at 5bc):
 * Slot DLMS (fw/overlay_dlms.c, 984 B): kind 0 DLMS SET-normal
 * (clock + capture_period, the new feature), kind 1 boot TRNG
 * collect + DRBG reseed, kind 2 LCD readout draw.
 * Slot BOOT (fw/overlay_boot.c, 990 B): kind 3 profile-flash
 * pf_init alone (pf_init + helpers are 976 B of the window).
 * Slot FLUSH (fw/overlay_flush.c, 5bf): kind 4 pf_append.
 * Slot AARE (fw/overlay_aare.c, 5bf): kind 5 build_aare.
 * Kinds 4/5 moved out of imem to fund DLMS block transfer
 * (5bf); without FLUSH, profile entries stay in the SRAM ring
 * only (MB_PF_STAT=3); without AARE, AARQ is dropped
 * (association unavailable, fail-closed).
 * Kinds 1-3 moved out of imem to fund the overlay loader +
 * trampolines + SET hook; net imem 16,373 -> 16,351 B.
 * If an overlay image is absent/corrupt the loader returns NULL
 * and every kind degrades exactly like its existing failure
 * path: SET answers temporary-failure, DRBG stays on the
 * provisioned seed, LCD stays blank, profile flash reports
 * not-ready (SRAM ring only). Metering and GET never depend on
 * the overlay.
 *
 * Payload rules (fw/overlay.h): no own .data/.bss, share state
 * via this context, return to caller, <= 1024 B. Function
 * pointers are imem addresses supplied by the caller, since the
 * payload is linked separately at 0x4C00. */
#ifndef OVERLAY_DLMS_H
#define OVERLAY_DLMS_H
#include <stdint.h>
#include "dlms_profile.h"
#include "dlms_hdlc.h"
#include "profile_flash.h"
#include "sec_store.h"

#define OVERLAY_KIND_SET  0u
#define OVERLAY_KIND_TRNG 1u
#define OVERLAY_KIND_LCD  2u
#define OVERLAY_KIND_PF_INIT 3u
#define OVERLAY_KIND_PF_APPEND 4u
#define OVERLAY_KIND_AARE      5u
/* CP002-06 block-transfer phases (fw/dlms_block.h ops), one
 * slot per phase group; see fw/overlay.h for addresses. */
#define OVERLAY_KIND_BLK_PARSE_RANGE 6u
#define OVERLAY_KIND_BLK_COUNT       7u
#define OVERLAY_KIND_BLK_FETCH       8u
#define OVERLAY_KIND_BLK_LAST4       9u
#define OVERLAY_KIND_BLK_DATABLOCK   10u
#define OVERLAY_KIND_BLK_ENCODE      11u
#define OVERLAY_KIND_BLK_SCAN_INIT   12u
#define OVERLAY_KIND_STATE_LOAD      13u  /* CP003-05 meter state */
#define OVERLAY_KIND_STATE_SAVE      14u
#define OVERLAY_KIND_STATE_PREPARE   15u  /* CP004 save phase 1 */
#define OVERLAY_KIND_SEC_PERSIST     16u  /* CP004 sec_persist */
#define OVERLAY_KIND_SEC_RESEED      17u  /* CP004 TRNG collect+reseed */
#define OVERLAY_KIND_GET_MAIN        18u  /* MISSION013 GET state machine */
#define OVERLAY_KIND_GET_ONE         19u  /* MISSION013 GET one descriptor */
#define OVERLAY_KIND_GET_PROFILE     20u  /* MISSION013 profile attrs */
#define OVERLAY_KIND_GET_TRUNC       21u  /* MISSION013 profile truncation */

typedef struct {
    uint8_t kind;
    /* kind 0 (SET): apdu/resp are the xDLMS APDU (no LLC/HDLC);
     * entry returns response length, or 0 to drop the frame. */
    const uint8_t *apdu;
    uint16_t alen;
    uint8_t *resp;
    uint16_t cap;
    void (*clock_set)(const uint8_t dt[12]); /* validated date-time */
    dlms_profile_t *profile;                 /* capture_period target */
    /* kind 1 (TRNG): entry returns 1 if entropy was collected and
     * handed to reseed(), 0 on health failure/timeout. */
    void (*reseed)(const uint8_t entropy[16]);
    /* kind 2 (LCD): draw lcd_value as 8-digit readout, return 1. */
    uint32_t lcd_value;
    /* kind 3 (pf_init): recover/format the profile flash log;
     * return 1 on success, 0 on transport error. */
    profile_flash_t *pf;
    const pf_ops_t *ops;   /* base/sectors are PF_BASE_ADDR /
                              PF_SECTORS, known to the payload */
    /* kind 4 (pf_append): entry to append to pf; return 1/0. */
    const dlms_profile_entry_t *entry;
    /* kind 5 (build_aare): hdlc state + resp buffer + result
     * fields; entry returns the AARE APDU length. */
    dlms_hdlc_t *hdlc;
    int aare_accepted;
    uint8_t aare_diag;
    uint8_t aare_context;
    int aare_include_stoc;
    /* kinds 6-12 (block phases): hdlc/apdu/alen/resp/cap above
     * are reused (apdu = descriptor for kind 6, resp/cap =
     * APDU buffer for kinds 10/11, alen = staged count for
     * kind 10); entry returns the dlms_block.h op result. */
    uint8_t blk_invoke;
    int32_t blk_arg;               /* want / first_total / n */
    int32_t blk_arg2;              /* raw-data length (kind 10) */
    dlms_profile_entry_t *blk_staging;  /* 4-entry batch buffer */
    /* kinds 13/14 (CP003-05 meter state): dlms points at live
     * g_dlms for both (LOAD at boot with interrupts off; SAVE
     * masks interrupts for the block copy inside the payload);
     * ops is the flash vtable above. */
    dlms_objects_t *dlms;
    uint64_t *creep_thresh;
    sec_store_t *sec;      /* kind 16 (CP004) */
    /* kinds 18/19 (MISSION013 GET): hdlc/apdu/alen/resp/cap
     * above are reused (kind 19: apdu = descriptor, alen =
     * descriptor length, resp/cap = result buffer); objects is
     * the live dlms_objects_t, get_state points at the caller's
     * dlms_get_state_t (fw/dlms_get.h). Entry returns the
     * dlms_get.h code / bytes written; -1 is loader-reserved. */
    const dlms_objects_t *objects;
    void *get_state;
} overlay_ctx_t;

/* Payload entry (offset 0 in the image). Also callable directly
 * in host tests (fw/overlay_dlms_test.c); kinds 1/2 touch MMIO
 * and are compiled out on host. */
int overlay_dlms_entry(void *ctx);
int overlay_boot_entry(void *ctx);
int overlay_flush_entry(void *ctx);
int overlay_aare_entry(void *ctx);
int overlay_blk_parse_entry(void *ctx);
int overlay_blk_count_entry(void *ctx);
int overlay_blk_fetch_entry(void *ctx);
int overlay_blk_last4_entry(void *ctx);
int overlay_blk_encode_entry(void *ctx);
int overlay_state_load_entry(void *ctx);
int overlay_state_save_entry(void *ctx);
int overlay_state_prepare_entry(void *ctx);
int overlay_sec_entry(void *ctx);
int overlay_get_main_entry(void *ctx);
int overlay_get_one_entry(void *ctx);
int overlay_get_profile_entry(void *ctx);
int overlay_get_trunc_entry(void *ctx);
#endif
