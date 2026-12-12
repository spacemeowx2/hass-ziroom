"""Map the function groups reported by the cloud to Home Assistant platforms."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

BINARY_ELEMENT_TYPES = {1, 2, 7, 8}
ON_ELEMENT_TYPES = {1, 7}

LIGHT_ROLES = {
    "set_on_off": "power",
    "set_brightness": "brightness",
    "set_color_tem": "color_temp",
}
CLIMATE_ROLES = {
    "set_on_off": "power",
    "set_mode": "mode",
    "set_tem": "temperature",
    "set_wind_speed": "fan",
    "set_wind_up_down": "swing",
}

KNOWN_NUMERIC_GROUPS = {"set_brightness", "set_color_tem", "set_tem"}


@dataclass(frozen=True)
class Element:
    """One controllable element of a function group."""

    oper_code: str
    state_code: str
    name: str
    value: str | None
    element_type: int | None
    param_value: str | None
    min: float | None
    max: float | None
    step: float | None


@dataclass(frozen=True)
class Capability:
    """One controllable function."""

    group_code: str
    group_name: str
    group_type: int | None
    state_code: str
    kind: str
    elements: tuple[Element, ...]
    min: float | None = None
    max: float | None = None
    step: float | None = None

    @property
    def on(self) -> Element:
        return self.elements[0]

    @property
    def off(self) -> Element:
        return self.elements[1]


@dataclass(frozen=True)
class ReadOnly:
    """A read-only state."""

    group_code: str
    group_name: str
    state_code: str
    name: str
    value: str | None = None


def parse_number(value: Any) -> float | None:
    """Parse a state value as a number; None if it is not a plain number."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or "_" in text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _to_float(value: Any) -> float | None:
    return parse_number(value)


def _to_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def device_kind(model_code: str | None, prod_type_name: str | None) -> str:
    code = (model_code or "").lower()
    name = prod_type_name or ""
    if code.startswith("light") or "灯" in name:
        return "light"
    if code.startswith("conditioner") or "空调" in name:
        return "climate"
    return "generic"


def _pick_on_off(items: list[Element]) -> tuple[Element, Element]:
    a, b = items
    na, nb = _to_float(a.value), _to_float(b.value)
    if na is not None and nb is not None and na != nb:
        return (a, b) if na > nb else (b, a)
    if a.element_type in ON_ELEMENT_TYPES and b.element_type not in ON_ELEMENT_TYPES:
        return a, b
    return b, a


def parse(groups: dict[str, Any] | None) -> tuple[list[Capability], list[ReadOnly]]:
    """Parse normalized function groups into (capabilities, read-only states)."""
    caps: list[Capability] = []
    read_only: list[ReadOnly] = []
    for code, group in (groups or {}).items():
        if not isinstance(group, dict):
            continue
        group_name = str(group.get("group_name") or code)
        group_type = _to_int(group.get("group_type"))
        by_state: dict[str, list[Element]] = {}
        for raw in group.get("elements") or []:
            state_code = str(raw.get("state_code") or "")
            if not state_code:
                continue
            oper_code = raw.get("oper_code")
            if not oper_code:
                read_only.append(
                    ReadOnly(
                        code,
                        group_name,
                        state_code,
                        str(raw.get("name") or group_name),
                        None if raw.get("value") is None else str(raw.get("value")),
                    )
                )
                continue
            by_state.setdefault(state_code, []).append(
                Element(
                    oper_code=str(oper_code),
                    state_code=state_code,
                    name=str(raw.get("name") or group_name),
                    value=None if raw.get("value") is None else str(raw.get("value")),
                    element_type=_to_int(raw.get("element_type")),
                    param_value=raw.get("param_value"),
                    min=_to_float(raw.get("min")),
                    max=_to_float(raw.get("max")),
                    step=_to_float(raw.get("step")),
                )
            )
        for state_code, items in by_state.items():
            if group_type == 2 or (
                len(items) == 1 and items[0].min is not None and items[0].max is not None
            ):
                el = items[0]
                caps.append(
                    Capability(
                        code, group_name, group_type, state_code, "numeric", tuple(items),
                        el.min, el.max, el.step,
                    )
                )
            elif len(items) == 2 and _is_binary_pair(items):
                on, off = _pick_on_off(items)
                caps.append(
                    Capability(code, group_name, group_type, state_code, "binary", (on, off))
                )
            else:
                caps.append(
                    Capability(code, group_name, group_type, state_code, "enum", tuple(items))
                )
    return caps, read_only


def _is_binary_pair(items: list[Element]) -> bool:
    types = {el.element_type for el in items}
    return len(types) == 2 and types <= BINARY_ELEMENT_TYPES


def _assign(kind: str, caps: list[Capability]) -> dict[str, Any]:
    out: dict[str, Any] = {"light": {}, "climate": {}, "switch": [], "select": [], "number": []}
    roles: dict[str, str] = {}
    if kind == "light":
        roles = LIGHT_ROLES
    elif kind == "climate":
        roles = CLIMATE_ROLES
    for cap in caps:
        role = roles.get(cap.group_code)
        if role is not None:
            out[kind][role] = cap
        elif cap.kind == "binary":
            out["switch"].append(cap)
        elif cap.kind == "enum":
            out["select"].append(cap)
        else:
            out["number"].append(cap)
    return out


def assign(kind: str, caps: list[Capability]) -> dict[str, Any]:
    """Assign capabilities to platforms."""
    out = _assign(kind, caps)
    if kind == "light":
        power = out["light"].get("power")
        if power is None or power.kind != "binary":
            return _assign("generic", caps)
    elif kind == "climate":
        power = out["climate"].get("power")
        mode = out["climate"].get("mode")
        if power is None or power.kind != "binary" or mode is None or mode.kind != "enum":
            return _assign("generic", caps)
    return out
