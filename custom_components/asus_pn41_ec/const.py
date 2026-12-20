"""Constants for the ASUS PN41 EC & Thermal Monitor integration."""

DOMAIN = "asus_pn41_ec"

CONF_SCAN_INTERVAL = "scan_interval"
CONF_ENABLE_EC = "enable_ec"

DEFAULT_SCAN_INTERVAL = 15
DEFAULT_ENABLE_EC = True

EC_CMD_PORT = 0x66
EC_DATA_PORT = 0x62
EC_READ_CMD = 0x80

EC_REG_TEMP = 0x30
EC_REG_FAN_HI = 0xB0
EC_REG_FAN_LO = 0xB1
