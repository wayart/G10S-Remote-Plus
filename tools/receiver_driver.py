"""Inspect or switch only the G10S USB child interfaces. Windows x64."""
import argparse
import sys
import ctypes as c
import os
import re
import winreg
from ctypes import wintypes as w
from pathlib import Path

api = c.WinDLL("setupapi", use_last_error=True)
new = c.WinDLL("newdev", use_last_error=True)
GUID = "{8CDCAE94-152C-45BF-921D-F82CC039A14A}"
P = c.c_void_p
D = w.DWORD
W = c.c_wchar
INF = Path(os.environ["SystemRoot"]) / "INF"


class Device(c.Structure):
    _fields_ = [("size",D),("guid",c.c_byte*16),("number",D),("reserved",P)]


class Params(c.Structure):
    _fields_ = [("size",D),("flags",D),("ex",D),("parent",P),("callback",P),
                ("context",P),("queue",P),("reserved",P),("zero",D),("path",W*260)]


class Driver(c.Structure):
    _fields_ = [("size",D),("kind",D),("reserved",P),("desc",W*256),
                ("manufacturer",W*256),("provider",W*256),("date",w.FILETIME),
                ("version",c.c_ulonglong)]


class Detail(c.Structure):
    _fields_ = [("size",D),("date",w.FILETIME),("offset",D),("length",D),
                ("reserved",P),("section",W*256),("inf",W*260),("desc",W*256),
                ("id",W)]


def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())


def struct(cls):
    obj = cls()
    obj.size = c.sizeof(cls)
    return obj


def devices():
    api.SetupDiGetClassDevsW.restype = P
    handle = P(api.SetupDiGetClassDevsW(None, "USB", None, 6))
    check(handle.value != P(-1).value)
    try:
        found = {}
        for index in range(65536):
            dev = struct(Device)
            if not api.SetupDiEnumDeviceInfo(handle,index,c.byref(dev)):
                check(c.get_last_error()==259)
                break
            buf = c.create_unicode_buffer(512)
            check(api.SetupDiGetDeviceInstanceIdW(handle,c.byref(dev),buf,len(buf),None))
            match = re.fullmatch(r"USB\\VID_1915&PID_1025&MI_0([23])\\([^\\]+)",buf.value,re.I)
            if match:
                port = int(match[1])
                if port in found:
                    raise RuntimeError("请只插一只 G10S 接收器")
                instance = buf.value
                check(api.SetupDiGetDeviceRegistryPropertyW(handle,c.byref(dev),4,None,buf,c.sizeof(buf),None))
                if buf.value.lower() not in ("hidusb","winusb"):
                    raise RuntimeError("未知驱动，已停止")
                found[port] = (instance,buf.value.lower())
        return found
    finally:
        api.SetupDiDestroyDeviceInfoList(handle)


def select(instance, enable, apply=False):
    if not re.fullmatch(r"USB\\VID_1915&PID_1025&MI_0[23]\\[^\\]+",instance,re.I):
        raise ValueError(instance)
    api.SetupDiCreateDeviceInfoList.restype = P
    h = P(api.SetupDiCreateDeviceInfoList(None,None))
    check(h.value != P(-1).value)
    try:
        dev = struct(Device)
        d = c.byref(dev)
        if not enable:
            check(api.SetupDiOpenDeviceInfoW(h,instance,None,0,d))
        node = None if enable else d
        param = struct(Params)
        check(api.SetupDiGetDeviceInstallParamsW(h,node,c.byref(param)))
        param.flags |= 0x10000 | 0x800000
        param.ex |= 0x800
        path = INF / ("winusb.inf" if enable else "input.inf")
        param.path = str(path)
        check(api.SetupDiSetDeviceInstallParamsW(h,node,c.byref(param)))
        kind = 1 if enable else 2
        check(api.SetupDiBuildDriverInfoList(h,node,kind))
        if enable:
            check(api.SetupDiOpenDeviceInfoW(h,instance,None,2,d))
            node = d
        for i in range(128):
            driver = struct(Driver)
            if not api.SetupDiEnumDriverInfoW(h,node,kind,i,c.byref(driver)):
                check(c.get_last_error()==259)
                break
            buf = c.create_string_buffer(16384)
            detail = Detail.from_buffer(buf)
            detail.size = c.sizeof(Detail)
            check(api.SetupDiGetDriverInfoDetailW(h,node,c.byref(driver),buf,len(buf),None))
            print(instance,driver.provider,detail.section,detail.inf)
            if (detail.section.lower() != ("winusb" if enable else "hid_inst")
                    or Path(detail.inf) != path or driver.provider != "Microsoft"):
                continue
            if apply:
                reboot = w.BOOL()
                check(new.DiInstallDevice(None,h,d,c.byref(driver),0,c.byref(reboot)))
                if reboot.value:
                    print("需重启 Windows 后生效")
            return
        raise RuntimeError(f"未找到 {path.name} 匹配项")
    finally:
        api.SetupDiDestroyDeviceInfoList(h)



def register(instance, add):
    path = "SYSTEM\\CurrentControlSet\\Enum\\" + instance + "\\Device Parameters"
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        try:
            values, typ = winreg.QueryValueEx(key, "DeviceInterfaceGUIDs")
            if typ != winreg.REG_MULTI_SZ:
                raise RuntimeError("未知接口注册值")
        except FileNotFoundError:
            values = []
        if add and GUID not in values:
            winreg.SetValueEx(key, "DeviceInterfaceGUIDs", 0, winreg.REG_MULTI_SZ, values+[GUID])
        if not add and GUID in values:
            values.remove(GUID)
            if values:
                winreg.SetValueEx(key, "DeviceInterfaceGUIDs", 0, winreg.REG_MULTI_SZ, values)
            else:
                winreg.DeleteValue(key, "DeviceInterfaceGUIDs")


def change(instance, enable):
    if enable:
        register(instance, True)
    try:
        select(instance, enable, True)
    except Exception:
        if enable:
            register(instance, False)
        raise
    if not enable:
        register(instance, False)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["inspect","enable","restore","trial"],default="inspect",nargs="?")
    args = parser.parse_args(argv)
    found = devices()
    print(found)
    if not found or (args.mode != "restore" and set(found) != {2,3}):
        raise RuntimeError("请插入 G10S 接收器")
    if args.mode == "restore":
        for instance, service in found.values():
            if service == "winusb":
                change(instance,False)
        print(devices())
        return
    for instance, service in found.values():
        select(instance,False)
        select(instance,True)
    if args.mode == "inspect":
        return
    if not getattr(sys, "frozen", False):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
    import time
    changed = []
    try:
        for port in ([2] if args.mode == "trial" else [2,3]):
            instance, service = found[port]
            if service != "hidusb":
                raise RuntimeError("请先还原原始 HID 驱动")
            change(instance,True)
            changed.append(instance)
            time.sleep(1)
            if devices()[port][1] != "winusb":
                raise RuntimeError("未切换成功")
            from winusb_remote import Pipe
            with Pipe(port) as pipe:
                print("WinUSB OK",port,pipe.endpoint)
        if args.mode == "enable":
            changed.clear()
    finally:
        for instance in reversed(changed):
            change(instance,False)
        print(devices())


if __name__ == "__main__":
    main()
