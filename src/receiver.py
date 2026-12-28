"""Decode only the 1915:1025 receiver's two dedicated interrupt endpoints."""
import struct

# USB HID keyboard usages -> Windows virtual keys
KEYS = {4+i: 65+i for i in range(26)}
KEYS.update({30+i: ord(k) for i, k in enumerate("1234567890")})
KEYS.update({58+i: 112+i for i in range(12)})
KEYS.update({40:13, 41:27, 42:8, 43:9, 44:32, 73:45, 74:36, 75:33,
             76:46, 77:35, 78:34, 79:39, 80:37, 81:40, 82:38, 101:93})
MODS = (162,160,164,91,163,161,165,92)
MEDIA = {0xCD:179, 0xB5:176, 0xB6:177, 0xB7:178, 0xE2:173, 0xE9:175,
         0xEA:174, 0x223:172, 0x224:166, 0x225:167, 0x40:93, 0x41:13,
         0x42:38, 0x43:40, 0x44:37, 0x45:39, 0x221:170}


def decode(interface, packet):
    """Return (channel, pressed signals, relative motion) or None for unrelated reports."""
    if interface == 2 and len(packet) == 8:
        if any(k in (1,2,3) for k in packet[2:]):
            return None
        keys = [m for i,m in enumerate(MODS) if packet[0] & (1<<i)]
        keys.extend(KEYS[k] for k in packet[2:] if k in KEYS)
        return "keyboard", tuple(f"key:{v}" for v in dict.fromkeys(keys)), ()
    if interface == 3 and len(packet) >= 3 and packet[0] == 2:
        usage = int.from_bytes(packet[1:3], "little")
        return "media", (f"hid:{usage}",) if usage else (), ()
    if interface == 3 and len(packet) >= 6 and packet[0] == 1:
        buttons = tuple(f"mouse:{1<<(2*i)}" for i in range(5) if packet[1] & (1<<i))
        return "mouse", buttons, struct.unpack_from("bbbb", packet, 2)
    return None


class Router:
    """Each press is either replaced or forwarded. Pin the decision until release."""
    def __init__(self, replace, forward, move):
        self.replace, self.forward, self.move = replace, forward, move
        self.held = {}

    def report(self, interface, packet):
        decoded = decode(interface, packet)
        if decoded is None:
            return
        channel, signals, motion = decoded
        if motion and any(motion):
            self.move(*motion)
        held = self.held.setdefault(channel, {})
        for code in reversed(tuple(held)):
            if code not in signals and held.pop(code):
                self.forward(code, False)
        for code in signals:
            if code not in held:
                held[code] = False
                if not self.replace(code):
                    held[code] = True
                    self.forward(code, True)

    def release(self, interface):
        for channel in (("keyboard",) if interface == 2 else ("mouse", "media")):
            for code, native in reversed(list(self.held.pop(channel, {}).items())):
                if native:
                    self.forward(code, False)
