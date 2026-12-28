<img src="assets/g10s.png" width="76" alt="G10S Remote Plus">

# G10S Remote Plus · 飞鼠助手

用 G10S 的麦克风键启动微信输入法或 Windows 听写。把菜单键设为截图、左右键设为切歌，或用翻页键切换浏览器标签。

[下载 Windows x64 预览版](https://github.com/wayart/G10S-Remote-Plus/releases) · [图文指南](docs/panel.md) · [English](README.en.md)

![控制台示例，AI 对话场景中的截图快捷键](assets/panel.png)

## 从这里开始

1. 插入 XING WEI 接收器（VID 1915 / PID 1025），从托盘退出旧语音桥。两个版本不能同时运行，请只保留一个登录自启项。
2. 下载 G10SRemotePlus.exe，核对发布页的 SHA256SUMS.txt。预览版未签名。双击确认安装到当前用户目录，默认登录自启。也可以用 `G10SRemotePlus.exe --panel` 直接试用。
3. 在面板中选择语音方式。先确认 Ctrl+Win 能调用微信输入法，或 Win+H 能正常听写。点击输入框，短按麦克风，说完停顿约 1.8 秒即可。识别由所选输入法或系统完成，可能需要联网。
4. 选择场景和按键，学习实物信号，录制快捷键并保存。切到目标程序试用。「场景工具」可预览预设、导入和导出快捷键。

| 模式 | 按键表现 | 退出程序后 |
| --- | --- | --- |
| 普通（默认） | 自定义动作与原功能都可能触发 | 系统继续处理原按键 |
| 独占（可选） | 映射键只执行新动作，常用未映射键由程序转发 | 飞鼠会暂停，需重新打开程序或恢复 HID |

**独占模式会更改接收器的两个 USB 接口驱动。** 仅在型号和报告格式匹配、有备用键鼠时使用。右上角「驱动工具」需要管理员确认。先读[启用与恢复](docs/panel.md)，卸载前先恢复 HID。切换驱动不会改动麦克风接口。

## 测试范围

1.3.0-beta.1 在 Windows 10 x64 通过单元测试、界面回放和打包自检。已在一台接收器上验证底层双接口连接和单接口恢复。新版安装卸载全流程、驱动工具完整往返、Windows 11 和其他固件仍待实测。

## 开发

Windows x64、Python 3.13（含 Tk）。在项目目录运行以下 PowerShell 命令。

```powershell
python -m pip install hidapi sounddevice numpy pystray pillow pyinstaller
python -m unittest discover -s tests
python tests/ui_smoke.py
python src/g10s_voice.py
.\build.ps1
.\dist\G10SRemotePlus.exe --self-check
```

## 来源

本项目基于 [Magicjuju/g10s-voice-bridge](https://github.com/Magicjuju/g10s-voice-bridge) 开发，保留上游 [MIT 许可证](LICENSE) 和[协议笔记](docs/protocol.md)。Plus 增加图形控制台、场景管理和可选的按键替换，由 wayart 独立维护。
