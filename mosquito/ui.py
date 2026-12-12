"""界面：开始面板、计分条、结算卡、双列排行榜。"""

from __future__ import annotations

import datetime
import sys
from pathlib import Path

from PySide6.QtCore import QRectF, QStandardPaths, Qt, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import config as C
from .game import MODES, Store

ACCENT = "#E2603F"
DIM = "rgba(255,255,255,0.45)"

DIFF_ORDER = ["easy", "normal", "hard", "hell"]


def diff_name(key: str) -> str:
    return C.DIFFICULTIES[key]["name"]


BTN_QSS = """
QPushButton {
    background: rgba(255,255,255,0.09);
    border: 1px solid rgba(255,255,255,0.14);
    border-radius: 10px;
    color: #ededed;
    font-size: 14px;
    padding: 9px 16px;
}
QPushButton:hover { background: rgba(255,255,255,0.17); }
QPushButton:pressed { background: rgba(255,255,255,0.24); }
QPushButton#primary {
    background: %s;
    border: none;
    color: #fff;
    font-size: 15px;
    font-weight: 600;
}
QPushButton#primary:hover { background: #ef6c48; }
QPushButton#ghost {
    background: transparent;
    border: none;
    color: rgba(255,255,255,0.55);
    font-size: 13px;
    padding: 4px 8px;
}
QPushButton#ghost:hover { color: #fff; }
QPushButton#chip {
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 8px;
    color: rgba(255,255,255,0.55);
    font-size: 13px;
    padding: 6px 0px;
}
QPushButton#chip:hover { background: rgba(255,255,255,0.12); }
QPushButton#chip:checked {
    background: rgba(226,96,63,0.92);
    border: 1px solid transparent;
    color: #fff;
}
""" % ACCENT


def _font(size: int, bold: bool = False) -> QFont:
    f = QFont("Microsoft YaHei UI")
    f.setPointSize(size)
    f.setBold(bold)
    return f


def _label(text: str, size: int = 10, bold: bool = False, color: str = "#ededed") -> QLabel:
    lab = QLabel(text)
    lab.setFont(_font(size, bold))
    lab.setStyleSheet(f"color: {color}; background: transparent;")
    return lab


class Card(QWidget):
    """圆角深色卡片，所有面板的底座。"""

    def __init__(self, w: int, h: int):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        # macOS 上 NSPanel 默认"应用一失焦就把面板移出屏幕"（hidesOnDeactivate=YES），
        # 表现为点一下桌面空白蚊子和计分条全消失。这个属性让 tool 窗失焦也保持显示。
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(w, h)
        self.setStyleSheet(BTN_QSS)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(QColor(255, 255, 255, 32), 1))
        p.setBrush(QColor(20, 22, 26, 255))
        p.drawRoundedRect(r, 18, 18)

    def center(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen:
            g = screen.availableGeometry()
            self.move(g.center().x() - self.width() // 2,
                      g.center().y() - self.height() // 2 - 40)


def _chips(parent, keys, current: str, on_pick) -> QButtonGroup:
    """一排难度选择按钮。"""
    box = QButtonGroup(parent)
    box.setExclusive(True)
    row = QHBoxLayout()
    row.setSpacing(8)
    for key in keys:
        b = QPushButton(diff_name(key))
        b.setObjectName("chip")
        b.setCheckable(True)
        b.setFixedWidth(88)
        b.setCursor(Qt.PointingHandCursor)
        b.setChecked(key == current)
        b.clicked.connect(lambda _=False, k=key: on_pick(k))
        box.addButton(b)
        row.addWidget(b)
    return row


class StartPanel(Card):
    def __init__(self, store: Store, difficulty: str, on_start, on_board, on_quit, on_diff):
        super().__init__(440, 424)
        self.difficulty = difficulty

        lay = QVBoxLayout(self)
        lay.setContentsMargins(30, 26, 30, 22)
        lay.setSpacing(6)

        lay.addWidget(_label("屏幕上有只蚊子", 18, True))
        lay.addWidget(_label("拍中它会掉在桌面上，一直留着。", 10, False, DIM))
        lay.addSpacing(4)
        lay.addWidget(_label("开局会收起窗口、藏起图标、换张壁纸，Esc 一键还原。", 9, False, DIM))
        lay.addSpacing(16)

        lay.addWidget(_label("难度", 9, False, DIM))
        lay.addLayout(_chips(self, DIFF_ORDER, difficulty, on_diff))
        lay.addSpacing(16)

        b_inf = QPushButton("无限模式 · 打到 500 只")
        b_inf.setObjectName("primary")
        b_inf.setCursor(Qt.PointingHandCursor)
        b_inf.clicked.connect(lambda: on_start("infinite"))
        lay.addWidget(b_inf)
        lay.addSpacing(8)

        b_tim = QPushButton("限时模式 · 30 秒能拍几只")
        b_tim.setCursor(Qt.PointingHandCursor)
        b_tim.clicked.connect(lambda: on_start("timed"))
        lay.addWidget(b_tim)

        lay.addStretch(1)
        lay.addWidget(_label(
            f"本难度最好：无限 {store.best('infinite', difficulty)} 只 · "
            f"30 秒 {store.best('timed', difficulty)} 只",
            9, False, DIM))

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        b_board = QPushButton("排行榜")
        b_board.setObjectName("ghost")
        b_board.setCursor(Qt.PointingHandCursor)
        b_board.clicked.connect(on_board)
        bottom.addWidget(b_board)
        b_quit = QPushButton("退出")
        b_quit.setObjectName("ghost")
        b_quit.setCursor(Qt.PointingHandCursor)
        b_quit.clicked.connect(on_quit)
        bottom.addWidget(b_quit)
        lay.addLayout(bottom)


class Hud(Card):
    """游戏进行中的小悬浮条：左边计数，右边计时，右上角一个收工按钮。"""

    end_requested = Signal()

    def __init__(self):
        super().__init__(300, 78)
        # macOS 上去掉了这个属性（NSPanel 在 WA_ShowWithoutActivating 下前置不出来），
        # Windows 保留：计分条不该把自己提成前台窗口，否则会抢走别的程序的焦点。
        if sys.platform != "darwin":
            self.setAttribute(Qt.WA_ShowWithoutActivating)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 12, 50, 12)  # 右边留出 ✕ 的位置
        lay.setSpacing(2)

        self.mode_label = _label("无限模式", 9, False, DIM)
        lay.addWidget(self.mode_label)

        row = QHBoxLayout()
        row.setSpacing(6)
        self.score_label = QLabel("0")
        self.score_label.setTextFormat(Qt.RichText)
        self.score_label.setFont(_font(24, True))
        self.score_label.setStyleSheet("color: #ededed; background: transparent;")
        row.addWidget(self.score_label)
        row.addStretch(1)
        self.right = _label("", 13, True, ACCENT)
        row.addWidget(self.right)
        lay.addLayout(row)

        self.end_btn = QToolButton(self)
        self.end_btn.setText("✕")
        self.end_btn.setFixedSize(24, 24)
        self.end_btn.setCursor(Qt.PointingHandCursor)
        self.end_btn.setToolTip("打完这局并记成绩（Esc 是作废）")
        self.end_btn.setStyleSheet(
            "QToolButton {"
            "  color: #d3d8e0; background: rgba(255,255,255,0.10);"
            "  border: none; border-radius: 12px; font-size: 12px;"
            "}"
            "QToolButton:hover { color: #ffffff; background: rgba(226,96,63,0.9); }"
            "QToolButton:pressed { background: rgba(226,96,63,1.0); }"
        )
        self.end_btn.move(self.width() - 13 - 24, 13)
        # 按钮只负责长相，点击统一由 Hud 自己判位置，避免子控件命中路径差异
        self.end_btn.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._hot = False
        self.setMouseTracking(True)

    # ---- 关掉本局：右上角一小块都可点，不吃像素级命中 ----
    def _close_hit(self, pos) -> bool:
        return pos.x() >= self.width() - 50 and pos.y() <= 50

    def _set_hot(self, on: bool) -> None:
        if on == self._hot:
            return
        self._hot = on
        self.end_btn.setStyleSheet(
            "QToolButton {"
            "  color: #ffffff; background: rgba(226,96,63,0.9);"
            "  border: none; border-radius: 12px; font-size: 12px;"
            "}" if on else
            "QToolButton {"
            "  color: #d3d8e0; background: rgba(255,255,255,0.10);"
            "  border: none; border-radius: 12px; font-size: 12px;"
            "}"
        )

    def mouseMoveEvent(self, e):  # noqa: N802
        self._set_hot(self._close_hit(e.position()))
        super().mouseMoveEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        self._set_hot(False)
        super().leaveEvent(e)

    def mousePressEvent(self, e):  # noqa: N802
        if e.button() == Qt.LeftButton and self._close_hit(e.position()):
            self.end_requested.emit()
            e.accept()
            return
        super().mousePressEvent(e)

    def place(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen:
            g = screen.availableGeometry()
            self.move(g.right() - self.width() - 28, g.top() + 28)

    def update_hud(self, session) -> None:
        rem = session.remaining()
        rem_s = None if rem is None else int(rem + 0.99)
        # 无限模式没有倒计时，就把已经打了多久显示出来
        used_s = int(session.elapsed()) if rem is None else None
        key = (session.name, session.difficulty, session.score, session.cap, rem_s, used_s)
        if getattr(self, "_key", None) == key:
            return
        self._key = key

        self.mode_label.setText(f"{session.name} · {diff_name(session.difficulty)}")
        tail = f" / {session.cap}" if session.cap else " 只"
        self.score_label.setText(
            f"{session.score}<span style='font-size:10pt; font-weight:400;"
            f" color:rgba(255,255,255,0.42)'>{tail}</span>"
        )
        if rem_s is not None:
            self.right.setText(f"{rem_s}s")
        elif used_s is not None:
            self.right.setText(f"{used_s // 60:02d}:{used_s % 60:02d}")


class ResultPanel(Card):
    def __init__(self, on_again, on_board, on_close):
        super().__init__(390, 350)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 22)
        lay.setSpacing(4)

        lay.addWidget(_label("本局结束", 11, False, DIM))
        lay.addSpacing(6)

        self.score = QLabel("0")
        self.score.setTextFormat(Qt.RichText)
        self.score.setFont(_font(40, True))
        self.score.setStyleSheet("color: #ededed; background: transparent;")
        lay.addWidget(self.score)
        self.rank = _label("", 11, False, ACCENT)
        lay.addWidget(self.rank)
        lay.addSpacing(10)
        self.best = _label("", 10, False, DIM)
        lay.addWidget(self.best)
        lay.addStretch(1)

        b_again = QPushButton("再来一局")
        b_again.setObjectName("primary")
        b_again.setCursor(Qt.PointingHandCursor)
        b_again.clicked.connect(on_again)
        lay.addWidget(b_again)
        lay.addSpacing(8)

        row = QHBoxLayout()
        b_board = QPushButton("排行榜")
        b_board.setCursor(Qt.PointingHandCursor)
        b_board.clicked.connect(on_board)
        row.addWidget(b_board)
        self.b_save = QPushButton("存成图")
        self.b_save.setCursor(Qt.PointingHandCursor)
        self.b_save.clicked.connect(self._save_image)
        row.addWidget(self.b_save)
        b_close = QPushButton("关闭")
        b_close.setCursor(Qt.PointingHandCursor)
        b_close.clicked.connect(on_close)
        row.addWidget(b_close)
        lay.addLayout(row)

    def show_result(self, session, rank: int | None, best: int) -> None:
        self.score.setText(
            f"{session.score}<span style='font-size:15pt; font-weight:400;"
            f" color:rgba(255,255,255,0.55)'> 只</span>"
        )
        title = f"{MODES[session.mode]['name']} · {diff_name(session.difficulty)}"
        if rank == 1:
            self.rank.setText("新纪录！")
        elif rank:
            self.rank.setText(f"{title} 第 {rank} 名")
        else:
            self.rank.setText(f"{title} · 没进前十")
        self.best.setText(f"这个榜的最好成绩 {best} 只")
        self.b_save.setText("存成图")

    def _save_image(self) -> None:
        shots = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
        folder = Path(shots) / "ScreenMosquito" if shots else Path.home() / "ScreenMosquito"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.grab().save(str(folder / f"战绩_{stamp}.png"), "PNG")
            self.b_save.setText("已保存 ✓")
        except Exception:
            self.b_save.setText("保存失败")


class BoardPanel(Card):
    """两个模式各占一列，互不干扰。"""

    def __init__(self, store: Store, difficulty: str, on_close):
        super().__init__(680, 470)
        self.store = store
        self.difficulty = difficulty

        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(10)

        head = QHBoxLayout()
        head.addWidget(_label("本地排行榜", 16, True))
        head.addStretch(1)
        b_close = QPushButton("✕")
        b_close.setObjectName("ghost")
        b_close.setCursor(Qt.PointingHandCursor)
        b_close.clicked.connect(on_close)
        head.addWidget(b_close)
        lay.addLayout(head)

        self.diff_row = QHBoxLayout()
        lay.addLayout(self.diff_row)
        self._build_chips(difficulty)

        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background: rgba(255,255,255,0.10);")
        lay.addWidget(line)

        cols = QHBoxLayout()
        cols.setSpacing(22)
        self.col_inf = self._build_column(cols, "无限模式 · 打到 500 只")
        sep = QFrame()
        sep.setFixedWidth(1)
        sep.setStyleSheet("background: rgba(255,255,255,0.08);")
        cols.addWidget(sep)
        self.col_tim = self._build_column(cols, "限时模式 · 30 秒")
        lay.addLayout(cols)
        lay.addStretch(1)
        lay.addWidget(_label("成绩只保存在这台电脑上，不上传任何服务器。", 9, False, DIM))

        self.refresh()

    def _build_chips(self, current: str) -> None:
        while self.diff_row.count():
            item = self.diff_row.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        for key in DIFF_ORDER:
            b = QPushButton(diff_name(key))
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setFixedWidth(88)
            b.setCursor(Qt.PointingHandCursor)
            b.setChecked(key == current)
            b.clicked.connect(lambda _=False, k=key: self.switch(k))
            self.diff_row.addWidget(b)
        self.diff_row.addStretch(1)

    def _build_column(self, parent, title: str) -> QVBoxLayout:
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(_label(title, 10, True, "rgba(255,255,255,0.72)"))
        col.addSpacing(4)
        box = QWidget()
        rows = QVBoxLayout(box)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(0)
        col.addWidget(box, 1)
        parent.addLayout(col, 1)
        return rows

    def switch(self, difficulty: str) -> None:
        self.difficulty = difficulty
        self._build_chips(difficulty)
        self.refresh()

    def _fill(self, rows_lay: QVBoxLayout, mode: str) -> None:
        while rows_lay.count():
            item = rows_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        rows = self.store.top(mode, self.difficulty)
        if not rows:
            rows_lay.addWidget(_label("还没有成绩", 9, False, DIM))
            rows_lay.addStretch(1)
            return
        for i, row in enumerate(rows, start=1):
            color = {1: "#F0C24B", 2: "#CFD6DC", 3: "#D89A63"}.get(i, "#ededed")
            line = QWidget()
            h = QHBoxLayout(line)
            h.setContentsMargins(4, 4, 4, 4)
            h.setSpacing(10)
            h.addWidget(_label(str(i), 10, True, color))
            h.addWidget(_label(f"{row['score']} 只", 11, i <= 3, color))
            h.addStretch(1)
            h.addWidget(_label(row.get("date", ""), 8, False, DIM))
            rows_lay.addWidget(line)
        rows_lay.addStretch(1)

    def refresh(self) -> None:
        self._fill(self.col_inf, "infinite")
        self._fill(self.col_tim, "timed")