"""Анализ потребления памяти (sys.getsizeof, tracemalloc)."""

import sys
import tracemalloc
from typing import Any

from .models import Laboratory, Student
from .services import Course


def _measure_peak(fn) -> tuple[Any, int]:
    """Замеряет пиковую память (в байтах) при выполнении fn(), не ломая tracemalloc."""
    was_tracing = tracemalloc.is_tracing()
    if was_tracing:
        tracemalloc.reset_peak()
        result = fn()
        _, peak = tracemalloc.get_traced_memory()
        return result, peak
    tracemalloc.start()
    try:
        result = fn()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak


def memory_summary(course: Course) -> dict[str, Any]:
    """Возвращает количество объектов, размеры внешних коллекций и память tracemalloc."""
    if tracemalloc.is_tracing():
        current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    else:
        _, peak_bytes = _measure_peak(lambda: course.group_report())
        current_bytes = peak_bytes

    return {
        "students_count": len(course._students),
        "labs_count": len(course._labs),
        "submissions_count": len(course._submissions),
        "students_dict_bytes": sys.getsizeof(course._students),
        "labs_dict_bytes": sys.getsizeof(course._labs),
        "submissions_list_bytes": sys.getsizeof(course._submissions),
        "current_bytes": current_bytes,
        "peak_bytes": peak_bytes,
    }


def compare_report_memory(course: Course) -> dict[str, Any]:
    """Сравнивает пиковую память построения отчётов списком и генератором."""

    def build_as_list() -> tuple[int, int]:
        reports = list(course.iter_student_reports())
        return len(reports), sum(r["attempts_count"] for r in reports)

    def build_as_generator() -> tuple[int, int]:
        count = 0
        attempts = 0
        for rep in course.iter_student_reports():
            count += 1
            attempts += rep["attempts_count"]
        return count, attempts

    list_res, list_peak = _measure_peak(build_as_list)
    gen_res, gen_peak = _measure_peak(build_as_generator)
    return {
        "students_count": list_res[0],
        "attempts_total": list_res[1],
        "list_peak_bytes": list_peak,
        "generator_peak_bytes": gen_peak,
        "generator_matches": list_res == gen_res,
    }


def _build_synthetic_course(sample_students: int, labs_count: int = 3) -> Course:
    """Создаёт временный курс для наглядного профилирования памяти."""
    demo = Course()
    for i in range(labs_count):
        demo.add_lab(
            Laboratory(
                laboratory_id=f"lab_{i + 1:02d}",
                title=f"Лабораторная работа {i + 1}",
                max_score=100.0,
                tags={"python", "demo"},
            )
        )
    for i in range(sample_students):
        sid = f"s{i + 1:04d}"
        demo.add_student(Student(sid, f"Студент Номер {i + 1}", "P3120"))
        for j in range(labs_count):
            demo.submit(sid, f"lab_{j + 1:02d}", float(60 + (i + j) % 41), "проверка")
    return demo


def profile_memory(course: Course, sample_students: int = 500) -> dict[str, Any]:
    """Полный профиль памяти: текущий курс и сравнение списка/генератора.

    Если в текущем курсе меньше 50 студентов, дополнительно измеряет
    синтетический курс из sample_students студентов для наглядности.
    """
    summary = memory_summary(course)
    current_cmp = compare_report_memory(course)
    result: dict[str, Any] = {
        "summary": summary,
        "current_comparison": current_cmp,
        "synthetic_comparison": None,
    }
    if len(course._students) < 50:
        demo = _build_synthetic_course(sample_students)
        result["synthetic_comparison"] = compare_report_memory(demo)
    return result
