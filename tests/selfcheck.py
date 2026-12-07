"""自检：不用手动点，也能确认判定、飞行、计分和榜单是正常的。

    python tests/selfcheck.py

会把榜单写到一个临时目录，不动你真实的成绩。
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 榜单目录重定向到临时目录，避免污染真实存档
_TMP = tempfile.mkdtemp(prefix="mosquito-check-")
os.environ["LOCALAPPDATA"] = _TMP
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QPointF, QRect, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from mosquito import config as C
from mosquito.bug import Mosquito
from mosquito.game import Session, Store

app = QApplication(sys.argv)
AREA = QRect(0, 0, 1200, 800)
hits = []


def make(diff: str = "easy") -> Mosquito:
    bug = Mosquito(AREA, lambda p, h: hits.append(p), C.DIFFICULTIES[diff])
    bug.heading = 0.0
    bug.pos = QPointF(500, 500)
    return bug


def click(bug: Mosquito, x: float, y: float) -> None:
    ev = QMouseEvent(
        QEvent.MouseButtonPress,
        QPointF(x, y),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier,
    )
    bug.mousePressEvent(ev)


def check_bug() -> None:
    b = make()
    click(b, 75, 75)
    assert not b.alive, "正中心应该拍中"
    assert hits, "拍中应触发回调"

    b = make()
    click(b, 98, 75)
    assert not b.alive, "悠闲难度下身体前段应该拍中"

    b = make("hell")
    click(b, 98, 75)
    assert b.alive, "地狱难度下同样位置不该拍中"
    assert b.startle > 0, "拍空应该有受惊反应"

    b = make()
    click(b, 20, 20)
    assert b.alive, "角落不该拍中"

    b = make()
    b.invincible = True
    click(b, 75, 75)
    assert b.alive, "拍不死模式下不该死"

    b = make()
    for _ in range(600):
        b.step(1 / 60)
    assert AREA.adjusted(-60, -60, 60, 60).contains(
        b.pos.toPoint()
    ), f"飞出区域 {b.pos}"


def check_session() -> None:
    inf = Session("infinite", "normal")
    assert inf.cap == 500 and inf.remaining() is None
    for _ in range(499):
        assert not inf.hit()
    assert inf.hit() and inf.over, "第 500 只应该结束无限模式"

    tim = Session("timed", "hard")
    assert tim.cap is None and tim.remaining() is not None
    assert not tim.hit(), "限时模式拍一只不该结束"
    assert tim.remaining() <= 30.0


def check_store() -> None:
    st = Store()
    assert st.best("infinite", "normal") == 0, "空榜应该是 0"

    rank = st.add("infinite", "normal", 12)
    assert rank == 1, f"第一条应该第 1 名，实际 {rank}"
    assert st.best("infinite", "normal") == 12

    st.add("infinite", "normal", 30)
    st.add("infinite", "normal", 5)
    assert st.best("infinite", "normal") == 30
    top = st.top("infinite", "normal")
    assert [x["score"] for x in top] == [30, 12, 5], top

    # 不同难度、不同模式互不影响
    assert st.best("infinite", "hell") == 0, "地狱榜不该混进普通榜成绩"
    assert st.best("timed", "normal") == 0, "限时榜不该混进无限榜成绩"
    assert st.add("timed", "normal", 7) == 1

    # 重新读盘还在
    again = Store()
    assert again.best("infinite", "normal") == 30, "存盘后读不回来"
    assert again.best("timed", "normal") == 7

    # 只留前十
    for i in range(20):
        st.add("timed", "normal", 100 + i)
    assert len(st.top("timed", "normal")) == 10


def check_prefs() -> None:
    from mosquito import platform_ops as P

    assert isinstance(P.available(), bool), "清桌面能力判断应该返回布尔"
    pf = P.Prefs()
    assert "clear_desktop" in pf.data, "偏好里该有清空桌面开关"
    before = pf.get("clear_desktop")
    pf.set("clear_desktop", not before)
    assert P.Prefs().get("clear_desktop") is (not before), "偏好没落盘"
    pf.set("clear_desktop", before)
    assert P.app_data_dir().is_absolute(), "数据目录该是绝对路径"


def main() -> int:
    check_bug()
    check_session()
    check_store()
    check_prefs()
    print("全部通过，共拍中", len(hits), "次")
    return 0


if __name__ == "__main__":
    sys.exit(main())