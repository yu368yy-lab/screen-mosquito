"""跨平台的小动作：把别人家的窗口收起来，退出时再放回去。

- Windows：ctypes 枚举顶层窗口，逐个最小化，能精确还原
- macOS：AppleScript 的 Hide Others，需要一次性「自动化」授权
- Linux：需要 wmctrl，没有就安静跳过

任何一步失败都不该影响游戏本身，所以这里只返回结果，不抛异常。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

PLATFORM_NAME = "Windows" if IS_WIN else ("macOS" if IS_MAC else "Linux")

_USER32 = None


@dataclass
class Hidden:
    """记下被收起来的窗口，之后照着还原。"""

    kind: str
    targets: list = field(default_factory=list)
    icons: bool = False


# ---------------- Windows ----------------


def _user32():
    global _USER32
    if _USER32 is None:
        import ctypes

        u = ctypes.WinDLL("user32", use_last_error=True)
        u.EnumWindows.restype = ctypes.c_bool
        u.IsWindowVisible.restype = ctypes.c_bool
        u.IsIconic.restype = ctypes.c_bool
        u.ShowWindow.restype = ctypes.c_bool
        u.GetWindowTextLengthW.restype = ctypes.c_int
        u.GetWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        u.GetWindow.restype = ctypes.c_void_p
        u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        u.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u.GetWindowLongW.restype = ctypes.c_long
        u.FindWindowExW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_wchar_p,
            ctypes.c_wchar_p,
        ]
        u.FindWindowExW.restype = ctypes.c_void_p
        _USER32 = u
    return _USER32


_SKIP_CLASSES = {
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "Progman",
    "WorkerW",
    "Windows.UI.Core.CoreWindow",
    "Windows.Internal.Shell.TabProxyWindow",
}
_SW_SHOWMINNOACTIVE = 7
_SW_RESTORE = 9
_GWL_EXSTYLE = -20
_WS_EX_TOOLWINDOW = 0x00000080
_GW_OWNER = 4


def _win_targets() -> list[int]:
    import ctypes
    from ctypes import wintypes

    u = _user32()
    my_pid = os.getpid()
    found: list[int] = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(hwnd, _lparam):
        try:
            if not u.IsWindowVisible(hwnd):
                return True
            if u.GetWindow(hwnd, _GW_OWNER):
                return True  # 对话框、工具窗，跟着主窗走
            if u.GetWindowTextLengthW(hwnd) == 0:
                return True
            cls = ctypes.create_unicode_buffer(128)
            u.GetClassNameW(hwnd, cls, 128)
            if cls.value in _SKIP_CLASSES:
                return True
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == my_pid:
                return True
            if u.IsIconic(hwnd):
                return True
            ex = u.GetWindowLongW(hwnd, _GWL_EXSTYLE)
            if ex & _WS_EX_TOOLWINDOW:
                return True
            r = wintypes.RECT()
            u.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right - r.left < 240 or r.bottom - r.top < 150:
                return True
            found.append(int(hwnd))
        except Exception:
            pass
        return True

    u.EnumWindows(each, None)
    return found


def _win_hide(hwnds: list[int]) -> list[int]:
    u = _user32()
    done = []
    for h in hwnds:
        try:
            u.ShowWindow(h, _SW_SHOWMINNOACTIVE)
            if u.IsIconic(h):
                done.append(h)
        except Exception:
            pass
    return done


def _win_restore(hwnds: list[int]) -> None:
    u = _user32()
    for h in reversed(hwnds):
        try:
            if u.IsIconic(h):
                u.ShowWindow(h, _SW_RESTORE)
        except Exception:
            pass


def _win_icon_list() -> int | None:
    """桌面图标其实是一个 SysListView32，挂在 SHELLDLL_DefView 下面。"""
    import ctypes

    u = _user32()
    found: list[int] = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(hwnd, _lparam):
        dv = u.FindWindowExW(hwnd, None, "SHELLDLL_DefView", None)
        if dv:
            lv = u.FindWindowExW(dv, None, "SysListView32", None)
            if lv:
                found.append(int(lv))
        return True

    u.EnumWindows(each, None)
    return found[0] if found else None


def _win_hide_icons() -> bool:
    try:
        lv = _win_icon_list()
        if not lv:
            return False
        u = _user32()
        u.ShowWindow(lv, 0)  # SW_HIDE
        return not u.IsWindowVisible(lv)
    except Exception:
        return False


def show_icons() -> None:
    """把桌面图标放回来。任何时候调用都安全。"""
    if not IS_WIN:
        return
    try:
        lv = _win_icon_list()
        if lv:
            _user32().ShowWindow(lv, 5)  # SW_SHOW
    except Exception:
        pass


# ---------------- macOS ----------------


def _osa(script: str) -> str:
    out = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        timeout=8,
    )
    return out.stdout.strip()


def _mac_visible_apps() -> list[str]:
    raw = _osa(
        'tell application "System Events" to get name of every process '
        "whose background only is false and visible is true"
    )
    if not raw:
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


def _mac_hide(names: list[str]) -> list[str]:
    mine = os.path.basename(sys.executable)
    done = []
    for name in names:
        if name in ("Finder", "Dock", "SystemUIServer", mine):
            continue
        try:
            _osa(f'tell application "System Events" to set visible of process "{name}" to false')
            done.append(name)
        except Exception:
            pass
    return done


def _mac_restore(names: list[str]) -> None:
    for name in names:
        try:
            _osa(f'tell application "System Events" to set visible of process "{name}" to true')
        except Exception:
            pass


# ---------------- Linux ----------------


def _wmctrl() -> str | None:
    return shutil.which("wmctrl")


def _linux_targets() -> list[str]:
    exe = _wmctrl()
    if not exe:
        return []
    try:
        out = subprocess.run(
            [exe, "-l"], capture_output=True, text=True, timeout=5
        ).stdout
    except Exception:
        return []
    ids = []
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 3:
            continue
        ids.append(parts[0])
    return ids


def _linux_hide(ids: list[str]) -> list[str]:
    exe = _wmctrl()
    if not exe:
        return []
    done = []
    for wid in ids:
        try:
            subprocess.run(
                [exe, "-i", "-r", wid, "-b", "add,hidden"],
                capture_output=True,
                timeout=4,
            )
            done.append(wid)
        except Exception:
            pass
    return done


def _linux_restore(ids: list[str]) -> None:
    exe = _wmctrl()
    if not exe:
        return
    for wid in ids:
        try:
            subprocess.run(
                [exe, "-i", "-r", wid, "-b", "remove,hidden"],
                capture_output=True,
                timeout=4,
            )
        except Exception:
            pass


# ---------------- 不拦鼠标的层 ----------------


def click_through(widget) -> None:
    """让一层窗口对真实鼠标彻底透明。

    Qt 的 WindowTransparentForInput 只改自家的事件分发，Windows 的命中测试还是会先把点击
    送到这一层，然后被丢掉——结果就是"点了蚊子没反应"。这里补一句 WS_EX_TRANSPARENT，
    系统层面直接跳过它。
    """
    if not IS_WIN:
        return
    try:
        u = _user32()
        hwnd = int(widget.winId())
        GWL_EXSTYLE = -20
        WS_EX_TRANSPARENT = 0x00000020
        WS_EX_NOACTIVATE = 0x08000000
        get = ctypes.windll.user32.GetWindowLongPtrW
        setl = ctypes.windll.user32.SetWindowLongPtrW
        get.restype = ctypes.c_ssize_t
        get.argtypes = [ctypes.c_void_p, ctypes.c_int]
        setl.restype = ctypes.c_ssize_t
        setl.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        style = get(ctypes.c_void_p(hwnd), GWL_EXSTYLE)
        setl(ctypes.c_void_p(hwnd), GWL_EXSTYLE,
             style | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE)
    except Exception:
        pass


def send_below(widget, ref) -> None:
    """把 widget 压在 ref 下面。

    Qt 的 raise_()/lower() 对一堆置顶无焦点窗口不太靠谱，直接问系统要位置。
    """
    if not IS_WIN:
        return
    try:
        u = ctypes.windll.user32
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOACTIVATE = 0x0010
        u.SetWindowPos(ctypes.c_void_p(int(widget.winId())),
                       ctypes.c_void_p(int(ref.winId())),
                       0, 0, 0, 0,
                       SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE)
    except Exception:
        pass


def send_to_top(widget) -> None:
    """把 widget 顶到置顶层最上面。"""
    if not IS_WIN:
        return
    try:
        u = ctypes.windll.user32
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOACTIVATE = 0x0010
        HWND_TOPMOST = -1
        u.SetWindowPos(ctypes.c_void_p(int(widget.winId())),
                       ctypes.c_void_p(HWND_TOPMOST),
                       0, 0, 0, 0,
                       SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE)
    except Exception:
        pass


# ---------------- 统一入口 ----------------


def available() -> bool:
    """这台机器上能不能真的清空桌面。"""
    if IS_WIN:
        return True
    if IS_MAC:
        return shutil.which("osascript") is not None
    if IS_LINUX:
        return _wmctrl() is not None
    return False


def hide_others() -> Hidden | None:
    """把当前打开的窗口全收起来，桌面图标也一起藏掉。"""
    try:
        if IS_WIN:
            done = _win_hide(_win_targets())
            icons = _win_hide_icons()
            if not done and not icons:
                return None
            return Hidden("win", done, icons)
        if IS_MAC:
            done = _mac_hide(_mac_visible_apps())
            return Hidden("mac", done) if done else None
        if IS_LINUX:
            done = _linux_hide(_linux_targets())
            return Hidden("linux", done) if done else None
    except Exception:
        return None
    return None


def restore(hidden: Hidden | None) -> None:
    if not hidden:
        return
    try:
        if hidden.kind == "win":
            _win_restore(hidden.targets)
            if hidden.icons:
                show_icons()
        elif hidden.kind == "mac":
            _mac_restore(hidden.targets)
        elif hidden.kind == "linux":
            _linux_restore(hidden.targets)
    except Exception:
        pass


# ---------------- 偏好设置 ----------------


def app_data_dir() -> Path:
    """各平台放用户数据的地方（和游戏无关，纯路径）。"""
    if IS_WIN and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "ScreenMosquito"
    if IS_MAC:
        return Path.home() / "Library" / "Application Support" / "ScreenMosquito"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "ScreenMosquito"


PREFS_FILE = app_data_dir() / "prefs.json"

DEFAULTS = {
    "clear_desktop": True,  # 开局把别的窗口收起来
    "difficulty": "normal",
}


class Prefs:
    def __init__(self) -> None:
        self.data = dict(DEFAULTS)
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if k in DEFAULTS and isinstance(v, type(DEFAULTS[k])):
                        self.data[k] = v
        except Exception:
            pass

    def save(self) -> None:
        try:
            PREFS_FILE.parent.mkdir(parents=True, exist_ok=True)
            PREFS_FILE.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:
            pass

    def get(self, key: str):
        return self.data.get(key, DEFAULTS.get(key))

    def set(self, key: str, value) -> None:
        self.data[key] = value
        self.save()