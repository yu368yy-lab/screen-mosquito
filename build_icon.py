"""生成应用图标 app.ico（构建打包时用，不参与运行时）。"""

import sys

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from mosquito.app import _tray_icon

app = QApplication(sys.argv)
src = _tray_icon()

pm = QPixmap(256, 256)
pm.fill(QColor(0, 0, 0, 0))
p = QPainter(pm)
p.setRenderHint(QPainter.Antialiasing, True)
p.drawPixmap(QRectF(0, 0, 256, 256), src.pixmap(64, 64), QRectF(0, 0, 64, 64))
p.end()

for size, path in ((256, "icon.png"), (0, "app.ico")):
    if size:
        pm.save(path, "PNG")
    else:
        ok = pm.save(path, "ICO")
        print("ico saved:", ok)