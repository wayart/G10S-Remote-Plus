"""Device-specific additional actions. Never execute command lines."""
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

PROFILES = ("日常", "AI 对话", "影音", "演示")
BUTTONS = {
    "play": "播放 / 暂停", "up": "上", "left": "左", "ok": "确认",
    "right": "右", "down": "下", "back": "主页 / 返回",
    "menu": "菜单", "pageup": "向上翻页", "pagedown": "向下翻页",
    "plus": "音量加", "minus": "音量减", "del": "删除", "mute": "静音",
}
DEFAULTS = dict(play="hid:205", up="key:38", down="key:40", left="key:37",
                right="key:39", ok="key:13", back="hid:548",
                menu="key:93", pageup="key:33", pagedown="key:34",
                plus="hid:233", minus="hid:234", mute="hid:226", del_="key:8")
DEFAULTS["del"] = DEFAULTS.pop("del_")
MODS = {"Ctrl": 17, "Alt": 18, "Shift": 16, "Win": 91}
KEYS = {k: ord(k) for k in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
KEYS.update({f"F{i}": 111+i for i in range(1, 25)})
KEYS.update(Enter=13, Space=32, Tab=9, Esc=27, Backspace=8, Delete=46,
            Left=37, Up=38, Right=39, Down=40, Home=36, End=35,
            PageUp=33, PageDown=34, Insert=45, PlayPause=179, Next=176, Prev=177)


def shortcut(value):
    *mods, key = value.split("+")
    if key not in KEYS or len(set(mods)) != len(mods) or not set(mods) <= MODS.keys():
        raise ValueError("请使用修饰键和一个字母、数字、功能键或导航键")
    return [MODS[m] for m in mods] + [KEYS[key]]


def validate(kind, value):
    if kind == "keys":
        shortcut(value)
    elif kind == "url":
        url = urlsplit(value)
        if url.scheme not in ("http", "https") or not url.hostname or any(c.isspace() for c in value):
            raise ValueError("请填写完整的 http 或 https 网址")
    elif kind == "path":
        if not Path(value).is_absolute() or not Path(value).exists():
            raise ValueError("请选择存在的文件或文件夹")
    elif kind != "none" or value:
        raise ValueError("不支持的动作")


class Remote:
    def __init__(self, path):
        self.path = Path(path)
        self.data = dict(profile=PROFILES[0], codes={}, actions={})
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data["profile"] not in PROFILES:
                raise ValueError("无效场景")
            # Both labels refer to one physical key. Prefer the old Back binding.
            for items in [data["codes"], *data["actions"].values()]:
                if "home" in items:
                    items.setdefault("back", items.pop("home"))
            for name, code in data["codes"].items():
                self.check_code(name, code, data["codes"])
            for profile, items in data["actions"].items():
                if profile not in PROFILES:
                    raise ValueError("无效场景")
                for name, (kind, value) in items.items():
                    if name not in BUTTONS or not isinstance(value, str) or kind not in ("keys","url","path"):
                        raise ValueError("无效配置")
            self.data = data

    @staticmethod
    def check_code(name, code, codes):
        if name not in BUTTONS or not re.fullmatch(r"(key|hid|mouse):[1-9]\d{0,4}", code) or code == "hid:207":
            raise ValueError("此信号不可绑定")
        for other, existing in codes.items():
            if name != other and code == existing:
                raise ValueError("已由「" + BUTTONS[other] + "」学习，请先清除该键")

    def resolve(self, code):
        codes = self.data["codes"]
        if code in ("hid:547", "hid:548") and code not in codes.values():
            if codes.get("back", code) in ("hid:547", "hid:548"):
                return "back"
        for source in (codes, DEFAULTS):
            for name, signal in source.items():
                if signal == code and codes.get(name, code) == code:
                    return name

    def action(self, name):
        data = self.data
        return data["actions"].get(data["profile"], {}).get(name, ("none", ""))

    def save(self, profile, name=None, code=None, kind="none", value="", reset=False):
        if profile not in PROFILES:
            raise ValueError("无效场景")
        data = json.loads(json.dumps(self.data))
        data["profile"] = profile
        if reset:
            data["actions"].pop(profile, None)
        if name is not None:
            if name not in BUTTONS:
                raise ValueError("无效按键")
            if code:
                self.check_code(name, code, data["codes"])
                data["codes"][name] = code
            elif code == "":
                data["codes"].pop(name, None)
            validate(kind, value)
            items = data["actions"].setdefault(profile, {})
            if kind == "none":
                items.pop(name, None)
            else:
                items[name] = [kind, value]
        self.persist(data)

    def persist(self, data):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.path)
        self.data = data

    def run(self, code, send):
        kind, value = self.action(self.resolve(code))
        validate(kind, value)
        if kind == "keys":
            keys = shortcut(value)
            send(*[(v, False) for v in keys], *[(v, True) for v in reversed(keys)])
        elif kind in ("url", "path"):
            os.startfile(value)
