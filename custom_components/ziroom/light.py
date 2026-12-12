"""Entity definition for light devices."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import ZiroomDevice
from .capabilities import Capability, assign, device_kind, parse_number
from .coordinator import ZiroomCoordinator
from .entity import ZiroomEntity, async_setup_entities


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class ZiroomLight(ZiroomEntity, LightEntity):
    """A Ziroom light."""

    def __init__(
        self,
        coordinator: ZiroomCoordinator,
        entry: ConfigEntry,
        device: ZiroomDevice,
        power: Capability,
        brightness: Capability | None,
        color_temp: Capability | None,
    ) -> None:
        super().__init__(coordinator, entry, device.dev_uuid, name=device.name)
        self._power = power
        self._brightness = brightness
        self._color_temp = color_temp

        if color_temp is not None:
            modes = {ColorMode.COLOR_TEMP}
            self._attr_min_color_temp_kelvin = int(color_temp.min or 2700)
            self._attr_max_color_temp_kelvin = int(color_temp.max or 6500)
        elif brightness is not None:
            modes = {ColorMode.BRIGHTNESS}
        else:
            modes = {ColorMode.ONOFF}
        self._attr_supported_color_modes = modes
        self._attr_color_mode = next(iter(modes))

    @property
    def is_on(self) -> bool | None:
        value = self._state(self._power.state_code)
        if value is None:
            return None
        return value == str(self._power.on.value)

    @property
    def brightness(self) -> int | None:
        if self._brightness is None:
            return None
        percent = parse_number(self._state(self._brightness.state_code))
        if percent is None:
            return None
        return round(_clamp(percent, 0, 100) * 255 / 100)

    @property
    def color_temp_kelvin(self) -> int | None:
        if self._color_temp is None:
            return None
        kelvin = parse_number(self._state(self._color_temp.state_code))
        return None if kelvin is None else int(kelvin)

    async def async_turn_on(self, **kwargs: Any) -> None:
        if not self.is_on:
            await self._async_send(self._power.on)
        if ATTR_BRIGHTNESS in kwargs and self._brightness is not None:
            percent = max(1, round(kwargs[ATTR_BRIGHTNESS] * 100 / 255))
            await self._async_send(self._brightness.elements[0], percent)
        if ATTR_COLOR_TEMP_KELVIN in kwargs and self._color_temp is not None:
            kelvin = int(
                _clamp(
                    kwargs[ATTR_COLOR_TEMP_KELVIN],
                    self.min_color_temp_kelvin,
                    self.max_color_temp_kelvin,
                )
            )
            await self._async_send(self._color_temp.elements[0], kelvin)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_send(self._power.off)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    def factory(
        coordinator: ZiroomCoordinator, entry: ConfigEntry, device: ZiroomDevice
    ) -> list[ZiroomEntity]:
        caps, _ = coordinator.capabilities_for(device.dev_uuid)
        roles = assign(device_kind(device.model_code, device.prod_type_name), caps)["light"]
        power = roles.get("power")
        if power is None:
            return []
        return [
            ZiroomLight(
                coordinator, entry, device, power, roles.get("brightness"), roles.get("color_temp")
            )
        ]

    async_setup_entities(hass, entry, async_add_entities, factory)
