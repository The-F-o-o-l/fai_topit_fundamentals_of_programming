"""Модульные тесты сервисного слоя CourseTracker (pytest)."""

from datetime import date

import pytest

from course_tracker.exceptions import DuplicateError, NotFoundError, ValidationError
from course_tracker.models import Laboratory, Student
from course_tracker.services import Course


def make_sample_course() -> Course:
    course = Course()
    course.add_student(Student("s001", "Анна Смирнова", "P3120"))
    course.add_student(Student("s002", "Борис Волков", "P3120"))
    course.add_student(Student("s003", "Дарья Орлова", "P3121"))
    course.add_lab(Laboratory("lab_01", "Базовые типы", max_score=100, deadline=date(2026, 10, 15), tags={"python", "types"}))
    course.add_lab(Laboratory("lab_02", "Память", max_score=100, tags={"python", "memory"}))
    return course


def test_duplicate_student_is_rejected():
    course = make_sample_course()
    with pytest.raises(DuplicateError):
        course.add_student(Student("s001", "Другой Студент", "P3120"))


def test_multiple_attempts_and_best_score():
    course = make_sample_course()
    sub1 = course.submit("s001", "lab_01", 70.0, "Черновик")
    sub2 = course.submit("s001", "lab_01", 92.5, "Исправлено")

    assert sub1.attempt == 1
    assert sub2.attempt == 2
    assert course.best_score("s001", "lab_01") == pytest.approx(92.5)


def test_student_average_score():
    course = make_sample_course()
    course.submit("s001", "lab_01", 70.0)
    course.submit("s001", "lab_01", 90.0)  # лучший по lab_01 = 90
    course.submit("s001", "lab_02", 80.0)  # лучший по lab_02 = 80

    assert course.student_average_score("s001") == pytest.approx(85.0)
    assert course.student_average_score("s002") is None


def test_missing_labs_for_student():
    course = make_sample_course()
    course.submit("s001", "lab_01", 85.0)

    missing = course.missing_labs("s001")
    assert [lab.laboratory_id for lab in missing] == ["lab_02"]


def test_submit_rejects_score_above_lab_max_and_unknown_ids():
    course = Course()
    course.add_student(Student("s001", "Анна", "P3120"))
    course.add_lab(Laboratory("lab_01", "Тест", max_score=50))

    with pytest.raises(ValidationError):
        course.submit("s001", "lab_01", 55)

    with pytest.raises(NotFoundError):
        course.submit("s999", "lab_01", 40)


def test_top_students_includes_tied_leaders():
    course = make_sample_course()
    course.submit("s001", "lab_01", 90.0)
    course.submit("s002", "lab_01", 90.0)
    course.submit("s003", "lab_01", 75.0)

    top1 = course.top_students(limit=1)
    assert [st.student_id for st, _ in top1] == ["s001", "s002"]


def test_course_protocols_and_independent_history_iteration():
    course = make_sample_course()
    course.submit("s001", "lab_01", 80.0)
    course.submit("s001", "lab_02", 95.0)

    assert len(course) == 3
    assert "s001" in course
    assert "s999" not in course
    assert len(list(course)) == 3

    hist = course.history("s001")
    it1 = iter(hist)
    it2 = iter(hist)
    assert next(it1).score == pytest.approx(80.0)
    assert next(it2).score == pytest.approx(80.0)  # независимый обход
    assert len(list(hist)) == 2                    # повторный обход


def test_snapshot_and_undo_are_independent_of_mutations():
    course = make_sample_course()
    course.create_snapshot()

    course.push_undo_snapshot()
    course.submit("s001", "lab_01", 88.0)
    assert course.best_score("s001", "lab_01") == pytest.approx(88.0)

    course.undo()
    assert course.best_score("s001", "lab_01") is None

    course.add_student(Student("s099", "Временный", "P3120"))
    course.restore_snapshot()
    assert "s099" not in course
