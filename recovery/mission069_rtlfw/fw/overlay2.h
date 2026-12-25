/* Mission069 overlay ABI v2 (candidate). Resident 5 KB
 * 0x0000-0x13FF, overlay window 3 KB 0x1400-0x1FFF in imem.
 * Loads are performed+MAC-verified by HW boot_verify assist
 * (MMIO 0x4000_0800); resident FW only triggers and dispatches.
 * Fail-closed: any error -> overlay_valid=0 in HW, fetch from
 * window is illegal-instruction; dispatch returns -1 and the
 * caller degrades (metering resident path unaffected).
 *
 * Slot plan (3 KB slots in flash, 4 KB stride; sizes from
 * Mission068/069 measured TU functions, [E] until partitioned):
 *   1 HDLC feed+assoc   dlms_hdlc_feed 2726 B
 *   2 DLMS GET          get_one+process_get ~2320 B
 *   3 DLMS SET/block    existing payloads (<=1152 B each)
 *   4 crypto+sec        dlms_crypto+sec_store ~2400 B
 *   5 boot/state/profile boot remainder, state, pf append
 * Cross-slot calls go through resident trampolines only:
 * overlay code must not call another slot directly (it may not
 * be loaded); it returns a request code / uses the resident
 * service table below. State shared via dmem context pointer,
 * as production overlays. No overlay .data/.bss (linker ASSERT).
 * ABI binding: header abi_ver must equal booted resident ABI
 * (HW-checked); bump RESIDENT_ABI on any service-table change. */
#ifndef OVERLAY2_H
#define OVERLAY2_H
#include <stdint.h>
#include <stdbool.h>

#define RESIDENT_ABI   1u
/* HOT: code that can execute during an overlay load (ISR and
 * every callee, overlay2_call poll loop, trap path). Hardware
 * faults fetch >=0x1000 while the assist owns bank1, so HOT
 * code + HOT_RODATA constants are pinned to bank0 by
 * resident.ld with a link-time ASSERT (__hot_end<=0x1000).
 * Production partition MUST tag: metrology_window_isr,
 * dlms_on_window, dlms_clock, dlms_profile_maybe_capture,
 * mailbox_sync, meter_rd64 and any helper they call.
 * Mission071: tagging is no longer the only guard --
 * check_callgraph_bank0.py walks the linked ELF from trap_entry
 * and overlay2_call and fails the build on any reachable
 * >=0x1000 target (tagged or not) and on any indirect site not
 * listed in bank0_indirect_allow.json. */
#define HOT __attribute__((section(".text.hot"), used))
#define HOT_RODATA __attribute__((section(".rodata.hot"), used))
#define OVERLAY_BASE2  0x1400u
#define OVERLAY_MAX2   3072u
#define RESIDENT_MAX   5120u

#define ASSIST_BASE 0x40000800u
#define ASSIST_CTRL   (*(volatile uint32_t *)(ASSIST_BASE + 0x00))
#define ASSIST_STATUS (*(volatile uint32_t *)(ASSIST_BASE + 0x00))
#define ASSIST_SLOT   (*(volatile uint32_t *)(ASSIST_BASE + 0x04))
#define ASSIST_ENTRY  (*(volatile uint32_t *)(ASSIST_BASE + 0x08))
#define ASSIST_BOOT   (*(volatile uint32_t *)(ASSIST_BASE + 0x0C))
#define ASSIST_ST_BUSY  (1u << 0)
#define ASSIST_ST_OK    (1u << 1)
#define ASSIST_ST_ERR   (1u << 2)
#define ASSIST_ST_VALID (1u << 3)

/* flash slot addresses (4 KB stride above production overlay
 * region; final map is a provisioning decision) */
#define OVL2_SLOT(n) (0x0D0000u + 0x1000u * (n))
#define OVL2_HDLC 1u
#define OVL2_GET  2u
#define OVL2_SET  3u
#define OVL2_CRYPTO 4u
#define OVL2_BOOT 5u

typedef int (*overlay2_entry_t)(void *ctx);

/* Resident services callable from overlay code. Fixed layout =
 * ABI; append-only within an ABI version. Pointers are filled
 * by resident boot; overlay receives &g_svc via ctx header. */
typedef struct {
    uint32_t abi;                 /* RESIDENT_ABI */
    int (*flash_read)(uint32_t addr, uint8_t *dst, uint32_t len);
    int (*flash_program)(uint32_t addr, const uint8_t *src, uint32_t len);
    int (*flash_erase)(uint32_t addr);
    uint32_t (*now_ms)(void);
    int (*overlay_call)(uint32_t slot_id, void *ctx); /* trampoline */
} resident_svc_t;

/* Load+verify slot via HW assist, then call its entry.
 * Returns entry result, or -1 fail-closed (missing/corrupt/
 * wrong-ABI/wrong-slot image; metering continues). Not callable
 * from ISR (blocks ~16 ms worst case; UART ring drains in ISR). */
int overlay2_call(uint32_t slot_id, void *ctx);

/* Currently loaded slot id, 0 = none/invalid. */
uint32_t overlay2_loaded(void);
#endif
