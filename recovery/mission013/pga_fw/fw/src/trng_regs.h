/* TRNG registers (milestone 5al, rtl/trng.v + rtl/ro_entropy.v).
 * MMIO window 0x4000_0700. Ring-oscillator entropy source with
 * continuous health tests (repetition-count / adaptive-proportion
 * / transition-count) and von Neumann debiasing. Output words are
 * DRBG reseed material (sec_rng_reseed), not direct key material:
 * min-entropy per sample is a silicon characterisation item, and
 * mixing under the provisioned seed is safe at any entropy >= 0.
 * ROs run only while CTRL.enable is set; a 16 B collection takes
 * ~2.5 ms at 10 MHz (1024-sample startup test + ~512 samples). */
#ifndef TRNG_REGS_H
#define TRNG_REGS_H
#include <stdint.h>
#include <stdbool.h>

#define TRNG_BASE   0x40000700u
#define TRNG_CTRL   (*(volatile uint32_t *)(TRNG_BASE + 0x00))
#define TRNG_STATUS (*(volatile uint32_t *)(TRNG_BASE + 0x00))
#define TRNG_DATA   (*(volatile uint32_t *)(TRNG_BASE + 0x04))
#define TRNG_RAW_TOTAL (*(volatile uint32_t *)(TRNG_BASE + 0x08))
#define TRNG_HEALTH (*(volatile uint32_t *)(TRNG_BASE + 0x0C))

#define TRNG_CTRL_ENABLE     (1u << 0)
#define TRNG_CTRL_IRQ_EN     (1u << 1)
#define TRNG_CTRL_CLEAR_FAIL (1u << 2)  /* honoured only disabled */
#define TRNG_STATUS_ENABLED  (1u << 0)
#define TRNG_STATUS_STARTUP  (1u << 1)
#define TRNG_STATUS_READY    (1u << 2)  /* FIFO non-empty */
#define TRNG_STATUS_FAIL     (1u << 3)  /* sticky health failure */
#define TRNG_STATUS_OVERFLOW (1u << 4)
#define TRNG_MIP_BIT         25u  /* cpu mip[25] = irq_ext[9] */

/* Collect len bytes (multiple of 4) of debiased TRNG output.
 * Polled with a bounded spin: on health failure or timeout the
 * block is disabled + cleared and false is returned, so the caller
 * keeps running on whatever seed it already had (fail-operational;
 * never block metering on entropy). Timeout is in STATUS polls,
 * sized ~50x the expected collection time at 10 MHz. */
static inline bool trng_collect(uint8_t *out, uint8_t len)
{
    TRNG_CTRL = TRNG_CTRL_ENABLE;
    uint32_t spin = 2000000u;
    while (len) {
        uint32_t st = TRNG_STATUS;
        if (st & TRNG_STATUS_FAIL)
            break;
        if (st & TRNG_STATUS_READY) {
            uint32_t w = TRNG_DATA;
            out[0] = w; out[1] = w >> 8;
            out[2] = w >> 16; out[3] = w >> 24;
            out += 4; len = (uint8_t)(len - 4);
            spin = 2000000u;
        } else if (--spin == 0)
            break;
    }
    TRNG_CTRL = 0;                    /* ROs off, FIFO zeroized */
    if (len) {
        TRNG_CTRL = TRNG_CTRL_CLEAR_FAIL;
        return false;
    }
    return true;
}

#endif
