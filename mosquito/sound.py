"""程序合成的音效：蚊子的嗡嗡声，以及拍中的一声脆响。

不依赖任何音频素材文件，全部用波形算出来，随包体积为零。
"""

from __future__ import annotations

import math
import os
import random
import struct
import tempfile
import wave

SR = 22050


def _write_wav(path: str, samples: list[float]) -> None:
    frames = b"".join(
        struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples
    )
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(frames)


def _buzz_samples() -> list[float]:
    """1 秒无缝循环。频率都取整数赫兹，接缝处不会咔一下。"""
    n = SR
    out = []
    for i in range(n):
        t = i / SR
        # 主频随风轻微游移，保持整数周期
        f = 516 + 6 * math.sin(math.tau * t)
        s = (
            math.sin(math.tau * f * t)
            + 0.42 * math.sin(math.tau * 2 * f * t)
            + 0.16 * math.sin(math.tau * 3 * f * t)
        )
        # 双翅拍打的颤动
        trem = 0.62 + 0.38 * math.sin(math.tau * 9 * t)
        out.append(s * trem * 0.16)
    return out


def _slap_samples() -> list[float]:
    """拍蚊子的一声：短促的噪声爆 + 一记低频闷响。"""
    n = int(SR * 0.22)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 34.0)
        white = random.uniform(-1, 1)
        lp += (white - lp) * 0.55  # 一层低通，去掉刺耳的高频
        thump = math.sin(math.tau * 92 * t) * math.exp(-t * 26.0)
        out.append((lp * 0.55 * env + thump * 0.5) * 0.7)
    # 收尾淡出，避免爆音
    tail = int(SR * 0.01)
    for i in range(tail):
        out[-tail + i] *= 1.0 - i / tail
    return out


class Sound:
    """音效播放器。QtMultimedia 不可用时自动静音，不影响主流程。"""

    def __init__(self) -> None:
        self.ok = False
        self.buzz_on = True
        self._dir = os.path.join(tempfile.gettempdir(), "screen-mosquito")
        os.makedirs(self._dir, exist_ok=True)
        self._buzz_path = os.path.join(self._dir, "buzz.wav")
        self._slap_path = os.path.join(self._dir, "slap.wav")
        try:
            if not os.path.exists(self._buzz_path):
                _write_wav(self._buzz_path, _buzz_samples())
            if not os.path.exists(self._slap_path):
                _write_wav(self._slap_path, _slap_samples())

            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect

            self._buzz = QSoundEffect()
            self._buzz.setSource(QUrl.fromLocalFile(self._buzz_path))
            self._buzz.setLoopCount(QSoundEffect.Infinite)
            self._buzz.setVolume(0.10)

            self._slap = QSoundEffect()
            self._slap.setSource(QUrl.fromLocalFile(self._slap_path))
            self._slap.setVolume(0.55)
            self.ok = True
        except Exception:
            self.ok = False

    def set_buzz(self, on: bool) -> None:
        self.buzz_on = on
        if not self.ok:
            return
        if on:
            self._buzz.play()
        else:
            self._buzz.stop()

    def slap(self) -> None:
        if self.ok:
            self._slap.play()

    def stop(self) -> None:
        if self.ok:
            self._buzz.stop()