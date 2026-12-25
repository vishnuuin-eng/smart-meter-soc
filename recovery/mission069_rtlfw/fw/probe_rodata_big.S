/* Mission073 negative rodata probe, linked THROUGH resident.ld:
 * 3800 B of .rodata pushes __rodata_end past 0x1000; the link
 * must fail on ASSERT(__rodata_end <= 0x1000). Rooted via
 * -Wl,--undefined=probe_rodata_big_start so --gc-sections
 * cannot drop it. */
    .section .rodata.big,"a",@progbits
    .globl probe_rodata_big_start
probe_rodata_big_start:
    .fill 3800, 1, 0xA5
