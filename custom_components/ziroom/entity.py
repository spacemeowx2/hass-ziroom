"""Base entity and shared platform setup for ziroom integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import ZiroomDevice
from .capabilities import Element
from .const import CONF_UID, DOMAIN
from .coordinator import ZiroomCoordinator

EntityFactory = Callable[[ZiroomCoordinator, ConfigEntry, ZiroomDevice], list["ZiroomEntity"]]


class ZiroomEntity(CoordinatorEntity[ZiroomCoordinator]):
    """Base class for all Ziroom entities."""

    _attr_has_entity_name = False
    _requires_online = True

    def __init__(
        self,
        coordinator: ZiroomCoordinator,
        entry: ConfigEntry,
        dev_uuid: str,
        *,
        name: str,
        suffix: str | None = None,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._dev_uuid = dev_uuid
        uid = entry.data.get(CONF_UID, "")
        self._attr_unique_id = f"{uid}_{dev_uuid}" + (f"_{suffix}" if suffix else "")
        self._attr_name = name

    @property
    def _device(self) -> ZiroomDevice | None:
        return self.coordinator.device_by_uuid(self._dev_uuid)

    @property
    def available(self) -> bool:
        device = self._device
        if not super().available or device is None:
            return False
        if not self._requires_online:
            return True
        return device.is_online or str(device.prod_type_id).upper().startswith("VIRTUAL")

    @property
    def device_info(self) -> DeviceInfo:
        device = self._device
        uid = self._entry.data.get(CONF_UID, "")
        return DeviceInfo(
            identifiers={(DOMAIN, f"{uid}_{self._dev_uuid}")},
            name=device.name if device else self._dev_uuid,
            manufacturer="自如",
            model=(device.prod_type_name or device.model_code) if device else None,
            suggested_area=device.room_name if device else None,
            configuration_url="https://ztoread.ziroom.com",
        )

    def _state(self, state_code: str | None) -> str | None:
        device = self._device
        if device is None or not state_code:
            return None
        value = device.dev_state_map.get(state_code)
        return None if value is None else str(value)

    async def _async_send(self, element: Element, value: Any = None) -> None:
        await self.coordinator.async_control(self._dev_uuid, element, value)


def async_setup_entities(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
    factory: EntityFactory,
) -> None:
    """Create entities for all devices, and for devices discovered later."""
    coordinator: ZiroomCoordinator = hass.data[DOMAIN][entry.entry_id]
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        new: list[ZiroomEntity] = []
        for device in coordinator.data.get("devices", []):
            if device.dev_uuid in known:
                continue
            known.add(device.dev_uuid)
            new.extend(factory(coordinator, entry, device))
        if new:
            async_add_entities(new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))
