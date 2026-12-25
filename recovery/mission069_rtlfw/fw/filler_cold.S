/* Mission070 test filler: cold resident code that pushes the
 * resident past 4 KB (into bank1) while the hot set stays in
 * bank0. Never called; linked before resident_skeleton.c so
 * main() itself lands >=0x1000. Proves the 069 gap is fixed:
 * resident >4 KB + IRQ during overlay load must not fault. */
    .section .text.cold.filler, "ax"
    .globl cold_filler
    .align 2
cold_filler:
    .rept 2050
    nop
    .endr
    ret
