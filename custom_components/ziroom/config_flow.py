"""Config flow for ziroom integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import ZiroomApi, ZiroomAuthError, ZiroomError, auto_relogin_for
from .const import (
    CONF_ALLOW_CONTROL,
    CONF_AUTO_RELOGIN,
    CONF_HID,
    CONF_HOME_NAME,
    CONF_IDENTITY,
    CONF_IMEI,
    CONF_MQTT_ENABLED,
    CONF_PASSWORD,
    CONF_PHONE,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    CONF_UID,
    DEFAULT_ALLOW_CONTROL,
    DEFAULT_IDENTITY,
    DEFAULT_MQTT_ENABLED,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    IDENTITIES,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


def _identity_selector() -> vol.In:
    return vol.In({key: value["label"] for key, value in IDENTITIES.items()})


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Ziroom."""

    VERSION = 1

    def __init__(self) -> None:
        self._api: ZiroomApi | None = None
        self._homes: list[dict[str, Any]] = []
        self._phone = ""
        self._password = ""
        self._identity = DEFAULT_IDENTITY
        self._reauth_entry: config_entries.ConfigEntry | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            identity = user_input.get(CONF_IDENTITY, DEFAULT_IDENTITY)
            api = ZiroomApi(
                async_create_clientsession(self.hass),
                phone=user_input[CONF_PHONE],
                password=user_input[CONF_PASSWORD],
                identity=identity,
            )
            try:
                await api.async_login()
                await self.async_set_unique_id(f"{identity}_{api.uid}")
                self._abort_if_unique_id_configured()
                homes = await api.async_get_homes()
            except ZiroomAuthError:
                errors["base"] = "invalid_auth"
            except ZiroomError:
                errors["base"] = "cannot_connect"
            else:
                self._api = api
                self._homes = homes
                self._phone = user_input[CONF_PHONE]
                self._password = user_input[CONF_PASSWORD]
                self._identity = identity
                if not homes:
                    errors["base"] = "no_home"
                elif len(homes) == 1:
                    return self._create_entry(homes[0])
                else:
                    return await self.async_step_select_home()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PHONE): str,
                    vol.Required(CONF_PASSWORD): str,
                    vol.Optional(CONF_IDENTITY, default=DEFAULT_IDENTITY): _identity_selector(),
                }
            ),
            errors=errors,
        )

    async def async_step_select_home(self, user_input: dict[str, Any] | None = None):
        """Let the user pick one home."""
        if user_input is not None:
            hid = user_input[CONF_HID]
            home = next((h for h in self._homes if h["hid"] == hid), self._homes[0])
            return self._create_entry(home)

        return self.async_show_form(
            step_id="select_home",
            data_schema=vol.Schema(
                {vol.Required(CONF_HID): vol.In({h["hid"]: h["name"] for h in self._homes})}
            ),
        )

    def _create_entry(self, home: dict[str, Any]):
        assert self._api is not None
        api = self._api
        return self.async_create_entry(
            title=f"自如 {home['name']}",
            data={
                CONF_PHONE: self._phone,
                CONF_PASSWORD: self._password,
                CONF_IMEI: api.imei,
                CONF_TOKEN: api.token,
                CONF_UID: api.uid,
                CONF_HID: home["hid"],
                CONF_HOME_NAME: home["name"],
                CONF_AUTO_RELOGIN: auto_relogin_for(self._identity),
                CONF_IDENTITY: self._identity,
            },
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]):
        """Handle re-authentication."""
        self._reauth_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None):
        entry = self._reauth_entry
        errors: dict[str, str] = {}
        if user_input is not None and entry is not None:
            identity = user_input.get(CONF_IDENTITY, DEFAULT_IDENTITY)
            api = ZiroomApi(
                async_create_clientsession(self.hass),
                phone=user_input[CONF_PHONE],
                password=user_input[CONF_PASSWORD],
                identity=identity,
            )
            try:
                await api.async_login()
                homes = await api.async_get_homes()
            except ZiroomAuthError:
                errors["base"] = "invalid_auth"
            except ZiroomError:
                errors["base"] = "cannot_connect"
            else:
                data = dict(entry.data)
                data.update(
                    {
                        CONF_PHONE: user_input[CONF_PHONE],
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                        CONF_IMEI: api.imei,
                        CONF_TOKEN: api.token,
                        CONF_UID: api.uid,
                        CONF_IDENTITY: identity,
                        CONF_AUTO_RELOGIN: auto_relogin_for(identity),
                    }
                )
                if homes and not any(h["hid"] == data.get(CONF_HID) for h in homes):
                    data[CONF_HID] = homes[0]["hid"]
                    data[CONF_HOME_NAME] = homes[0]["name"]
                self.hass.config_entries.async_update_entry(entry, data=data)
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        current = entry.data if entry is not None else {}
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PHONE, default=current.get(CONF_PHONE, "")): str,
                    vol.Required(CONF_PASSWORD): str,
                    vol.Optional(
                        CONF_IDENTITY, default=current.get(CONF_IDENTITY, DEFAULT_IDENTITY)
                    ): _identity_selector(),
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> "ZiroomOptionsFlow":
        return ZiroomOptionsFlow()


class ZiroomOptionsFlow(config_entries.OptionsFlow):
    """Handle an options flow for Ziroom."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        entry = self.config_entry
        current_hid = entry.options.get(CONF_HID) or entry.data.get(CONF_HID, "")

        homes: list[dict[str, Any]] = []
        try:
            api = ZiroomApi(
                async_create_clientsession(self.hass),
                token=entry.data.get(CONF_TOKEN),
                uid=entry.data.get(CONF_UID),
                identity=entry.data.get(CONF_IDENTITY, DEFAULT_IDENTITY),
            )
            homes = await api.async_get_homes()
        except ZiroomError as err:
            _LOGGER.warning("拉取家庭列表失败，选项里只显示当前家庭：%s", err)
        home_options = {h["hid"]: h["name"] for h in homes} or {
            current_hid: entry.data.get(CONF_HOME_NAME, current_hid)
        }

        options = entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_HID, default=current_hid): vol.In(home_options),
                    vol.Optional(
                        CONF_SCAN_INTERVAL,
                        default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): vol.All(
                        vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                    ),
                    vol.Optional(
                        CONF_ALLOW_CONTROL,
                        default=options.get(CONF_ALLOW_CONTROL, DEFAULT_ALLOW_CONTROL),
                    ): bool,
                    vol.Optional(
                        CONF_MQTT_ENABLED,
                        default=options.get(CONF_MQTT_ENABLED, DEFAULT_MQTT_ENABLED),
                    ): bool,
                }
            ),
        )
