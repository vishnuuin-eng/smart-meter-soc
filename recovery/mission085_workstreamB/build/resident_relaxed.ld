/* M085 resident link, derived from mission069 resident.ld
 * (Mission070-075 bank0/rodata/reserve ASSERTs retained).
 * Added: explicit HOT placement for ISR callees in other TUs
 * (dlms_model/dlms_profile) and outlined helpers, so tagging
 * is not the only mechanism; callgraph guard verifies. */
/* Mission069 resident link, Mission070 bank0 fix.
 * Resident 5 KB imem 0x0000-0x13FF, overlay 0x1400-0x1FFF.
 * HARDWARE RULE (soc_full8): during an overlay load the assist
 * owns bank1 (0x1000-0x1FFF) macro ports; instruction fetch
 * >=0x1000 faults fail-closed. Therefore EVERYTHING that can
 * execute during a load must live in bank0 (<0x1000):
 *   _start, trap_entry/fault_spin, overlay2_call poll loop,
 *   metrology_window_isr AND all its callees, memcpy/memset and
 *   compiler runtime helpers reachable from the ISR.
 * Tag such code HOT (.text.hot, see overlay2.h) / .rodata.hot
 * for constants it reads. ALL other .rodata/.srodata is pinned in its
 * own section below 0x1000 too (Mission073: merging .rodata
 * into .text hid bank1 constants from check_rodata_bank0.py --
 * no .rodata section, no R symbols in the linked ELF). Cold
 * resident code may fill the rest
 * of bank0 and continue into 0x1000-0x13FF; it must not run
 * (directly, via ISR, or via function pointer) during a load.
 * The ASSERTs below make a bank0 overflow a link error, not a
 * field halt. If the hot set cannot fit 4 KB, the 5+3 split
 * must be revisited -- do not weaken these ASSERTs. */
ENTRY(_start)
MEMORY {
    rom (rx)  : ORIGIN = 0x00000000, LENGTH = 0x4000
    ram (rwx) : ORIGIN = 0x00004000, LENGTH = 0x1000
}
SECTIONS {
    .text.hot : {
        __hot_start = .;
        KEEP(*(.text.start))
        KEEP(*(.text.trap))
        *(.text.hot)
        KEEP(*(.text.hot.filler)) /* Mission070 negative test only */
        *(.text.hot.*)
        *(.text.memcpy)
        *(.text.memset)
        *(.text.__muldi3)
        *(.text.__divdi3)
        *(.text.__udivdi3)
        *(.text.__moddi3)
        *(.text.__umoddi3)
        *(.text.__ashldi3)
        *(.text.__ashrdi3)
        *(.text.__lshrdi3)
        *(.text.dlms_on_window)
        *(.text.dlms_profile_maybe_capture)
        *(.text.energy_add)
        *(.text.div64_32)
        *(.text.isqrt64)
        *(.text.clamp_sum)
        *(.text.phase_correct)
        *(.text.OUTLINED_FUNCTION_*)
        *(.rodata.hot)
        *(.rodata.hot.*)
        *(.srodata.hot)
        *(.srodata.hot.*)
        __hot_end = .;
    } > rom
    .rodata : {
        __rodata_start = .;
        *(.srodata .srodata.* .rodata .rodata.*)
        __rodata_end = .;
    } > rom
    .text : {
        KEEP(*(.text.cold.filler)) /* Mission070 test filler only */
        *(.text .text.*)
    } > rom
    .mailbox (NOLOAD) : { . = ALIGN(4); . += 132; } > ram
    .data : {
        __data_start = .;
        *(.data .data.* .sdata .sdata.*)
        __data_end = .;
    } > ram AT > rom
    __data_load = LOADADDR(.data);
    .bss : {
        __bss_start = .;
        *(.bss .bss.* .sbss .sbss.* COMMON)
        __bss_end = .;
    } > ram
    __stack_top = ORIGIN(ram) + LENGTH(ram);
    ASSERT(__hot_start == 0, "hot section must start at 0")
    ASSERT(__hot_end <= 0x1000,
           "HOT SET EXCEEDS BANK0: code that runs during overlay load must fit below 0x1000; tag ISR callees HOT or revisit 5+3 split")
    ASSERT(trap_entry < 0x1000, "trap_entry must be in bank0")
    ASSERT(overlay2_call < 0x1000, "overlay2_call poll loop must be in bank0")
    ASSERT(metrology_window_isr < 0x1000,
           "metrology_window_isr must be in bank0 (tag HOT)")
    ASSERT(__rodata_end <= 0x1000,
           "rodata in bank1: constants must stay below 0x1000 (assist owns bank1 during overlay load); shrink/tag .rodata.hot or revisit 5+3 split")
    ASSERT(SIZEOF(.text.hot) + SIZEOF(.rodata) + SIZEOF(.text) + SIZEOF(.data) <= 0x4000,
           "resident exceeds 5 KB")
    ASSERT(SIZEOF(.text.hot) + SIZEOF(.rodata) + SIZEOF(.text) + SIZEOF(.data) <= 0x4000,
           "resident breaks 10% reserve")
    /* Mission075 owner gap: SIZEOF sums miss alignment padding
     * between sections (e.g. .data load-address alignment).
     * The end address is the real resident footprint. */
    ASSERT(__data_load + SIZEOF(.data) <= 0x4000,
           "resident breaks 10% reserve")
    ASSERT(__bss_end <= __stack_top - 0x200,
           "bss leaves <512 B stack")
}
