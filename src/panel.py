"""G10S desktop editor and main-thread action dispatcher."""
import os
import queue
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

from remote import BUTTONS, DEFAULTS, PROFILES, MODS, KEYS, Remote
from raw_input import Listener

BG, INK, MUTED = "#f1f4f8", "#102942", "#51647b"
BLUE, TEAL = "#08685f", "#007864"
KINDS = {"保留原功能": "none", "键盘快捷键": "keys", "网页": "url", "程序或文件": "path", "文件夹": "path"}


class Panel:
    def __init__(self, app, hidden):
        self.app = app
        self.exclusive = None
        dedicated = app.EXCLUSIVE
        self.root = r = tk.Tk()
        r.title("G10S Remote Plus  ·  飞鼠助手")
        from PIL import ImageTk
        from brand import icon
        self.logo = ImageTk.PhotoImage(icon(36))
        r.iconphoto(True, self.logo)
        r.configure(bg=BG)
        if r.winfo_screenheight() < 750:
            r.tk.call("tk", "scaling", 1.1)
        r.protocol("WM_DELETE_WINDOW", self.hide)
        r.option_add("*Font", ("Microsoft YaHei UI", 10))
        r.option_add("*TCombobox*Listbox.font", ("Microsoft YaHei UI", 10))
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", padding=6, fieldbackground="white", arrowsize=14, bordercolor="#d2dce5")
        style.map("TCombobox", fieldbackground=[("readonly","white")], background=[("readonly","#edf3f6")])
        style.configure("TEntry", padding=7)
        self.queue = app.panel_events
        self.path = Path(app.DATA_DIR) / "remote.json"
        try:
            self.remote = Remote(self.path)
        except Exception as exc:
            app.log(f"配置读取失败: {exc}")
            self.remote = Remote(self.path.with_name("remote-recovery.json"))
            messagebox.showwarning("配置异常", "原配置保留，本次使用 remote-recovery.json")
        self.selected = "back"
        self.pending = None
        self.learning = self.recording = False
        self.status = tk.StringVar(value="等待接收器")
        self.signal = tk.StringVar(value="按下飞鼠按键，可查看信号")
        self.note = tk.StringVar()
        self.profile = tk.StringVar(value=self.remote.data["profile"])
        self.kind = tk.StringVar()
        self.value = tk.StringVar()
        self.voice = tk.StringVar(value="Windows 听写" if app.is_winh() else "微信输入法")
        self.last = {}
        head = tk.Frame(r, bg=BG)
        head.pack(fill="x", padx=24, pady=(16,12))
        tk.Label(head, image=self.logo, bg=BG).pack(side="left", padx=(0,8))
        self.label(head, "G10S Remote Plus", 16, INK, True).pack(side="left")
        self.btn(head, "驱动工具", self.driver).pack(side="right", padx=(12,0))
        self.label(head, self.status, 10, TEAL, True).pack(side="right")
        body = tk.Frame(r, bg=BG)
        body.pack(padx=24, fill="both", expand=True)
        self.canvas = tk.Canvas(body, width=286, height=546, bg="#102942", highlightthickness=0)
        self.canvas.pack(side="left", fill="y")
        box = tk.Frame(body, bg="white", padx=22, pady=16)
        box.pack(side="left", padx=(14,0), fill="both", expand=True)
        row = tk.Frame(box, bg="white")
        row.pack(fill="x")
        self.label(row, "使用场景", 10, MUTED).pack(side="left")
        self.combo(row, self.profile, PROFILES, self.switch, 12).pack(side="left", padx=10)
        menu = tk.Menubutton(row, text="场景工具  ▾", bg="#e3f5ef", fg=BLUE, padx=12, pady=6, cursor="hand2")
        options = tk.Menu(menu, tearoff=False)
        menu.configure(menu=options)
        menu.pack(side="right")
        options.add_command(label="应用当前场景预设…", command=lambda:self.transfer("preset"))
        options.add_command(label="导入快捷键…", command=lambda:self.transfer("import"))
        options.add_command(label="导出快捷键…", command=lambda:self.transfer("export"))
        options.add_separator()
        options.add_command(label="重置当前场景…", command=self.reset)
        ttk.Separator(box).pack(fill="x", pady=12)
        self.title = self.label(box, "", 15, INK, True)
        self.title.pack(anchor="w")
        self.code = self.label(box, "", 10, MUTED)
        self.code.pack(anchor="w", pady=(3,7))
        row = tk.Frame(box, bg="white")
        row.pack(fill="x")
        self.learn = self.btn(row, "学习按键", self.listen)
        self.learn.pack(side="left")
        self.btn(row, "恢复此键", self.clear).pack(side="left", padx=6)
        self.label(box, "替换动作" if dedicated else "附加动作", 10, MUTED).pack(anchor="w", pady=(12,4))
        self.combo(box, self.kind, list(KINDS), self.mode).pack(fill="x")
        row = tk.Frame(box, bg="white")
        row.pack(fill="x", pady=7)
        self.entry = ttk.Entry(row, textvariable=self.value, width=32)
        self.entry.pack(side="left", expand=True, fill="x")
        self.pick = self.btn(row, "录制", self.choose)
        self.pick.pack(side="left", padx=(6,0))
        self.hint = self.label(box, "", 9, MUTED)
        self.hint.pack(anchor="w")
        self.btn(box, "保存当前按键", self.save, BLUE).pack(fill="x", pady=(12,6))
        self.label(box, self.note, 9, TEAL).pack(anchor="w")
        ttk.Separator(box).pack(fill="x", pady=10)
        row = tk.Frame(box, bg="white")
        row.pack(fill="x")
        self.label(row, "语音输入", 10, MUTED).pack(side="left")
        self.combo(row, self.voice, ["微信输入法","Windows 听写"], self.change_voice, 15).pack(side="right")
        self.label(box, "短按麦克风开始，再按停止，也可等静音自动结束。", 9, MUTED).pack(anchor="w", pady=(6,0))
        self.label(r, self.signal, 10, INK, True).pack(anchor="w", padx=24, pady=(9,2))
        self.label(r, "独占模式下已配置的按键只执行新动作。关闭窗口保留托盘，退出程序会暂停飞鼠。" if dedicated else "切到其他窗口后附加动作生效，原按键功能仍保留。关闭窗口后继续在托盘运行。", 9, MUTED).pack(anchor="w", padx=24, pady=(0,12))
        r.bind("<KeyPress>", self.record)
        self.select("back")
        r.update_idletasks()
        r.resizable(False, False)
        self.listener = None
        if dedicated:
            from exclusive import Exclusive
            self.exclusive = Exclusive(app, self)
        else:
            self.setup_listener(app)
        if hidden:
            r.withdraw()
        r.after(40, self.tick)

    def driver(self):
        if self.app._active.is_set():
            self.note.set("请先结束语音输入")
            return
        if not messagebox.askokcancel("驱动工具", "打开工具将退出 Plus。确认前不会修改驱动。操作完成或取消后请重新打开程序。"):
            return
        try:
            from driver_ui import launch
            launch()
            self.app._quit.set()
        except Exception as exc:
            messagebox.showerror("无法打开",str(exc))

    def setup_listener(self, app):
        r = self.root
        try:
            self.listener = Listener(r.winfo_id(), self.queue.put, app.log, app.VID, app.PID)
            app.log("Raw Input 已注册")
        except Exception as exc:
            app.log(f"Raw Input 不可用: {exc}")
            self.signal.set("键鼠监听不可用，仍可使用媒体键与语音")

    def label(self, parent, text, size, color, bold=False):
        args = {"textvariable": text} if isinstance(text, tk.Variable) else {"text": text}
        return tk.Label(parent, bg=parent["bg"], fg=color, anchor="w",
                        font=("Microsoft YaHei UI", size, "bold" if bold else "normal"), **args)

    def combo(self, parent, var, values, fn, width=22):
        c = ttk.Combobox(parent, state="readonly", textvariable=var, values=values, width=width)
        c.bind("<<ComboboxSelected>>", lambda e: fn())
        return c

    def btn(self, parent, title, fn, bg="#e3f5ef"):
        return tk.Button(parent, text=title, bg=bg, fg="white" if bg == BLUE else BLUE,
                         relief="flat", bd=0, padx=12, pady=6, cursor="hand2", command=fn)

    def draw(self):
        c = self.canvas
        c.delete("all")
        c.create_text(143, 24, text="G10S    ·    "+self.profile.get(), fill="#c1d2ed", font=("Microsoft YaHei UI", 11,"bold"))
        c.create_oval(44,106,242,304,outline="#58edb9",width=3)
        for key, x, y, title in [
            ("play",143,68,"播放 / 暂停"), ("up",143,145,"▲"), ("left",82,205,"◀"),
            ("ok",143,205,"OK"), ("right",204,205,"▶"), ("down",143,265,"▼"),
            ("back",81,336,"主页 / 返回"), ("menu",205,336,"菜单"),
            ("pageup",64,394,"页 ＋"), ("pagedown",64,446,"页 －"), ("plus",222,394,"音 ＋"),
            ("minus",222,446,"音 －"), ("del",92,501,"DEL"), ("mute",194,501,"静音")]:
            color = "#58edb9" if key == self.selected else "#25445d"
            if y in (145,205,265):
                c.create_oval(x-25,y-25,x+25,y+25,fill=color,outline="",tags=key)
            else:
                w = 58 if key=="play" else 53 if y==336 else 34
                c.create_line(x-w+20,y,x+w-20,y,width=40,capstyle="round",fill=color,tags=key)
            c.create_text(x,y,text=title,fill=INK if key == self.selected else "white",font=("Microsoft YaHei UI",10,"bold"),tags=key)
            if self.remote.action(key)[0] != "none":
                c.create_oval(x+14,y-17,x+21,y-10,fill="#ffa953",outline="",tags=key)
            c.tag_bind(key, "<Button-1>", lambda e,k=key: self.select(k))
        c.create_oval(114,391,172,449,fill="#bb4056",outline="")
        c.create_text(143,420,text="语音",fill="white")
        c.configure(cursor="hand2")

    def select(self, key):
        self.cancel()
        self.selected, self.pending = key, None
        self.title.configure(text=BUTTONS[key])
        learned = self.remote.data["codes"].get(key)
        self.code.configure(text="已学习   "+learned if learned else "预设   "+DEFAULTS[key]+"   ·   建议先学习确认")
        kind, value = self.remote.action(key)
        self.kind.set("文件夹" if kind=="path" and os.path.isdir(value) else next(k for k,v in KINDS.items() if v==kind))
        self.mode()
        self.value.set(value)
        self.note.set("橙色圆点标记已设置的按键")
        self.draw()

    def cancel(self):
        self.learning = self.recording = False
        self.learn.configure(text="学习按键")
        self.pick.configure(text="录制" if self.kind.get()=="键盘快捷键" else "选择")

    def mode(self):
        self.cancel()
        kind = KINDS[self.kind.get()]
        self.value.set("")
        self.entry.configure(state="disabled" if kind=="none" else "normal")
        self.pick.configure(state="disabled" if kind in ("none","url") else "normal")
        self.hint.configure(text={"none":"此键只执行系统原有操作", "url":"例如 https://chatgpt.com",
                                  "keys":"可录制或输入 Ctrl+C、Win+Shift+S、Enter 等",
                                  "path":"仅选择可信的本地目标，不支持命令行参数"}[kind])

    def listen(self):
        if self.learning:
            self.cancel()
            self.note.set("已取消")
            return
        self.cancel()
        self.learning = True
        self.deadline = time.monotonic()+10
        self.learn.configure(text="取消学习")
        self.note.set("请在 10 秒内按一次对应飞鼠键")

    def choose(self):
        if self.kind.get()=="键盘快捷键":
            if self.recording:
                self.cancel()
                self.note.set("已取消录制")
                return
            self.cancel()
            self.root.focus_set()
            self.recording = True
            self.pick.configure(text="取消")
            self.note.set("在键盘按组合键，系统保留热键请手动填写")
        else:
            path = filedialog.askdirectory() if self.kind.get()=="文件夹" else filedialog.askopenfilename()
            if path:
                self.value.set(path)

    def record(self, event):
        if not self.recording:
            return
        key = next((k for k,v in KEYS.items() if v==event.keycode), None)
        if key:
            mods = [k for k,v in MODS.items() if self.app.user32.GetAsyncKeyState(v) & 0x8000]
            self.value.set("+".join(mods+[key]))
            self.cancel()
            self.note.set("已录制，请保存")
        return "break"

    def save(self, reset=False):
        kind = KINDS[self.kind.get()]
        try:
            self.remote.save(self.profile.get(), self.selected, self.pending, kind, self.value.get().strip())
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc))
            return
        self.select(self.selected)
        self.note.set("已恢复" if reset else "已保存，立即生效")

    def clear(self):
        if messagebox.askyesno("恢复此键", "清除当前场景此动作，并移除所有场景共享的此键学习记录？"):
            self.pending = ""
            self.kind.set("保留原功能")
            self.mode()
            self.save(True)

    def switch(self, reset=False):
        try:
            self.remote.save(self.profile.get(), reset=reset)
        except Exception as exc:
            self.profile.set(self.remote.data["profile"])
            messagebox.showerror("切换失败", str(exc))
        self.select(self.selected)

    def transfer(self, mode):
        from profiles import PRESETS, merge, read_profile, export_profile
        profile = self.profile.get()
        filters = [("G10S 快捷键","*.json")]
        try:
            if mode == "export":
                path = filedialog.asksaveasfilename(defaultextension=".json",initialfile=profile+".json",filetypes=filters)
                if path:
                    export_profile(self.remote,path)
                    self.note.set("已导出快捷键，不含网址、本机路径和学习信号")
                return
            if mode == "preset":
                keys = PRESETS[profile]
            else:
                path = filedialog.askopenfilename(filetypes=filters)
                if not path:
                    return
                keys = read_profile(path)
            summary = "\n".join(f"{BUTTONS[k]}    →    {v}" for k,v in keys.items())
            if messagebox.askyesno("确认快捷键",f"仅覆盖「{profile}」下列按键，其他键不变。\n请确认每个快捷键的用途。\n\n{summary}",default="no"):
                merge(self.remote,keys)
                self.select(self.selected)
                self.note.set("已应用 "+str(len(keys))+" 个快捷键")
        except Exception as exc:
            messagebox.showerror("配置未应用",str(exc))

    def reset(self):
        if messagebox.askyesno("重置场景", "清除此场景的所有自定义动作？保留学习记录。"):
            self.switch(True)

    def change_voice(self):
        a = self.app
        if a._active.is_set():
            self.voice.set("Windows 听写" if a.is_winh() else "微信输入法")
            self.note.set("请先结束语音输入")
            return
        win = self.voice.get()=="Windows 听写"
        a.CONFIG.update(target="winh" if win else "wechat", trigger_keys=["win","h"] if win else ["ctrl","win"])
        a.save_config()
        self.note.set("语音模式已切换")

    def hide(self):
        self.cancel()
        self.root.withdraw()

    def event(self, code, exclusive=False):
        if isinstance(code, tuple):
            self.exclusive.process(*code)
            return
        if code == "show":
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
            return
        if code in ("online", "offline"):
            self.status.set("●  接收器已连接" if code=="online" else "○  等待接收器")
            return
        if code == "hid:207":
            self.signal.set("麦克风   ·   语音专用")
            return
        name = self.remote.resolve(code)
        self.signal.set("最近信号   "+code+"    /    "+BUTTONS.get(name, "未分配"))
        now = time.monotonic()
        if self.learning:
            self.last[code] = now
            self.pending = code
            self.cancel()
            self.code.configure(text="待保存   "+code)
            self.note.set("已捕获，保存后所有场景共用此信号")
            return True
        if exclusive:
            if self.remote.action(name)[0] == "none":
                return False
            if self.root.tk.call("focus", "-displayof", self.root._w) or self.recording or self.app._active.is_set():
                return True
            self.remote.run(code, self.app._send)
            return True
        if self.root.tk.call("focus", "-displayof", self.root._w) or self.recording or self.app._active.is_set() or now-self.last.get(code,0)<0.35:
            return
        self.last[code] = now
        self.remote.run(code, self.app._send)

    def tick(self):
        if self.app._quit.is_set():
            if self.exclusive:
                self.exclusive.close()
            if self.listener:
                self.listener.close()
            self.root.destroy()
            return
        if self.learning and time.monotonic()>self.deadline:
            self.cancel()
            self.note.set("未收到信号，请确认接收器已连接")
        for _ in range(60):
            try:
                self.event(self.queue.get_nowait())
            except queue.Empty:
                break
            except Exception as exc:
                self.app.log(f"动作失败: {exc}")
                self.note.set("动作失败，请查看日志")
        self.root.after(8 if self.exclusive else 40, self.tick)
