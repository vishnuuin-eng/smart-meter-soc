/* Mission069 overlay payload link: 3 KB window 0x1400-0x1FFF.
 * Entry first (entry_off=0). No .data/.bss: state via ctx. */
ENTRY(overlay_entry)
SECTIONS {
    .text 0x1400 : {
        KEEP(*(.text.entry))
        *(.text .text.*)
        *(.rodata .rodata.*)
    }
    .bss : { *(.bss .bss.* COMMON) }
    ASSERT(SIZEOF(.text) <= 3072, "overlay payload exceeds 3 KB window")
    ASSERT(SIZEOF(.bss) == 0, "overlay payload must not have .bss")
}
