"""Config and options flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.migraine_diary.const import DOMAIN

from .conftest import setup_entry


async def test_user_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "  "}
    )
    assert result["errors"] == {"name": "name_required"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "Alex",
            "medications_10_days": ["Triptan A", " "],
            "medications_15_days": ["triptan a", "Painkiller B", "painkiller b"],
            "triggers": ["sleep"],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Alex"
    assert result["options"] == {
        "medications_10_days": ["Triptan A"],
        "medications_15_days": ["Painkiller B"],
        "triggers": ["sleep"],
    }
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "alex"}
    )
    assert result["type"] is FlowResultType.ABORT


async def test_options_flow(hass: HomeAssistant) -> None:
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "medications_10_days": ["Triptan C"],
            "medications_15_days": [],
            "triggers": [],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["medications_10_days"] == ["Triptan C"]
    assert entry.runtime_data.limit_for("triptan c") == 10
