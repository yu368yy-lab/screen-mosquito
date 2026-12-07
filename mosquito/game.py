"""游戏模式、难度与本地纪录存档。

榜是按「模式 × 难度」分开的，一共 8 个榜，互不干扰。
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path

from .platform_ops import app_data_dir

APP_DIR = app_data_dir()
SCORE_FILE = APP_DIR / "scores.json"

MODES = {
    "infinite": {"name": "无限模式", "cap": 500, "short": "无限"},
    "timed": {"name": "限时模式", "cap": None, "duration": 30.0, "short": "30 秒"},
}


def board_key(mode: str, difficulty: str) -> str:
    return f"{mode}:{difficulty}"


class Store:
    """本地排行榜。就是一个 json，只存在这台机器上。"""

    def __init__(self) -> None:
        self.data: dict[str, list[dict]] = {}
        self.load()

    def load(self) -> None:
        try:
            if not SCORE_FILE.exists():
                return
            raw = json.loads(SCORE_FILE.read_text(encoding="utf-8"))
            for key, items in raw.items():
                if isinstance(items, list):
                    self.data[key] = [
                        x for x in items if isinstance(x, dict) and "score" in x
                    ][:10]
            self._migrate_legacy()
        except Exception:
            self.data = {}

    def _migrate_legacy(self) -> None:
        """v0.2 的旧榜没有难度，统一归到普通难度。"""
        for mode in MODES:
            old = self.data.pop(mode, None)
            if old:
                key = board_key(mode, "normal")
                merged = self.data.get(key, []) + old
                merged.sort(key=lambda x: (-x["score"], x.get("ts", 0)))
                self.data[key] = merged[:10]

    def save(self) -> None:
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            SCORE_FILE.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:
            pass

    def top(self, mode: str, difficulty: str) -> list[dict]:
        return self.data.get(board_key(mode, difficulty), [])[:10]

    def best(self, mode: str, difficulty: str) -> int:
        top = self.top(mode, difficulty)
        return int(top[0]["score"]) if top else 0

    def add(self, mode: str, difficulty: str, score: int) -> int | None:
        """记一条成绩，返回名次（1 起）；没进前十返回 None。"""
        if score <= 0:
            return None
        key = board_key(mode, difficulty)
        items = self.data.setdefault(key, [])
        rec = {
            "score": int(score),
            "date": datetime.now().strftime("%m-%d %H:%M"),
            "ts": time.time(),
        }
        items.append(rec)
        items.sort(key=lambda x: (-x["score"], x.get("ts", 0)))
        del items[10:]
        self.save()
        try:
            return items.index(rec) + 1
        except ValueError:
            return None


class Session:
    """一局游戏。"""

    def __init__(self, mode: str, difficulty: str):
        cfg = MODES[mode]
        self.mode = mode
        self.difficulty = difficulty
        self.name = cfg["name"]
        self.cap = cfg["cap"]
        self.duration = cfg.get("duration")
        self.score = 0
        self.started = time.monotonic()
        self.over = False

    def remaining(self) -> float | None:
        if self.duration is None:
            return None
        return max(0.0, self.duration - (time.monotonic() - self.started))

    def elapsed(self) -> float:
        return max(0.0, time.monotonic() - self.started)

    def hit(self) -> bool:
        """记一次击杀。返回这一局是否该结束了。"""
        self.score += 1
        if self.cap is not None and self.score >= self.cap:
            self.over = True
        return self.over

    def check_time(self) -> bool:
        if self.duration is not None and self.remaining() <= 0.0:
            self.over = True
        return self.over