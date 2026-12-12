"""Entity definition for switch devices."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import ZiroomDevice
from .capabilities import Capability, assign, device_kind
from .coordinator import ZiroomCoordinator
from .entity import ZiroomEntity, async_setup_entities


class ZiroomSwitch(ZiroomEntity, SwitchEntity):
    """A Ziroom switch."""

    def __init__(
        self,
        coordinator: ZiroomCoordinator,
        entry: ConfigEntry,
        device: ZiroomDevice,
        cap: Capability,
        main: bool,
    ) -> None:
        super().__init__(
            coordinator,
            entry,
            device.dev_uuid,
            name=device.name if main else f"{device.name} {cap.group_name}",
            suffix=None if main else cap.group_code,
        )
        self._cap = cap
        if "插座" in (device.prod_type_name or ""):
            self._attr_device_class = SwitchDeviceClass.OUTLET

    @property
    def is_on(self) -> bool | None:
        value = self._state(self._cap.state_code)
        if value is None:
            return None
        return value == str(self._cap.on.value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_send(self._cap.on)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_send(self._cap.off)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    def factory(
        coordinator: ZiroomCoordinator, entry: ConfigEntry, device: ZiroomDevice
    ) -> list[ZiroomEntity]:
        caps, _ = coordinator.capabilities_for(device.dev_uuid)
        assigned = assign(device_kind(device.model_code, device.prod_type_name), caps)
        return [
            ZiroomSwitch(coordinator, entry, device, cap, main=cap.group_code == "set_on_off")
            for cap in assigned["switch"]
        ]

    async_setup_entities(hass, entry, async_add_entities, factory)
