/* Load-disconnect relay MMIO register map (rtl/relay.v, milestone 5u).
 * Base 0x4000_0500, IRQ on cpu mip[23] (done/fault/reject pendings).
 * Latching relay: timed coil pulses, zero holding power. Switching is
 * synchronised to the voltage zero crossing (contact life); a command
 * is accepted only inside the arm window opened by the 0xA55A magic,
 * so a stray MMIO write cannot disconnect a consumer. Aux-contact
 * feedback mismatch after cooldown = welded/failed relay fault. */
#ifndef RELAY_REGS_H
#define RELAY_REGS_H
#include <stdint.h>

#define RELAY_BASE        0x40000500u
#define RELAY32(off)      (*(volatile uint32_t *)(uintptr_t)(RELAY_BASE + (off)))

#define Y_CTRL            0x00u
#define Y_CMD             0x04u  /* W [0]target 1=connect 0=disconnect */
#define Y_ARM             0x08u  /* W 0xA55A opens arm window */
#define Y_STATUS          0x0Cu  /* pendings W1C, see Y_STAT_* */
#define Y_PULSE_MS        0x10u  /* coil pulse width, ms (default 50) */
#define Y_TIMING          0x14u  /* [7:0]zc_timeout [15:8]cooldown
                                    [23:16]arm_window, all ms */
#define Y_OP_COUNT        0x18u  /* actuations since reset (RO) */

#define Y_CTRL_EN         (1u << 0)
#define Y_CTRL_IRQ        (1u << 1)
#define Y_CTRL_ZC         (1u << 2)  /* zero-cross synchronised */
#define Y_CTRL_FB         (1u << 3)  /* aux-contact fault check */

#define Y_ARM_MAGIC       0xA55Au
#define Y_CONNECT         1u
#define Y_DISCONNECT      0u

#define Y_STAT_STATE      (1u << 0)  /* 1 = connected (assumed) */
#define Y_STAT_BUSY       (1u << 1)
#define Y_STAT_ARMED      (1u << 2)
#define Y_STAT_DONE       (1u << 3)  /* W1C */
#define Y_STAT_FAULT      (1u << 4)  /* W1C: fb mismatch (welded) */
#define Y_STAT_REJECT     (1u << 5)  /* W1C: command not accepted */
#define Y_STAT_FB_IN      (1u << 6)
#define Y_STAT_ZC_WAIT    (1u << 7)
#define Y_STAT_ZC_MISSED  (1u << 8)  /* W1C: fired on zc timeout */
#define Y_STAT_PEND_MASK  (Y_STAT_DONE | Y_STAT_FAULT | Y_STAT_REJECT \
                           | Y_STAT_ZC_MISSED)

/* Defaults: 50 ms pulse, 25 ms zc timeout (> 50 Hz half-cycle),
 * 200 ms cooldown, 100 ms arm window; zero-cross + feedback on. */
static inline void relay_init(void)
{
    RELAY32(Y_PULSE_MS) = 50u;
    RELAY32(Y_TIMING) = (100u << 16) | (200u << 8) | 25u;
    RELAY32(Y_CTRL) = Y_CTRL_EN | Y_CTRL_IRQ | Y_CTRL_ZC | Y_CTRL_FB;
}

/* Arm + command as one call: the only sanctioned actuation path.
 * Completion/fault arrives on mip[23]; poll Y_STAT_BUSY if polled. */
static inline void relay_command(uint32_t target)
{
    RELAY32(Y_ARM) = Y_ARM_MAGIC;
    RELAY32(Y_CMD) = target;
}

static inline uint32_t relay_connected(void)
{
    return RELAY32(Y_STATUS) & Y_STAT_STATE;
}

#endif /* RELAY_REGS_H */
