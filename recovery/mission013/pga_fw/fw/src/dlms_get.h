/* DLMS GET cluster relocated to SPI-flash overlay slots
 * (MISSION013, isolated copy; production fw/ untouched).
 * Single source: overlay payloads fw/overlay_get_main.c and
 * fw/overlay_get_one.c include fw/dlms_get.c and gc-sections keep
 * only the phase each slot runs; host tests link it directly and
 * install dlms_get_hook_direct. The imem firmware does NOT link
 * this file: fw/dlms_hdlc.c keeps only orchestration (GET-next,
 * profile-block streaming, with-list profile truncation, which
 * themselves call the block-phase overlay) and calls the GET
 * phases through dlms_hdlc_t.get_hook (main.c loads the slot per
 * phase). A GET phase must never load another overlay while it
 * is executing (the window would be clobbered under its return
 * address), so the main phase is a resumable state machine: it
 * yields to resident code for each descriptor (YIELD_ONE runs
 * the GET_ONE slot, YIELD_TRUNC runs resident profile
 * truncation, YIELD_PROFILE_BLOCK runs resident block streaming
 * terminally), and resident code resumes it with state->r set.
 * State lives in the caller's dlms_get_state_t (stack), never in
 * payload .data/.bss.
 *
 * Return convention: -1 is reserved for "overlay unavailable"
 * (loader failure in main.c) and is never returned here.
 * DLMS_GET_OP_MAIN returns a DLMS_GET_* code; DLMS_GET_OP_ONE
 * returns bytes written (0 = drop frame, as pre-relocation
 * get_one). Overlay unavailable degrades fail-closed: resident
 * code answers data-access-result 2 (temporary-failure) for
 * GET-normal/with-list; GET-request-next stays resident and is
 * unaffected; metering never depends on the GET overlay. */
#ifndef DLMS_GET_H
#define DLMS_GET_H
#include <stdint.h>
#include "dlms_hdlc.h"

#define DLMS_GET_OP_MAIN    0u  /* process_get state machine step */
#define DLMS_GET_OP_ONE     1u  /* one descriptor -> A-XDR result */
#define DLMS_GET_OP_PROFILE 2u  /* profile non-buffer attributes */
#define DLMS_GET_OP_TRUNC   3u  /* with-list profile truncation step */

#define DLMS_GET_DROP              0  /* malformed: drop frame */
#define DLMS_GET_DONE              1  /* resp[0..state->n) complete */
#define DLMS_GET_YIELD_ONE         2  /* run OP_ONE at state off/n */
#define DLMS_GET_YIELD_TRUNC       3  /* resident profile truncation */
#define DLMS_GET_YIELD_PROFILE_BLK 4  /* resident block streaming */
#define DLMS_GET_YIELD_PROFILE     5  /* run OP_PROFILE at state off/n */
#define DLMS_GET_YIELD_BLK_OP      6  /* resident blk_op, see state */

typedef struct {
    uint16_t off;    /* descriptor offset in apdu (yield point) */
    uint16_t n;      /* response bytes written so far */
    uint16_t dlen;   /* current descriptor length */
    uint16_t r;      /* result bytes from yielded phase (resume) */
    uint8_t  i;      /* with-list index */
    uint8_t  count;  /* with-list count (1..8) */
    uint8_t  mode;   /* 0 unstarted, 1 normal, 3 with-list */
    uint8_t  awaiting; /* 1 = state->r holds yielded result */
    /* truncation sub-machine (OP_TRUNC) + blk_op yield */
    uint16_t t_k;      /* bytes written in truncation result */
    uint16_t t_esize;  /* encoded entry size */
    uint16_t t_want;   /* fetch batch wanted */
    uint8_t  t_count;  /* entries written */
    uint8_t  t_phase;  /* truncation phase */
    uint8_t  blk_op;   /* DLMS_BLK_OP_* for resident to run */
    uint16_t blk_resp_off; /* resp offset for blk_op, 0xFFFF none */
    int32_t  blk_arg;  /* blk_op arg (want/fit/got) */
    int32_t  blk_result; /* blk_op result (resume) */
} dlms_get_state_t;

/* One state-machine step. apdu/alen/resp/cap are the GET-request
 * APDU and response buffer (no LLC), as pre-relocation
 * process_get. GET-request-next (C0 02) is resident-only and
 * must not be passed here (returns DLMS_GET_DROP). */
int32_t dlms_get_main_step(dlms_hdlc_t *h, const dlms_objects_t *o,
                           const uint8_t *apdu, uint16_t alen,
                           uint8_t *resp, uint16_t cap,
                           dlms_get_state_t *state);

/* One descriptor (class-id/obis/attr/access at d[0..avail)) ->
 * A-XDR result at out. Profile-buffer (class 7 attr 2) is NOT
 * served here: resident code yields it to truncation/block
 * streaming before calling; if reached anyway it answers
 * temporary-failure (2), never a fabricated value. */
uint16_t dlms_get_one(dlms_hdlc_t *h, const dlms_objects_t *o,
                      const uint8_t *d, uint16_t avail,
                      uint8_t *out, uint16_t cap);

/* Load-profile non-buffer attributes (logical_name,
 * capture_objects, capture_period, entries_in_use,
 * profile_entries). Buffer attr 2 answers temporary-failure. */
uint16_t dlms_get_profile_nonbuffer(dlms_hdlc_t *h,
                                    const uint8_t *d, uint16_t avail,
                                    uint8_t *out, uint16_t cap);

/* With-list profile-buffer truncation step: yields
 * DLMS_GET_YIELD_BLK_OP per block phase (resident runs blk_op
 * and resumes with state->blk_result), then DLMS_GET_DONE with
 * state->r = result bytes (0 = drop, as pre-relocation). */
int32_t dlms_get_trunc_step(dlms_hdlc_t *h, const uint8_t *apdu,
                            uint16_t alen, uint8_t *resp,
                            uint16_t cap, dlms_get_state_t *state);

/* Direct dispatch for host tests (no flash loader). Signature
 * matches dlms_hdlc_t.get_hook. For OP_ONE, apdu/alen/resp/cap
 * are repurposed as descriptor/avail/out/cap. */
int32_t dlms_get_hook_direct(void *ctx, dlms_hdlc_t *h,
                             const dlms_objects_t *o, uint8_t op,
                             const uint8_t *apdu, uint16_t alen,
                             uint8_t *resp, uint16_t cap,
                             void *state);
#endif
