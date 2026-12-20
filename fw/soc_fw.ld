/* Linker script for soc_full (5g; 5an memory map): imem ROM
 * 0x0000-0x3FFF (16 KB), dmem SRAM 0x4000-0x4FFF. Code/rodata in
 * ROM; data/bss/stack in SRAM.
 * boot.S copies .data from its ROM load image and zeroes .bss. */
ENTRY(_start)

MEMORY
{
    rom (rx)  : ORIGIN = 0x00000000, LENGTH = 0x4000
    ram (rwx) : ORIGIN = 0x00004000, LENGTH = 0x1000
}

SECTIONS
{
    .text : {
        KEEP(*(.text.start))
        *(.text .text.*)
        *(.rodata .rodata.*)
    } > rom

    /* SRAM mailbox @0x4000 (fw/main.c): reserve 128 B (32 words) so
     * .data/.bss cannot collide with it. Milestone 5y fix: the old
     * 64 B reservation was overrun by mailbox indices 16..20 (added
     * 5q-5u), which aliased g_dlms in .bss -- RTC/UART/relay mailbox
     * writes corrupted the DLMS energy registers. */
    .mailbox (NOLOAD) : {
        . = ALIGN(4);
        . += 132;  /* CP004 +MB_MS_STAT */
    } > ram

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

    /* 5bd: top 1 KB of dmem (0x4C00-0x4FFF) is the SPI-overlay
     * execution window (fw/overlay.h); stack grows down from
     * below it. bss ends ~0x4890, so ~880 B of stack remains --
     * ASSERT below keeps bss out of the overlay window. */
    __stack_top = ORIGIN(ram) + LENGTH(ram) - 0x480;  /* CP004 1152 B overlay */

    ASSERT(SIZEOF(.text) + SIZEOF(.data) <= 0x4000, "firmware exceeds 16 KB imem ROM")
    /* CP002-06: 10% imem reserve guard (image <= 14745 B,
     * reserve >= 1639 B) restored by block-transfer overlay
     * relocation; fail at link time if it regresses. */
    ASSERT(SIZEOF(.text) + SIZEOF(.data) <= 14745, "firmware breaks 10% imem reserve (CP002-06)")
    ASSERT(__bss_end <= __stack_top - 0x200, "bss leaves <512 B stack below overlay window")
}
