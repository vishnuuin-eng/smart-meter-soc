/* Relay SoC test firmware (milestone 5u, tb/tb_soc_relay.v).
 * Fast timing for sim (1 ms = 10000 clk in soc_full): 2 ms pulse,
 * 3 ms zc timeout, 2 ms cooldown, 50 ms arm window. TB toggles
 * relay_zc (zero crossings) and models the aux contact on relay_fb.
 * 1. Un-armed disconnect -> reject IRQ (mip[23]), still connected.
 * 2. relay_command(DISCONNECT) -> WFI until done IRQ, state = 0.
 * 3. relay_command(CONNECT)    -> WFI until done IRQ, state = 1.
 * mailbox[0]=magic [1]=irq count [2]=pendings OR-accumulated
 * [3]=state after disconnect [4]=final state [5]=op_count. */
#include <stdint.h>
#include "relay_regs.h"

#define MAILBOX      ((volatile uint32_t *)0x1000u)
#define MB_MAGIC     0u
#define MB_IRQ_COUNT 1u
#define MB_PEND_OR   2u
#define MB_STATE_DISC 3u
#define MB_STATE_FIN 4u
#define MB_OPS       5u
#define MB_MAGIC_VAL 0xC0FFEE06u

static uint32_t g_irq_count;
static uint32_t g_pend_or;

void metrology_window_isr(void)
{
    uint32_t mip;
    __asm__ volatile("csrr %0, mip" : "=r"(mip));
    if (mip & (1u << 23)) {
        uint32_t st = RELAY32(Y_STATUS);
        g_pend_or |= st & Y_STAT_PEND_MASK;
        RELAY32(Y_STATUS) = st & Y_STAT_PEND_MASK;   /* W1C */
        g_irq_count++;
        MAILBOX[MB_IRQ_COUNT] = g_irq_count;
        MAILBOX[MB_PEND_OR] = g_pend_or;
    }
}

static void wait_irqs(uint32_t n)
{
    while (g_irq_count < n) {
        __asm__ volatile("wfi");
    }
}

int main(void)
{
    relay_init();
    RELAY32(Y_PULSE_MS) = 2u;                        /* fast for sim */
    RELAY32(Y_TIMING) = (50u << 16) | (2u << 8) | 3u;
    __asm__ volatile("csrs mie, %0" :: "r"(1u << 23));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));

    RELAY32(Y_CMD) = Y_DISCONNECT;                   /* un-armed: reject */
    wait_irqs(1u);

    relay_command(Y_DISCONNECT);
    wait_irqs(2u);                                   /* done IRQ */
    MAILBOX[MB_STATE_DISC] = relay_connected();
    while (RELAY32(Y_STATUS) & Y_STAT_BUSY) { }  /* cooldown + fb check */

    relay_command(Y_CONNECT);
    wait_irqs(3u);
    MAILBOX[MB_STATE_FIN] = relay_connected();
    MAILBOX[MB_OPS] = RELAY32(Y_OP_COUNT);
    MAILBOX[MB_MAGIC] = MB_MAGIC_VAL;

    for (;;) {
        __asm__ volatile("wfi");
    }
}
