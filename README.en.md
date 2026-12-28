# G10S Remote Plus

[Windows x64 beta](https://github.com/wayart/G10S-Remote-Plus/releases) · [中文](README.md)

Use an XING WEI G10S receiver (1915:1025) to trigger Windows voice typing or WeType. Learn button signals, record shortcuts and switch among four profiles. The interface is in Chinese.

![Remote panel](assets/panel.png)

Exit the original voice bridge before running Plus. Verify the unsigned executable against SHA256SUMS.txt. Double-click to install with login startup or run `G10SRemotePlus.exe --panel` for a portable session. Choose a voice provider, focus a text box and tap the microphone button.

Standard mode adds actions without suppressing native input. For matching hardware only, the optional driver tool switches MI_02 and MI_03 to WinUSB. Mapped presses are replaced. Keep a spare keyboard and mouse. The remote will pause when Plus exits. Restore HID through the driver tool before uninstalling. Reopen Plus after switching. See the [illustrated guide](docs/panel.md).

Tested on Windows 10 x64. Windows 11, other firmware and full installer and driver round trips still need testing.

Based on [Magicjuju/g10s-voice-bridge](https://github.com/Magicjuju/g10s-voice-bridge). [MIT license](LICENSE).
