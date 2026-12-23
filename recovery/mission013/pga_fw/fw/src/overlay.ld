/* Overlay payload link (5be): image runs from dmem top 1 KB.
 * Entry symbol first (header entry_off = 0). .rodata is included
 * in the image: dmem is data-readable, unlike imem ROM. No
 * .data/.bss: payload shares state via the context pointer
 * (fw/overlay_dlms.h); ASSERT enforces it. */
ENTRY(overlay_dlms_entry)
SECTIONS
{
    .text 0x4B80 : {
        KEEP(*(.text.entry))
        *(.text .text.*)
        *(.rodata .rodata.*)
    }
    .bss : { *(.bss .bss.* COMMON) }
    ASSERT(SIZEOF(.text) <= 1152, "overlay payload exceeds 1 KB window")
    ASSERT(SIZEOF(.bss) == 0, "overlay payload must not have .bss")
}
