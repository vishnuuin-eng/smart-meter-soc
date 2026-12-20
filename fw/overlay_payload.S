    .text
    .globl _start
_start:                      /* linked/run at 0x4C00 (dmem overlay) */
    addi a0, a0, 7
    lui  t0, 4               /* 0x4000 mailbox */
    sw   a0, 4(t0)           /* store from overlay code */
    lw   a1, 4(t0)           /* load from dmem while fetching overlay */
    addi a0, a1, 1
    ret
