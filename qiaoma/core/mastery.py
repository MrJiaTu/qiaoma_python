"""单题的独立作答记录与间隔复习。"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from datetime import date, timedelta

_INTERVALS = (1, 3, 7, 14, 30)


@dataclass
class Progress:
    first_pass: date | None = None
    first_independent: bool | None = None
    last_attempt: date | None = None
    last_review: date | None = None
    next_review: date | None = None
    stage: int = 0
    independent: bool = False
    retry: bool = False
    help_counts: list[int] = field(default_factory=lambda: [0, 0, 0])
    help_used: bool = False
    _extra: dict = field(default_factory=dict, repr=False)

    @classmethod
    def load(cls, data: dict) -> Progress:
        if not isinstance(data, dict):
            raise TypeError("单题进度格式异常")
        known = {f.name for f in fields(cls) if f.name != "_extra"}
        values = {k: v for k, v in data.items() if k in known}
        for key in ("first_pass", "last_attempt", "last_review", "next_review"):
            if values.get(key) is not None:
                values[key] = date.fromisoformat(values[key])
        progress = cls(**values)
        progress._extra = {k: v for k, v in data.items() if k not in known}
        if (
            type(progress.stage) is not int
            or not 0 <= progress.stage < len(_INTERVALS)
            or not isinstance(progress.help_counts, list)
            or len(progress.help_counts) != 3
            or any(type(n) is not int or n < 0 for n in progress.help_counts)
            or any(
                type(flag) is not bool
                for flag in (progress.independent, progress.retry, progress.help_used)
            )
            or (
                progress.first_independent is not None
                and type(progress.first_independent) is not bool
            )
        ):
            raise ValueError("单题进度格式异常")
        return progress

    def dump(self) -> dict:
        return self._extra | {
            key: value.isoformat() if isinstance(value, date) else value
            for key, value in vars(self).items()
            if key != "_extra"
        }

    def use_help(self, level: int) -> None:
        self.help_counts[level - 1] += 1
        self.help_used = True

    def fail(self, day: date, *, completed: bool, review: bool) -> None:
        self.last_attempt = day
        if completed:
            if review:
                self.last_review = day
            self.retry = True
            self.independent = False
            self.stage = 0
            self.next_review = day

    def succeed(self, day: date, *, completed: bool, review: bool) -> bool:
        """处理通过记录，返回本次是否属于无帮助的到期复习。"""
        self.last_attempt = day
        if not completed:
            self.first_pass = day
            self.first_independent = not self.help_used
            self.stage = 0
        elif review:
            self.last_review = day
            if self.next_review is not None and self.next_review > day:
                return False  # 提前练习不改变原排期。
            if self.help_used or self.retry or self.next_review is None:
                # 看过帮助、刚刚订正、旧版从未排期的题都从一天开始巩固。
                self.stage = 0
            else:
                self.stage = min(self.stage + 1, len(_INTERVALS) - 1)
        else:
            return False  # 重查已有答案既不升级，也不消除本轮求助记录。

        self.independent = not self.help_used
        self.next_review = day + timedelta(days=_INTERVALS[self.stage])
        self.help_used = False
        self.retry = False
        return completed and self.independent
