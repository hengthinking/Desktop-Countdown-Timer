#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
桌面倒计时 — macOS 原生悬浮倒计时

原版基于 Tkinter，但 macOS 自带的 Tk 8.5 在新系统上无法正常绘制内容
（窗口只显示一块白屏），因此改为 PyObjC / AppKit 原生实现。

交互：
- 左键拖动：移动窗口
- 左键单击：开始 / 暂停 / 继续 / 停止
- 拖拽卡片右下角：放大 / 缩小（字号随之缩放）
- 悬停：卡片上方浮出 ⋯（菜单）和 ×（关闭）
- 右键：选择时长、自定义时分秒、透明度、置顶、退出
- 倒计时结束：显示 00:00，红色闪烁 + 提示音，点击停止

偏好（尺寸、时长、透明度、置顶）保存在 NSUserDefaults，重启后恢复。
"""

import math
from datetime import datetime, timedelta

import objc
from objc import python_method
from Foundation import (
    NSObject, NSTimer, NSUserDefaults, NSString, NSMakePoint, NSMakeRect, NSMakeSize,
)
from AppKit import (
    NSApp, NSApplication, NSApplicationActivationPolicyRegular,
    NSAlert, NSAlertFirstButtonReturn, NSBackingStoreBuffered,
    NSBezierPath, NSColor, NSControlStateValueOff, NSControlStateValueOn,
    NSCursor, NSFont, NSFontAttributeName, NSFontWeightSemibold,
    NSForegroundColorAttributeName, NSIntersectsRect, NSLineCapStyleRound,
    NSMenu, NSMenuItem, NSNormalWindowLevel, NSFloatingWindowLevel, NSStatusWindowLevel,
    NSEvent, NSScreen, NSSound, NSTextField, NSTrackingActiveAlways, NSTrackingArea,
    NSTrackingInVisibleRect, NSTrackingMouseEnteredAndExited, NSView,
    NSViewWidthSizable, NSViewHeightSizable, NSWindow,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorFullScreenAuxiliary,
    NSWindowCollectionBehaviorStationary, NSWindowStyleMaskBorderless,
    NSBeep,
)

# ----------------------------- 外观常量 -----------------------------
HOVER_BAND = 18.0          # 卡片上方为悬停按钮预留的透明条
DEFAULT_WINDOW_WIDTH = 110.0
DEFAULT_WINDOW_HEIGHT = 82.0
CORNER_RADIUS = 12.0
MIN_WINDOW_WIDTH = 70.0
MIN_WINDOW_HEIGHT = 48.0
DEFAULT_ALPHA = 0.5        # 默认 50% 透明度

COLOR_BG = NSColor.colorWithSRGBRed_green_blue_alpha_(0.07, 0.07, 0.08, 0.92)
COLOR_BG_ALARM = NSColor.colorWithSRGBRed_green_blue_alpha_(0.80, 0.14, 0.14, 0.98)
COLOR_BORDER = NSColor.colorWithSRGBRed_green_blue_alpha_(1.0, 1.0, 1.0, 0.10)
COLOR_BORDER_HOVER = NSColor.colorWithSRGBRed_green_blue_alpha_(1.0, 1.0, 1.0, 0.22)
COLOR_TEXT = NSColor.colorWithSRGBRed_green_blue_alpha_(1.0, 1.0, 1.0, 0.96)
COLOR_ACCENT = NSColor.colorWithSRGBRed_green_blue_alpha_(0.31, 0.76, 0.97, 1.0)
COLOR_WARN = NSColor.colorWithSRGBRed_green_blue_alpha_(1.0, 0.32, 0.32, 1.0)
COLOR_BTN_BACK = NSColor.colorWithSRGBRed_green_blue_alpha_(0.16, 0.16, 0.18, 0.92)
COLOR_BTN_HOVER = NSColor.colorWithSRGBRed_green_blue_alpha_(0.30, 0.30, 0.34, 0.95)

PRESET_MINUTES = (5, 10, 15, 25, 30, 45, 60, 90)
OPACITY_CHOICES = (1.0, 0.8, 0.7, 0.5, 0.4, 0.2)


def _defaults():
    return NSUserDefaults.standardUserDefaults()


def duration_title(minutes):
    if minutes < 60:
        return "%d 分钟" % minutes
    if minutes == 60:
        return "1 小时"
    hours = minutes / 60.0
    return ("%d 小时" % hours) if hours == int(hours) else ("%.1f 小时" % hours)


def format_seconds(secs, show_hours=False):
    secs = max(0, int(secs))
    if show_hours or secs >= 3600:
        return "%d:%02d:%02d" % (secs // 3600, (secs % 3600) // 60, secs % 60)
    return "%02d:%02d" % (secs // 60, secs % 60)


def measure_text(text, font):
    return NSString.stringWithString_(text).sizeWithAttributes_(
        {NSFontAttributeName: font}
    ).width


class CountdownWindow(NSWindow):
    """无边框窗口默认不能成为 key window，这里放开，保证能收到鼠标事件。"""

    def canBecomeKeyWindow(self):
        return True

    def canBecomeMainWindow(self):
        return True

    def constrainFrameRect_toScreen_(self, frameRect, screen):
        # 默认实现会把窗口限制在菜单栏/Dock 以内，这里原样返回，
        # 允许拖到菜单栏上方甚至屏幕边缘之外
        return frameRect


class CountdownView(NSView):
    """整张卡片的自绘视图，同时承担状态机、菜单和动画。"""

    # ----------------------------- 生命周期 -----------------------------
    def initWithFrame_(self, frame):
        self = objc.super(CountdownView, self).initWithFrame_(frame)
        if self is None:
            return None

        defaults = _defaults()
        saved_duration = defaults.integerForKey_("LastDuration")
        self.total = int(saved_duration) if saved_duration > 0 else 30 * 60
        self.remaining = self.total
        self.end_time = None
        self.status = "idle"          # idle / running / paused / finished
        self.topmost = (
            bool(defaults.boolForKey_("AlwaysOnTop"))
            if defaults.objectForKey_("AlwaysOnTop") is not None else True
        )
        self.opacity = (
            defaults.doubleForKey_("Opacity")
            if defaults.objectForKey_("Opacity") is not None else DEFAULT_ALPHA
        )

        self.hover = False
        self.flash_on = False
        self.pulse_count = 0
        self._last_text = None
        self.drag_start_screen = None
        self.window_origin = None
        self.window_size = None
        self.drag_moved = False
        self.resizing = False
        self._sound = None
        self.flash_timer = None

        self.tick_timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.2, self, "tick:", None, True
        )
        return self

    def acceptsFirstMouse_(self, event):
        return True

    def updateTrackingAreas(self):
        for area in self.trackingAreas():
            self.removeTrackingArea_(area)
        options = (
            NSTrackingMouseEnteredAndExited
            | NSTrackingActiveAlways
            | NSTrackingInVisibleRect
        )
        area = NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            self.bounds(), options, self, None
        )
        self.addTrackingArea_(area)
        objc.super(CountdownView, self).updateTrackingAreas()

    def resetCursorRects(self):
        # 右下角是缩放热区
        self.addCursorRect_cursor_(self._resize_rect(), NSCursor.crosshairCursor())

    def mouseEntered_(self, event):
        self.hover = True
        self.setNeedsDisplay_(True)

    def mouseExited_(self, event):
        self.hover = False
        self.setNeedsDisplay_(True)

    # ----------------------------- 状态机 -----------------------------
    @python_method
    def _start_timer(self, seconds):
        self.total = max(1, int(seconds))
        self.remaining = self.total
        self.end_time = datetime.now() + timedelta(seconds=self.total)
        self.status = "running"
        self._stop_alarm()
        _defaults().setInteger_forKey_(self.total, "LastDuration")
        self._last_text = None
        self.setNeedsDisplay_(True)

    @python_method
    def pause(self):
        if self.status == "running":
            self.remaining = max(
                0, int(math.ceil((self.end_time - datetime.now()).total_seconds()))
            )
            self.status = "paused"
            self.setNeedsDisplay_(True)

    @python_method
    def resume(self):
        if self.status == "paused" and self.remaining > 0:
            self.end_time = datetime.now() + timedelta(seconds=self.remaining)
            self.status = "running"
            self.setNeedsDisplay_(True)

    @python_method
    def reset(self):
        self._stop_alarm()
        self.status = "idle"
        self.remaining = self.total
        self.flash_on = False
        self._last_text = None
        self.setNeedsDisplay_(True)

    @python_method
    def toggle(self):
        if self.status == "idle":
            self._start_timer(self.total)
        elif self.status == "running":
            self.pause()
        elif self.status == "paused":
            self.resume()
        elif self.status == "finished":
            self.reset()

    def tick_(self, timer):
        if self.status == "running":
            rest = (self.end_time - datetime.now()).total_seconds()
            if rest <= 0:
                self.remaining = 0
                self._finish()
            else:
                self.remaining = int(math.ceil(rest))
        text = self._time_text()
        if text != self._last_text:
            self._last_text = text
            self.setNeedsDisplay_(True)

    @python_method
    def _finish(self):
        self.status = "finished"
        self.flash_on = False
        self.pulse_count = 0
        self._play_alarm()
        self.flash_timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.3, self, "flashTick:", None, True
        )
        window = self.window()
        if window is not None:
            window.orderFrontRegardless()

    def flashTick_(self, timer):
        self.flash_on = not self.flash_on
        self.pulse_count += 1
        if self.pulse_count in (2, 4):
            self._play_alarm()
        if self.pulse_count > 20:
            timer.invalidate()
            self.flash_timer = None
            self.flash_on = False
        self.setNeedsDisplay_(True)

    @python_method
    def _play_alarm(self):
        sound = NSSound.soundNamed_("Glass")
        if sound is not None:
            self._sound = sound
            sound.play()
        else:
            NSBeep()

    @python_method
    def _stop_alarm(self):
        if self.flash_timer is not None:
            self.flash_timer.invalidate()
            self.flash_timer = None
        if self._sound is not None:
            self._sound.stop()
            self._sound = None
        self.flash_on = False

    # ----------------------------- 文本 -----------------------------
    @python_method
    def _time_text(self):
        if self.status == "finished":
            return "00:00"
        # 按「剩余时间」决定是否显示小时：剩不到 1 小时就只显示 分:秒
        return format_seconds(self.remaining)

    # ----------------------------- 绘制 -----------------------------
    @python_method
    def _card_rect(self):
        bounds = self.bounds()
        height = max(20.0, bounds.size.height - HOVER_BAND)
        # 卡片贴窗口顶部，透明条放在下方：
        # 若透明条在上方，窗口顶边会顶进菜单栏而被系统往下压
        return NSMakeRect(0.0, HOVER_BAND, bounds.size.width, height)

    @python_method
    def _fit_font(self, text, max_width, max_height):
        size = max(9.0, min(max_height * 0.62, 72.0))
        while size > 9.0:
            font = NSFont.monospacedDigitSystemFontOfSize_weight_(size, NSFontWeightSemibold)
            if measure_text(text, font) <= max_width:
                return font
            size -= 1.0
        return NSFont.monospacedDigitSystemFontOfSize_weight_(9.0, NSFontWeightSemibold)

    def drawRect_(self, rect):
        card = self._card_rect()
        width = card.size.width
        height = card.size.height
        radius = min(CORNER_RADIUS, height / 2.0)

        # 背景（报警时红黑交替）
        alarm_flash = self.status == "finished" and self.flash_on
        (COLOR_BG_ALARM if alarm_flash else COLOR_BG).setFill()
        NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(card, radius, radius).fill()

        # 边框
        (COLOR_BORDER_HOVER if self.hover else COLOR_BORDER).setStroke()
        border = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            NSMakeRect(
                card.origin.x + 0.5, card.origin.y + 0.5,
                card.size.width - 1.0, card.size.height - 1.0,
            ),
            max(1.0, radius - 0.5), max(1.0, radius - 0.5),
        )
        border.setLineWidth_(1.0)
        border.stroke()

        # 时间文字
        text = self._time_text()
        if self.status == "finished" or (self.status != "idle" and self.remaining <= 60):
            color = COLOR_WARN
        elif self.status == "running":
            color = COLOR_ACCENT
        else:
            color = COLOR_TEXT
        font = self._fit_font(text, card.size.width - 20.0, height)
        self._draw_centered(
            text, card.origin.y + height / 2.0, width, font, color
        )

        # 悬停按钮（卡片上方的透明条里，不压住时间）
        if self.hover:
            for center, kind in (
                (self._close_center(), "close"),
                (self._menu_center(), "menu"),
            ):
                COLOR_BTN_HOVER.setFill()
                NSBezierPath.bezierPathWithOvalInRect_(
                    NSMakeRect(center.x - 7.5, center.y - 7.5, 15.0, 15.0)
                ).fill()
                if kind == "close":
                    glyph = NSBezierPath.bezierPath()
                    glyph.setLineWidth_(1.4)
                    glyph.setLineCapStyle_(NSLineCapStyleRound)
                    glyph.moveToPoint_(NSMakePoint(center.x - 3.0, center.y - 3.0))
                    glyph.lineToPoint_(NSMakePoint(center.x + 3.0, center.y + 3.0))
                    glyph.moveToPoint_(NSMakePoint(center.x - 3.0, center.y + 3.0))
                    glyph.lineToPoint_(NSMakePoint(center.x + 3.0, center.y - 3.0))
                    COLOR_TEXT.setStroke()
                    glyph.stroke()
                else:
                    for offset in (-3.2, 0.0, 3.2):
                        COLOR_TEXT.setFill()
                        NSBezierPath.bezierPathWithOvalInRect_(
                            NSMakeRect(center.x + offset - 1.0, center.y - 1.0, 2.0, 2.0)
                        ).fill()

    @python_method
    def _draw_centered(self, text, center_y, width, font, color):
        attrs = {NSFontAttributeName: font, NSForegroundColorAttributeName: color}
        string = NSString.stringWithString_(text)
        size = string.sizeWithAttributes_(attrs)
        x = (width - size.width) / 2.0
        y = center_y - size.height / 2.0
        string.drawAtPoint_withAttributes_(NSMakePoint(x, y), attrs)

    # ----------------------------- 热区 -----------------------------
    @python_method
    def _close_center(self):
        bounds = self.bounds()
        return NSMakePoint(bounds.size.width - 14.0, HOVER_BAND / 2.0)

    @python_method
    def _menu_center(self):
        bounds = self.bounds()
        return NSMakePoint(bounds.size.width - 36.0, HOVER_BAND / 2.0)

    @python_method
    def _hit(self, point, center):
        return abs(point.x - center.x) <= 9.0 and abs(point.y - center.y) <= 9.0

    @python_method
    def _resize_rect(self):
        bounds = self.bounds()
        return NSMakeRect(bounds.size.width - 18.0, HOVER_BAND, 18.0, 18.0)

    # ----------------------------- 鼠标 -----------------------------
    def mouseDown_(self, event):
        view_point = self.convertPoint_fromView_(event.locationInWindow(), None)
        # 记录的是「屏幕坐标」而不是窗口内坐标：
        # 窗口跟着鼠标移动时，窗口内坐标会一起变，用它算位移会导致拖拽发黏、抖动
        self.drag_start_screen = NSEvent.mouseLocation()
        self.window_origin = self.window().frame().origin
        self.window_size = self.window().frame().size
        self.drag_moved = False
        self.resizing = (
            view_point.x >= self.bounds().size.width - 18.0
            and HOVER_BAND <= view_point.y <= HOVER_BAND + 18.0
        )

    def mouseDragged_(self, event):
        current = NSEvent.mouseLocation()
        dx = current.x - self.drag_start_screen.x
        dy = current.y - self.drag_start_screen.y
        if abs(dx) + abs(dy) > 2:
            self.drag_moved = True
        if not self.drag_moved:
            return
        window = self.window()
        if self.resizing:
            new_w = max(MIN_WINDOW_WIDTH, self.window_size.width + dx)
            new_h = max(MIN_WINDOW_HEIGHT, self.window_size.height - dy)
            window.setFrame_display_(
                NSMakeRect(
                    self.window_origin.x,
                    self.window_origin.y + self.window_size.height - new_h,
                    new_w,
                    new_h,
                ),
                True,
            )
            window.invalidateCursorRectsForView_(self)
        else:
            window.setFrameOrigin_(
                NSMakePoint(self.window_origin.x + dx, self.window_origin.y + dy)
            )

    def mouseUp_(self, event):
        point = self.convertPoint_fromView_(event.locationInWindow(), None)
        if self.drag_moved:
            if self.resizing:
                # 记住调整后的尺寸，下次启动沿用
                frame = self.window().frame()
                defaults = _defaults()
                defaults.setDouble_forKey_(frame.size.width, "WindowW")
                defaults.setDouble_forKey_(frame.size.height, "WindowH")
            return
        if self._hit(point, self._close_center()):
            NSApp.terminate_(None)
            return
        if self._hit(point, self._menu_center()):
            self._popup_menu(point)
            return
        self.toggle()

    def rightMouseDown_(self, event):
        point = self.convertPoint_fromView_(event.locationInWindow(), None)
        self._popup_menu(point)

    # ----------------------------- 菜单 -----------------------------
    @python_method
    def _popup_menu(self, point):
        menu = self._build_menu()
        menu.popUpMenuPositioningItem_atLocation_inView_(None, point, self)

    @python_method
    def _build_menu(self):
        menu = NSMenu.alloc().init()
        menu.setAutoenablesItems_(False)

        header = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("倒计时时长", None, "")
        header.setEnabled_(False)
        menu.addItem_(header)

        for minutes in PRESET_MINUTES:
            item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                duration_title(minutes), "startPreset:", ""
            )
            item.setTarget_(self)
            item.setRepresentedObject_(minutes)
            if self.status in ("running", "paused") and self.total == minutes * 60:
                item.setState_(NSControlStateValueOn)
            menu.addItem_(item)

        custom = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("自定义…", "customDuration:", "")
        custom.setTarget_(self)
        menu.addItem_(custom)

        menu.addItem_(NSMenuItem.separatorItem())

        if self.status in ("running", "paused"):
            title = "暂停" if self.status == "running" else "继续"
            item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, "togglePause:", "")
            item.setTarget_(self)
            menu.addItem_(item)

        item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("重置", "resetTimer:", "")
        item.setTarget_(self)
        menu.addItem_(item)

        menu.addItem_(NSMenuItem.separatorItem())

        # 透明度子菜单
        opacity_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("透明度", None, "")
        submenu = NSMenu.alloc().init()
        submenu.setAutoenablesItems_(False)
        for value in OPACITY_CHOICES:
            sub = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                "%d%%" % int(round(value * 100)), "setOpacity:", ""
            )
            sub.setTarget_(self)
            sub.setRepresentedObject_(float(value))
            if abs(self.opacity - value) < 0.001:
                sub.setState_(NSControlStateValueOn)
            submenu.addItem_(sub)
        opacity_item.setSubmenu_(submenu)
        menu.addItem_(opacity_item)

        topmost = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "始终置顶", "toggleTopmost:", ""
        )
        topmost.setTarget_(self)
        topmost.setState_(NSControlStateValueOn if self.topmost else NSControlStateValueOff)
        menu.addItem_(topmost)

        menu.addItem_(NSMenuItem.separatorItem())

        quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("退出", "quitApp:", "")
        quit_item.setTarget_(self)
        menu.addItem_(quit_item)
        return menu

    # ----------------------------- 菜单动作 -----------------------------
    def startPreset_(self, sender):
        self._start_timer(int(sender.representedObject()) * 60)

    def customDuration_(self, sender):
        NSApp.activateIgnoringOtherApps_(True)
        alert = NSAlert.alloc().init()
        alert.setMessageText_("自定义倒计时")
        alert.setInformativeText_("按 时 : 分 : 秒 输入")

        container = NSView.alloc().initWithFrame_(NSMakeRect(0.0, 0.0, 250.0, 30.0))

        def add_label(text, x, width):
            label = NSTextField.alloc().initWithFrame_(NSMakeRect(x, 6.0, width, 18.0))
            label.setStringValue_(text)
            label.setBezeled_(False)
            label.setDrawsBackground_(False)
            label.setEditable_(False)
            label.setSelectable_(False)
            container.addSubview_(label)

        def add_field(x, value):
            field = NSTextField.alloc().initWithFrame_(NSMakeRect(x, 4.0, 46.0, 22.0))
            field.setStringValue_(value)
            field.setAlignment_(2)  # 居中
            container.addSubview_(field)
            return field

        total = self.total
        add_field(0.0, str(total // 3600))
        add_label("时", 50.0, 16.0)
        add_field(70.0, "%02d" % ((total % 3600) // 60))
        add_label("分", 120.0, 16.0)
        add_field(140.0, "%02d" % (total % 60))
        add_label("秒", 190.0, 16.0)

        alert.setAccessoryView_(container)
        alert.addButtonWithTitle_("开始")
        alert.addButtonWithTitle_("取消")
        if alert.runModal() != NSAlertFirstButtonReturn:
            return
        try:
            fields = [
                v for v in container.subviews()
                if isinstance(v, NSTextField) and v.isEditable()
            ]
            hours = max(0, int(float(str(fields[0].stringValue()) or 0)))
            minutes = max(0, int(float(str(fields[1].stringValue()) or 0)))
            seconds = max(0, int(float(str(fields[2].stringValue()) or 0)))
        except (ValueError, IndexError):
            return
        total_seconds = hours * 3600 + minutes * 60 + seconds
        if 0 < total_seconds <= 99 * 3600 + 59 * 60 + 59:
            self._start_timer(total_seconds)

    def togglePause_(self, sender):
        if self.status == "running":
            self.pause()
        elif self.status == "paused":
            self.resume()

    def resetTimer_(self, sender):
        self.reset()

    def setOpacity_(self, sender):
        self.opacity = float(sender.representedObject())
        self._apply_opacity()
        _defaults().setDouble_forKey_(self.opacity, "Opacity")

    def toggleTopmost_(self, sender):
        self.topmost = not self.topmost
        self._apply_level()
        _defaults().setBool_forKey_(self.topmost, "AlwaysOnTop")

    def quitApp_(self, sender):
        NSApp.terminate_(None)

    @python_method
    def _apply_level(self):
        window = self.window()
        if window is None:
            return
        # 用 NSStatusWindowLevel 而不是 NSFloatingWindowLevel：
        # 浮动层(3) 低于菜单栏(24)，窗口盖到菜单栏上时点击会被菜单栏吃掉；
        # 25 及以上才能压住菜单栏并优先收到点击
        window.setLevel_(NSStatusWindowLevel if self.topmost else NSNormalWindowLevel)

    @python_method
    def _apply_opacity(self):
        window = self.window()
        if window is not None:
            window.setAlphaValue_(self.opacity)


def build_main_menu():
    """标准应用菜单（含「退出 ⌘Q」）。

    应用以普通前台应用身份运行（见 AppDelegate），Dock 图标的右键菜单
    会据此提供「退出」；没有主菜单时 Dock 只给「打开 / 强制退出」。
    """
    main_menu = NSMenu.alloc().init()

    app_menu_item = NSMenuItem.alloc().init()
    main_menu.addItem_(app_menu_item)
    app_menu = NSMenu.alloc().init()
    app_menu.addItem_(
        NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "关于 桌面倒计时", "orderFrontStandardAboutPanel:", ""
        )
    )
    app_menu.addItem_(NSMenuItem.separatorItem())
    app_menu.addItem_(
        NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "退出 桌面倒计时", "terminate:", "q"
        )
    )
    app_menu_item.setSubmenu_(app_menu)

    # 编辑菜单：让「自定义时长」的输入框支持 ⌘C / ⌘V / ⌘A
    edit_menu_item = NSMenuItem.alloc().init()
    main_menu.addItem_(edit_menu_item)
    edit_menu = NSMenu.alloc().initWithTitle_("编辑")
    for title, action, key in (
        ("剪切", "cut:", "x"),
        ("复制", "copy:", "c"),
        ("粘贴", "paste:", "v"),
        ("全选", "selectAll:", "a"),
    ):
        edit_menu.addItem_(
            NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, action, key)
        )
    edit_menu_item.setSubmenu_(edit_menu)

    return main_menu


class AppDelegate(NSObject):
    def applicationDidFinishLaunching_(self, notification):
        app = NSApplication.sharedApplication()
        # 用普通前台应用策略而不是 Accessory：
        # Accessory / LSUIElement 的进程在 Dock 里不算「正在运行」，
        # 右键 Dock 图标只有「打开 / 强制退出」，没有「退出」。
        app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
        app.setMainMenu_(build_main_menu())

        width, height = restore_size()
        view = CountdownView.alloc().initWithFrame_(NSMakeRect(0.0, 0.0, width, height))
        view.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)

        x, y = default_origin(width, height)
        window = CountdownWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x, y, width, height),
            NSWindowStyleMaskBorderless,
            NSBackingStoreBuffered,
            False,
        )
        window.setTitle_("")
        window.setOpaque_(False)
        window.setBackgroundColor_(NSColor.clearColor())
        window.setHasShadow_(True)
        window.setMovableByWindowBackground_(False)
        window.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorStationary
            | NSWindowCollectionBehaviorFullScreenAuxiliary
        )
        window.setContentView_(view)
        self.window = window
        view._apply_level()
        view._apply_opacity()
        window.orderFrontRegardless()

    def applicationShouldHandleReopen_hasVisibleWindows_(self, app, hasVisibleWindows):
        # 点击 Dock 图标时把倒计时卡片重新提到最前
        window = getattr(self, "window", None)
        if window is not None:
            window.orderFrontRegardless()
        return False

    def applicationShouldTerminateAfterLastWindowClosed_(self, app):
        return False


def default_size():
    """默认尺寸：按验收时的观感固定下来"""
    return (DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)


def restore_size():
    """恢复上次调整过的尺寸；没调整过就用默认尺寸"""
    defaults = _defaults()
    if defaults.objectForKey_("WindowW") is None:
        return default_size()
    width = defaults.doubleForKey_("WindowW")
    height = defaults.doubleForKey_("WindowH")
    if width < MIN_WINDOW_WIDTH or height < MIN_WINDOW_HEIGHT:
        return default_size()
    return (width, height)


def default_origin(width, height):
    # 用主屏（screens()[0]）而不是 mainScreen——LSUIElement 应用没启动时
    # mainScreen 可能指向副屏，窗口会跑到另一边
    frame = NSScreen.screens()[0].visibleFrame()
    # 卡片右边缘距屏幕右侧 40，顶边贴着菜单栏下方（透明条在卡片下方，不占顶部）
    x = frame.origin.x + frame.size.width - width - 40.0
    y = frame.origin.y + frame.size.height - height
    return (x, y)


def main():
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
    delegate = AppDelegate.alloc().init()
    app.setDelegate_(delegate)
    app.run()


if __name__ == "__main__":
    main()
