"""Run explicitly on a Windows desktop. No key injection or real config changes."""
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import g10s_voice as app
from panel import Panel

with tempfile.TemporaryDirectory() as tmp:
    app.DATA_DIR = tmp
    app.LOG_PATH = str(Path(tmp) / "test.log")
    app.CONFIG_PATH = str(Path(tmp) / "config.json")
    app.VERBOSE = True
    p = Panel(app, False)
    r = p.root
    assert p.listener
    r.update()
    print("window", r.winfo_width(), r.winfo_height(), r.winfo_screenheight())
    p.event("online")
    if "--preview" in sys.argv:
        from PIL import ImageGrab
        from profiles import merge, PRESETS
        import ctypes
        p.profile.set("AI 对话")
        p.switch()
        merge(p.remote,PRESETS["AI 对话"])
        p.select("menu")
        r.update()
        time.sleep(.4)
        handle = ctypes.windll.user32.GetParent(r.winfo_id())
        ImageGrab.grab(window=handle).save("assets/panel.png")
        p.profile.set("日常")
        p.switch()
    p.select("menu")
    p.listen()
    p.event("hid:300")
    p.kind.set("键盘快捷键")
    p.mode()
    p.choose()
    p.record(SimpleNamespace(keycode=65))
    assert p.value.get() == "A"
    p.save()
    assert p.remote.action("menu") == ["keys","A"]
    p.profile.set("影音")
    p.switch()
    assert p.remote.action("menu")[0] == "none"
    p.voice.set("微信输入法")
    p.change_voice()
    assert app.CONFIG["trigger_keys"] == ["ctrl","win"]
    p.hide()
    r.update()
    assert r.state()=="withdrawn"
    from receiver import Router
    from unittest.mock import patch
    forwarded = []
    router = Router(lambda code:p.event(code, exclusive=True),
                    lambda *args:forwarded.append(args), lambda *args:None)
    p.remote.save("影音", "back", None, "keys", "A")
    with patch.object(app, "_send") as send:
        for pkt in ([2,36,2],[2,36,2],[2,0,0]):
            router.report(3,bytes(pkt))
        send.assert_called_once_with((65,False),(65,True))
        assert not forwarded
        p.remote.save("影音", "back")
        for pkt in ([2,36,2],[2,0,0]):
            router.report(3,bytes(pkt))
        assert forwarded == [("hid:548", True), ("hid:548", False)]
    p.event("show")
    r.update()
    assert r.state()=="normal"
    app._quit.set()
    r.after(1000, r.quit)
    r.mainloop()
    print("UI smoke passed")
