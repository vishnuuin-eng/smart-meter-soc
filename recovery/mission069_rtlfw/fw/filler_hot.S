/* Mission070 negative test: hot filler that alone exceeds
 * bank0. Linking this MUST fail the resident.ld ASSERT. */
    .section .text.hot.filler, "ax"
    .globl hot_filler
    .align 2
hot_filler:
    .rept 2100
    nop
    .endr
    ret
