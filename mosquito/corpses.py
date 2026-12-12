"""尸体层：一张铺满桌面、完全不接收鼠标事件的全透明画布。

拍中的蚊子会掉在这上面，然后一直留在那儿。开局时这层还会顺手铺上干净壁纸——
壁纸和尸体画在同一层，省得两个透明层互相抢 z 顺序（抢输了尸体就被壁纸盖住）。
"""

from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from . import platform_ops as P

from . import config as C
from .render import draw_mosquito

_CORPSE_SIZE = 130


def render_corpse() -> QPixmap:
    """画一只dead蚊子，之后直接贴图，省得每帧重画。"""
    pm = QPixmap(_CORPSE_SIZE, _CORPSE_SIZE)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.translate(_CORPSE_SIZE / 2, _CORPSE_SIZE / 2)
    draw_mosquito(p, 0.0, dead=True)
    p.end()
    return pm


class CorpseLayer(QWidget):
    def __init__(self, area: QRect):
        super().__init__(
            None,
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
            | Qt.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setGeometry(area)
        self.area = QRect(area)
        self._items: list[dict] = []
        self._backdrop: QPixmap | None = None

    def showEvent(self, _e):  # noqa: N802
        super().showEvent(_e)
        P.click_through(self)  # 尸体层绝不能吃掉真实点击

    # ---------- 对外 ----------

    def set_backdrop(self, pixmap: QPixmap | None, area: QRect | None = None) -> None:
        """开局铺一张壁纸在尸体下面，收工时传 None 撤掉。"""
        self._backdrop = pixmap
        if area is not None:
            self.area = QRect(area)
            self.setGeometry(self.area)
        self.update()

    def add_corpse(self, global_pos: QPointF, heading: float) -> None:
        self._items.append(
            {
                "pix": render_corpse(),
                "pos": QPointF(global_pos),
                "age": 0.0,
                # 落地时歪一点，像被拍歪的
                "angle": math.degrees(heading) + random.uniform(-40, 40),
            }
        )
        if len(self._items) > C.CORPSE_LIMIT:
            self._items.pop(0)
        self.update()

    def clear(self) -> None:
        self._items.clear()
        self.update()

    def count(self) -> int:
        return len(self._items)

    def tick(self, dt: float) -> None:
        if not self._items:
            return
        moving = False
        for it in self._items:
            if it["age"] < C.CORPSE_FALL_TIME:
                it["age"] += dt
                moving = True
        if moving:
            self.update()

    # ---------- 绘制 ----------

    def _backdrop_src(self) -> QRectF:
        """铺满并裁切，避免壁纸被拉变形。"""
        pm = self._backdrop
        pw, ph = pm.width(), pm.height()
        ww, wh = self.width(), self.height()
        if pw <= 0 or ph <= 0 or ww <= 0 or wh <= 0:
            return QRectF(0, 0, pw, ph)
        scale = max(ww / pw, wh / ph)
        cw, ch = ww / scale, wh / scale
        return QRectF((pw - cw) / 2, (ph - ch) / 2, cw, ch)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        if self._backdrop is not None:
            p.fillRect(self.rect(), QColor("#f2ede2"))  # 兜底底色，避免露出一角桌面
            p.drawPixmap(self.rect(), self._backdrop, self._backdrop_src().toRect())
        if not self._items:
            return
        half = _CORPSE_SIZE / 2
        for it in self._items:
            t = min(1.0, it["age"] / C.CORPSE_FALL_TIME) if C.CORPSE_FALL_TIME > 0 else 1.0
            ease = 1.0 - (1.0 - t) ** 3            # 摔下来，先快后慢
            drop = C.CORPSE_FALL_DISTANCE * ease
            angle = it["angle"] * ease

            pos = it["pos"]
            p.save()
            p.translate(pos.x() - self.area.left(), pos.y() - self.area.top() + drop)
            p.rotate(angle)
            p.drawPixmap(
                QRectF(-half, -half, _CORPSE_SIZE, _CORPSE_SIZE),
                it["pix"],
                QRectF(0, 0, _CORPSE_SIZE, _CORPSE_SIZE),
            )
            p.restore()