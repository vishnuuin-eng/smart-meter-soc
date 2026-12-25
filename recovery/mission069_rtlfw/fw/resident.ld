/* Mission069 resident link: 5 KB imem 0x0000-0x13FF, dmem
 * 0x4000-0x4FFF pure data (stack top 0x5000, +1152 B vs
 * production overlay-in-dmem). 10% reserve ASSERT retained:
 * resident <= 4608 B. */
ENTRY(_start)
MEMORY {
    rom (rx)  : ORIGIN = 0x00000000, LENGTH = 0x1400
    ram (rwx) : ORIGIN = 0x00004000, LENGTH = 0x1000
}
SECTIONS {
    .text : {
        KEEP(*(.text.start))
        *(.text.hot)  /* bank0: ISR+poll during overlay load */
        *(.text .text.*)
        *(.rodata .rodata.*)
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
    ASSERT(SIZEOF(.text) + SIZEOF(.data) <= 0x1400,
           "resident exceeds 5 KB")
    ASSERT(SIZEOF(.text) + SIZEOF(.data) <= 4608,
           "resident breaks 10% reserve")
    ASSERT(__bss_end <= __stack_top - 0x200,
           "bss leaves <512 B stack")
}
