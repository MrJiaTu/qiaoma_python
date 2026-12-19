"""课程完整性：主课 280 题，实战 13 题。"""

from __future__ import annotations

from qiaoma.core.manifest import DIFFICULTIES, load_manifest, reference_code
from qiaoma.core.workspace import packaged_curriculum


def test_curriculum_shape_and_unique_ids():
    manifest = load_manifest(packaged_curriculum())
    assert len(manifest.topics) == len({t.id for t in manifest.topics}) == 32
    assert len(manifest.exercises) == len({e.id for e in manifest.exercises}) == 293
    for topic in manifest.topics:
        exercises = manifest.exercises_for(topic.id)
        total = 1 if topic.id in {"ledger", "grades", "organizer"} else 10
        assert len(exercises) == total, topic.id


def test_tracks_follow_plan():
    manifest = load_manifest(packaged_curriculum())
    tracks = {}
    for topic in manifest.topics:
        tracks.setdefault(topic.track, []).append(topic.id)
    assert len(tracks["初级"]) == 12
    assert len(tracks["中级"]) == 8
    assert len(tracks["算法"]) == 5
    assert len(tracks["面试"]) == 3
    assert tracks["实战"] == ["practice", "ledger", "grades", "organizer"]


def test_every_exercise_and_check_file_exists():
    root = packaged_curriculum()
    manifest = load_manifest(root)
    for exercise in manifest.exercises:
        assert exercise.path(root).is_file(), f"缺题目文件：{exercise.id}"
        assert exercise.check_path(root).is_file(), f"缺检查文件：{exercise.id}"


def test_every_exercise_has_two_hints_and_a_separate_reference():
    manifest = load_manifest(packaged_curriculum())
    for exercise in manifest.exercises:
        assert exercise.difficulty in DIFFICULTIES
        assert len(exercise.hints) == len(set(exercise.hints)) == 2
        lines = {line.strip() for line in reference_code(exercise).splitlines()}
        for hint in exercise.hints:
            assert hint.strip() and hint.strip() not in lines, exercise.id
