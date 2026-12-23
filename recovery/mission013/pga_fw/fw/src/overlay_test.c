/* Host test for overlay loader (5bd): fake NOR flash, header/
 * CRC/length/entry validation. Build:
 * gcc -DOVERLAY_HOST_TEST -I fw fw/overlay_test.c fw/overlay.c \
 *     fw/dlms_profile.c -o /tmp/overlay_test && /tmp/overlay_test */
#include "overlay.h"
#include <stdio.h>
#include <string.h>
uint8_t overlay_host_buf[OVERLAY_MAX];
static uint8_t flash[0x0C5000];
static bool rd(void *ctx, uint32_t a, uint8_t *b, uint32_t n)
{ (void)ctx; memcpy(b, flash + a, n); return true; }
static bool rd_fail(void *ctx, uint32_t a, uint8_t *b, uint32_t n)
{ (void)ctx; (void)a; (void)b; (void)n; return false; }
static int fails;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL %s\n", m); fails++; } \
                         else printf("ok %s\n", m); } while (0)
static void put32(uint8_t *p, uint32_t v)
{ p[0]=v; p[1]=v>>8; p[2]=v>>16; p[3]=v>>24; }
static void image(const uint8_t *payload, uint32_t len, uint32_t entry)
{
    uint8_t *h = flash + OVERLAY_FLASH_ADDR;
    memcpy(h, "OVL1", 4); put32(h+4, len);
    put32(h+8, overlay_crc32(payload, len)); put32(h+12, entry);
    memcpy(h + OVERLAY_HDR, payload, len);
}
int main(void)
{
    pf_ops_t ops = { rd, NULL, NULL, NULL };
    const uint8_t payload[] = {0x82,0x80,0x13,0x00,0xAA,0xBB}; /* ret;nop;.. */
    CHECK(overlay_crc32((const uint8_t *)"123456789", 9) == 0xCBF43926u,
          "crc32 IEEE check value");
    image(payload, sizeof payload, 0);
    overlay_entry_t e = overlay_load(&ops, OVERLAY_SLOT_DLMS);
    CHECK(e == (overlay_entry_t)(uintptr_t)OVERLAY_BASE, "valid image loads");
    CHECK(memcmp(overlay_host_buf, payload, sizeof payload) == 0,
          "payload copied byte-exact");
    image(payload, sizeof payload, 2);
    CHECK(overlay_load(&ops, OVERLAY_SLOT_DLMS) ==
          (overlay_entry_t)(uintptr_t)(OVERLAY_BASE + 2), "entry offset");
    flash[OVERLAY_FLASH_ADDR + OVERLAY_HDR] ^= 0xFF;
    CHECK(overlay_load(&ops, OVERLAY_SLOT_DLMS) == NULL, "corrupt payload rejected (CRC)");
    image(payload, sizeof payload, 0);
    flash[OVERLAY_FLASH_ADDR] = 'X';
    CHECK(overlay_load(&ops, OVERLAY_SLOT_DLMS) == NULL, "bad magic rejected");
    image(payload, OVERLAY_MAX + 1, 0);
    CHECK(overlay_load(&ops, OVERLAY_SLOT_DLMS) == NULL, "oversize rejected");
    image(payload, sizeof payload, sizeof payload);
    CHECK(overlay_load(&ops, OVERLAY_SLOT_DLMS) == NULL, "entry==len rejected");
    image(payload, sizeof payload, 1);
    CHECK(overlay_load(&ops, OVERLAY_SLOT_DLMS) == NULL, "odd entry rejected");
    ops.read = rd_fail;
    image(payload, sizeof payload, 0);
    CHECK(overlay_load(&ops, OVERLAY_SLOT_DLMS) == NULL, "transport error rejected");
    printf(fails ? "overlay_test FAIL (%d)\n" : "overlay_test PASS\n", fails);
    return fails != 0;
}
