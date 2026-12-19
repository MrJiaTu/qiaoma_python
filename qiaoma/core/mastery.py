"""单题的独立作答记录与间隔复习。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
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

    @classmethod
    def load(cls, data: dict) -> Progress:
        fields = data.copy()
        for key in ("first_pass", "last_attempt", "last_review", "next_review"):
            if value := fields.get(key):
                fields[key] = date.fromisoformat(value)
        return cls(**fields)

    def dump(self) -> dict:
        return {
            key: value.isoformat() if isinstance(value, date) else value
            for key, value in asdict(self).items()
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
