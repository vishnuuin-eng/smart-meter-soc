/* Linker script for soc_full (milestone 5g): imem ROM 0x0000-0x0FFF,
 * dmem SRAM 0x1000-0x1FFF. Code/rodata in ROM; data/bss/stack in SRAM.
 * boot.S copies .data from its ROM load image and zeroes .bss. */
ENTRY(_start)

MEMORY
{
    rom (rx)  : ORIGIN = 0x00000000, LENGTH = 0x1000
    ram (rwx) : ORIGIN = 0x00001000, LENGTH = 0x1000
}

SECTIONS
{
    .text : {
        KEEP(*(.text.start))
        *(.text .text.*)
        *(.rodata .rodata.*)
    } > rom

    /* SRAM mailbox @0x1000 (fw/main.c): reserve 64 B so .data/.bss
     * (g_dlms) cannot collide with it. */
    .mailbox (NOLOAD) : {
        . = ALIGN(4);
        . += 64;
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

    __stack_top = ORIGIN(ram) + LENGTH(ram);

    ASSERT(SIZEOF(.text) + SIZEOF(.data) <= 0x1000, "firmware exceeds 4 KB imem ROM")
}
