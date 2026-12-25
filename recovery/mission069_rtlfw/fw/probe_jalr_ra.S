# Mission072 probe: jalr ra,0(ra) writes ra -- it is a CALL through
# ra, not a return (return is jalr zero,0(ra) / ret). Guard must
# FAIL this ELF as an unlisted indirect call on the ISR path.
    .section .text.probe,"ax"
    .globl trap_entry
    .type trap_entry,@function
trap_entry:
    jalr ra, 0(ra)
    ret
    .size trap_entry,.-trap_entry
    .globl overlay2_call
    .type overlay2_call,@function
overlay2_call:
    jr a5
    .size overlay2_call,.-overlay2_call
