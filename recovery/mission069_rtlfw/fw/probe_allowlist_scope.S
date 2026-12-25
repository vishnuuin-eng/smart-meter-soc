# Mission072 probe: allowlist is per-function in JSON; a SECOND
# indirect site inside overlay2_call must NOT inherit the allowance
# for the single verified tail jump. Guard must FAIL this ELF.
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
    jr a4
    .size overlay2_call,.-overlay2_call
