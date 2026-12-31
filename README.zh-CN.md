# 桌面倒计时

**一个浮在所有窗口之上的极简倒计时。**

🌐 [English](README.md) | [简体中文](README.zh-CN.md)

![桌面倒计时](assets/preview-sunset-3.jpg)

![平台](https://img.shields.io/badge/platform-macOS%2012%2B-lightgrey)
![技术栈](https://img.shields.io/badge/built%20with-Python%20%2B%20PyObjC-blue)
![协议](https://img.shields.io/badge/license-MIT-green)

做演示、做饭、学习、番茄钟的时候，需要一眼就能看到的计时器？桌面倒计时把一张小巧的半透明倒计时卡片放在你 Mac 屏幕的最上层。点一下就开始，随手拖到任何位置——甚至可以盖住菜单栏。时间没到之前，它绝不碍事；时间一到，立刻提醒你。

无需账号、没有广告、不做统计、不联网。就是一个纯粹的倒计时。

## ✨ 亮点

- **始终可见，从不碍事** —— 卡片浮在所有窗口之上，还能盖住菜单栏和 Dock；透明度可从 100% 一路调到 20%。
- **一键控制** —— 点卡片就能开始、暂停、继续、重置，不用切窗口。
- **预设 + 自定义** —— 5 / 10 / 15 / 25 / 30 / 45 / 60 / 90 分钟预设，也可以按时 : 分 : 秒自由输入。
- **到点一定叫得醒你** —— 归零时卡片红色闪烁并播放提示音，停在 00:00，直到你手动重置。
- **大小随你调** —— 拖拽右下角即可缩放，数字自动跟着变大变小，尺寸会被记住。
- **原生轻量** —— 单个 Python 文件直接驱动原生 AppKit（PyObjC），不是 Electron，没有浏览器内核，没有后台服务。
- **天生隐私友好** —— 零网络代码、零账号、零埋点，一切都留在你的 Mac 上。
- **正常退出** —— Dock 图标右键 → 退出，或按 ⌘Q；鼠标悬停卡片也有 × / ⋯ 快捷按钮。

## 🎯 适合谁

- **番茄钟 / 深度工作** —— 屏幕角落挂一个 25 分钟专注计时，不需要一整套效率软件。
- **会议、演讲、直播** —— 需要瞥一眼就知道还剩多久的倒计时，演示时也一直可见。
- **学习考试** —— 给刷题、阅读、复习划分时间块。
- **极简主义者** —— 只想要一个计时器，就只给你一个计时器。

## 📦 安装

### 方式一：直接下载安装包

前往 [Releases](https://github.com/hengthinking/Desktop-Countdown-Timer/releases/latest) 下载最新版 `Desktop-Countdown-v0.2.1.zip`。

解压后把 `桌面倒计时.app` 拖进「应用程序」即可运行。Universal 通用二进制，Apple Silicon 和 Intel Mac 都能用。

> **首次打开提示**：应用没有 Apple 开发者签名/公证，macOS 第一次会拦截。请到「系统设置 → 隐私与安全性」，往下找到并点击「仍要打开」（旧版系统：右键点击应用 → 打开）。只需操作一次。

### 方式二：让 AI 编程助手帮你装

把这个仓库地址发给你的 AI 助手（Claude Code、Codex 等），说一声 **「安装这个」**。它会自动克隆、构建并把 App 放进 `/Applications`，大约两分钟。

```
https://github.com/hengthinking/Desktop-Countdown-Timer
```

### 方式三：从源码构建

需要 macOS 12+ 和 Python 3.9+（系统自带的 Python 即可）。

```bash
git clone https://github.com/hengthinking/Desktop-Countdown-Timer.git
cd Desktop-Countdown-Timer

python3 -m venv venv
./venv/bin/pip install -r requirements.txt

# 构建 .app
./venv/bin/python setup.py py2app

# 安装
ditto "dist/桌面倒计时.app" "/Applications/桌面倒计时.app"
```

### 方式四：不打包，直接运行源码

```bash
./venv/bin/python sleep_timer.py
```

## 🖱 使用

| 操作 | 效果 |
|---|---|
| 单击卡片 | 开始 / 暂停 / 继续 / 重置 |
| 拖动卡片 | 移到任意位置，包括盖住菜单栏 |
| 拖右下角 | 缩放卡片，数字自动适配大小 |
| 悬停卡片 | 浮出 ×（退出）和 ⋯（菜单）按钮 |
| 右键卡片 | 选择时长、自定义时长、透明度、始终置顶、退出 |
| 右键 Dock 图标 → 退出 | 退出（也可以按 ⌘Q） |

### 右键菜单

- **倒计时时长** —— 5 到 90 分钟预设
- **自定义…** —— 按 时 : 分 : 秒 输入
- **暂停 / 继续**、**重置**
- **透明度** —— 100%、80%、70%、50%、40%、20%
- **始终置顶** —— 默认开启
- **退出**

## 🔄 使用节奏

```
选一个时长
  → 点一下卡片开始
  → 拖到你想放的位置
  → 归零时：红色闪烁 + 提示音，停在 00:00
  → 点一下重置，再来一轮
```

## 🛠 技术实现

| 部分 | 实现 |
|---|---|
| 界面 | PyObjC 调用原生 AppKit，不是 Electron |
| 绘制 | 自绘 `NSView`：圆角卡片、时间数字、悬停按钮 |
| 窗口 | 无边框 `NSWindow`，普通前台应用（Dock 图标可右键退出） |
| 偏好存储 | `NSUserDefaults` —— 尺寸、时长、透明度、置顶 |
| 打包 | py2app |
| 源码 | 单文件：[`sleep_timer.py`](sleep_timer.py) |

## ❓ 常见问题

**会把数据传到网上吗？**
不会。项目里没有任何网络代码——没有账号、没有统计、没有更新检查。

**为什么 Dock 里有图标？**
这样它才像一个正常的 Mac 应用：可以右键 Dock 图标选「退出」，也可以按 ⌘Q。倒计时卡片本身仍然是无边框悬浮的。

**设置保存在哪里？**
`~/Library/Preferences/com.yourname.desktop-timer.plist`（`NSUserDefaults`）：上次时长、透明度、始终置顶、窗口尺寸。

**应用没有签名，macOS 会拦吗？**
下载后首次打开会拦：应用未经过 Apple 公证，Gatekeeper 会要求确认。请到「系统设置 → 隐私与安全性」点「仍要打开」（旧版系统：右键点击应用 → 打开），只需操作一次。

**能改外观吗？**
可以——配色、圆角、字体、预设时长都是 [`sleep_timer.py`](sleep_timer.py) 顶部的常量，改完重新打包即可。

## 🤝 贡献

欢迎提 Issue 和 PR。目标是保持小而原生、运行时零外部依赖——如果一个功能塞不进一个可读的单文件，它大概率应该单独做一个应用。

## 📄 开源协议

[MIT](LICENSE) © hengthinking

## 🙏 致谢

灵感来自 [Joanna-Beauty/Desktop-Countdown-Timer](https://github.com/Joanna-Beauty/Desktop-Countdown-Timer)（一个 Tkinter 实现的早期版本）。本项目是独立使用原生 AppKit（PyObjC）重写的版本，重新设计了悬浮卡片与自定义菜单，支持 Dock 右键退出，并完善了打包流程。
