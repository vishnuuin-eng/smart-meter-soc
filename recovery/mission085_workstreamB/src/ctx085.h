/* M085 candidate partition ABI v2. Resident 5 KB + 3 KB window.
 * Leaf-slot rule: a slot never calls another slot and never
 * returns into overwritten code. Multi-slot sequences are
 * orchestrated by resident code with APDU staging in dmem:
 *   glo-GET = CRYPTO decipher -> GET/PROFILE -> CRYPTO cipher
 *   profile block = PROFILE orchestration <-> BLK phase slots
 *     (staged blk_op requests, state below)
 *   boot = PF -> STATE -> SEC (assoc fill) -> SEC reseed ->
 *     SET LCD, resident orchestrator, production order
 * State lives in resident .bss via this ctx; slots have no
 * .data/.bss (linker ASSERT). SPI driver duplicated into each
 * flash-using slot; entry re-inits o.ops pointers to its own
 * copy before use (valid only while that slot is loaded;
 * resident never dereferences them). */
#ifndef CTX085_H
#define CTX085_H
#include "overlay_dlms.h"
#define SLOT085_GET      1u
#define SLOT085_ASSOC    2u
#define SLOT085_SET      3u
#define SLOT085_SEC      4u
#define SLOT085_PF       5u
#define SLOT085_STATE    6u
#define SLOT085_CRYPTO   7u
#define SLOT085_PROFILE  8u
#define SLOT085_BOOT     9u
#define SLOT085_BLK_PARSE  10u
#define SLOT085_BLK_COUNT  11u
#define SLOT085_BLK_FETCH  12u
#define SLOT085_BLK_LAST4  13u
#define SLOT085_BLK_ENCODE 14u
#define KIND085_GET     20u
#define KIND085_AARQ    21u
#define KIND085_ACTION  22u
#define KIND085_GLO_DEC 23u
#define KIND085_GLO_ENC 24u
#define KIND085_SEC_INIT 25u
#define KIND085_PROFILE_START  26u
#define KIND085_PROFILE_RESUME 27u
#define KIND085_GET_ONE 28u
#define KIND085_BOOT_EARLY 29u
#define KIND085_BOOT_ASSOC 30u
#define KIND085_BOOT_IRQ   31u
#define KIND085_PF_FLUSH_CHECK 32u
#define KIND085_STATE_SAVE_CHECK 33u
#define KIND085_FRAME_PARSE 34u
#define KIND085_FRAME_APDU  35u
#define KIND085_FRAME_GLO   36u
#define SLOT085_FRAME 15u
#define FRAME085_DROP 0u
#define FRAME085_TX   1u
#define FRAME085_APDU 2u
#define MODE085_PROFILE_BLOCK 0u
#define MODE085_PROFILE_NEXT  1u
#define MODE085_PROFILE_TRUNC 2u
#define RET085_NEED_LIST 1001
#define RET085_BLK_REQ   2000
typedef struct {
    overlay_ctx_t o;
    uint8_t *stage;
    uint16_t stage_len;
    dlms_assoc_cfg_t *assoc_cfg;
    uint32_t *pf_flushed;
    uint32_t *ms_seq;
    uint8_t blk_mode, blk_stage, blk_req_op, blk_req_invoke;
    int32_t blk_result, blk_req_arg, blk_req_arg2;
    const uint8_t *blk_desc;
    uint16_t blk_desc_len;
    uint8_t *blk_resp_base, *blk_req_resp;
    uint16_t blk_cap, blk_k, blk_esize, blk_count;
    uint32_t blk_left, blk_sent, blk_n, blk_block_no;
    int32_t blk_first_total, blk_total, blk_got, blk_want;
    uint16_t blk_raw, blk_ahdr;
    uint8_t blk_invoke;
    uint8_t *tx;
    void (*clock_fn)(uint8_t out[12]);
    uint8_t frame_action, frame_client, frame_ctrl;
    uint16_t frame_apdu_off, frame_apdu_len, frame_len;
} ctx085_t;
#endif
