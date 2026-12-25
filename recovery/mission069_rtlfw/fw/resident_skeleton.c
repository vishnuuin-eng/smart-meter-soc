/* Mission069 resident skeleton (candidate TB firmware, NOT the
 * partitioned production firmware). Exercises: boot_verify
 * resident boot, overlay2_call valid slot, corrupt slot
 * fail-closed, IRQ during overlay execution, fetch gate after
 * failed load. Results in mailbox words for tb_soc_full8. */
#include "overlay2.h"
#include <stdint.h>
#include <stddef.h>

#define MAILBOX ((volatile uint32_t *)0x4000u)
typedef struct { uint32_t in, out, loops; } ctx_t;
static ctx_t g_ctx;

HOT void metrology_window_isr(void) { MAILBOX[3]++; }

int main(void)
{
    /* enable machine IRQs (uart mip[20] used by TB force) */
    __asm__ volatile("csrs mie, %0" :: "r"(1u << 20));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
    MAILBOX[0] = 0xB007u;
    g_ctx.in = 0x1234u;
    int r = overlay2_call(OVL2_HDLC, &g_ctx);   /* valid slot 1 */
    MAILBOX[1] = (uint32_t)r;
    MAILBOX[2] = g_ctx.out;
    r = overlay2_call(OVL2_GET, &g_ctx);        /* corrupt slot 2 */
    MAILBOX[4] = (uint32_t)r;                   /* expect -1 */
    MAILBOX[5] = overlay2_loaded();             /* expect 0 */
    MAILBOX[6] = 0xD09Eu;
    /* fetch gate: jump into invalid overlay window -> illegal
     * instruction -> trap fault_spin (TB checks pc resident) */
    ((void (*)(void))(uintptr_t)OVERLAY_BASE2)();
    MAILBOX[7] = 0xBADu;                        /* must not reach */
    for (;;) { }
}
