# Mission072 probe: trap_entry body runs off its end (no ret/jump)
# into the next symbol at 0x1000 (bank1). Guard must follow the
# fall-through and FAIL. Matters for hand-written boot.S labels.
    .section .text.probe,"ax"
    .globl overlay2_call
    .type overlay2_call,@function
overlay2_call:
    jr a5
    .size overlay2_call,.-overlay2_call
    .org 0xffe
    .globl trap_entry
    .type trap_entry,@function
trap_entry:
    nop
    .size trap_entry,.-trap_entry
    .org 0x1000
    .globl cold_fallthrough_target
    .type cold_fallthrough_target,@function
cold_fallthrough_target:
    ret
    .size cold_fallthrough_target,.-cold_fallthrough_target
