/* Minimal memset/memcpy for the freestanding rv32imc build (no newlib
 * in the VM toolchain path used here; these are the only libc symbols
 * the firmware references). Byte loops: fine at DLMS window rates. */
#include <stddef.h>

void *memset(void *dst, int v, size_t n)
{
    unsigned char *d = (unsigned char *)dst;
    while (n--) *d++ = (unsigned char)v;
    return dst;
}

void *memcpy(void *dst, const void *src, size_t n)
{
    unsigned char *d = (unsigned char *)dst;
    const unsigned char *s = (const unsigned char *)src;
    while (n--) *d++ = *s++;
    return dst;
}
