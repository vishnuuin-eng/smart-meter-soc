/* Mission073 positive rodata probe: a real .rodata constant in
 * the resident link must appear as a .rodata section + R symbol
 * below 0x1000 (pre-fix resident.ld merged .rodata into .text,
 * so the audit saw neither). */
#include <stdint.h>
__attribute__((used)) const uint32_t probe_const_table[4] = {
    0x11111111u, 0x22222222u, 0x33333333u, 0x44444444u
};
