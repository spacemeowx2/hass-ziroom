"""Entity definition for select devices."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import ZiroomDevice
from .capabilities import Capability, assign, device_kind
from .coordinator import ZiroomCoordinator
from .entity import ZiroomEntity, async_setup_entities


class ZiroomSelect(ZiroomEntity, SelectEntity):
    """A Ziroom enum control."""

    def __init__(
        self,
        coordinator: ZiroomCoordinator,
        entry: ConfigEntry,
        device: ZiroomDevice,
        cap: Capability,
    ) -> None:
        super().__init__(
            coordinator,
            entry,
            device.dev_uuid,
            name=f"{device.name} {cap.group_name}",
            suffix=cap.group_code,
        )
        self._cap = cap
        self._by_option: dict[str, object] = {}
        for el in cap.elements:
            option = el.name if el.name not in self._by_option else f"{el.name} ({el.value})"
            self._by_option[option] = el
        self._attr_options = list(self._by_option)

    @property
    def current_option(self) -> str | None:
        value = self._state(self._cap.state_code)
        for option, el in self._by_option.items():
            if str(el.value) == value:
                return option
        return None

    async def async_select_option(self, option: str) -> None:
        element = self._by_option.get(option)
        if element is None:
            return
        await self._async_send(element)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    def factory(
        coordinator: ZiroomCoordinator, entry: ConfigEntry, device: ZiroomDevice
    ) -> list[ZiroomEntity]:
        caps, _ = coordinator.capabilities_for(device.dev_uuid)
        assigned = assign(device_kind(device.model_code, device.prod_type_name), caps)
        return [ZiroomSelect(coordinator, entry, device, cap) for cap in assigned["select"]]

    async_setup_entities(hass, entry, async_add_entities, factory)
