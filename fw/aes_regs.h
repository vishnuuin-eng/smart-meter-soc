/* AES-128 accelerator registers (milestone 5ai, rtl/aes128.v).
 * MMIO window 0x4000_0600. KEY/DATA write-only, big-endian words
 * (KEY0[31:24] = key byte 0). 576 cycles encrypt / 776 decrypt at
 * sysclk; poll STATUS.done or take irq mip[24] (CTRL.irq_en).
 * Zeroize after key use: CTRL.zeroize clears key/data/state.
 * GHASH + suite-0 wrapper sequencing stay in fw/dlms_crypto.c;
 * this header is the AES primitive only. */
#ifndef AES_REGS_H
#define AES_REGS_H
#include <stdint.h>

#define AES_BASE 0x40000600u
#define AES_CTRL   (*(volatile uint32_t *)(AES_BASE + 0x00))
#define AES_STATUS (*(volatile uint32_t *)(AES_BASE + 0x00))
#define AES_KEY(n)  (*(volatile uint32_t *)(AES_BASE + 0x04 + 4 * (n)))
#define AES_DATA(n) (*(volatile uint32_t *)(AES_BASE + 0x14 + 4 * (n)))
#define AES_OUT(n)  (*(volatile uint32_t *)(AES_BASE + 0x24 + 4 * (n)))

#define AES_CTRL_START_ENC  (1u << 0)
#define AES_CTRL_START_DEC  (1u << 1)
#define AES_CTRL_IRQ_EN     (1u << 2)
#define AES_CTRL_ZEROIZE    (1u << 3)
#define AES_CTRL_CLEAR_DONE (1u << 4)
#define AES_STATUS_BUSY     (1u << 0)
#define AES_STATUS_DONE     (1u << 1)
#define AES_STATUS_IRQ_EN   (1u << 2)
#define AES_MIP_BIT         24u  /* cpu mip[24] = irq_ext[8] */

/* Single-block AES-128, polled. in/out may alias (input is latched
 * into the accelerator before OUT is read). Key is reloaded every
 * call -- 8 MMIO writes, negligible vs 576 cycles, and no key
 * residency between calls unless the caller skips zeroize. */
static inline void aes128_hw_block(const uint8_t key[16],
                                   const uint8_t in[16],
                                   uint8_t out[16], int decrypt)
{
    for (int w = 0; w < 4; w++) {
        AES_KEY(w) = ((uint32_t)key[4*w] << 24) |
                     ((uint32_t)key[4*w+1] << 16) |
                     ((uint32_t)key[4*w+2] << 8) | key[4*w+3];
        AES_DATA(w) = ((uint32_t)in[4*w] << 24) |
                      ((uint32_t)in[4*w+1] << 16) |
                      ((uint32_t)in[4*w+2] << 8) | in[4*w+3];
    }
    AES_CTRL = decrypt ? AES_CTRL_START_DEC : AES_CTRL_START_ENC;
    while (!(AES_STATUS & AES_STATUS_DONE))
        ;
    for (int w = 0; w < 4; w++) {
        uint32_t v = AES_OUT(w);
        out[4*w] = v >> 24; out[4*w+1] = v >> 16;
        out[4*w+2] = v >> 8; out[4*w+3] = v;
    }
}

static inline void aes128_hw_zeroize(void)
{
    AES_CTRL = AES_CTRL_ZEROIZE;
}

#endif
