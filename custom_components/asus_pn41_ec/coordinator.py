"""DataUpdateCoordinator for ASUS PN41 EC & Thermal Monitor."""
from __future__ import annotations

from datetime import timedelta
import glob
import logging
import os
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    DOMAIN,
    EC_CMD_PORT,
    EC_DATA_PORT,
    EC_READ_CMD,
    EC_REG_FAN_HI,
    EC_REG_FAN_LO,
    EC_REG_TEMP,
)

_LOGGER = logging.getLogger(__name__)


def _read_ec_registers() -> tuple[int | None, int | None]:
    """Read fan RPM (0xB0:0xB1) and EC temperature (0x30) from /dev/port."""
    fd = None
    try:
        fd = os.open("/dev/port", os.O_RDWR)

        def inb(addr: int) -> int:
            os.lseek(fd, addr, os.SEEK_SET)
            return os.read(fd, 1)[0]

        def outb(addr: int, val: int) -> None:
            os.lseek(fd, addr, os.SEEK_SET)
            os.write(fd, bytes([val]))

        def ec_read(reg: int) -> int:
            for _ in range(5000):
                if not (inb(EC_CMD_PORT) & 0x02):
                    break
            else:
                raise TimeoutError("EC IBF timeout before command")

            outb(EC_CMD_PORT, EC_READ_CMD)

            for _ in range(5000):
                if not (inb(EC_CMD_PORT) & 0x02):
                    break
            else:
                raise TimeoutError("EC IBF timeout before address")

            outb(EC_DATA_PORT, reg)

            for _ in range(5000):
                if inb(EC_CMD_PORT) & 0x01:
                    break
            else:
                raise TimeoutError("EC OBF timeout waiting for data")

            return inb(EC_DATA_PORT)

        fan_hi = ec_read(EC_REG_FAN_HI)
        fan_lo = ec_read(EC_REG_FAN_LO)
        ec_temp = ec_read(EC_REG_TEMP)

        fan_rpm = (fan_hi << 8) | fan_lo
        return fan_rpm, ec_temp
    except (OSError, TimeoutError) as err:
        _LOGGER.debug("Unable to read EC via /dev/port: %s", err)
        return None, None
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass


def _find_coretemp_dir() -> str | None:
    """Locate the hwmon directory corresponding to coretemp."""
    for name_path in sorted(glob.glob("/sys/class/hwmon/hwmon*/name")):
        try:
            with open(name_path, "r", encoding="utf-8") as f:
                if f.read().strip() == "coretemp":
                    return os.path.dirname(name_path)
        except OSError:
            continue
    return None


def _read_acpitz_temperature() -> float | None:
    """Read the ACPI thermal-zone temperature without assuming hwmon numbering."""
    for name_path in sorted(glob.glob("/sys/class/hwmon/hwmon*/name")):
        try:
            with open(name_path, "r", encoding="utf-8") as f:
                if f.read().strip() != "acpitz":
                    continue
            path = os.path.join(os.path.dirname(name_path), "temp1_input")
            with open(path, "r", encoding="utf-8") as f:
                raw = int(f.read().strip())
            return round(raw / 1000.0, 1)
        except (OSError, ValueError) as err:
            _LOGGER.debug("Unable to read ACPI thermal-zone temperature: %s", err)
            continue
    return None


def _read_coretemp(hwmon_dir: str | None) -> dict[str, float]:
    """Read package and per-core temperatures from coretemp."""
    temps: dict[str, float] = {}
    if not hwmon_dir:
        return temps

    mapping = {
        "cpu_pkg": "temp1_input",
        "core_0": "temp2_input",
        "core_1": "temp3_input",
        "core_2": "temp4_input",
        "core_3": "temp5_input",
    }

    for key, filename in mapping.items():
        path = os.path.join(hwmon_dir, filename)
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = int(f.read().strip())
                temps[key] = round(raw / 1000.0, 1)
        except (OSError, ValueError):
            continue

    return temps


class AsusPn41Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to poll ASUS PN41 hardware sensors."""

    def __init__(
        self,
        hass: HomeAssistant,
        scan_interval: int,
        enable_ec: bool,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.enable_ec = enable_ec
        self._hwmon_dir = _find_coretemp_dir()
        self._ec_warned = False

    def _poll_hardware(self) -> dict[str, Any]:
        """Synchronous hardware polling executed in executor."""
        data: dict[str, Any] = _read_coretemp(self._hwmon_dir)
        data["hwmon0_temp1"] = _read_acpitz_temperature()

        if self.enable_ec:
            fan_rpm, ec_temp = _read_ec_registers()
            if fan_rpm is None and not self._ec_warned:
                _LOGGER.warning(
                    "Direct access to /dev/port is restricted inside Home Assistant Core container; "
                    "EC fan RPM and EC temperature sensors will be unavailable"
                )
                self._ec_warned = True
            data["fan_rpm"] = fan_rpm
            data["ec_temp"] = ec_temp
        else:
            data["fan_rpm"] = None
            data["ec_temp"] = None

        return data

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from hardware."""
        return await self.hass.async_add_executor_job(self._poll_hardware)
