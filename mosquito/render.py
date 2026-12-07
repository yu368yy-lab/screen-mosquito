"""蚊子的画法。活着、死了两套姿势，全部由 QPainter 现画，不用素材。"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient


def _legs_alive(p: QPainter, phase: float) -> None:
    p.setBrush(Qt.NoBrush)
    for i, ox in enumerate((2.5, -1.0, -5.0)):
        wob = math.sin(phase * 6.0 + i * 1.9) * 2.2
        for sign in (-1, 1):
            pen = QPen(QColor(34, 27, 23, 240), 1.0)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            path = QPainterPath(QPointF(ox, sign * 2.6))
            path.quadTo(ox - 2.0, sign * (13.0 + wob), ox - 13.0, sign * (15.0 + wob))
            p.drawPath(path)


def _legs_dead(p: QPainter) -> None:
    """死后六条腿往背上折起来——真实死蚊子就这个姿势。"""
    p.setBrush(Qt.NoBrush)
    for ox in (3.0, -2.0, -7.0):
        for sign in (-1, 1):
            pen = QPen(QColor(44, 36, 30, 235), 1.15)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            path = QPainterPath(QPointF(ox, sign * 2.2))
            path.lineTo(ox - 2.2, sign * 9.5)    # 先向外撑
            path.lineTo(ox - 8.5, sign * 7.0)    # 再折回来
            p.drawPath(path)


def _wings_alive(p: QPainter, phase: float) -> None:
    flap = math.sin(phase * 60.0)
    blur = 0.45 + 0.55 * abs(flap)
    for sign in (-1, 1):
        p.save()
        p.translate(1.0, sign * 2.0)
        p.rotate(sign * (-16 + flap * 6))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(226, 236, 244, int(52 + 46 * blur)))
        p.drawEllipse(QPointF(-9.0, 0.0), 11.5, 2.6)
        pen = QPen(QColor(255, 255, 255, int(76 * blur)), 0.6)
        p.setPen(pen)
        p.drawLine(QPointF(-18.0, 0.0), QPointF(0.5, 0.0))
        p.restore()


def _wings_dead(p: QPainter) -> None:
    """死后翅膀平摊在背上，压在身体下面。"""
    for sign in (-1, 1):
        p.save()
        p.translate(-10.5, sign * 3.0)
        p.rotate(sign * -2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(228, 232, 236, 105))
        p.drawEllipse(QPointF(0, 0), 11.0, 1.9)
        p.restore()


def draw_mosquito(p: QPainter, phase: float, dead: bool = False) -> None:
    """在调用者给定的原点处画一只蚊子，头朝 +X。"""
    # 柔光：不管壁纸什么颜色，都能看清轮廓
    halo = QRadialGradient(QPointF(0, 0), 30)
    halo.setColorAt(0.0, QColor(255, 255, 255, 16))
    halo.setColorAt(0.5, QColor(255, 255, 255, 7))
    halo.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(halo)
    p.drawEllipse(QPointF(0, 0), 30, 26)

    # 接触阴影
    p.setBrush(QColor(0, 0, 0, 40 if dead else 46))
    p.drawEllipse(QPointF(-6, 6), 22 if dead else 20, 6 if dead else 4)

    if dead:
        _wings_dead(p)
    else:
        _legs_alive(p, phase)

    # 腹部
    abdomen = QPainterPath(QPointF(-1.5, 0.0))
    abdomen.cubicTo(-8.0, -5.6, -18.0, -4.6, -26.0, -0.4)
    abdomen.cubicTo(-18.0, 4.6, -8.0, 5.6, -1.5, 0.0)
    p.setBrush(QColor(58, 48, 42) if dead else QColor(52, 42, 35, 250))
    p.setPen(QPen(QColor(226, 232, 238, 55), 0.9))
    p.drawPath(abdomen)
    p.setPen(Qt.NoPen)

    # 腹节横纹
    p.setBrush(QColor(206, 190, 170, 100 if dead else 118))
    for ox, hh in ((-7.0, 3.4), (-11.0, 3.0), (-15.0, 2.4), (-19.0, 1.6)):
        p.drawRect(QRectF(ox, -hh / 2, 1.1, hh))

    # 胸口
    p.setBrush(QColor(40, 33, 29) if dead else QColor(34, 27, 23, 252))
    p.drawEllipse(QPointF(1.0, 0.0), 5.0, 4.6)

    # 头
    p.setBrush(QColor(34, 28, 24) if dead else QColor(28, 22, 19, 252))
    p.drawEllipse(QPointF(6.6, 0.0), 3.5, 3.2)

    # 复眼（死了褪成灰）
    p.setBrush(QColor(118, 102, 96) if dead else QColor(88, 30, 34, 245))
    p.drawEllipse(QPointF(8.0, -1.7), 1.8, 1.6)
    p.drawEllipse(QPointF(8.0, 1.7), 1.8, 1.6)

    # 口器
    pen = QPen(QColor(46, 38, 33, 240), 1.0)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(9.6, 0.0), QPointF(24.0, 0.0))

    # 触须
    p.setPen(QPen(QColor(52, 44, 38, 205), 0.7))
    p.drawLine(QPointF(7.5, -2.0), QPointF(12.5, -5.5))
    p.drawLine(QPointF(7.5, 2.0), QPointF(12.5, 5.5))

    if dead:
        _legs_dead(p)
    else:
        _wings_alive(p, phase)