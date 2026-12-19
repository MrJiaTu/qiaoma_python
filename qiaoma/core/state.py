"""学习进度：持久化到工作区 state.json。"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

from .manifest import Exercise, Manifest
from .stats import LearningStats, summarize


class State:
    """记录进度、打卡和复习清单，调用 save() 后写入工作区。"""

    def __init__(
        self,
        workspace: Path,
        completed: set[str],
        current_id: str | None,
    ) -> None:
        self._workspace = Path(workspace)
        self.completed = completed
        self.current_id = current_id
        self.favorites: set[str] = set()
        self.mistakes: set[str] = set()
        self._activity: dict[date, Counter[str]] = {}
        self._stamp: tuple[int, int] | None = None

    # ---- 持久化 ----

    @staticmethod
    def _file_stamp(path: Path) -> tuple[int, int] | None:
        try:
            info = path.stat()
        except FileNotFoundError:
            return None
        return info.st_ino, info.st_mtime_ns

    def refreshed(self) -> State:
        """终端界面长时间打开时，识别命令行在此期间保存的进度。"""
        if self._file_stamp(self._workspace / "state.json") != self._stamp:
            return State.load(self._workspace)
        return self

    @classmethod
    def load(cls, workspace: Path) -> State:
        state_path = Path(workspace) / "state.json"
        stamp = cls._file_stamp(state_path)
        if stamp is None:
            return cls(workspace, completed=set(), current_id=None)
        data = json.loads(state_path.read_text(encoding="utf-8"))
        state = cls(workspace, set(data.get("completed", [])), data.get("current"))
        state._stamp = stamp
        state.favorites = set(data.get("favorites", []))
        state.mistakes = set(data.get("mistakes", []))
        # 旧工作区没有日期记录，保留完成进度，不补造打卡。
        state._activity = {
            date.fromisoformat(day): Counter(counts)
            for day, counts in data.get("activity", {}).items()
        }
        return state

    def save(self) -> None:
        state_path = self._workspace / "state.json"
        payload = {
            "completed": sorted(self.completed),
            "current": self.current_id,
            "favorites": sorted(self.favorites),
            "mistakes": sorted(self.mistakes),
            "activity": {
                day.isoformat(): counts for day, counts in self._activity.items()
            },
        }
        # 在同一目录写完并关闭临时文件后再替换，避免写入中断损坏原进度。
        temp_path = None
        try:
            with NamedTemporaryFile(
                "w", dir=self._workspace, encoding="utf-8", delete=False
            ) as temp:
                temp_path = Path(temp.name)
                json.dump(payload, temp, ensure_ascii=False, indent=2)
            stamp = self._file_stamp(temp_path)
            temp_path.replace(state_path)
            self._stamp = stamp
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    # ---- 进度操作 ----

    def is_done(self, exercise_id: str) -> bool:
        return exercise_id in self.completed

    def mark_done(self, exercise_id: str) -> None:
        self.completed.add(exercise_id)

    def set_current(self, exercise_id: str) -> None:
        self.current_id = exercise_id

    def record_result(
        self, exercise_id: str, status: str, *, today: date | None = None
    ) -> None:
        """记录一次实际判题。复习失败也只加入错题本，不撤销完成记录。"""
        if status == "blocked":
            return
        if status == "passed":
            self.mark_done(exercise_id)
            self.mistakes.discard(exercise_id)
        elif status == "failed":
            self.mistakes.add(exercise_id)
        else:
            raise ValueError(f"未知判题结果：{status}")
        self._activity.setdefault(today or date.today(), Counter())[status] += 1

    def stats(self, manifest: Manifest, *, today: date | None = None) -> LearningStats:
        return summarize(
            self._activity,
            completed=sum(self.is_done(ex.id) for ex in manifest.exercises),
            total=len(manifest.exercises),
            today=today or date.today(),
        )

    def toggle_favorite(self, exercise_id: str) -> bool:
        """切换收藏并返回切换后的状态。"""
        if exercise_id in self.favorites:
            self.favorites.remove(exercise_id)
            return False
        self.favorites.add(exercise_id)
        return True

    def review_exercises(
        self, manifest: Manifest, source: str = "mistakes"
    ) -> list[Exercise]:
        """按课程顺序列出复习题，忽略已移除或锁定的题目。"""
        if source not in ("mistakes", "favorites"):
            raise ValueError(f"未知复习清单：{source}")
        ids = self.mistakes if source == "mistakes" else self.favorites
        return [
            ex
            for ex in manifest.exercises
            if ex.id in ids and self.is_unlocked(manifest, ex)
        ]

    # ---- 顺序解锁 ----

    def blocking_exercise(
        self, manifest: Manifest, exercise: Exercise
    ) -> Exercise | None:
        """返回该题之前第一道未完成的同课题题目；无阻塞返回 None。

        指向「第一个未完成的前驱」而不是「物理前一个题目」，
        这样 completed 有空洞时提示仍指向学员真正该做的题。
        """
        siblings = manifest.exercises_for(exercise.topic)
        ids = [ex.id for ex in siblings]
        try:
            index = ids.index(exercise.id)
        except ValueError:
            return None  # 清单外的题目 id
        for prev in siblings[:index]:
            if not self.is_done(prev.id):
                return prev
        return None

    def is_unlocked(self, manifest: Manifest, exercise: Exercise) -> bool:
        """课题内顺序解锁判定；已完成的题始终可访问。"""
        return self.is_done(exercise.id) or (
            self.blocking_exercise(manifest, exercise) is None
        )

    def lock_message(self, manifest: Manifest, exercise: Exercise) -> str | None:
        """未解锁时返回可直接展示的中文提示；可访问时返回 None。

        TUI 与 CLI 共用这句话，避免两处文案漂移。
        """
        if self.is_done(exercise.id):
            return None
        blocking = self.blocking_exercise(manifest, exercise)
        if blocking is None:
            return None
        return f"🔒 该题未解锁：先完成 {blocking.id} {blocking.title}"

    # ---- 题目导航 ----

    def resume_exercise(self, manifest: Manifest) -> Exercise | None:
        """优先续做上次打开的未完成题，失效或锁定时按课程顺序选题。"""
        if self.current_id and not self.is_done(self.current_id):
            try:
                current = manifest.exercise(self.current_id)
            except KeyError:
                pass
            else:
                if self.is_unlocked(manifest, current):
                    return current
        return self.first_pending(manifest)

    def first_pending(self, manifest: Manifest) -> Exercise | None:
        """按课程顺序返回第一道未完成的题目；全部完成返回 None。"""
        for ex in manifest.exercises:
            if not self.is_done(ex.id):
                return ex
        return None

    def next_after(self, exercise_id: str, manifest: Manifest) -> Exercise | None:
        """返回指定题目之后的下一道题；已是最后一题返回 None。"""
        ids = [ex.id for ex in manifest.exercises]
        try:
            index = ids.index(exercise_id)
        except ValueError:
            return None
        if index + 1 < len(ids):
            return manifest.exercises[index + 1]
        return None

    def topic_progress(self, manifest: Manifest, topic_id: str) -> tuple[int, int]:
        """返回某课题 (已完成数, 总题数)。"""
        exercises = manifest.exercises_for(topic_id)
        done = sum(1 for ex in exercises if self.is_done(ex.id))
        return done, len(exercises)
