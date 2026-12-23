/* Metrology MMIO register map (metrology_v4 + meter_post_serial).
 * Base 0x40000000. 64-bit sums are LO/HI register pairs.
 * Q average MUST use Q_COUNT as denominator (v4 warm-up gating). */
#ifndef METER_REGS_H
#define METER_REGS_H
#include <stdint.h>

#define METER_BASE        0x40000000u
#define REG32(off)        (*(volatile uint32_t *)(uintptr_t)(METER_BASE + (off)))

#define M_CTRL            0x00u   /* bit0: enable, bit1: hpf_en */
#define M_STATUS          0x04u   /* bit0: window_done (irq), bit1: first_window */
#define M_P_SUM_LO        0x10u
#define M_P_SUM_HI        0x14u
#define M_Q_SUM_LO        0x18u
#define M_Q_SUM_HI        0x1Cu
#define M_V2_SUM_LO       0x20u
#define M_V2_SUM_HI       0x24u
#define M_I2_SUM_LO       0x28u
#define M_I2_SUM_HI       0x2Cu
#define M_IN2_SUM_LO      0x30u
#define M_IN2_SUM_HI      0x34u
#define M_PERIOD          0x40u   /* samples per mains cycle (128 @ 50 Hz) */
#define M_Q_COUNT         0x44u   /* Q terms accumulated this window */
#define M_GAIN_Q14        0x48u   /* calibration gain, 16384 = 1.0 */
#define M_CREEP_TH_LO     0x4Cu
#define M_CREEP_TH_HI     0x50u
#define M_TAMPER_TH_LO    0x54u
#define M_TAMPER_TH_HI    0x58u
#define M_P_CAL_LO        0x5Cu   /* gain-scaled, creep-zeroed (post_serial) */
#define M_P_CAL_HI        0x60u
#define M_FLAGS           0x64u   /* bit0 creep, bit1 tamper, bit2 result_valid */

#define M_CTRL_ENABLE     (1u << 0)
#define M_CTRL_HPF_EN     (1u << 1)
#define M_STATUS_DONE     (1u << 0)
#define M_STATUS_FIRST    (1u << 1)
#define M_FLAG_CREEP      (1u << 0)
#define M_FLAG_TAMPER     (1u << 1)
#define M_FLAG_VALID      (1u << 2)

static inline uint64_t meter_rd64(uint32_t lo_off)
{
    uint32_t lo = REG32(lo_off);
    uint32_t hi = REG32(lo_off + 4u);
    return ((uint64_t)hi << 32) | lo;
}

#endif /* METER_REGS_H */
