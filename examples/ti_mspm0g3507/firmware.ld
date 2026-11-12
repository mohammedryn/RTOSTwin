ENTRY(Reset_Handler)
MEMORY {
  FLASH (rx) : ORIGIN = 0x00000000, LENGTH = 128K
  RAM (rwx) : ORIGIN = 0x20200000, LENGTH = 32K
}
__StackTop = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS {
  .intvecs : { KEEP(*(.intvecs)) } > FLASH
  .note.gnu.build-id : { *(.note.gnu.build-id) } > FLASH
  .text : { *(.text*) *(.rodata*) KEEP(*(.init)) KEEP(*(.fini)) . = ALIGN(4); } > FLASH
  .ARM.extab : { *(.ARM.extab*) } > FLASH
  .ARM.exidx : { __exidx_start = .; *(.ARM.exidx*) __exidx_end = .; } > FLASH
  .preinit_array : { PROVIDE_HIDDEN(__preinit_array_start = .); KEEP(*(.preinit_array*)) PROVIDE_HIDDEN(__preinit_array_end = .); } > FLASH
  .init_array : { PROVIDE_HIDDEN(__init_array_start = .); KEEP(*(SORT(.init_array.*))) KEEP(*(.init_array)) PROVIDE_HIDDEN(__init_array_end = .); } > FLASH
  .fini_array : { PROVIDE_HIDDEN(__fini_array_start = .); KEEP(*(.fini_array*)) PROVIDE_HIDDEN(__fini_array_end = .); } > FLASH
  .data : { . = ALIGN(4); __data_start__ = .; *(.data*) . = ALIGN(4); __data_end__ = .; } > RAM AT> FLASH
  __data_load__ = LOADADDR(.data);
  .ramfunc : { . = ALIGN(4); __ramfunct_start__ = .; *(.ramfunc*) . = ALIGN(4); __ramfunct_end__ = .; } > RAM AT> FLASH
  __ramfunct_load__ = LOADADDR(.ramfunc);
  .bss (NOLOAD) : { . = ALIGN(4); __bss_start__ = .; *(.bss*) *(COMMON) . = ALIGN(4); __bss_end__ = .; } > RAM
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
  ASSERT(. <= __StackTop, "Static RAM and reserved main stack exceed SRAM")
  /DISCARD/ : { *(.note.GNU-stack) }
}
