"""G10S exclusive transport. Never consume events from Windows' other devices."""
import threading

from receiver import MEDIA, Router
from winusb_remote import Pipe

MOUSE = {1:(2,4,0), 4:(8,16,0), 16:(32,64,0), 64:(128,256,1), 256:(128,256,2)}


def native(app, code, down):
    source, number = code.split(":")
    n = int(number)
    if source == "mouse":
        press, release, data = MOUSE[n]
        app.user32.mouse_event(press if down else release,0,0,data,0)
    else:
        key = MEDIA.get(n) if source == "hid" else n
        if key:
            app._send((key, not down))


def move(app, x, y, wheel, horizontal):
    if x or y:
        app.user32.mouse_event(1,x,y,0,0)
    if wheel:
        app.user32.mouse_event(0x800,0,0,120*wheel,0)
    if horizontal:
        app.user32.mouse_event(0x1000,0,0,120*horizontal,0)


def listen(app, port):
    last_error = None
    while not app._quit.is_set():
        try:
            with Pipe(port) as pipe:
                app.log(f"WinUSB MI_0{port} 已连接")
                last_error = None
                app.panel_events.put((port, True))
                while not app._quit.is_set():
                    data = pipe.read()
                    if data:
                        app.panel_events.put((port, data))
        except Exception as exc:
            if str(exc) != last_error:
                app.log(f"WinUSB MI_0{port}: {exc}")
                last_error = str(exc)
        finally:
            app.panel_events.put((port, False))
        app._quit.wait(1)


class Exclusive:
    def __init__(self, app, panel):
        self.app = app
        self.panel = panel
        self.online = set()
        self.router = Router(self.replace,lambda *args:native(app,*args),lambda *args:move(app,*args))
        for port in (2,3):
            threading.Thread(target=listen,args=(app,port),daemon=True).start()

    def replace(self, code):
        if code == "hid:207":
            self.panel.event(code)
            if self.app._active.is_set():
                self.app.stop_dictation("key")
            else:
                self.app.start_dictation()
            return True
        return self.panel.event(code, exclusive=True)

    def process(self, port, data):
        if data is True:
            self.online.add(port)
        elif data is False:
            if port in self.online:
                self.router.release(port)
                if port == 3:
                    self.app.stop_dictation("disconnect")
                self.online.discard(port)
        else:
            self.router.report(port,data)
            return
        self.panel.status.set("●  独占替换已连接" if len(self.online)==2 else "○  等待独占接口")

    def close(self):
        for port in (2,3):
            self.router.release(port)
