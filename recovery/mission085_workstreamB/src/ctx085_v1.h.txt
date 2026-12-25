/* M085 candidate partition ABI. Resident 5 KB + 3 KB window.
 * Leaf-slot rule: a slot never calls another slot and never
 * returns into overwritten code. Multi-slot sequences are
 * orchestrated by resident code with APDU staging in dmem
 * (stage[] below), e.g. glo-GET = ASSOC decipher -> GET ->
 * ASSOC cipher. State lives in resident .bss structs reached
 * through this ctx; slots have no .data/.bss (linker ASSERT).
 * Slot ids are overlay2_call ids (flash OVL2_SLOT(n)). */
#ifndef CTX085_H
#define CTX085_H
#include "overlay_dlms.h"   /* overlay_ctx_t + production kinds */
#define SLOT085_GET   1u
#define SLOT085_ASSOC 2u
#define SLOT085_SET   3u
#define SLOT085_SEC   4u
#define SLOT085_PF    5u
#define SLOT085_STATE 6u
#define SLOT085_CRYPTO 7u
#define KIND085_GET     20u
#define KIND085_AARQ    21u
#define KIND085_ACTION  22u
#define KIND085_GLO_DEC 23u
#define KIND085_GLO_ENC 24u
#define KIND085_SEC_INIT 25u
typedef struct {
    overlay_ctx_t o;        /* apdu/resp/cap/alen/hdlc/dlms/sec/
                               ops/pf/entry/profile/clock_set/
                               creep_thresh/blk_arg/blk_arg2 */
    uint8_t *stage;         /* 176 B dmem APDU staging */
    uint16_t stage_len;
} ctx085_t;
#endif
