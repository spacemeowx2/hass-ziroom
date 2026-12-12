"""Control requests and the MQTT channel for ziroom integration."""

from __future__ import annotations

import json
import logging
import random
import ssl
import string
import time
from typing import Any

_LOGGER = logging.getLogger(__name__)

MQTT_UPLINK_TOPIC = "/smart/home/homeapi"
MSG_TYPE_CONTROL = "controlDevice"
MSG_TYPE_CONTROL_ACK = 1

_SNO_ALPHABET = string.ascii_letters + string.digits


class ControlDisabled(RuntimeError):
    """Exception raised when control is disabled."""


def gen_sno(length: int = 32) -> str:
    return "".join(random.choices(_SNO_ALPHABET, k=length))


def format_value(value: Any) -> str:
    """Format a numeric parameter as a plain value string."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    return str(int(num)) if num.is_integer() else str(num)


def build_control_request(
    *,
    oper_code: str,
    dev_uuid: str,
    prod_type_id: str,
    hid: str,
    param: Any = None,
    oper_source: str = "18",
    oper_location: str = "1",
    uid: str | None = None,
) -> dict[str, Any]:
    """Build a control request body."""
    req: dict[str, Any] = {
        "prodOperCode": oper_code,
        "devUuid": dev_uuid,
        "prodTypeId": prod_type_id,
        "hid": hid,
        "sno": gen_sno(),
        "operExtra": {
            "operSource": oper_source,
            "operType": "1",
            "operLocation": oper_location,
        },
    }
    if param is not None:
        req["param"] = param
    if uid:
        req["uid"] = uid
    return req


def build_mqtt_payload(req: dict[str, Any], app_date_ms: int | None = None) -> dict[str, Any]:
    """Build the uplink MQTT payload."""
    return {
        "msgBody": req,
        "msgHeader": {"appDate": str(app_date_ms or int(time.time() * 1000))},
        "msgType": MSG_TYPE_CONTROL,
    }


class ZiroomMqtt:
    """A thin wrapper around paho-mqtt."""

    def __init__(
        self,
        host: str,
        port: int,
        client_id: str,
        username: str,
        password: str,
        on_message=None,
        on_connect=None,
        on_disconnect=None,
        uplink_topic: str = MQTT_UPLINK_TOPIC,
    ) -> None:
        import paho.mqtt.client as mqtt

        if hasattr(mqtt, "CallbackAPIVersion"):
            client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION1, client_id=client_id, clean_session=True
            )
        else:
            client = mqtt.Client(client_id=client_id, clean_session=True)
        client.username_pw_set(username, password)
        client.tls_set(cert_reqs=ssl.CERT_NONE)
        client.tls_insecure_set(True)
        client.reconnect_delay_set(min_delay=5, max_delay=120)
        client.on_connect = self._handle_connect
        client.on_disconnect = self._handle_disconnect
        if on_message is not None:
            client.on_message = on_message

        self._client = client
        self._host = host
        self._port = port
        self._uplink_topic = uplink_topic
        self._subscriptions: list[tuple[str, int]] = []
        self._user_on_connect = on_connect
        self._user_on_disconnect = on_disconnect
        self.connected = False
        self.closing = False

    def _handle_connect(self, client, userdata, flags, rc, *args) -> None:
        code = getattr(rc, "value", rc)
        self.connected = code == 0
        if self.connected:
            for topic, qos in self._subscriptions:
                client.subscribe(topic, qos=qos)
        if self._user_on_connect is not None:
            self._user_on_connect(self.connected, code)

    def _handle_disconnect(self, client, userdata, rc, *args) -> None:
        self.connected = False
        if self._user_on_disconnect is not None:
            self._user_on_disconnect(getattr(rc, "value", rc), self.closing)

    def connect(self, keepalive: int = 60) -> None:
        """Connect and start the network loop (blocking)."""
        self._client.connect(self._host, self._port, keepalive=keepalive)
        self._client.loop_start()

    def subscribe(self, topic: str, qos: int = 2) -> None:
        """Subscribe to a topic; queued until connected."""
        self._subscriptions.append((topic, qos))
        if self.connected:
            self._client.subscribe(topic, qos=qos)

    def publish_control(self, payload: dict[str, Any], *, allow_control: bool = False) -> None:
        """Publish a control command (requires allow_control=True)."""
        if not allow_control:
            raise ControlDisabled(
                "控制被禁用：这是会真正改变设备状态的调用。"
                "确认要下发时显式传 allow_control=True。"
            )
        if not self.connected:
            raise RuntimeError("MQTT 未连接")
        self._client.publish(
            self._uplink_topic, json.dumps(payload, ensure_ascii=False), qos=0, retain=False
        )

    def disconnect(self) -> None:
        self.closing = True
        try:
            self._client.loop_stop()
            self._client.disconnect()
        finally:
            self.connected = False
