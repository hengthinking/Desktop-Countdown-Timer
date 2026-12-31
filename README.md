# Desktop Countdown

**A tiny countdown that floats above everything on your Mac.**

🌐 [English](README.md) | [简体中文](README.zh-CN.md)

![Desktop Countdown](assets/preview-sunset-3.jpg)

![Platform](https://img.shields.io/badge/platform-macOS%2012%2B-lightgrey)
![Built with](https://img.shields.io/badge/built%20with-Python%20%2B%20PyObjC-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Need a timer you can actually see while presenting, cooking, studying, or deep in a Pomodoro session? Desktop Countdown puts a compact, translucent countdown card on top of everything else on your Mac. One click to start. Drag it wherever you want — even over the menu bar. It stays out of your way until time is up.

No account, no ads, no analytics, no network. Just a countdown.

## ✨ Highlights

- **Always in view, never in the way** — the card floats above all windows and can sit on top of the menu bar and Dock; tune its opacity from 100% down to 20%.
- **One-click control** — click the card to start, pause, resume, or reset. No need to switch windows.
- **Presets and custom time** — 5 / 10 / 15 / 25 / 30 / 45 / 60 / 90 minutes, or enter hours : minutes : seconds.
- **Gets loud when it matters** — at 00:00 the card flashes red and plays a chime, then waits at 00:00 until you reset it.
- **Made to fit your screen** — drag the bottom-right corner to resize; the digits scale automatically and the size is remembered.
- **Genuinely native and lightweight** — one small Python file driving native AppKit through PyObjC. No Electron, no browser engine, no background services.
- **Private by design** — zero network code, zero accounts, zero telemetry. Everything stays on your Mac.
- **Quits the normal way** — right-click the Dock icon → Quit, or press ⌘Q; hover × / ⋯ on the card when you're in a hurry.

## 🎯 Who is it for

- **Pomodoro and deep work** — keep a 25-minute focus block in the corner without a full productivity suite.
- **Meetings, talks, and live streams** — a glanceable countdown that stays visible while you present.
- **Study and exams** — time-box practice sets, reading, or revision.
- **Minimalists** — if you just want a timer, you get a timer.

## 📦 Install

### Option 1: Download the app

Grab the latest release: **[Download Desktop-Countdown-v0.2.1.zip](https://github.com/hengthinking/Desktop-Countdown-Timer/releases/latest)**

Unzip it, drag `桌面倒计时.app` into `/Applications`, and run it. Universal build — works on both Apple Silicon and Intel Macs.

> **First launch on another Mac:** the app is unsigned (no paid Apple Developer certificate), so macOS Gatekeeper will block it the first time. Open **System Settings → Privacy & Security**, scroll down and click **Open Anyway** (on older macOS: right-click the app → **Open**). You only need to do this once.

### Option 2: Let your AI coding agent do it

Send your coding agent (Claude Code, Codex, etc.) this repo URL and say **"install this"**. It will clone, build, and put the app in `/Applications` — about two minutes.

```
https://github.com/hengthinking/Desktop-Countdown-Timer
```

### Option 3: Build from source

Requires macOS 12+ and Python 3.9+ (the system Python works).

```bash
git clone https://github.com/hengthinking/Desktop-Countdown-Timer.git
cd Desktop-Countdown-Timer

python3 -m venv venv
./venv/bin/pip install -r requirements.txt

# build the .app
./venv/bin/python setup.py py2app

# install
ditto "dist/桌面倒计时.app" "/Applications/桌面倒计时.app"
```

### Option 4: Run straight from source

No packaging needed:

```bash
./venv/bin/python sleep_timer.py
```

## 🖱 Use it

| Action | What happens |
|---|---|
| Click the card | Start / pause / resume / reset |
| Drag the card | Move it anywhere, including over the menu bar |
| Drag the bottom-right corner | Resize — the digits scale with the card |
| Hover the card | Reveals the × (quit) and ⋯ (menu) buttons |
| Right-click the card | Duration, custom time, opacity, always-on-top, quit |
| Right-click the Dock icon → Quit | Quit (⌘Q works too) |

### Right-click menu

- **Duration** — 5 to 90 minute presets
- **Custom…** — enter hours : minutes : seconds
- **Pause / Resume**, **Reset**
- **Opacity** — 100%, 80%, 70%, 50%, 40%, 20%
- **Always on top** — on by default
- **Quit**

## 🔄 How it feels

```
Pick a duration
  → click the card to start
  → drag it wherever you want
  → at zero: red flash + chime, stays at 00:00
  → click to reset and go again
```

## 🛠 Under the hood

| What | How |
|---|---|
| UI | Native AppKit via PyObjC — not Electron |
| Drawing | Custom `NSView`: rounded card, digits, hover buttons |
| Window | Borderless `NSWindow`, regular foreground app (Dock icon with Quit) |
| Persistence | `NSUserDefaults` — size, duration, opacity, always-on-top |
| Packaging | py2app |
| Source | One file: [`sleep_timer.py`](sleep_timer.py) |

## ❓ FAQ

**Does it send anything over the network?**
No. There is no networking code at all — no accounts, no analytics, no update checks.

**Why does it show a Dock icon?**
So it behaves like a normal Mac app: right-click the Dock icon to choose Quit, or press ⌘Q. The countdown card itself stays borderless and floating.

**Where are my settings stored?**
In `~/Library/Preferences/com.yourname.desktop-timer.plist` (`NSUserDefaults`): last duration, opacity, always-on-top, and window size.

**The app is unsigned — will macOS block it?**
On the first launch after downloading, yes: macOS Gatekeeper asks for confirmation because the app isn't notarized by Apple. Go to **System Settings → Privacy & Security** and click **Open Anyway** (on older macOS: right-click the app → Open). You only need to do this once.

**Can I change the look?**
Yes — colors, radii, fonts, and preset durations are constants at the top of [`sleep_timer.py`](sleep_timer.py). Edit, rebuild, done.

## 🤝 Contributing

Issues and pull requests are welcome. The goal is to keep this small, native, and dependency-free at runtime — if a feature can't fit in a single readable file, it probably belongs in a separate app.

## 📄 License

[MIT](LICENSE) © hengthinking

## 🙏 Credits

Inspired by [Joanna-Beauty/Desktop-Countdown-Timer](https://github.com/Joanna-Beauty/Desktop-Countdown-Timer), an early Tkinter-based countdown. This project is an independent native AppKit (PyObjC) rewrite with a redesigned floating card, custom menu, Dock Quit support, and cleaner packaging.
