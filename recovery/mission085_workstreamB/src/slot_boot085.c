/* M085 BOOT leaf slot: early init + relay/IRQ enable.
 * Production main.c boot_init head verbatim semantics.
 * Resident fallback (metering-only, fail-closed assoc) runs
 * if this slot cannot load; see SUMMARY degradation note. */
#include "ctx085.h"
#include "meter_regs.h"
#include "rtc_regs.h"
#include "uart_regs.h"
#include "spi_regs.h"
#include "relay_regs.h"
#include "dlms_model.c"
#include "dlms_profile.c"
#include "lib.c"
static void assoc_clear(dlms_hdlc_t *h)
{
    volatile uint8_t *v;
    h->assoc_state = 0;
    h->blk_next_no = 0;            /* link/assoc reset ends long GET */
    h->assoc_ciphering = 0;
    h->assoc_mech = 0;
    h->ctos_len = 0;
    h->stoc_len = 0;
    v = h->ctos; for (int i = 0; i < 16; i++) v[i] = 0;
    v = h->stoc; for (int i = 0; i < 16; i++) v[i] = 0;
}
void dlms_hdlc_init(dlms_hdlc_t *h)
{
    h->len = 0;
    h->want = 0;
    h->in_frame = 0;
    h->server_addr = 0x03u;    /* logical device 1 */
    h->ns = 0;
    h->clock_fn = 0;
    h->profile = 0;
    h->profile_flash = 0;
    h->assoc = 0;
    h->set_hook = 0;
    h->set_hook_ctx = 0;
    h->aare_hook = 0;
    h->aare_hook_ctx = 0;
    h->blk_hook = 0;
    h->blk_hook_ctx = 0;
    h->ic_tx_i = 0;
    h->ic_rx_i = 0;
    h->ic_rx_valid = 0;
    h->blk_next_no = 0;
    h->blk_has_pending = 0;
    assoc_clear(h);
}

__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind == KIND085_BOOT_EARLY) {
        dlms_init(c->o.dlms);
        dlms_hdlc_init(c->o.hdlc);
        c->o.hdlc->clock_fn = c->clock_fn;
        c->o.hdlc->profile = c->o.profile;
        c->o.hdlc->profile_flash = c->o.pf;
        dlms_profile_init(c->o.profile,
                          DLMS_PROFILE_DEFAULT_PERIOD_S);
        REG32(M_GAIN_Q14) = 16384u;
        REG32(M_CREEP_TH_LO) = 0u;
        REG32(M_CREEP_TH_HI) = 0u;
        REG32(M_TAMPER_TH_LO) = 0u;
        REG32(M_TAMPER_TH_HI) = 0u;
        REG32(M_CTRL) = M_CTRL_ENABLE | M_CTRL_HPF_EN;
        rtc_init();
        uart_config(9600u, U_CTRL_PAR_NONE);
        spi_init();
        uint32_t id = spi_flash_jedec_id(0);
        uint32_t mfr = id >> 16, cap = id & 0xFFu;
        return (mfr != 0u && mfr != 0xFFu && cap >= 0x14u &&
                cap <= 0x20u) ? 1 : 0;
    }
    if (c->o.kind == KIND085_BOOT_IRQ) {
        relay_init();
        __asm__ volatile("csrs mie, %0" :: "r"((1u << 16) |
                         (1u << 18) | (1u << 20) | (1u << 23)));
        __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
        return 1;
    }
    return -1;
}
