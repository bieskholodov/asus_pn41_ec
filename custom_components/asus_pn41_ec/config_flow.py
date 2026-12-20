"""Config flow for ASUS PN41 EC & Thermal Monitor integration."""
from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback

from .const import (
    CONF_ENABLE_EC,
    CONF_SCAN_INTERVAL,
    DEFAULT_ENABLE_EC,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)


class AsusPn41ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for ASUS PN41."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(
                title="ASUS Mini PC PN41",
                data=user_input,
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
                    vol.Coerce(int), vol.Range(min=5, max=300)
                ),
                vol.Required(CONF_ENABLE_EC, default=DEFAULT_ENABLE_EC): bool,
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Get the options flow for this handler."""
        return AsusPn41OptionsFlow(config_entry)


class AsusPn41OptionsFlow(OptionsFlow):
    """Handle options flow for ASUS PN41."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL,
            self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
        current_ec = self.config_entry.options.get(
            CONF_ENABLE_EC,
            self.config_entry.data.get(CONF_ENABLE_EC, DEFAULT_ENABLE_EC),
        )

        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                    vol.Coerce(int), vol.Range(min=5, max=300)
                ),
                vol.Required(CONF_ENABLE_EC, default=current_ec): bool,
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
