"""学习进度：持久化到工作区 state.json。"""

from __future__ import annotations

import json
import os
import stat
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

from .display import symbols
from .locking import workspace_lock
from .manifest import Exercise, Manifest
from .mastery import Progress
from .stats import LearningStats, summarize

_TARGETED_LIMIT = 5
_DEFAULT_GOALS = {"new": 4, "review": 3, "challenge": 1}
MAX_GOAL = 99
PREVIOUS_STATE = ".qiaoma-state.previous.json"
_UNCHECKED = object()


class StateReadError(ValueError):
    """已存在的学习记录格式异常，保留原件并由启动入口提供自检命令。"""


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """重复字段可能掩盖进度，不能只取 JSON 中的最后一份。"""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 中有重复字段")
    return result


def _ids(values: list) -> set[str]:
    if not isinstance(values, list) or any(
        not isinstance(v, str) or not v for v in values
    ):
        raise ValueError("题号列表格式异常")
    return set(values)


def _counts(values: dict) -> Counter[str]:
    if not isinstance(values, dict) or any(
        type(n) is not int or n < 0 for n in values.values()
    ):
        raise ValueError("次数格式异常")
    return Counter(values)


def _dated_items(records: dict) -> Iterator[tuple[date, dict]]:
    """同一天可有多种 ISO 写法，不能在规范化时静默丢弃其中一份。"""
    seen = set()
    for key, values in records.items():
        day = date.fromisoformat(key)
        if day in seen:
            raise ValueError("进度中同一天有多份记录")
        seen.add(day)
        yield day, values


def _check_new_progress(workspace: Path) -> None:
    """主文件缺失但仍有快照时，须先恢复，不能让空记录挡住恢复入口。"""
    try:
        (workspace / PREVIOUS_STATE).lstat()
    except FileNotFoundError:
        return
    raise StateReadError("缺少 state.json，已保留本地进度备份。")


def write_snapshot(
    path: Path,
    content: bytes,
    *,
    expected: bytes | None | object = _UNCHECKED,
    initial: bool = False,
) -> None:
    """同目录写完并同步临时文件，成功后一次替换。调用方持有工作区锁。"""
    temp_path = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(content)
            temp.flush()
            os.fsync(temp.fileno())
        if path.is_symlink():
            raise StateReadError("进度路径是链接，已取消保存。")
        # 外部编辑器和同步软件不使用工作区锁。临时文件写完后再核对一次。
        if expected is not _UNCHECKED:
            current = path.read_bytes() if path.exists() else None
            if current != expected:
                raise ValueError("学习记录已在其他窗口更新，请重新读取后再保存。")
        if initial:
            _check_new_progress(path.parent)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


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
        self.welcome_seen = False
        self.favorites: set[str] = set()
        self.mistakes: set[str] = set()
        self.failure_counts: Counter[str] = Counter()
        self._activity: dict[date, Counter[str]] = {}
        self._progress: dict[str, Progress] = {}
        self.daily_goals: dict[str, int] = _DEFAULT_GOALS.copy()
        self._daily: dict[date, dict[str, str]] = {}
        self._extra: dict = {}
        self._extra_goals: dict = {}
        self._stamp: tuple[int, int, int] | None = None
        self._raw: bytes | None = None

    # ---- 持久化 ----

    @staticmethod
    def _file_stamp(path: Path) -> tuple[int, int, int] | None:
        try:
            info = path.lstat()
        except FileNotFoundError:
            _check_new_progress(path.parent)
            return None
        if not stat.S_ISREG(info.st_mode):
            raise StateReadError("state.json 是链接或非常规文件，已停止读取。")
        return info.st_ino, info.st_mtime_ns, info.st_size

    def refreshed(self) -> State:
        """终端界面长时间打开时，识别命令行在此期间保存的进度。"""
        stamp = self._file_stamp(self._workspace / "state.json")
        if self._stamp is not None and stamp is None:
            raise StateReadError("state.json 已在其他窗口移走，请先检查学习目录。")
        if stamp != self._stamp:
            return State.load(self._workspace)
        return self

    @classmethod
    def load(cls, workspace: Path) -> State:
        state_path = Path(workspace) / "state.json"
        stamp = cls._file_stamp(state_path)
        if stamp is None:
            return cls(workspace, completed=set(), current_id=None)
        state = cls.from_bytes(workspace, state_path.read_bytes())
        state._stamp = stamp
        return state

    @classmethod
    def from_bytes(cls, workspace: Path, content: bytes) -> State:
        """兼容旧记录，在任何业务操作前统一验证已知结构。"""
        try:
            data = json.loads(
                content.decode("utf-8-sig"), object_pairs_hook=unique_fields
            )
            # 拒绝无法无损写回 UTF-8 JSON 的无效转义和非有限数值。
            json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
            state = cls._from_data(workspace, data)
        except (
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            RecursionError,
        ) as error:
            raise StateReadError("无法读取 state.json，原记录已保留。") from error
        state._raw = content
        return state

    @classmethod
    def _from_data(cls, workspace: Path, data: dict) -> State:
        if not isinstance(data, dict):
            raise TypeError("进度应为 JSON 对象")
        data = data.copy()
        current = data.pop("current", None)
        if current is not None and not isinstance(current, str):
            raise ValueError("续学题号格式异常")
        state = cls(workspace, _ids(data.pop("completed", [])), current)
        # 已有进度的老用户保持原来的启动体验，可以用 qiaoma tour 主动打开引导。
        state.welcome_seen = data.pop("welcome_seen", True)
        if type(state.welcome_seen) is not bool:
            raise ValueError("引导标记格式异常")
        state.favorites = _ids(data.pop("favorites", []))
        state.mistakes = _ids(data.pop("mistakes", []))
        # 旧版只有错题集合，无法从每日总量反推出各题错过几次。
        state.failure_counts = _counts(data.pop("failure_counts", {}))
        # 旧工作区没有日期记录，保留完成进度，不补造打卡。
        state._activity = {
            day: _counts(counts)
            for day, counts in _dated_items(data.pop("activity", {}))
        }
        state._progress = {
            key: Progress.load(record)
            for key, record in data.pop("progress", {}).items()
        }
        for key, value in data.pop("daily_goals", {}).items():
            if key not in _DEFAULT_GOALS:
                state._extra_goals[key] = value
            elif type(value) is not int or not 0 <= value <= MAX_GOAL:
                raise ValueError("每日目标格式异常")
            else:
                state.daily_goals[key] = value
        for day, results in _dated_items(data.pop("daily", {})):
            if not isinstance(results, dict) or any(
                not isinstance(v, str) for v in results.values()
            ):
                raise ValueError("每日练习记录格式异常")
            state._daily[day] = results
        state._extra = data
        return state

    @contextmanager
    def edit(self) -> Iterator[State]:
        """短事务。拿到锁后再刷新，避免基于旧快照覆盖另一个进程的进度。"""
        with workspace_lock(self._workspace):
            latest = self.refreshed()
            # 未改变的内存快照也要隔离，防止磁盘写入失败后下一次收藏又带入通关。
            if latest is self:
                latest = deepcopy(self)
            yield latest
            latest._write()
            # 保持已有调用者持有的 State 引用有效，只在原子替换成功后同步。
            self.__dict__.update(vars(latest))

    def save(self) -> None:
        """保存单个快照。交互界面和命令行修改进度时用 edit()。"""
        with workspace_lock(self._workspace):
            if self._stamp != self._file_stamp(self._workspace / "state.json"):
                raise ValueError("学习记录已在其他窗口更新，请重新读取后再保存。")
            self._write()

    def _write(self) -> None:
        state_path = self._workspace / "state.json"
        payload = {
            **self._extra,
            "completed": sorted(self.completed),
            "current": self.current_id,
            "welcome_seen": self.welcome_seen,
            "favorites": sorted(self.favorites),
            "mistakes": sorted(self.mistakes),
            "failure_counts": self.failure_counts,
            "progress": {key: p.dump() for key, p in self._progress.items()},
            "daily_goals": self._extra_goals | self.daily_goals,
            "daily": {day.isoformat(): results for day, results in self._daily.items()},
            "activity": {
                day.isoformat(): counts for day, counts in self._activity.items()
            },
        }
        content = json.dumps(
            payload, ensure_ascii=False, indent=2, allow_nan=False
        ).encode("utf-8")
        if self._raw is not None:
            if state_path.read_bytes() != self._raw:
                raise ValueError("学习记录已在其他窗口更新，请重新读取后再保存。")
            if self._raw == content:
                return  # 打开同一道题时保留上一次真正变更前的备份。
            write_snapshot(self._workspace / PREVIOUS_STATE, self._raw)
        write_snapshot(
            state_path, content, expected=self._raw, initial=self._raw is None
        )
        self._raw = content
        self._stamp = self._file_stamp(state_path)

    # ---- 进度操作 ----

    def is_done(self, exercise_id: str) -> bool:
        return exercise_id in self.completed

    def mark_done(self, exercise_id: str) -> None:
        self.completed.add(exercise_id)

    def finish_welcome(self) -> None:
        self.welcome_seen = True

    def set_current(self, exercise_id: str) -> None:
        self.current_id = exercise_id

    def record_help(self, exercise_id: str, level: int) -> None:
        """记录本轮用过的帮助。关闭面板、重启应用和判题失败都不重置。"""
        if type(level) is not int or level not in (1, 2, 3):
            raise ValueError(f"未知帮助等级：{level}")
        self._progress.setdefault(exercise_id, Progress()).use_help(level)

    def help_used(self, exercise_id: str) -> bool:
        """本轮是否已查看本题提示或参考解答。"""
        progress = self._progress.get(exercise_id)
        return bool(progress and progress.help_used)

    def help_counts(self, exercise_id: str) -> tuple[int, int, int]:
        """依次返回一级提示、二级提示和参考答案的累计查看次数。"""
        progress = self._progress.get(exercise_id)
        return tuple(progress.help_counts) if progress else (0, 0, 0)

    def first_pass(self, exercise_id: str) -> date | None:
        progress = self._progress.get(exercise_id)
        return progress.first_pass if progress else None

    def independent(self, exercise_id: str) -> bool | None:
        """首次通过时是否独立完成。未通过和旧版缺少记录的题均返回 None。"""
        progress = self._progress.get(exercise_id)
        return progress.first_independent if progress else None

    def last_attempt(self, exercise_id: str) -> date | None:
        progress = self._progress.get(exercise_id)
        return progress.last_attempt if progress else None

    def mastery(self, exercise_id: str) -> str:
        if exercise_id in self.mistakes:
            return "待订正"
        if not self.is_done(exercise_id):
            return "未学习"
        progress = self._progress.get(exercise_id)
        if not progress or not progress.independent:
            return "已完成"
        return "已掌握" if progress.stage else "独立完成"

    def due_date(self, exercise_id: str) -> date | None:
        progress = self._progress.get(exercise_id)
        return progress.next_review if progress else None

    def due_exercises(
        self, manifest: Manifest, *, today: date | None = None
    ) -> list[Exercise]:
        """优先复习逾期题。旧题无排期，随当天到期题按课程顺序排列。"""
        day = today or date.today()
        due = [
            ex
            for ex in manifest.exercises
            if self.is_done(ex.id) and (self.due_date(ex.id) or day) <= day
        ]
        return sorted(due, key=lambda ex: self.due_date(ex.id) or day)

    def upcoming_review(
        self, manifest: Manifest, *, today: date | None = None
    ) -> tuple[date, int] | None:
        """下一次未来排期和当日题量。旧记录或已移除的题不产生虚假排期。"""
        day = today or date.today()
        soonest = None
        count = 0
        for ex in manifest.exercises:
            if ex.id not in self.completed:
                continue
            due = self.due_date(ex.id)
            if due is None or due <= day:
                continue
            if soonest is None or due < soonest:
                soonest, count = due, 1
            elif due == soonest:
                count += 1
        return (soonest, count) if soonest else None

    def attempts_on(self, day: date) -> int:
        activity = self._activity.get(day, Counter())
        return activity["passed"] + activity["failed"]

    def daily_counts(self, *, today: date | None = None) -> dict[str, int]:
        counts = Counter(self._daily.get(today or date.today(), {}).values())
        return {category: counts[category] for category in _DEFAULT_GOALS}

    def record_result(
        self,
        exercise_id: str,
        status: str,
        *,
        today: date | None = None,
        review: bool = False,
        difficulty: str = "",
    ) -> None:
        """记录一次实际判题。仅从空白副本重新作答时传入 review=True。

        复习失败保留完成记录，同时加入错题本并排入当天的复习清单。
        """
        if status == "blocked":
            return
        if status not in ("passed", "failed"):
            raise ValueError(f"未知判题结果：{status}")
        day = today or date.today()
        completed = self.is_done(exercise_id)
        progress = self._progress.setdefault(exercise_id, Progress())
        if status == "passed":
            reviewed = progress.succeed(day, completed=completed, review=review)
            if not completed:
                category = "challenge" if difficulty == "挑战" else "new"
                self._daily.setdefault(day, {})[exercise_id] = category
            elif reviewed:
                # 同题同日只计一次，保留当天的首通分类。
                self._daily.setdefault(day, {}).setdefault(exercise_id, "review")
            self.mark_done(exercise_id)
            self.mistakes.discard(exercise_id)
        else:
            progress.fail(day, completed=completed, review=review)
            self.mistakes.add(exercise_id)
            self.failure_counts[exercise_id] += 1
        self._activity.setdefault(day, Counter())[status] += 1

    def stats(self, manifest: Manifest, *, today: date | None = None) -> LearningStats:
        practice = {t.id for t in manifest.topics if t.track == "实战"}
        core = [ex.id for ex in manifest.exercises if ex.topic not in practice]
        return summarize(
            self._activity,
            completed=sum(self.is_done(ex.id) for ex in manifest.exercises),
            total=len(manifest.exercises),
            today=today or date.today(),
            core_complete=bool(practice and core) and self.completed.issuperset(core),
        )

    def toggle_favorite(self, exercise_id: str) -> bool:
        """切换收藏并返回切换后的状态。"""
        if exercise_id in self.favorites:
            self.favorites.remove(exercise_id)
            return False
        self.favorites.add(exercise_id)
        return True

    def review_exercises(
        self, manifest: Manifest, source: str = "mistakes", *, today: date | None = None
    ) -> list[Exercise]:
        """错题和收藏保留课程顺序，专项练习按历史错误推荐。"""
        if source == "targeted":
            return self._targeted_exercises(manifest)
        if source == "due":
            return self.due_exercises(manifest, today=today)
        if source not in ("mistakes", "favorites"):
            raise ValueError(f"未知复习清单：{source}")
        ids = self.mistakes if source == "mistakes" else self.favorites
        return [
            ex
            for ex in manifest.exercises
            if ex.id in ids and self.is_unlocked(manifest, ex)
        ]

    def _targeted_exercises(self, manifest: Manifest) -> list[Exercise]:
        """先订正，再复习反复出错的题，余位按课题各补一道巩固练习。"""
        priority = []
        topics: Counter[str] = Counter()
        for ex in manifest.exercises:
            count = self.failure_counts[ex.id]
            pending = ex.id in self.mistakes
            if not (pending or count) or not self.is_unlocked(manifest, ex):
                continue
            # 旧错题只作为排序依据，不写入历史次数。
            topics[ex.topic] += max(count, 1)
            if pending or (count >= 2 and self.is_done(ex.id)):
                priority.append(ex)
        # 稳定排序，同分时保留课程顺序。
        priority.sort(
            key=lambda ex: (ex.id not in self.mistakes, -self.failure_counts[ex.id])
        )
        queue = priority[:_TARGETED_LIMIT]
        for topic, _ in topics.most_common():
            if len(queue) == _TARGETED_LIMIT:
                break
            siblings = (
                ex
                for ex in manifest.exercises_for(topic)
                if ex.id not in self.mistakes
                and not self.failure_counts[ex.id]
                and self.is_unlocked(manifest, ex)
            )
            # 优先尝试本课题中下一道可做的新题，再选做过的题。
            extra = min(siblings, key=lambda ex: self.is_done(ex.id), default=None)
            if extra is not None:
                queue.append(extra)
        return queue

    def recommendation_reason(self, manifest: Manifest, exercise: Exercise) -> str:
        """解释专项练习中这道题为何入选。"""
        count = self.failure_counts[exercise.id]
        if exercise.id in self.mistakes:
            return f"待订正 · 已错 {count} 次" if count else "待订正"
        if count >= 2:
            return f"已订正 · 曾错 {count} 次"
        topic = next(
            (t.name for t in manifest.topics if t.id == exercise.topic), exercise.topic
        )
        return f"同课题巩固 · {topic}"

    # ---- 顺序解锁 ----

    def blocking_exercise(
        self, manifest: Manifest, exercise: Exercise
    ) -> Exercise | None:
        """返回该题之前第一道未完成的同课题题目；无阻塞返回 None。

        指向「第一个未完成的前驱」而不是「物理前一个题目」，
        这样 completed 有空洞时提示仍指向学员真正该做的题。
        """
        first = None
        for prev in manifest.exercises:
            if prev.topic != exercise.topic:
                continue
            if prev.id == exercise.id:
                return first
            if first is None and prev.id not in self.completed:
                first = prev
        return None  # 清单外的题目 id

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
        return f"{symbols('🔒')} 该题未解锁：先完成 {blocking.id} {blocking.title}"

    # ---- 题目导航 ----

    def resume_exercise(self, manifest: Manifest) -> Exercise | None:
        """优先续做上次打开的未完成题，失效或锁定时按课程顺序选题。"""
        if self.current_id:
            try:
                current = manifest.exercise(self.current_id)
            except KeyError:
                pass
            else:
                if self.is_done(current.id):
                    return self.next_pending_after(current, manifest)
                if self.is_unlocked(manifest, current):
                    return current
        return self.first_pending(manifest)

    def next_pending_after(
        self, current: Exercise, manifest: Manifest
    ) -> Exercise | None:
        """刚通过时和下次启动走同一路径。先补本课题，再向后找，末尾回到开头。"""
        first = following = None
        seen = False
        for ex in manifest.exercises:
            if ex.id == current.id:
                seen = True
                continue
            if ex.id in self.completed:
                continue
            if ex.topic == current.topic:
                return ex
            if first is None:
                first = ex
            if seen and following is None and self.is_unlocked(manifest, ex):
                following = ex
        return following or first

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
