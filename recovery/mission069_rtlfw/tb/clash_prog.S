/* Mission073 clash test program: data reads from imem while the
 * TB forces assist writes to bank1 colliding with the read wait
 * cycle. Results to dmem mailbox 0x4000. */
    .section .text.start,"ax"
    .globl _start
_start:
    li   t2, 0x4000
    li   t0, 0x1200        /* bank1 resident const A */
    lw   t1, 0(t0)
    sw   t1, 0(t2)
    li   t0, 0x1204        /* bank1 resident const B */
    lw   t1, 0(t0)
    sw   t1, 4(t2)
    li   t0, 0x0800        /* bank0 const, assist writes bank1 */
    lw   t1, 0(t0)
    sw   t1, 8(t2)
    li   t0, 0x1208        /* bank1 const C, clash in wait cyc */
    lw   t1, 0(t0)
    sw   t1, 12(t2)
    li   t1, 0xD09E
    sw   t1, 16(t2)
1:  j    1b
