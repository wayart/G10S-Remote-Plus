import ctypes as c
import struct
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
if sys.platform == "win32":
    import raw_input as raw


@unittest.skipUnless(sys.platform == "win32", "Windows Raw Input")
class DeviceTests(unittest.TestCase):
    def test_filter_and_repeat(self):
        events = []
        reader = raw.Listener.__new__(raw.Listener)
        reader.match = "VID_1915&PID_1025&"
        reader.devices, reader.held, reader.emit = {}, set(), events.append

        def info(device, command, name, count):
            name.value = "HID#" + (reader.match if device == 2 else "VID_046D&PID_C534&") + "MI_02"

        def read(packet, command, buf, size, offset):
            device, kind, flags, key = packet
            header = raw.Header.from_buffer(buf)
            header.device, header.type = device, kind
            if kind:
                struct.pack_into("<H2xH", buf, offset+2, flags, key)
            else:
                struct.pack_into("<H", buf, offset+4, flags)
            return offset + 16

        with patch.object(raw, "read", read), patch.object(raw, "info", info):
            for device in (1, 2):
                for flags in (0, 0, 1, 0, 1):
                    reader.input((device, 1, flags, 37))
                reader.input((device, 1, 0, 175))
                reader.input((device, 0, 1, 0))
                reader.input((device, 0, 2, 0))
        self.assertEqual(events, ["key:37", "key:37", "mouse:1"])
