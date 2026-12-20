    .text
    .globl _start
_start:                      /* imem 0: install overlay payload at 0x4C00 */
    lui  t1, 5
    addi t1, t1, -1024       /* 0x4C00 */
    li   t2, 0x6291051d      /* overlay_payload.S words (see gen script) */
    sw   t2, 0(t1)
    li   t2, 0x00a2a223
    sw   t2, 4(t1)
    li   t2, 0x0042a583
    sw   t2, 8(t1)
    li   t2, 0x00158513
    sw   t2, 12(t1)
    li   t2, 0x00018082      /* ret + nop pad */
    sw   t2, 16(t1)
    li   a0, 35
    jalr ra, 0(t1)           /* call into dmem overlay */
    lui  t0, 4               /* mailbox 0x4000 */
    sw   a0, 0(t0)           /* expect 43 */
    li   t2, 1
    sw   t2, 8(t0)           /* done marker */
1:  j    1b
