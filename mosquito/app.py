"""应用外壳：托盘、帧循环、开局与结算。"""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import (
    QElapsedTimer,
    QEvent,
    QObject,
    QPointF,
    QRect,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QGuiApplication,
    QIcon,
    QPainter,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import config as C
from . import platform_ops as P
from . import wallpaper as W
from .bug import Mosquito
from .corpses import CorpseLayer
from .escwatch import EscWatcher
from .game import MODES, Session, Store
from .sound import Sound
from .ui import BoardPanel, Hud, ResultPanel, StartPanel, diff_name


def _virtual_area() -> QRect:
    screens = QGuiApplication.screens()
    if not screens:
        return QRect(0, 0, 1280, 800)
    area = QRect(screens[0].geometry())
    for s in screens[1:]:
        area = area.united(s.geometry())
    return area


def _tray_icon() -> QIcon:
    """托盘图标：一只很小的蚊子剪影。"""
    pm = QPixmap(64, 64)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setPen(QColor(0, 0, 0, 0))
    p.setBrush(QColor(38, 30, 26))
    p.drawEllipse(QPointF(30, 36), 15, 7)
    p.drawEllipse(QPointF(46, 34), 7, 6)
    p.setPen(QColor(38, 30, 26))
    p.drawLine(QPointF(53, 34), QPointF(62, 30))
    p.setBrush(QColor(210, 225, 235, 170))
    p.drawPolygon(
        QPolygonF([QPointF(30, 30), QPointF(12, 18), QPointF(16, 30), QPointF(30, 33)])
    )
    p.drawPolygon(
        QPolygonF([QPointF(30, 42), QPointF(12, 52), QPointF(16, 41), QPointF(30, 39)])
    )
    p.end()
    return QIcon(pm)


class App(QObject):
    def __init__(self, qapp: QApplication):
        super().__init__()
        self.qapp = qapp
        self.area = _virtual_area()
        self.sound = Sound()
        self.store = Store()
        self.corpses = CorpseLayer(self.area)
        self.corpses.show()

        self.bugs: list[Mosquito] = []
        self.pending: list[float] = []
        self.count = 1
        self.immortal = False
        self.prefs = P.Prefs()
        P.show_icons()  # 上次要是崩了，别把桌面图标留在隐藏状态

        diff = self.prefs.get("difficulty")
        self.difficulty = diff if diff in C.DIFFICULTIES else C.DEFAULT_DIFFICULTY
        self.session: Session | None = None
        self._hidden = None  # 被收起来的窗口
        self._wall_on = False  # 开局是不是铺了自己的壁纸
        self.esc = EscWatcher()
        self.esc.escaped.connect(self.on_escape)
        # 应用级兜底：不管当前是哪个窗口在前台，Esc 事件进到消息循环就拦下来。
        # macOS 上监听窗拿不到焦点，单靠它的 keyPressEvent 不可靠，这里统一收。
        # Windows 走底层键盘钩子，本来就全局有效，不重复挂，免得一次 Esc 触发两遍。
        if sys.platform != "win32":
            self.qapp.installEventFilter(self)

        self.start_panel = None
        self.result_panel = None
        self.board_panel = None
        self.hud = Hud()
        self.hud.end_requested.connect(self.end_session)  # 右上角 ✕ = 打完这局，结算并记成绩
        self.hud.hide()

        self._clock = QElapsedTimer()
        self._clock.start()
        self._last = 0.0
        self.timer = QTimer()
        self.timer.timeout.connect(self._tick)
        self.timer.start(int(1000 / C.FPS))

        self._build_tray()
        if self.sound.ok:
            self.sound.set_buzz(True)
        self.show_start()

        # 调试/录屏用：设了 MOSQUITO_AUTOSTART=infinite 或 timed 就自动开一局
        auto = os.environ.get("MOSQUITO_AUTOSTART", "")
        if auto in MODES:
            QTimer.singleShot(500, lambda: self.start_session(auto))

    # ---------- 面板 ----------

    def _clear_panels(self) -> None:
        for name in ("start_panel", "result_panel", "board_panel"):
            w = getattr(self, name)
            if w is not None:
                w.hide()
                w.deleteLater()
                setattr(self, name, None)

    def show_start(self) -> None:
        self._clear_panels()
        self.start_panel = StartPanel(
            self.store,
            self.difficulty,
            on_start=self.start_session,
            on_board=self.show_board,
            on_quit=self.quit,
            on_diff=self.set_difficulty,
        )
        self.start_panel.center()
        self.start_panel.show()
        self.start_panel.raise_()

    def show_result(self, session: Session, rank: int | None, best: int) -> None:
        self._clear_panels()
        self.result_panel = ResultPanel(
            on_again=lambda: self.start_session(session.mode),
            on_board=lambda: self.show_board(session.difficulty),
            on_close=self.show_start,
        )
        self.result_panel.show_result(session, rank, best)
        self.result_panel.center()
        self.result_panel.show()

    def show_board(self, difficulty: str | None = None) -> None:
        self._clear_panels()
        self.board_panel = BoardPanel(
            self.store, difficulty or self.difficulty, on_close=self._close_board
        )
        self.board_panel.center()
        self.board_panel.show()

    def _close_board(self) -> None:
        if self.board_panel:
            self.board_panel.hide()
            self.board_panel.deleteLater()
            self.board_panel = None
        if self.session is None:
            self.show_start()

    def set_difficulty(self, key: str) -> None:
        if key not in C.DIFFICULTIES:
            return
        self.difficulty = key
        self.prefs.set("difficulty", key)
        if self.start_panel is not None:
            self.show_start()

    # ---------- 摸鱼：清空桌面 / Esc 回桌面 ----------

    def clear_desktop_on(self) -> bool:
        return bool(self.prefs.get("clear_desktop")) and P.available()

    def _hide_desktop(self) -> None:
        """把别家窗口收起来、盖一层干净壁纸，只留桌面和蚊子。"""
        if self._hidden is not None or not self.clear_desktop_on():
            return
        self._show_wallpaper()
        self._hidden = P.hide_others()

    def _show_wallpaper(self) -> None:
        """给尸体层铺一张自己的壁纸（不动系统设置），再把 HUD 顶回来。"""
        if self._wall_on:
            return
        pm = W.backdrop()
        if pm is None:
            return
        # 壁纸和尸体画在同一层：两个透明层抢 z 顺序时，输的那层会被完全盖住
        self.corpses.set_backdrop(pm, W.cover_area())
        self._wall_on = True
        P.send_to_top(self.corpses)
        P.send_to_top(self.hud)

    def _drop_wallpaper(self) -> None:
        if not self._wall_on:
            return
        self.corpses.set_backdrop(None, self.area)
        self._wall_on = False

    def _restore_desktop(self) -> None:
        self._drop_wallpaper()
        if self._hidden is not None:
            P.restore(self._hidden)
            self._hidden = None

    def set_clear_desktop(self, on: bool) -> None:
        self.prefs.set("clear_desktop", bool(on))
        if not on:
            self._restore_desktop()

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
            self.on_escape()
            return True
        return False

    def on_escape(self) -> None:
        """按 Esc：本局作废，桌面原样还回来。"""
        if self.session is not None:
            self.abort_session()
            return
        if self.board_panel is not None or self.result_panel is not None:
            self._clear_panels()
            self._restore_desktop()

    def abort_session(self) -> None:
        if self.session is None:
            return
        self.session = None
        for b in self.bugs:
            b.kill()
        self.bugs.clear()
        self.pending.clear()
        self.hud.hide()
        self.esc.stop()
        self.corpses.clear()  # 走了就别留一地尸体
        self._restore_desktop()
        self.tray.showMessage(
            "本局作废",
            "桌面已经还给你了，摸鱼记录不留痕。",
            QSystemTrayIcon.Information,
            2500,
        )

    # ---------- 局 ----------

    def start_session(self, mode: str) -> None:
        self._clear_panels()
        for b in self.bugs:
            b.kill()
        self.bugs.clear()
        self.pending.clear()
        self.corpses.clear()

        self.session = Session(mode, self.difficulty)
        self._hide_desktop()
        self.esc.start()
        self.hud.update_hud(self.session)
        self.hud.place()
        self.hud.show()
        # 注意：不要对 Hud 调 activateWindow()。它是 WA_ShowWithoutActivating 的
        # Tool 置顶窗，一旦被提成 key window，macOS 在点击窗外时会合成一次"取消(Esc)"，
        # 导致点一下桌面空白就误作废本局。Esc 键盘兜底由全局事件过滤器 + catcher 负责。
        for _ in range(self.count):
            self._spawn()
        # 面板隐藏后，对局窗要主动前置到前台，否则 Tool 窗会停在后台层级看不到。
        # 只在 macOS 上这么做：Windows 的置顶层本来就压在最上面，主动 activate
        # 反而会把焦点从别的窗口抢过来（摸鱼的时候最忌讳这个）。
        self.hud.raise_()
        for b in self.bugs:
            b.raise_()
        if sys.platform == "darwin":
            self.hud.activateWindow()
            self.qapp.setActiveWindow(self.hud)

    def end_session(self) -> None:
        if self.session is None:
            return
        s = self.session
        self.session = None
        for b in self.bugs:
            b.kill()
        self.bugs.clear()
        self.pending.clear()
        self.hud.hide()
        self.esc.stop()
        self.corpses.clear()  # 一局结束就清场，别把尸体留在桌面上
        self._restore_desktop()

        rank = self.store.add(s.mode, s.difficulty, s.score)
        best = self.store.best(s.mode, s.difficulty)
        self.show_result(s, rank, best)

    def _spawn(self) -> None:
        bug = Mosquito(self.area, self._on_swat, C.DIFFICULTIES[self.difficulty])
        bug.invincible = self.immortal
        bug.show()
        self.bugs.append(bug)

    def _on_swat(self, pos: QPointF, heading: float) -> None:
        if self.session is None:
            return
        self.corpses.add_corpse(pos, heading)
        self.sound.slap()
        if self.session.hit():
            self.end_session()
            return
        # 隔一会儿补一只，不然拍完这只就没得打了
        self.pending.append(C.RESPAWN_DELAY)

    def _tick(self) -> None:
        now = self._clock.elapsed() / 1000.0
        dt = min(0.05, max(0.0, now - self._last))
        self._last = now
        if dt <= 0.0:
            return

        for bug in list(self.bugs):
            if bug.alive:
                bug.step(dt)
        self.bugs = [b for b in self.bugs if b.alive]
        self.corpses.tick(dt)

        if self.session is None:
            return

        self.session.check_time()
        if self.session.over:
            self.end_session()
            return
        self.hud.update_hud(self.session)

        alive = sum(1 for b in self.bugs if b.alive)
        still = []
        for t in self.pending:
            t -= dt
            if t <= 0:
                if alive < self.count:
                    self._spawn()
                    alive += 1
            else:
                still.append(t)
        self.pending = still

    # ---------- 托盘 ----------

    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(_tray_icon())
        self.tray.setToolTip("屏幕上有只蚊子")
        menu = QMenu()

        act_inf = QAction("无限模式", menu)
        act_inf.triggered.connect(lambda: self.start_session("infinite"))
        menu.addAction(act_inf)

        act_tim = QAction("限时 30 秒", menu)
        act_tim.triggered.connect(lambda: self.start_session("timed"))
        menu.addAction(act_tim)

        act_end = QAction("结束本局（Esc）", menu)
        act_end.triggered.connect(self.end_session)
        menu.addAction(act_end)

        menu.addSeparator()

        self.act_cleardesk = QAction("开局清空桌面", menu, checkable=True)
        self.act_cleardesk.setChecked(bool(self.prefs.get("clear_desktop")))
        self.act_cleardesk.setEnabled(P.available())
        self.act_cleardesk.triggered.connect(self.set_clear_desktop)
        menu.addAction(self.act_cleardesk)

        diff_menu = menu.addMenu("难度")
        group = QActionGroup(diff_menu)
        group.setExclusive(True)
        for key in ("easy", "normal", "hard", "hell"):
            act = QAction(diff_name(key), diff_menu, checkable=True)
            act.setChecked(key == self.difficulty)
            act.triggered.connect(lambda _=False, k=key: self._tray_difficulty(k))
            group.addAction(act)
            diff_menu.addAction(act)
        self.diff_actions = group

        for n in (1, 2, 3):
            act = QAction(f"{n} 只同时飞", menu, checkable=True)
            act.setChecked(n == self.count)
            act.triggered.connect(lambda _=False, n=n: self.set_count(n))
            menu.addAction(act)

        menu.addSeparator()

        act_board = QAction("排行榜", menu)
        act_board.triggered.connect(lambda: self.show_board())
        menu.addAction(act_board)

        self.act_buzz = QAction("嗡嗡声", menu, checkable=True)
        self.act_buzz.setChecked(self.sound.ok)
        self.act_buzz.setEnabled(self.sound.ok)
        self.act_buzz.triggered.connect(self.sound.set_buzz)
        menu.addAction(self.act_buzz)

        self.act_immortal = QAction("拍不死模式", menu, checkable=True)
        self.act_immortal.triggered.connect(self.set_immortal)
        menu.addAction(self.act_immortal)

        act_clear = QAction("清扫尸体", menu)
        act_clear.triggered.connect(self.corpses.clear)
        menu.addAction(act_clear)

        menu.addSeparator()
        act_quit = QAction("放过我", menu)
        act_quit.triggered.connect(self.quit)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.show()

    def _tray_difficulty(self, key: str) -> None:
        self.difficulty = key
        self.prefs.set("difficulty", key)
        if self.start_panel is not None:
            self.show_start()

    def set_count(self, n: int) -> None:
        self.count = n
        alive = [b for b in self.bugs if b.alive]
        while self.session is not None and len(alive) < n:
            self._spawn()
            alive = [b for b in self.bugs if b.alive]
        while len(alive) > n:
            alive[-1].kill()
            alive.pop()

    def set_immortal(self, checked: bool) -> None:
        self.immortal = checked
        for b in self.bugs:
            b.invincible = checked

    def quit(self) -> None:
        self.esc.stop()
        self._restore_desktop()
        self.corpses.clear()
        self.sound.stop()
        self.tray.hide()
        self.qapp.quit()


def main() -> int:
    QApplication.setApplicationName("Screen Mosquito")
    qapp = QApplication(sys.argv)
    qapp.setQuitOnLastWindowClosed(False)

    if not QSystemTrayIcon.isSystemTrayAvailable():
        print("系统托盘不可用", file=sys.stderr)

    app = App(qapp)
    qapp.aboutToQuit.connect(app.sound.stop)
    return qapp.exec()

