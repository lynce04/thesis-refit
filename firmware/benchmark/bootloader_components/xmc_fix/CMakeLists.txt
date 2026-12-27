# Bootloader fix for the flash chip of this board (RDID 0x207018, XMC).
# ESP-IDF v5.5.7 runs the XMC startup flow for this chip and then rejects it, because its ID is
# not in the list of known XMC chips (bootloader_flash.c, is_xmc_chip_strict) -> endless reboot.
# The linker option --wrap sends every call of bootloader_flash_xmc_startup() to our function
# __wrap_bootloader_flash_xmc_startup() (xmc_fix.c); all other chips still use the original.
idf_component_register(SRCS "xmc_fix.c"
                       REQUIRES bootloader_support log)
target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=bootloader_flash_xmc_startup")
target_link_libraries(${COMPONENT_LIB} INTERFACE "-u __wrap_bootloader_flash_xmc_startup")
