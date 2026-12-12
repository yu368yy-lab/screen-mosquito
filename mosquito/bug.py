"""蚊子本体：飞行物理 + 点击判定。画法在 render.py。"""

from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QColor, QCursor, QPainter
from PySide6.QtWidgets import QWidget

from . import config as C
from .render import draw_mosquito


# ---------- QPointF 小工具 ----------
def _len(p: QPointF) -> float:
    return math.hypot(p.x(), p.y())


def _add(a: QPointF, b: QPointF) -> QPointF:
    return QPointF(a.x() + b.x(), a.y() + b.y())


def _sub(a: QPointF, b: QPointF) -> QPointF:
    return QPointF(a.x() - b.x(), a.y() - b.y())


def _mul(p: QPointF, s: float) -> QPointF:
    return QPointF(p.x() * s, p.y() * s)


def _norm(p: QPointF) -> QPointF:
    n = _len(p)
    if n < 1e-6:
        return QPointF(1.0, 0.0)
    return QPointF(p.x() / n, p.y() / n)


class Mosquito(QWidget):
    """一只在屏幕上乱飞的蚊子。窗口很小，跟着蚊子移动。"""

    def __init__(self, area: QRect, on_swat, diff: dict | None = None):
        super().__init__(
            None,
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setFixedSize(C.WINDOW_SIZE, C.WINDOW_SIZE)

        self.area = QRect(area)
        self.on_swat = on_swat
        self.diff = diff or C.DIFFICULTIES[C.DEFAULT_DIFFICULTY]
        self.speed_min, self.speed_max = self.diff["speed"]
        self.fear_radius, self.fear_force = self.diff["fear"]
        self.land_chance = self.diff["land"]
        self.hit_radius = self.diff["hit"]

        self.alive = True
        self.invincible = False

        self.pos = self._random_point()
        ang = random.uniform(0.0, math.tau)
        self.vel = QPointF(math.cos(ang), math.sin(ang)) * random.uniform(
            self.speed_min * 1.5, self.speed_max * 0.6
        )
        self.heading = ang
        self.phase = random.uniform(0.0, 20.0)
        self.rest = 0.0
        self.startle = 0.0

        self.target = self._random_point()
        self.target_timer = random.uniform(0.7, 2.0)
        self.jitter = QPointF(0.0, 0.0)

        self._sync_window()

    # ---------- 飞行 ----------

    def _random_point(self) -> QPointF:
        a = self.area
        m = 8
        return QPointF(
            random.uniform(a.left() + m, a.right() - m),
            random.uniform(a.top() + m, a.bottom() - m),
        )

    def _sync_window(self) -> None:
        half = C.WINDOW_SIZE / 2
        self.move(int(round(self.pos.x() - half)), int(round(self.pos.y() - half)))

    def step(self, dt: float) -> None:
        if not self.alive:
            return

        self.phase += dt
        self.startle = max(0.0, self.startle - dt)

        # 换巡游目标；到点了有概率停下来歇一会儿，这时候最好拍
        self.target_timer -= dt
        if self.target_timer <= 0.0 or _len(_sub(self.target, self.pos)) < 40:
            self.target = self._random_point()
            self.target_timer = random.uniform(0.6, 1.8)
            if self.rest <= 0.0 and random.random() < self.land_chance:
                self.rest = random.uniform(*C.LAND_TIME)

        base_speed = random.uniform(self.speed_min, self.speed_max)
        if self.rest > 0.0:
            self.rest -= dt
            base_speed = 0.0
        elif self.startle > 0.0:
            base_speed = self.speed_max * 1.25

        # 躲避鼠标
        cur = QCursor.pos()
        away = _sub(self.pos, QPointF(cur.x(), cur.y()))
        dist = _len(away)
        if dist < self.fear_radius:
            push = (self.fear_radius - dist) / self.fear_radius
            self.vel = _add(self.vel, _mul(_norm(away), self.fear_force * push * dt))

        # 朝目标转向
        desired = _mul(_norm(_sub(self.target, self.pos)), base_speed)
        self.vel = _add(self.vel, _mul(_sub(desired, self.vel), 3.2 * dt))

        # 随机抖动
        scale = 260.0 if self.rest > 0.0 else 700.0
        self.jitter = _add(
            _mul(self.jitter, 0.88),
            QPointF(random.uniform(-1, 1), random.uniform(-1, 1)),
        )
        self.vel = _add(self.vel, _mul(self.jitter, scale * dt))

        # 限速
        sp = _len(self.vel)
        if sp > self.speed_max * 1.4:
            self.vel = _mul(self.vel, self.speed_max * 1.4 / sp)
        elif 0 < sp < self.speed_min * 0.6:
            self.vel = _mul(_norm(self.vel), self.speed_min * 0.6)

        self.pos = _add(self.pos, _mul(self.vel, dt))

        # 边缘反弹
        a = self.area
        pad = 6
        if self.pos.x() < a.left() + pad:
            self.pos.setX(a.left() + pad)
            self.vel.setX(abs(self.vel.x()) * 0.7)
        elif self.pos.x() > a.right() - pad:
            self.pos.setX(a.right() - pad)
            self.vel.setX(-abs(self.vel.x()) * 0.7)
        if self.pos.y() < a.top() + pad:
            self.pos.setY(a.top() + pad)
            self.vel.setY(abs(self.vel.y()) * 0.7)
        elif self.pos.y() > a.bottom() - pad:
            self.pos.setY(a.bottom() - pad)
            self.vel.setY(-abs(self.vel.y()) * 0.7)

        # 朝向跟随速度
        if _len(self.vel) > 1.0:
            want = math.atan2(self.vel.y(), self.vel.x())
            diff = (want - self.heading + math.pi) % math.tau - math.pi
            self.heading += diff * min(1.0, 12.0 * dt)

        self._sync_window()
        self.update()

    # ---------- 交互 ----------

    def mousePressEvent(self, e):  # noqa: N802
        local = QPointF(
            e.position().x() - C.WINDOW_SIZE / 2,
            e.position().y() - C.WINDOW_SIZE / 2,
        )
        # 转到身体坐标系，用椭圆判定；难度越高判定越小
        ca, sa = math.cos(-self.heading), math.sin(-self.heading)
        bx = local.x() * ca - local.y() * sa
        by = local.x() * sa + local.y() * ca
        hit = abs(bx) < self.hit_radius * 0.95 and abs(by) < self.hit_radius * 0.47
        hit = hit or math.hypot(local.x(), local.y()) < self.hit_radius

        if hit and not self.invincible:
            self.kill()
            self.on_swat(QPointF(self.pos), self.heading)
        elif not self.invincible:
            # 拍空：受惊，朝反方向窜走
            self.startle = C.STARTLE_TIME
            click_x = e.position().x() - C.WINDOW_SIZE / 2
            click_y = e.position().y() - C.WINDOW_SIZE / 2
            away_from_click = _norm(_sub(QPointF(0, 0), QPointF(click_x, click_y)))
            self.vel = _add(self.vel, _mul(away_from_click, 420.0))
        e.accept()

    def kill(self) -> None:
        self.alive = False
        self.hide()

    # ---------- 绘制 ----------

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        # 整块窗口铺一层几乎看不见的底色：分层窗口的完全透明像素会被鼠标穿透，
        # 只覆盖蚊子身体的话，点翅膀或腿旁边就"没反应"了。alpha=2 肉眼看不出来，
        # 但足以让这块区域接住鼠标。
        p.fillRect(self.rect(), QColor(255, 255, 255, 2))
        p.translate(C.WINDOW_SIZE / 2, C.WINDOW_SIZE / 2)
        p.rotate(math.degrees(self.heading))
        # 停下歇脚时翅膀也放慢
        speed = 0.35 if self.rest > 0.0 else 1.0
        draw_mosquito(p, self.phase * speed)