/* Mission074 negative .srodata probe through resident.ld: 3800 B
 * .srodata.big must be captured by *(.srodata .srodata.* ...)
 * and fail ASSERT(__rodata_end <= 0x1000), not orphan-placed. */
    .section .srodata.big,"a",@progbits
    .globl probe_srodata_big_start
probe_srodata_big_start:
    .fill 3800, 1, 0x5A
