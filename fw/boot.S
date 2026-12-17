/* Smart meter SoC firmware entry (milestone 5g): gcc rv32imc boot.
 * _start runs at pc=0 (imem ROM base): sp = SRAM top, zero .bss,
 * copy .data from ROM, mtvec = trap_entry (direct mode), call main.
 * trap_entry saves caller-saved regs, dispatches machine interrupts
 * (mip[16] window-done) to metrology_window_isr(), mret. Synchronous
 * exceptions (ecall/illegal) spin in place so a fault is visible in
 * simulation (cpu pc stops) instead of silently looping. */
    .section .text.start, "ax"
    .globl _start
_start:
    la   sp, __stack_top
    la   t0, __data_load
    la   t1, __data_start
    la   t2, __data_end
1:  bgeu t1, t2, 2f
    lw   t3, 0(t0)
    sw   t3, 0(t1)
    addi t0, t0, 4
    addi t1, t1, 4
    j    1b
2:  la   t1, __bss_start
    la   t2, __bss_end
3:  bgeu t1, t2, 4f
    sw   zero, 0(t1)
    addi t1, t1, 4
    j    3b
4:  la   t0, trap_entry
    csrw mtvec, t0
    call main
5:  j    5b                      /* main never returns; park if it does */

    .section .text.trap, "ax"
    .globl trap_entry
    .align 2
trap_entry:
    addi sp, sp, -64
    sw   ra,  0(sp)
    sw   t0,  4(sp)
    sw   t1,  8(sp)
    sw   t2, 12(sp)
    sw   a0, 16(sp)
    sw   a1, 20(sp)
    sw   a2, 24(sp)
    sw   a3, 28(sp)
    sw   a4, 32(sp)
    sw   a5, 36(sp)
    sw   a6, 40(sp)
    sw   a7, 44(sp)
    sw   t3, 48(sp)
    sw   t4, 52(sp)
    sw   t5, 56(sp)
    sw   t6, 60(sp)
    csrr t0, mcause
    bltz t0, 1f                 /* interrupt bit set -> IRQ path */
    j    fault_spin             /* synchronous exception: park */
1:  call metrology_window_isr
    lw   ra,  0(sp)
    lw   t0,  4(sp)
    lw   t1,  8(sp)
    lw   t2, 12(sp)
    lw   a0, 16(sp)
    lw   a1, 20(sp)
    lw   a2, 24(sp)
    lw   a3, 28(sp)
    lw   a4, 32(sp)
    lw   a5, 36(sp)
    lw   a6, 40(sp)
    lw   a7, 44(sp)
    lw   t3, 48(sp)
    lw   t4, 52(sp)
    lw   t5, 56(sp)
    lw   t6, 60(sp)
    addi sp, sp, 64
    mret

fault_spin:
    j fault_spin
