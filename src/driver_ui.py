"""Explicit, interactive WinUSB changes. Do not load user mappings while elevated."""
import ctypes
import os
import sys
import time
from pathlib import Path

TITLE = "G10S Remote Plus · 驱动工具"


def launch():
    if not getattr(sys, "frozen", False):
        raise RuntimeError("开发版请使用 tools/receiver_driver.py")
    shell = ctypes.windll.shell32.ShellExecuteW
    shell.restype = ctypes.c_void_p
    result = shell(None, "runas", sys.executable, "--driver-tool", None, 1)
    if not result or result <= 32:
        raise RuntimeError("已取消或无法启动驱动工具，原模式保留。")


def run():
    box = ctypes.windll.user32.MessageBoxW
    try:
        if not ctypes.windll.shell32.IsUserAnAdmin():
            raise PermissionError("请从控制台打开驱动工具并允许管理员权限。")
        if not getattr(sys, "frozen", False):
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
        from receiver_driver import devices, main
        from winusb_remote import paths
        for _ in range(60):
            mutex = ctypes.windll.kernel32.OpenMutexW(0x100000, False, "Global\\g10s_voice_bridge")
            if not mutex:
                break
            ctypes.windll.kernel32.CloseHandle(mutex)
            time.sleep(.1)
        else:
            raise RuntimeError("请先退出其他语音桥。")
        found = devices()
        if set(found) != {2,3}:
            raise RuntimeError("请只插入一只支持的 G10S 接收器。")
        restore = any(service == "winusb" for _,service in found.values())
        if restore and not paths():
            raise RuntimeError("检测到其他 WinUSB 配置，已停止。")
        action = "恢复系统 HID" if restore else "启用独占替换"
        note = ("恢复后系统重新处理按键，普通模式会保留原动作。" if restore else
                "仅供已核对的 XING WEI 1915:1025 接收器。退出程序后飞鼠会暂停。请准备独立键鼠。")
        if box(None, f"{action}？\n\n{note}\n仅变更 MI_02 和 MI_03，麦克风不变。\n操作后请重新打开 Plus。", TITLE, 0x134) != 6:
            return 0
        main(["restore" if restore else "enable"])
        updated = devices()
        if set(updated) != {2,3} or any(service != ("hidusb" if restore else "winusb")
                                         for _, service in updated.values()):
            raise RuntimeError("设备未完全切换，请重新连接接收器并检查状态。")
        box(None, action+"完成。请重新打开 G10S Remote Plus。", TITLE, 64)
        return 0
    except Exception as exc:
        box(None, f"未完成操作\n{exc}\n请检查设备状态，必要时恢复 HID。", TITLE, 16)
        return 1
