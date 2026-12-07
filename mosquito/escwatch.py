"""按 Esc 结束本局。

Windows 装一个全局键盘钩子，不需要任何窗口有焦点，最可靠；
macOS / Linux 没有免权限的全局钩子，就铺一层透明全屏窗口去接键盘，
程序自己也顺手激活到前台（反正桌面已经被清空了）。
"""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtWidgets import QApplication, QWidget

IS_WIN = sys.platform.startswith("win")

VK_ESCAPE = 0x1B
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_QUIT = 0x0012
WH_KEYBOARD_LL = 13


if IS_WIN:

    class _HookThread(QThread):
        hit = Signal()

        def __init__(self) -> None:
            super().__init__()
            self._tid = 0
            self._ok = False

        @property
        def ok(self) -> bool:
            return self._ok

        def run(self) -> None:  # noqa: C901
            from ctypes import wintypes

            user32 = ctypes.WinDLL("user32", use_last_error=True)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

            # 64 位下必须显式声明，否则句柄被截成 32 位，钩子装不上
            user32.SetWindowsHookExW.restype = ctypes.c_void_p
            user32.SetWindowsHookExW.argtypes = [
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_void_p,
                wintypes.DWORD,
            ]
            user32.CallNextHookEx.restype = ctypes.c_ssize_t
            user32.CallNextHookEx.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int,
                wintypes.WPARAM,
                ctypes.c_ssize_t,
            ]
            user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
            kernel32.GetModuleHandleW.restype = ctypes.c_void_p
            kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]

            class KB(ctypes.Structure):
                _fields_ = [
                    ("vkCode", wintypes.DWORD),
                    ("scanCode", wintypes.DWORD),
                    ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD),
                    ("extra", ctypes.c_void_p),
                ]

            HOOKPROC = ctypes.WINFUNCTYPE(
                ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
            )

            self._tid = kernel32.GetCurrentThreadId()

            def proc(code, wparam, lparam):
                if code >= 0 and wparam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                    try:
                        kb = ctypes.cast(lparam, ctypes.POINTER(KB)).contents
                        if kb.vkCode == VK_ESCAPE:
                            self.hit.emit()
                    except Exception:
                        pass
                return user32.CallNextHookEx(None, code, wparam, lparam)

            self._proc = HOOKPROC(proc)
            hook = user32.SetWindowsHookExW(
                WH_KEYBOARD_LL, self._proc, kernel32.GetModuleHandleW(None), 0
            )
            self._ok = bool(hook)
            if not hook:
                return

            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))

            user32.UnhookWindowsHookEx(ctypes.c_void_p(hook))

        def stop(self) -> None:
            if self._tid:
                try:
                    ctypes.WinDLL("user32").PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
                except Exception:
                    pass
            self.wait(800)


class _Catcher(QWidget):
    """mac / linux 用：铺满屏幕的透明层，只收键盘。"""

    def __init__(self, on_esc):
        super().__init__(
            None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._on_esc = on_esc

    def keyPressEvent(self, e):  # noqa: N802
        if e.key() == Qt.Key_Escape:
            self._on_esc()
        e.accept()


class EscWatcher(QObject):
    """统一接口：start() 开始监听，stop() 停。escaped 信号只在真的按下时发。"""

    escaped = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._thread = None
        self._catcher = None
        self.active = False

    def start(self) -> bool:
        if self.active:
            return True
        if IS_WIN:
            self._thread = _HookThread()
            self._thread.hit.connect(self.escaped)
            self._thread.start()
            self._thread.wait(300)
            self.active = self._thread.ok
            if not self.active:
                self._thread = None
            return self.active

        self._catcher = _Catcher(self.escaped.emit)
        self._catcher.showFullScreen()
        self._catcher.raise_()
        self._catcher.activateWindow()
        self._catcher.setFocus()
        try:
            QApplication.setActiveWindow(self._catcher)
        except Exception:
            pass
        self.active = True
        return True

    def stop(self) -> None:
        if self._thread is not None:
            self._thread.stop()
            self._thread = None
        if self._catcher is not None:
            self._catcher.hide()
            self._catcher.deleteLater()
            self._catcher = None
        self.active = False