"""Модульные тесты моделей предметной области (pytest)."""

from datetime import date

import pytest

from course_tracker.exceptions import ValidationError
from course_tracker.models import Laboratory, Student, Submission


def test_student_is_created():
    student = Student("s001", "Анна Смирнова", "P3120")

    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.group == "P3120"
    assert student.is_active is True


def test_student_rejects_empty_id_or_name():
    with pytest.raises(ValidationError):
        Student("", "Анна Смирнова", "P3120")

    with pytest.raises(ValidationError):
        Student("s 001", "Анна Смирнова", "P3120")

    with pytest.raises(ValidationError):
        Student("s001", "   ", "P3120")


def test_laboratory_is_created_with_normalized_tags():
    lab = Laboratory(
        laboratory_id="lab_01",
        title="Базовые типы",
        description="Типы и операции",
        max_score=100,
        deadline=date(2026, 10, 15),
        tags={"Python", " types ", "", "python"},
    )

    assert lab.laboratory_id == "lab_01"
    assert lab.max_score == 100.0
    assert lab.tags == {"python", "types"}


def test_laboratory_rejects_non_positive_max_score():
    with pytest.raises(ValidationError):
        Laboratory("lab_01", "Тест", max_score=0)

    with pytest.raises(ValidationError):
        Laboratory("lab_01", "Тест", max_score=-10)


def test_submission_rejects_out_of_range_score():
    with pytest.raises(ValidationError):
        Submission(student_id="s001", laboratory_id="lab_01", attempt=1, score=101)

    with pytest.raises(ValidationError):
        Submission(student_id="s001", laboratory_id="lab_01", attempt=1, score=-1)


def test_submission_rejects_invalid_attempt_and_status():
    with pytest.raises(ValidationError):
        Submission(student_id="s001", laboratory_id="lab_01", attempt=0, score=50)

    with pytest.raises(ValidationError):
        Submission(
            student_id="s001",
            laboratory_id="lab_01",
            attempt=1,
            score=50,
            status="unknown",
        )
