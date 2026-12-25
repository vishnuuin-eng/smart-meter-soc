/* Mission075 owner reserve-padding probe.
 * Section-size sum stays <=4608, but .data load-address
 * alignment padding pushes __data_load+SIZEOF(.data) >4608.
 * Old SIZEOF-sum reserve ASSERT passes this; the end-address
 * ASSERT must reject it. Never called. */
    .section .text.cold.filler, "ax"
    .globl cold_filler
    .align 2
cold_filler:
    .rept 1800
    nop
    .endr
    ret
    .section .data.padalign, "aw", @progbits
    .balign 512
    .globl probe_pad_data
probe_pad_data:
    .word 0x07507507
