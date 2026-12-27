// Bootloader fix for the XMC flash chip of this ESP32-S3-DevKitC-1 (see CMakeLists.txt).
#include <stdint.h>
#include "esp_err.h"
#include "esp_log.h"

#define THIS_BOARD_FLASH_ID 0x207018u     // RDID printed by the bootloader: XMC, 16 MB

uint32_t bootloader_read_flash_id(void);               // from ESP-IDF bootloader_support (RDID command 0x9F)
esp_err_t __real_bootloader_flash_xmc_startup(void);   // the original ESP-IDF function
esp_err_t __wrap_bootloader_flash_xmc_startup(void);

esp_err_t __wrap_bootloader_flash_xmc_startup(void)
{
    uint32_t id = bootloader_read_flash_id();
    if (id == THIS_BOARD_FLASH_ID) {
        // same as ESP-IDF does for XMC chips it knows: skip the startup flow
        ESP_EARLY_LOGI("xmc_fix", "flash %06X: known chip of this board, XMC startup flow skipped", (unsigned)id);
        return ESP_OK;
    }
    return __real_bootloader_flash_xmc_startup();
}
