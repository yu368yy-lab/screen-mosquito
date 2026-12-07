"""开局的干净壁纸。

有些壁纸和蚊子颜色几乎一样，蚊子飞过去根本看不见。所以开局直接铺一层自己的壁纸窗口，
把桌面盖住，只留下这张干净的背景；退出就收掉，系统壁纸一根手指都没动过。

想换成自己的图：把一张 PNG 放到 `%LOCALAPPDATA%\\ScreenMosquito\\wallpaper.png`，
程序会优先用它，没有就用这里画的浅米色渐变。
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPointF, QRect
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPixmap,
    QRadialGradient,
)

from . import platform_ops as P

NAME = "wallpaper_default.png"
CUSTOM = "wallpaper.png"


def custom_image() -> Path | None:
    p = P.app_data_dir() / CUSTOM
    return p if p.exists() else None


def generate(path: Path) -> Path:
    """画一张浅米色渐变 + 中间打光 + 四角压暗的壁纸。"""
    screen = QGuiApplication.primaryScreen()
    if screen:
        geo = screen.geometry()
        dpr = screen.devicePixelRatio()
        w, h = int(geo.width() * dpr), int(geo.height() * dpr)
    else:
        w, h = 2560, 1440
    w, h = max(1920, w), max(1080, h)

    img = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    base = QLinearGradient(0, 0, w, h)
    base.setColorAt(0.0, QColor("#f8f5ee"))
    base.setColorAt(0.42, QColor("#eee7da"))
    base.setColorAt(1.0, QColor("#cbc2b1"))
    p.fillRect(0, 0, w, h, base)

    light = QRadialGradient(QPointF(w * 0.3, h * 0.22), max(w, h) * 0.72)
    light.setColorAt(0.0, QColor(255, 255, 255, 120))
    light.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(0, 0, w, h, light)

    vignette = QRadialGradient(QPointF(w / 2, h / 2), max(w, h) * 0.62)
    vignette.setColorAt(0.5, QColor(70, 60, 48, 0))
    vignette.setColorAt(1.0, QColor(70, 60, 48, 100))
    p.fillRect(0, 0, w, h, vignette)
    p.end()

    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(path), "PNG")
    return path


def image_path() -> Path | None:
    """这次该用哪张图：用户的优先，否则现画一张。"""
    mine = custom_image()
    if mine:
        return mine
    cached = P.app_data_dir() / NAME
    if cached.exists():
        return cached
    try:
        return generate(cached)
    except Exception:
        return None


def backdrop() -> QPixmap | None:
    """取这张壁纸，铺在尸体层上。拿不到就返回 None。"""
    path = image_path()
    if path is None:
        return None
    pm = QPixmap(str(path))
    return None if pm.isNull() else pm


def cover_area() -> QRect:
    """壁纸盖的范围：主屏去掉任务栏那块。"""
    screen = QGuiApplication.primaryScreen()
    if screen is None:
        return QRect(0, 0, 1920, 1080)
    return screen.availableGeometry()
