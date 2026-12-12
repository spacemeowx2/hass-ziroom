"""Entity definition for sensor devices."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfPower, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import ZiroomDevice
from .capabilities import parse_number
from .coordinator import ZiroomCoordinator
from .entity import ZiroomEntity, async_setup_entities

KNOWN_STATE_NAMES = {
    "hongyanUSB_powerstatus": "功率",
    "hongyanUSB_zhiliu_switchstatus": "USB 通道开关状态",
    "ZH-C0102_sensor_alarm_notify": "传感器报警通知",
    "ZH-C0102_lock_call_notify": "门锁呼叫通知",
    "zh_c0102_switchstate": "开关状态",
    "zh_c0102_switchstate2": "开关状态 2",
}

KNOWN_STATE_VALUES = {
    "lock_state": {"12": "门虚掩", "15": "门未关"},
    "yg0002_warning_state": {"1": "防撬", "5": "防试开"},
}

CLIMATE_CURRENT_TEMP_GROUP = "show_inside_tem"


def _unit_for(state_code: str) -> tuple[str | None, SensorDeviceClass | None]:
    code = state_code.lower()
    if "battery" in code:
        return PERCENTAGE, SensorDeviceClass.BATTERY
    if "temp" in code:
        return UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE
    if "power" in code:
        return UnitOfPower.WATT, SensorDeviceClass.POWER
    return None, None


class ZiroomStateSensor(ZiroomEntity, SensorEntity):
    """A read-only state of a Ziroom device."""

    def __init__(
        self,
        coordinator: ZiroomCoordinator,
        entry: ConfigEntry,
        device: ZiroomDevice,
        state_code: str,
        label: str,
        value_names: dict[str, str],
    ) -> None:
        super().__init__(
            coordinator, entry, device.dev_uuid, name=f"{device.name} {label}", suffix=state_code
        )
        self._state_code = state_code
        self._value_names = value_names
        unit, device_class = _unit_for(state_code)
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        if unit is not None:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> float | str | None:
        raw = self._state(self._state_code)
        if raw is None:
            return None
        if self._attr_native_unit_of_measurement is not None:
            number = parse_number(raw)
            if number is not None:
                return number
        return self._value_names.get(raw, raw)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    def factory(
        coordinator: ZiroomCoordinator, entry: ConfigEntry, device: ZiroomDevice
    ) -> list[ZiroomEntity]:
        caps, read_only = coordinator.capabilities_for(device.dev_uuid)
        used = {cap.state_code for cap in caps}
        used.update(
            r.state_code for r in read_only if r.group_code == CLIMATE_CURRENT_TEMP_GROUP
        )
        labels: dict[str, str] = {}
        value_names: dict[str, dict[str, str]] = {}
        for item in read_only:
            labels.setdefault(item.state_code, item.group_name)
            if item.value is not None:
                value_names.setdefault(item.state_code, {})[item.value] = item.name

        entities: list[ZiroomEntity] = []
        for state_code in device.dev_state_map:
            if state_code in used:
                continue
            label = labels.get(state_code) or KNOWN_STATE_NAMES.get(state_code) or state_code
            entities.append(
                ZiroomStateSensor(
                    coordinator,
                    entry,
                    device,
                    state_code,
                    label,
                    {**KNOWN_STATE_VALUES.get(state_code, {}), **value_names.get(state_code, {})},
                )
            )
        return entities

    async_setup_entities(hass, entry, async_add_entities, factory)
