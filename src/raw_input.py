"""Non-blocking Windows Raw Input for the remote's keyboard and mouse."""
import ctypes as c
from ctypes import wintypes as w
import struct

u = c.WinDLL("user32", use_last_error=True)
PTR = c.c_void_p
PROC = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class Device(c.Structure):
    _fields_ = [("page", w.WORD), ("usage", w.WORD), ("flags", w.DWORD), ("hwnd", w.HWND)]


class Header(c.Structure):
    _fields_ = [("type", w.DWORD), ("length", w.DWORD), ("device", w.HANDLE), ("param", w.WPARAM)]


def api(name, result, *args):
    fn = getattr(u, name)
    fn.restype, fn.argtypes = result, args
    return fn


register = api("RegisterRawInputDevices", w.BOOL, PTR, w.UINT, w.UINT)
read = api("GetRawInputData", w.UINT, PTR, w.UINT, PTR, PTR, w.UINT)
info = api("GetRawInputDeviceInfoW", w.UINT, PTR, w.UINT, PTR, PTR)
subclass = api("SetWindowLongPtrW" if c.sizeof(PTR) == 8 else "SetWindowLongW",
               PTR, w.HWND, c.c_int, PTR)
previous = api("CallWindowProcW", c.c_ssize_t, PTR, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class Listener:
    def __init__(self, hwnd, emit, log, vid, pid):
        self.emit, self.log, self.hwnd = emit, log, hwnd
        self.match = f"VID_{vid:04X}&PID_{pid:04X}&"
        self.devices = {}
        self.held = set()
        self.proc = PROC(self.handle)
        self.old = subclass(hwnd, -4, self.proc)
        if not self.old:
            raise c.WinError(c.get_last_error())
        regs = (Device * 2)(Device(1, 6, 0x2100, hwnd), Device(1, 2, 0x2100, hwnd))
        if not register(regs, 2, c.sizeof(Device)):
            err = c.get_last_error()
            subclass(hwnd, -4, self.old)
            raise c.WinError(err)

    def close(self):
        regs = (Device * 2)(Device(1, 6, 1, None), Device(1, 2, 1, None))
        register(regs, 2, c.sizeof(Device))
        subclass(self.hwnd, -4, self.old)

    def handle(self, hwnd, msg, wp, lp):
        try:
            if msg == 0xFE:
                self.devices.clear()
                self.held.clear()
            elif msg == 0xFF:
                self.input(lp)
        except Exception as exc:
            self.log(f"Raw Input: {exc}")
        return previous(self.old, hwnd, msg, wp, lp)

    def input(self, handle):
        buf = c.create_string_buffer(256)
        size = w.UINT(len(buf))
        start = c.sizeof(Header)
        n = read(handle, 0x10000003, buf, c.byref(size), start)
        if not start + 8 <= n <= len(buf):
            return
        header = Header.from_buffer(buf)
        dev = header.device
        if not dev:
            return
        if dev not in self.devices:
            name = c.create_unicode_buffer(512)
            count = w.UINT(len(name))
            info(dev, 0x20000007, name, c.byref(count))
            self.devices[dev] = self.match in name.value.upper()
        if not self.devices[dev]:
            return
        if header.type == 1:
            flags, key = struct.unpack_from("<H2xH", buf, start+2)
            # Media/browser keys already arrive via the consumer HID collection.
            if not 0 < key < 255 or 166 <= key <= 183:
                return
            if flags & 1:
                self.held.discard(key)
            elif key not in self.held:
                self.held.add(key)
                self.emit(f"key:{key}")
        elif header.type == 0:
            flags, = struct.unpack_from("<H", buf, start+4)
            for bit in (1, 4, 16, 64, 256):
                if flags & bit:
                    self.emit(f"mouse:{bit}")
