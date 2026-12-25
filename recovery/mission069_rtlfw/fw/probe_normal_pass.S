# Mission072 probe (positive control): normal return in trap_entry
# plus the single allowlisted jr in overlay2_call must PASS.
    .section .text.probe,"ax"
    .globl trap_entry
    .type trap_entry,@function
trap_entry:
    ret
    .size trap_entry,.-trap_entry
    .globl overlay2_call
    .type overlay2_call,@function
overlay2_call:
    jr a5
    .size overlay2_call,.-overlay2_call
