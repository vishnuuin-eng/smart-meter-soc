/* Mission071 NEGATIVE test 2: indirect call on the ISR path with
 * no allowlist entry. Static analysis cannot follow the pointer,
 * so check_callgraph_bank0.py MUST reject this ELF even though the
 * actual target happens to be in bank0. Listing the target set in
 * bank0_indirect_allow.json is the only way to permit such a site. */
#include "overlay2.h"
#include <stdint.h>

#define MAILBOX ((volatile uint32_t *)0x4000u)

HOT static void isr_helper(void) { MAILBOX[3]++; }
static void (*volatile g_isr_fn)(void) = isr_helper;

HOT void metrology_window_isr(void) { g_isr_fn(); }

int main(void)
{
    MAILBOX[0] = 0xBAD2u;
    for (;;) { }
}
