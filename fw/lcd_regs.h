/* Segment LCD MMIO register map (rtl/lcd.v, milestone 5t).
 * Base 0x4000_0400, frame IRQ on cpu mip[22].
 * 4 COM x 32 SEG = 128 segments, 1/4 duty, AC polarity flips each
 * half frame (zero net DC per segment). seg_out = pixel XOR polarity,
 * com_out one-hot; 1/3-bias levels are made in the pad ring.
 *
 * Glass map (firmware convention): digit d (0 = leftmost) occupies
 * SEG columns 2d (left) and 2d+1 (right):
 *   a=(COM0,left) b=(COM1,left) c=(COM2,left) d=(COM3,left)
 *   e=(COM3,right) f=(COM0,right) g=(COM1,right) dp=(COM2,right)
 * 16 digits max; a real meter uses 6-8 digits and the remaining
 * SEG columns for annunciators via lcd_set_segment() directly. */
#ifndef LCD_REGS_H
#define LCD_REGS_H
#include <stdint.h>

#define LCD_BASE          0x40000400u
#define LCD32(off)        (*(volatile uint32_t *)(uintptr_t)(LCD_BASE + (off)))

#define L_CTRL            0x00u
#define L_DIV             0x04u  /* frame = fclk / ((DIV+1) * 8) */
#define L_STATUS          0x08u  /* [0]frame_pend W1C, see L_STAT_* */
#define L_FB(com)         (0x10u + 4u * (uint32_t)(com))  /* COM0..3 */

#define L_CTRL_EN         (1u << 0)
#define L_CTRL_IRQ        (1u << 1)
#define L_CTRL_BLINK      (1u << 2)
#define L_CTRL_ALL_ON     (1u << 3)
#define L_CTRL_BLINK_SHIFT(n) (((uint32_t)(n) & 0xFu) << 4) /* 2^n frames */

#define L_STAT_FRAME_PEND (1u << 0)
#define L_STAT_COM(s)     (((s) >> 1) & 3u)
#define L_STAT_POL        (1u << 3)
#define L_STAT_BLINK      (1u << 4)
#define L_STAT_FRAMES(s)  (((s) >> 8) & 0xFFFFu)

#ifndef LCD_SYSCLK_HZ
#define LCD_SYSCLK_HZ 10000000u       /* simulation clock; board override */
#endif

/* DIV for a target frame rate (64 Hz default: above flicker fusion,
 * below the rate where LCD contrast falls off). */
static inline uint32_t lcd_div_for(uint32_t frame_hz)
{
    uint32_t d = LCD_SYSCLK_HZ / (8u * frame_hz);
    if (d == 0u) d = 1u;
    if (d > 65536u) d = 65536u;
    return d - 1u;
}

static inline void lcd_clear(void)
{
    LCD32(L_FB(0)) = 0; LCD32(L_FB(1)) = 0;
    LCD32(L_FB(2)) = 0; LCD32(L_FB(3)) = 0;
}

/* 64 Hz frame, blink period 2^5 frames (~0.5 s) when enabled.
 * Frame IRQ off by default: the display needs no CPU attention
 * between value updates (PPA); enable L_CTRL_IRQ + mie[22] to
 * update tear-free on frame boundaries. */
static inline void lcd_init(void)
{
    LCD32(L_CTRL) = 0;
    LCD32(L_DIV) = lcd_div_for(64u);
    lcd_clear();
    LCD32(L_STATUS) = L_STAT_FRAME_PEND;
    LCD32(L_CTRL) = L_CTRL_EN | L_CTRL_BLINK_SHIFT(5u);
}

static inline void lcd_set_segment(uint32_t com, uint32_t seg, int on)
{
    uint32_t v = LCD32(L_FB(com & 3u));
    if (on) v |= (1u << (seg & 31u));
    else    v &= ~(1u << (seg & 31u));
    LCD32(L_FB(com & 3u)) = v;
}

/* Seven-segment patterns, bits a..g in [6:0] (a = bit6).
 * NO const tables here: this is a Harvard SoC -- the instruction ROM
 * is not data-readable (loads below 0x1000 return 0xDEADBEEF), so a
 * .rodata table silently reads garbage. Measured in tb_soc_lcd
 * bring-up (display decoded 989010 instead of 123456). Patterns are
 * immediates / packed constants in code instead. */
static inline uint32_t lcd_digit_pat(uint32_t digit)
{
    /* b..g (6 bits) packed per digit: digits 0-4 in lo, 5-9 in hi;
     * segment a is on for every digit except 1 and 4. An if-chain
     * here was table-ised by gcc into .rodata -- measured, hence
     * packed immediates. */
    uint32_t packed, pat;
    if (digit > 9u) return 0u;
    packed = (digit < 5u) ? 0x33E6DC3Eu : 0x3BFF07DBu;
    pat = (packed >> (6u * (digit % 5u))) & 0x3Fu;
    if (digit != 1u && digit != 4u) pat |= 0x40u;
    return pat;
}

/* Draw one digit (0..9, >9 = blank) at position pos (0 = leftmost),
 * with optional decimal point. Read-modify-writes the 4 FB words.
 * Segment->COM packed 2 bits/segment (a..g: 0,1,2,3,3,0,1 = 0x13E4);
 * right-column flags packed 1 bit/segment (e,f,g = 0x70). */
static inline void lcd_put_digit(uint32_t pos, uint32_t digit, int dp)
{
    uint32_t pat = lcd_digit_pat(digit);
    uint32_t s;
    for (s = 0; s < 7u; s++) {
        int on = (pat >> (6u - s)) & 1u;
        uint32_t com = (0x13E4u >> (2u * s)) & 3u;
        uint32_t right = (0x70u >> s) & 1u;
        lcd_set_segment(com, 2u * pos + right, on);
    }
    lcd_set_segment(2u, 2u * pos + 1u, dp);   /* dp = COM2, right */
}

/* Right-aligned unsigned value in ndigits positions starting at
 * pos0, leading positions blanked (a lone 0 still shows). */
static inline void lcd_show_u32(uint32_t pos0, uint32_t value,
                                uint32_t ndigits)
{
    uint32_t i;
    for (i = 0; i < ndigits; i++) {
        uint32_t pos = pos0 + ndigits - 1u - i;
        if (value == 0u && i != 0u) lcd_put_digit(pos, 10u, 0);
        else                        lcd_put_digit(pos, value % 10u, 0);
        value /= 10u;
    }
}

#endif /* LCD_REGS_H */
