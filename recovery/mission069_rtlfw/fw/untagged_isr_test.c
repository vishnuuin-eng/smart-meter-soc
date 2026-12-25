/* Mission071 NEGATIVE test: ISR callee deliberately NOT tagged HOT.
 * Linked with filler_cold.S so untagged_callee lands in bank1
 * (>=0x1000) while __hot_end stays low and resident.ld ASSERTs +
 * check_bank0.py still PASS -- exactly the owner gap2 hole.
 * check_callgraph_bank0.py MUST reject this ELF naming
 * untagged_callee. If it passes, the guard is broken. */
#include "overlay2.h"
#include <stdint.h>

#define MAILBOX ((volatile uint32_t *)0x4000u)

__attribute__((noinline, used))
void untagged_callee(void) { MAILBOX[3]++; }   /* no HOT tag: bug */

HOT void metrology_window_isr(void) { untagged_callee(); }

int main(void)
{
    MAILBOX[0] = 0xBAD1u;
    for (;;) { }
}
