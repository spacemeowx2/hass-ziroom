"""Entity definition for number devices."""

from __future__ import annotations

import logging

from homeassistant.components.number import NumberEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import ZiroomDevice
from .capabilities import KNOWN_NUMERIC_GROUPS, Capability, assign, device_kind, parse_number
from .coordinator import ZiroomCoordinator
from .entity import ZiroomEntity, async_setup_entities

_LOGGER = logging.getLogger(__name__)


class ZiroomNumber(ZiroomEntity, NumberEntity):
    """A Ziroom numeric control."""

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
        self._attr_native_min_value = cap.min if cap.min is not None else 0.0
        self._attr_native_max_value = cap.max if cap.max is not None else 100.0
        self._attr_native_step = cap.step if cap.step else 1.0

    @property
    def native_value(self) -> float | None:
        return parse_number(self._state(self._cap.state_code))

    async def async_set_native_value(self, value: float) -> None:
        await self._async_send(self._cap.elements[0], value)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    def factory(
        coordinator: ZiroomCoordinator, entry: ConfigEntry, device: ZiroomDevice
    ) -> list[ZiroomEntity]:
        caps, _ = coordinator.capabilities_for(device.dev_uuid)
        assigned = assign(device_kind(device.model_code, device.prod_type_name), caps)
        entities: list[ZiroomEntity] = []
        for cap in assigned["number"]:
            if cap.group_code not in KNOWN_NUMERIC_GROUPS:
                current = device.dev_state_map.get(cap.state_code)
                if parse_number(current) is None:
                    _LOGGER.debug(
                        "跳过数值实体 %s / %s：状态 %r 不是数字", device.name, cap.group_code, current
                    )
                    continue
            entities.append(ZiroomNumber(coordinator, entry, device, cap))
        return entities

    async_setup_entities(hass, entry, async_add_entities, factory)
