ENTRY(Reset_Handler)
MEMORY {
  FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 512K
  RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 96K
}
_estack = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS {
  .isr_vector : { KEEP(*(.isr_vector)) } > FLASH
  .note.gnu.build-id : { *(.note.gnu.build-id) } > FLASH
  .text : { *(.text*) *(.rodata*) KEEP(*(.init)) KEEP(*(.fini)) . = ALIGN(4); } > FLASH
  .ARM.extab : { *(.ARM.extab*) } > FLASH
  .ARM.exidx : { __exidx_start = .; *(.ARM.exidx*) __exidx_end = .; } > FLASH
  .preinit_array : { PROVIDE_HIDDEN(__preinit_array_start = .); KEEP(*(.preinit_array*)) PROVIDE_HIDDEN(__preinit_array_end = .); } > FLASH
  .init_array : { PROVIDE_HIDDEN(__init_array_start = .); KEEP(*(SORT(.init_array.*))) KEEP(*(.init_array)) PROVIDE_HIDDEN(__init_array_end = .); } > FLASH
  .fini_array : { PROVIDE_HIDDEN(__fini_array_start = .); KEEP(*(.fini_array*)) PROVIDE_HIDDEN(__fini_array_end = .); } > FLASH
  .data : { . = ALIGN(4); _sdata = .; *(.data*) . = ALIGN(4); _edata = .; } > RAM AT> FLASH
  _sidata = LOADADDR(.data);
  .bss (NOLOAD) : { . = ALIGN(4); _sbss = .; *(.bss*) *(COMMON) . = ALIGN(4); _ebss = .; } > RAM
  .rtostwin_panic (NOLOAD) : {
    . = ALIGN(4); __rtostwin_panic_start = .;
    KEEP(*(.noinit.rtostwin_panic))
    __rtostwin_panic_end = .;
  } > RAM
  ASSERT(SIZEOF(.rtostwin_panic) == 0 || SIZEOF(.rtostwin_panic) == 256,
         "panic retention requires exactly one 256-byte slot")
  .rtostwin_history (NOLOAD) : {
    . = ALIGN(4); __rtostwin_history_start = .;
    KEEP(*(.noinit.rtostwin_history))
    __rtostwin_history_end = .;
  } > RAM
  ASSERT(SIZEOF(.rtostwin_history) == 0 || (SIZEOF(.rtostwin_history) >= 84 && ((SIZEOF(.rtostwin_history) - 44) % 40) == 0),
         "retained history requires one bounded history store")
  .noinit (NOLOAD) : { . = ALIGN(8); *(.noinit*) . = ALIGN(8); } > RAM
  .main_stack (NOLOAD) : { . = ALIGN(8); . += 2048; } > RAM
  ASSERT(. <= _estack, "Static RAM and reserved main stack exceed SRAM")
  /DISCARD/ : { *(.note.GNU-stack) }
}
