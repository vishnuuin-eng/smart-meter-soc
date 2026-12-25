/* M085 STATE leaf slot: meter-state load/prepare/save +
 * save cadence check. Full meter_state.c, MS_MASK_IRQ.
 * SPI driver duplicated in-slot. */
#include "ctx085.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#define put32 pf_put32
#define get32 pf_get32
#define put16 pf_put16
#define get16 pf_get16
#define sector_addr pf_sector_addr
#include "profile_flash.c"
#undef put32
#undef get32
#undef put16
#undef get16
#undef sector_addr
#include "dlms_model.c"
#define MS_MASK_IRQ
#include "meter_state.c"
#include "spi_flash.c"
#include "lib.c"
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    spi_flash_ops_init((pf_ops_t *)c->o.ops);
    if (c->o.kind == OVERLAY_KIND_STATE_LOAD)
        return ms_load2(c->o.ops, c->o.dlms, c->o.creep_thresh);
    if (c->o.kind == OVERLAY_KIND_STATE_PREPARE) {
        uint32_t packed, seq;
        uint8_t st = ms_prepare_save(c->o.ops, c->o.dlms,
                                     *c->o.creep_thresh, false,
                                     &packed, &seq);
        c->o.blk_arg = (int32_t)packed;
        c->o.blk_arg2 = (int32_t)seq;
        c->o.dlms->ms_status = st;
        return st;
    }
    if (c->o.kind == OVERLAY_KIND_STATE_SAVE) {
        uint8_t st = ms_write_record(c->o.ops, c->o.dlms,
                                     *c->o.creep_thresh,
                                     (uint32_t)c->o.blk_arg,
                                     (uint32_t)c->o.blk_arg2,
                                     c->o.dlms->ms_status & ~7u);
        c->o.dlms->ms_status = st;
        return st;
    }
    if (c->o.kind == KIND085_STATE_SAVE_CHECK) {
        /* Production main-loop cadence + two-phase save. */
        uint32_t packed, seq;
        uint8_t st = ms_prepare_save(c->o.ops, c->o.dlms,
                                     *c->o.creep_thresh, false,
                                     &packed, &seq);
        c->o.dlms->ms_status = st;
        if ((st & 7u) == 0) {
            st = ms_write_record(c->o.ops, c->o.dlms,
                                 *c->o.creep_thresh, packed, seq,
                                 st & ~7u);
            c->o.dlms->ms_status = st;
        }
        if ((st & 7u) != 0)
            c->o.dlms->state_dirty = true;
        return st;
    }
    return -1;
}
