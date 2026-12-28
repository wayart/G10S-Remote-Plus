"""Share shortcuts only. Never import executable paths or machine-specific codes."""
import json
from pathlib import Path
from remote import BUTTONS, shortcut

PRESETS = {
    "日常": {"menu":"Win+Shift+S","left":"Ctrl+C","right":"Ctrl+V","back":"Ctrl+Z"},
    "AI 对话": {"menu":"Win+Shift+S","pageup":"Ctrl+Shift+Tab","pagedown":"Ctrl+Tab","back":"Esc"},
    "影音": {"left":"Prev","right":"Next","menu":"F11","back":"Esc"},
    "演示": {"menu":"F5","back":"Esc","left":"PageUp","right":"PageDown"},
}


def checked(bindings):
    if not isinstance(bindings, dict) or not bindings:
        raise ValueError("没有可用快捷键")
    result = {}
    for name, value in bindings.items():
        if name not in BUTTONS or not isinstance(value,str):
            raise ValueError("只接受已知按键和键盘快捷键")
        shortcut(value)
        result[name] = value
    return result


def read_profile(path):
    source = Path(path)
    if source.stat().st_size > 32768:
        raise ValueError("配置文件过大")
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    if not isinstance(data,dict) or set(data) != {"format","keys"} or data["format"]!="G10S-keys-v1":
        raise ValueError("请选择 Plus 导出的快捷键配置")
    return checked(data["keys"])


def export_profile(remote, path):
    keys = {name:v for name in BUTTONS for k,v in [remote.action(name)] if k=="keys"}
    data = {"format":"G10S-keys-v1","keys":checked(keys)}
    if Path(path).resolve().parent == remote.path.resolve().parent:
        raise ValueError("请导出到个人文档等其他目录，避免覆盖运行配置")
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2), encoding="utf-8")


def merge(remote, bindings):
    data = json.loads(json.dumps(remote.data))
    actions = data["actions"].setdefault(data["profile"], {})
    actions.update({k:["keys",v] for k,v in checked(bindings).items()})
    remote.persist(data)
