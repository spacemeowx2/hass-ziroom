"""Entry for ziroom integration."""

from __future__ import annotations

import asyncio
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_RESTORED
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import ZiroomApi, auto_relogin_for
from .const import (
    CONF_AUTO_RELOGIN,
    CONF_HID,
    CONF_IDENTITY,
    CONF_IMEI,
    CONF_PASSWORD,
    CONF_PHONE,
    CONF_TOKEN,
    CONF_UID,
    DEFAULT_IDENTITY,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import ZiroomCoordinator

_LOGGER = logging.getLogger(__name__)

type ZiroomConfigEntry = ConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: ZiroomConfigEntry) -> bool:
    """Set up the Ziroom integration from a config entry."""
    session = async_create_clientsession(hass)
    identity = entry.data.get(CONF_IDENTITY, DEFAULT_IDENTITY)
    api = ZiroomApi(
        session,
        phone=entry.data.get(CONF_PHONE, ""),
        password=entry.data.get(CONF_PASSWORD, ""),
        imei=entry.data.get(CONF_IMEI),
        token=entry.data.get(CONF_TOKEN),
        uid=entry.data.get(CONF_UID),
        auto_relogin=entry.data.get(CONF_AUTO_RELOGIN, auto_relogin_for(identity)),
        identity=identity,
    )
    coordinator = ZiroomCoordinator(hass, api, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    _async_remove_stale_devices(hass, entry, coordinator.data.get("devices", []))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    entry.async_create_task(hass, _async_remove_stale_entities(hass, entry, coordinator))
    return True


def _async_remove_stale_devices(hass: HomeAssistant, entry: ConfigEntry, devices) -> None:
    registry = dr.async_get(hass)
    uid = entry.data.get(CONF_UID, "")
    valid = {f"{uid}_{device.dev_uuid}" for device in devices}
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if any(ident[0] == DOMAIN and ident[1] not in valid for ident in device.identifiers):
            registry.async_remove_device(device.id)


async def _async_remove_stale_entities(
    hass: HomeAssistant, entry: ConfigEntry, coordinator: ZiroomCoordinator
) -> None:
    await asyncio.sleep(1)
    if hass.data.get(DOMAIN, {}).get(entry.entry_id) is not coordinator:
        return
    registry = er.async_get(hass)
    removed: list[str] = []
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.disabled_by is not None:
            continue
        state = hass.states.get(reg_entry.entity_id)
        if state is None or state.attributes.get(ATTR_RESTORED):
            registry.async_remove(reg_entry.entity_id)
            removed.append(reg_entry.entity_id)
    if removed:
        _LOGGER.info("清理了 %d 个不再提供的实体：%s", len(removed), ", ".join(removed))


async def _async_update_listener(hass: HomeAssistant, entry: ZiroomConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ZiroomConfigEntry) -> bool:
    """Unload or reload a config entry."""
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if coordinator is not None:
        await coordinator.async_stop_mqtt()
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unloaded
