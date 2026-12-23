"""Хранилище JSON/CSV, атомарное сохранение и транзакция с откатом."""

from collections.abc import Iterator
from contextlib import contextmanager
import csv
from datetime import date, datetime
import json
import os
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from .exceptions import CourseTrackerError, StorageError
from .models import Laboratory, Student, Submission
from .services import Course


# ============================================================
# 1. Сериализация моделей в dict и обратно
# ============================================================
def student_to_dict(student: Student) -> dict[str, Any]:
    """Преобразует Student в словарь для сохранения в JSON."""
    return {
        "student_id": student.student_id,
        "full_name": student.full_name,
        "group": student.group,
        "registered_at": student.registered_at.isoformat(),
        "is_active": student.is_active,
    }


def student_from_dict(data: dict[str, Any]) -> Student:
    """Восстанавливает Student из словаря JSON."""
    return Student(
        student_id=data["student_id"],
        full_name=data["full_name"],
        group=data["group"],
        registered_at=datetime.fromisoformat(data["registered_at"]),
        is_active=data.get("is_active", True),
    )


def lab_to_dict(lab: Laboratory) -> dict[str, Any]:
    """Преобразует Laboratory в словарь для сохранения в JSON."""
    return {
        "laboratory_id": lab.laboratory_id,
        "title": lab.title,
        "description": lab.description,
        "max_score": lab.max_score,
        "deadline": lab.deadline.isoformat() if lab.deadline else None,
        "tags": sorted(lab.tags),
    }


def lab_from_dict(data: dict[str, Any]) -> Laboratory:
    """Восстанавливает Laboratory из словаря JSON."""
    return Laboratory(
        laboratory_id=data["laboratory_id"],
        title=data["title"],
        description=data.get("description", ""),
        max_score=data["max_score"],
        deadline=date.fromisoformat(data["deadline"]) if data.get("deadline") else None,
        tags=set(data.get("tags", [])),
    )


def submission_to_dict(sub: Submission) -> dict[str, Any]:
    """Преобразует Submission в словарь для сохранения в JSON."""
    return {
        "student_id": sub.student_id,
        "laboratory_id": sub.laboratory_id,
        "attempt": sub.attempt,
        "score": sub.score,
        "submitted_at": sub.submitted_at.isoformat(),
        "comment": sub.comment,
        "status": sub.status,
    }


def submission_from_dict(data: dict[str, Any]) -> Submission:
    """Восстанавливает Submission из словаря JSON."""
    return Submission(
        student_id=data["student_id"],
        laboratory_id=data["laboratory_id"],
        attempt=data["attempt"],
        score=data["score"],
        submitted_at=datetime.fromisoformat(data["submitted_at"]),
        comment=data.get("comment", ""),
        status=data.get("status", "submitted"),
    )


def course_to_dict(course: Course) -> dict[str, Any]:
    """Сериализует всё состояние курса в словарь."""
    return {
        "students": [student_to_dict(s) for s in course.list_students()],
        "labs": [lab_to_dict(lab) for lab in course.list_labs()],
        "submissions": [submission_to_dict(sub) for sub in course.iter_submissions()],
    }


def course_from_dict(data: dict[str, Any]) -> Course:
    """Восстанавливает объект Course из словаря JSON."""
    course = Course()
    for item in data.get("students", []):
        course.add_student(student_from_dict(item))
    for item in data.get("labs", []):
        course.add_lab(lab_from_dict(item))
    for item in data.get("submissions", []):
        sub = submission_from_dict(item)
        course._submissions.append(sub)
    return course

def save_course(course: Course, path: Path) -> None:
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(course_to_dict(course), f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except (OSError, TypeError, ValueError) as exc:
        tmp_path.unlink(missing_ok=True)
        raise StorageError(f"Не удалось сохранить данные: {exc}") from exc

@contextmanager
def course_transaction(course: Course) -> Iterator[Course]:
    """Выполняет блок изменений атомарно: при ошибке откатывает состояние."""
    # ВСЁ ДО yield выполняется при входе в with
    snapshot = course._capture_state()
    try:
        yield course       # отдаём course внутрь блока with
    except Exception:
        # ВСЁ ЗДЕСЬ выполняется, если внутри with вылетела ошибка
        course._apply_state(snapshot)
        raise
        # пробрасываем ошибку дальше, чтобы пользователь её увидел


def load_course(path: Path) -> Course:
    course = Course()
    if not path.exists():
        return course
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
            return course_from_dict(data)
    except(OSError, json.JSONDecodeError, KeyError, ValueError, CourseTrackerError) as exc:
        raise StorageError(f"Не удалось загрузить данные: {exc}") from exc

def import_students_csv(course: Course, path: Path) -> tuple[int, list[str]]:
    """Импортирует студентов из CSV. Возвращает (число принятых, список ошибок)."""
    if not path.exists():
        raise StorageError(f"Файл не найден: {path}")
    accepted = 0
    errors: list[str] = []
    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for line_no, row in enumerate(reader, start=2):
                try:
                    student_id = (row.get("student_id") or "").strip()
                    full_name = (row.get("full_name") or "").strip()
                    group = (row.get("group") or "").strip()
                    student = Student(
                        student_id=student_id,
                        full_name=full_name,
                        group=group,
                    )
                    course.add_student(student)
                    accepted += 1
                except CourseTrackerError as exc:
                    errors.append(f"Строка {line_no}: {exc}")
    except OSError as exc:
        raise StorageError(f"Ошибка чтения CSV: {exc}") from exc
    return accepted, errors


def import_submissions_csv(course: Course, path: Path) -> tuple[int, list[str]]:
    """Импортирует попытки сдачи из CSV. Возвращает (число принятых, список ошибок)."""
    if not path.exists():
        raise StorageError(f"Файл не найден: {path}")
    accepted = 0
    errors: list[str] = []
    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for line_no, row in enumerate(reader, start=2):
                try:
                    student_id = (row.get("student_id") or "").strip()
                    laboratory_id = (row.get("laboratory_id") or "").strip()
                    score = float((row.get("score") or "").strip())
                    comment = (row.get("comment") or "").strip()
                    course.submit(student_id, laboratory_id, score, comment)
                    accepted += 1
                except (ValueError, CourseTrackerError) as exc:
                    errors.append(f"Строка {line_no}: {exc}")
    except OSError as exc:
        raise StorageError(f"Ошибка чтения CSV: {exc}") from exc
    return accepted, errors


def export_report_json(course: Course, path: Path) -> None:
    """Атомарно экспортирует сводный отчёт по курсу в JSON."""
    students_data: list[dict[str, Any]] = []
    for rep in course.iter_student_reports():
        students_data.append(
            {
                "student": student_to_dict(rep["student"]),
                "attempts_count": rep["attempts_count"],
                "completed_labs": rep["completed_labs"],
                "total_labs": rep["total_labs"],
                "best_score": rep["best_score"],
                "average_score": rep["average_score"],
                "best_by_lab": rep["best_by_lab"],
                "missing_labs": rep["missing_labs"],
            }
        )
    payload = {
        "group_report": course.group_report(),
        "students": students_data,
        "missing_report": course.missing_report(),
    }
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except (OSError, TypeError, ValueError) as exc:
        tmp_path.unlink(missing_ok=True)
        raise StorageError(f"Не удалось экспортировать JSON-отчёт: {exc}") from exc


def export_report_csv(course: Course, path: Path) -> None:
    """Экспортирует табличный отчёт по студентам в CSV."""
    fieldnames = [
        "student_id",
        "full_name",
        "group",
        "is_active",
        "attempts_count",
        "completed_labs",
        "total_labs",
        "best_score",
        "average_score",
        "missing_labs",
    ]
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tmp_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for rep in course.iter_student_reports():
                st = rep["student"]
                writer.writerow(
                    {
                        "student_id": st.student_id,
                        "full_name": st.full_name,
                        "group": st.group,
                        "is_active": st.is_active,
                        "attempts_count": rep["attempts_count"],
                        "completed_labs": rep["completed_labs"],
                        "total_labs": rep["total_labs"],
                        "best_score": "" if rep["best_score"] is None else f"{rep['best_score']:.2f}",
                        "average_score": "" if rep["average_score"] is None else f"{rep['average_score']:.2f}",
                        "missing_labs": ";".join(rep["missing_labs"]),
                    }
                )
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except OSError as exc:
        tmp_path.unlink(missing_ok=True)
        raise StorageError(f"Не удалось экспортировать CSV-отчёт: {exc}") from exc