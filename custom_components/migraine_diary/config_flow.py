"""Config flow: one diary per person, with their acute medication."""

from __future__ import annotations

from typing import Any

import probatio as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
)

from .const import (
    CONF_MEDS_10,
    CONF_MEDS_15,
    CONF_NAME,
    CONF_TRIGGERS,
    DEFAULT_TRIGGERS,
    DOMAIN,
)
from .manager import DiaryConfigEntry

LIST = TextSelector(TextSelectorConfig(multiple=True))


def _clean(values: list[str] | None) -> list[str]:
    """Trimmed, without empty lines or doubles (case-insensitive)."""
    seen: set[str] = set()
    out: list[str] = []
    for value in values or []:
        value = value.strip()
        if value and value.lower() not in seen:
            seen.add(value.lower())
            out.append(value)
    return out


def _options_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_MEDS_10, default=defaults.get(CONF_MEDS_10, [])): LIST,
            vol.Optional(CONF_MEDS_15, default=defaults.get(CONF_MEDS_15, [])): LIST,
            vol.Optional(
                CONF_TRIGGERS, default=defaults.get(CONF_TRIGGERS, DEFAULT_TRIGGERS)
            ): LIST,
        }
    )


def _options(user_input: dict[str, Any]) -> dict[str, Any]:
    meds_10 = _clean(user_input.get(CONF_MEDS_10))
    lower_10 = {m.lower() for m in meds_10}
    return {
        CONF_MEDS_10: meds_10,
        # A medication can only be in one class; the stricter one wins.
        CONF_MEDS_15: [
            m for m in _clean(user_input.get(CONF_MEDS_15)) if m.lower() not in lower_10
        ],
        CONF_TRIGGERS: _clean(user_input.get(CONF_TRIGGERS)),
    }


class MigraineDiaryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a diary."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if not name:
                errors[CONF_NAME] = "name_required"
            else:
                await self.async_set_unique_id(name.lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=name, data={CONF_NAME: name}, options=_options(user_input)
                )
        schema = vol.Schema({vol.Required(CONF_NAME): str}).extend(
            _options_schema({}).schema
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(entry: DiaryConfigEntry) -> DiaryOptionsFlow:
        return DiaryOptionsFlow()


class DiaryOptionsFlow(OptionsFlowWithReload):
    """Change the medication and trigger lists."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=_options(user_input))
        return self.async_show_form(
            step_id="init", data_schema=_options_schema(dict(self.config_entry.options))
        )
