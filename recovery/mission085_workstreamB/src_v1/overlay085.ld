/* M085 overlay leaf slot: 3 KB window 0x1400-0x1FFF.
 * Derived from mission069 overlay3k.ld; added .srodata
 * placement (Mission074 lesson) and .data==0 ASSERT.
 * Entry first (entry_off=0). No .data/.bss: state via ctx. */
ENTRY(overlay_entry)
SECTIONS {
    .text 0x1400 : {
        KEEP(*(.text.entry))
        *(.text .text.*)
        *(.srodata .srodata.* .rodata .rodata.*)
    }
    .data : { *(.data .data.* .sdata .sdata.*) }
    .bss : { *(.bss .bss.* .sbss .sbss.* COMMON) }
    /DISCARD/ : { *(.comment) *(.riscv.attributes) }
    ASSERT(SIZEOF(.text) <= 3072, "overlay payload exceeds 3 KB window")
    ASSERT(SIZEOF(.data) == 0, "overlay payload must not have .data")
    ASSERT(SIZEOF(.bss) == 0, "overlay payload must not have .bss")
}
