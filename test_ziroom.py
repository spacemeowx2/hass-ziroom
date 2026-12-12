import asyncio
import pathlib
import sys
import types

# Load custom_components/ziroom as a package without running __init__.py (which imports homeassistant)
_pkg = types.ModuleType("ziroom")
_pkg.__path__ = [str(pathlib.Path(__file__).resolve().parent / "custom_components" / "ziroom")]
sys.modules["ziroom"] = _pkg

import aiohttp  # noqa: E402
from ziroom.api import ZiroomApi  # noqa: E402


async def test():
    phone = input("请输入您的手机号: ")
    password = input("请输入您的密码: ")
    async with aiohttp.ClientSession() as session:
        api = ZiroomApi(session, phone=phone, password=password)
        await api.async_login()
        for home in await api.async_get_homes():
            print(home)
            for device in await api.async_get_devices(home["hid"]):
                print("   ", device.name, device.prod_type_name, device.room_name, device.is_online)


if __name__ == "__main__":
    asyncio.run(test())
