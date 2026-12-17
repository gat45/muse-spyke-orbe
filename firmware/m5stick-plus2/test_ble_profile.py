"""Verify the resolved SDK configuration and unchanged-size OTA slot. No device I/O."""
from pathlib import Path
import sys

REQUIRED = (
    "BT_NIMBLE_ENABLED", "BTDM_CTRL_MODE_BLE_ONLY",
    "MUSE_GADGET_BLE_AUDIO", "MUSE_GADGET_BLE_STANDALONE",
    "MUSE_GADGET_BLE_SESSION", "MUSE_GADGET_BLE_LIVE_CALL",
    "MUSE_GADGET_BLE_LC3", "ESP_INT_WDT", "ESP_TASK_WDT_EN",
    "ESP_TASK_WDT_INIT", "ESP_TASK_WDT_PANIC",
    "ESP_INT_WDT_CHECK_CPU1", "ESP_TASK_WDT_CHECK_IDLE_TASK_CPU0",
    "ESP_TASK_WDT_CHECK_IDLE_TASK_CPU1", "MUSE_BOOTGUARD",
)
FORBIDDEN = (
    "BT_BLUEDROID_ENABLED", "BTDM_CTRL_MODE_BTDM", "BTDM_CTRL_MODE_BR_EDR_ONLY",
    "MUSE_REALTIME_VOICE", "MUSE_GADGET_BLE_QUEUE", "MUSE_GADGET_BLE_VIDEO",
    "HOMEHUB_OTA_ENABLED",
)

def verify(text, size):
    cfg = dict(line.split("=", 1) for line in text.splitlines()
               if line.startswith("CONFIG_") and "=" in line)
    for name in REQUIRED:
        if cfg.get("CONFIG_" + name) != "y":
            raise ValueError(f"{name} must be enabled")
    for name in FORBIDDEN:
        if cfg.get("CONFIG_" + name) == "y":
            raise ValueError(f"{name} must be disabled")
    if cfg.get("CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU") != "247":
        raise ValueError("unexpected MTU")
    if cfg.get("CONFIG_PARTITION_TABLE_CUSTOM_FILENAME") != '"partitions_muse_8mb.csv"':
        raise ValueError("unexpected partition table")
    if not 0 < size <= 0x3E0000:
        raise ValueError("image does not fit Plus2 OTA slot")

def selftest():
    fixture = "\n".join("CONFIG_" + n + "=y" for n in REQUIRED)
    fixture += '\nCONFIG_BT_NIMBLE_ATT_PREFERRED_MTU=247\nCONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions_muse_8mb.csv"'
    verify(fixture, 0x3E0000)
    for bad, size in [(fixture.replace("CONFIG_MUSE_GADGET_BLE_AUDIO=y", ""), 1),
                      (fixture + "\nCONFIG_MUSE_REALTIME_VOICE=y", 1),
                      (fixture.replace("MTU=247", "MTU=23"), 1),
                      (fixture, 0x3E0001)]:
        try:
            verify(bad, size)
        except ValueError:
            continue
        raise AssertionError("invalid profile accepted")
    print("BLE profile validator: 5/5 cases pass")

if __name__ == "__main__":
    if len(sys.argv) == 1:
        selftest()
    else:
        verify(Path(sys.argv[1]).read_text(), Path(sys.argv[2]).stat().st_size)
        print("Resolved BLE profile and OTA slot validated")
