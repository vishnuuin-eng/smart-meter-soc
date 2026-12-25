/* Mission069 example overlay payload (slot 1): proves entry
 * ABI, ctx state, rodata in window, long execution for IRQ
 * test. Real slots carry HDLC/GET/etc per overlay2.h plan. */
#include <stdint.h>
typedef struct { uint32_t in, out, loops; } ctx_t;
static const uint32_t k_table[4] = {0x11111111u, 0x22222222u,
                                    0x33333333u, 0x44444444u};
__attribute__((section(".text.entry")))
int overlay_entry(void *p)
{
    ctx_t *c = (ctx_t *)p;
    uint32_t acc = c->in;
    for (uint32_t i = 0; i < 30000u; i++) {
        acc += k_table[i & 3u] + i;
        c->loops = i;
    }
    c->out = acc;
    return 42;
}
