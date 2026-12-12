"""Constants for ziroom integration."""

DOMAIN = "ziroom"
PLATFORMS = ["sensor", "light", "switch", "climate", "select", "number"]

BASE_URL = "https://ztoread.ziroom.com"

LOGIN_PATH = "/dp/login/v8"
SMS_CODE_PATH = "/dp/verify/code/get/v2"
SMS_LOGIN_PATH = "/dp/dynamic/login/v6"
AUTH_PATH = "/dp/auth/v1"

HOME_LIST_PATH = "/homeapi/v10/home/queryHomeList"
ROOM_LIST_PATH = "/homeapi/v9/home/findAreaList"
DEVICE_LIST_PATH = "/homeapi/v10/home/indexDisplayList"
ALL_DEVICE_LIST_PATH = "/homeapi/index/device/list"
ALL_DEVICE_LIST_VERSION = 21
RUMOR_LIST_PATH = "/homeapi/v4/homePageDevice/findRumorDeviceList"
RUMOR_LIST_VERSION = "25"
DEVICE_LIST_VERSION = "10"
DEVICE_DETAIL_PATH = "/homeapi/v3/device/deviceDetailPage"
CONTROL_PATH = "/homeapi/v2/device/controlDeviceByOperCode"
MQTT_MSG_PATH = "/homeapi/v5/mq/getMqttMsg"

DES_KEY = b"vpRZ1kmU"
DES_IV = b"EbpU4WtY"

APP_VERSION = "7.20.4"
USER_AGENT = "Xiaomi#M2102K1AC"
CLIENT_TYPE = "1"
APP_TYPE = "1"
IDENTITIES = {
    "ziroom": {"client_id": "1", "sys": "app", "bu": "ZU_ZHU", "label": "自如（Ziroom）"},
    "zhiaijia": {"client_id": "4", "sys": "zihome-app", "bu": "JIA_ZHUANG_SHI_CHANG", "label": "智爱家（ZIHOME）"},
    "yezhu": {"client_id": "14", "sys": "yezhu-app", "bu": "YE_ZHU", "label": "业主端"},
}
DEFAULT_IDENTITY = "zhiaijia"
AGREEMENT_VER = "1"
PASSWORD_PREFIX = "c"
PASSWORD_SUFFIX = "b"

CODE_TOKEN_EXPIRED = "40005"
CODE_PASSWORD_ERROR = "40003"
CODE_VCODE_ERROR = "40001"

CONF_PHONE = "phone"
CONF_PASSWORD = "password"
CONF_HID = "hid"
CONF_IMEI = "imei"
CONF_TOKEN = "token"
CONF_UID = "uid"
CONF_HOME_NAME = "home_name"
CONF_AUTO_RELOGIN = "auto_relogin"
CONF_IDENTITY = "identity"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_ALLOW_CONTROL = "allow_control"
CONF_MQTT_ENABLED = "mqtt_enabled"
DEFAULT_SCAN_INTERVAL = 300
MIN_SCAN_INTERVAL = 30
MAX_SCAN_INTERVAL = 3600
DEFAULT_ALLOW_CONTROL = True
DEFAULT_MQTT_ENABLED = True
MIN_COMMAND_INTERVAL = 1.2
