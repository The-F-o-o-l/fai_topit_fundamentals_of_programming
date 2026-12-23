"""Интерактивный консольный интерфейс CourseTracker."""

from collections.abc import Callable
from datetime import date
from pathlib import Path
import shlex
import tracemalloc
from typing import Any

from . import __version__
from .exceptions import CourseTrackerError, ValidationError
from .logging_utils import log_action, setup_logging
from .memory import memory_summary, profile_memory
from .models import Laboratory, Student
from .services import Course
from .storage import (
    course_transaction,
    export_report_csv,
    export_report_json,
    import_students_csv,
    import_submissions_csv,
    load_course,
    save_course,
)

HELP_TEXT = """Доступные команды:
  help                                             — показать эту справку
  exit                                             — сохранить состояние и выйти
  save                                             — сохранить состояние в JSON

  student add <id> "<ФИО>" <группа>                — добавить студента
  student list [id|name|group]                     — список студентов
  student show <id>                                — карточка студента
  student deactivate <id>                          — деактивировать студента
  student activate <id>                            — активировать студента
  student search <запрос>                          — поиск (без учёта регистра)

  lab add <id> "<название>" <макс> <дата|-> <теги|-> ["<описание>"]
                                                   — добавить лабораторную работу
  lab list                                         — список лабораторных работ
  lab show <id>                                    — карточка лабораторной работы
  lab search <запрос>                              — поиск по названию, описанию, тегам

  submit <student_id> <lab_id> <балл> ["<коммент>"]
                                                   — зарегистрировать попытку сдачи
  submission accept <student_id> <lab_id> <попытка>
                                                   — принять попытку
  submission reject <student_id> <lab_id> <попытка> ["<коммент>"]
                                                   — отклонить попытку
  history <student_id>                             — история попыток студента

  report student <id>                              — отчёт по студенту
  report group                                     — сводный отчёт по группе
  report lab <id>                                  — отчёт по лабораторной работе
  report missing                                   — несданные работы студентов
  top [limit]                                      — рейтинг студентов (по умолчанию 5)

  import students <путь.csv>                       — импорт студентов из CSV
  import submissions <путь.csv>                    — импорт попыток из CSV
  export json <путь.json>                          — экспорт отчёта в JSON
  export csv <путь.csv>                            — экспорт отчёта в CSV

  snapshot create                                  — создать снимок состояния
  snapshot restore                                 — восстановить снимок состояния
  undo                                             — отменить последнее изменение

  memory                                           — краткий отчёт по памяти
  memory profile                                   — профиль памяти (список vs генератор)

Примеры:
  student add s001 "Анна Смирнова" P3120
  lab add lab_01 "Базовые типы" 100 2026-10-15 python,types
  submit s001 lab_01 87.5 "Первая попытка\""""


def _run_mutation(course: Course, action: Callable[[], Any]) -> Any:
    """Выполняет изменяющую операцию в транзакции; в undo пишет только при успехе."""
    snapshot = course._capture_state()
    with course_transaction(course):
        result = action()
    course._undo_stack.append(snapshot)
    return result


def _parse_float(raw: str, field_name: str) -> float:
    try:
        return float(raw)
    except ValueError as exc:
        raise ValidationError(f"Поле {field_name!r} должно быть числом: {raw!r}") from exc


def _parse_int(raw: str, field_name: str) -> int:
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationError(
            f"Поле {field_name!r} должно быть целым числом: {raw!r}"
        ) from exc


def _parse_date(raw: str) -> date | None:
    if raw == "-":
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValidationError(
            f"Некорректная дата {raw!r}; используйте формат YYYY-MM-DD или '-'"
        ) from exc


def _parse_tags(raw: str) -> set[str]:
    if raw == "-":
        return set()
    return {part.strip() for part in raw.split(",") if part.strip()}


def _print_import_result(accepted: int, errors: list[str]) -> None:
    print(f"Принято: {accepted}, отклонено: {len(errors)}")
    for err in errors:
        print(f"  - {err}")


def _print_distribution(distribution: dict[str, int]) -> None:
    print("Распределение результатов:")
    for bucket, count in distribution.items():
        print(f"  {bucket:>6}: {count}")


def _print_memory_summary(summary: dict[str, Any]) -> None:
    print(f"Студенты: {summary['students_count']}")
    print(f"Работы: {summary['labs_count']}")
    print(f"Попытки: {summary['submissions_count']}")
    print(f"Внешняя коллекция _students (sys.getsizeof): {summary['students_dict_bytes']} байт")
    print(f"Внешняя коллекция _labs (sys.getsizeof): {summary['labs_dict_bytes']} байт")
    print(f"Внешняя коллекция _submissions (sys.getsizeof): {summary['submissions_list_bytes']} байт")
    print(f"Текущая память: {summary['current_bytes']} байт")
    print(f"Пиковая память: {summary['peak_bytes']} байт")


def _print_comparison(label: str, cmp: dict[str, Any]) -> None:
    print(f"{label} (студентов: {cmp['students_count']}, попыток: {cmp['attempts_total']}):")
    print(f"  Списком:     пик = {cmp['list_peak_bytes']} байт")
    print(f"  Генератором: пик = {cmp['generator_peak_bytes']} байт")
    if cmp["generator_peak_bytes"] > 0:
        ratio = cmp["list_peak_bytes"] / cmp["generator_peak_bytes"]
        print(f"  Отношение:   {ratio:.2f}x")


def _add_lab_command(
    course: Course,
    lab_id: str,
    title: str,
    max_score_raw: str,
    deadline_raw: str,
    tags_raw: str,
    description: str = "",
) -> None:
    max_score = _parse_float(max_score_raw, "max_score")
    deadline = _parse_date(deadline_raw)
    tags = _parse_tags(tags_raw)

    def action() -> None:
        lab = Laboratory(
            laboratory_id=lab_id,
            title=title,
            description=description,
            max_score=max_score,
            deadline=deadline,
            tags=tags,
        )
        course.add_lab(lab)

    _run_mutation(course, action)
    print(f"Лабораторная работа {lab_id} добавлена.")


@log_action
def handle_command(course: Course, tokens: list[str], state_path: Path) -> bool:
    """Обрабатывает одну разобранную команду. Возвращает False для выхода."""
    match tokens:
        # ---- Справка, сохранение, выход ----
        case ["help"]:
            print(HELP_TEXT)

        case ["exit"]:
            save_course(course, state_path)
            print("Работа завершена.")
            return False

        case ["save"]:
            save_course(course, state_path)
            print("Данные сохранены.")

        # ---- Студенты ----
        case ["student", "add", student_id, full_name, group]:
            def action() -> None:
                course.add_student(Student(student_id, full_name, group))

            _run_mutation(course, action)
            print(f"Студент {student_id} добавлен.")

        case ["student", "list"]:
            students = course.list_students()
            if not students:
                print("Список студентов пуст.")
            for st in students:
                status = "активен" if st.is_active else "неактивен"
                print(f"  {st.student_id} | {st.full_name} | {st.group} | {status}")

        case ["student", "list", sort_by]:
            students = course.list_students(sort_by=sort_by)
            if not students:
                print("Список студентов пуст.")
            for st in students:
                status = "активен" if st.is_active else "неактивен"
                print(f"  {st.student_id} | {st.full_name} | {st.group} | {status}")

        case ["student", "show", student_id]:
            st = course.get_student(student_id)
            status = "активен" if st.is_active else "неактивен"
            print(f"ID: {st.student_id}")
            print(f"ФИО: {st.full_name}")
            print(f"Группа: {st.group}")
            print(f"Статус: {status}")
            print(f"Дата регистрации: {st.registered_at.strftime('%Y-%m-%d %H:%M')}")

        case ["student", "deactivate", student_id]:
            _run_mutation(course, lambda: course.set_student_active(student_id, False))
            print(f"Студент {student_id} деактивирован.")

        case ["student", "activate", student_id]:
            _run_mutation(course, lambda: course.set_student_active(student_id, True))
            print(f"Студент {student_id} активирован.")

        case ["student", "search", query]:
            found = course.search_students(query)
            if not found:
                print("Студенты не найдены.")
            for st in found:
                status = "активен" if st.is_active else "неактивен"
                print(f"  {st.student_id} | {st.full_name} | {st.group} | {status}")

        # ---- Лабораторные работы ----
        case ["lab", "add", lab_id, title, max_score_raw, deadline_raw, tags_raw]:
            _add_lab_command(course, lab_id, title, max_score_raw, deadline_raw, tags_raw)

        case ["lab", "add", lab_id, title, max_score_raw, deadline_raw, tags_raw, description]:
            _add_lab_command(
                course,
                lab_id,
                title,
                max_score_raw,
                deadline_raw,
                tags_raw,
                description,
            )

        case ["lab", "list"]:
            labs = course.list_labs()
            if not labs:
                print("Список лабораторных работ пуст.")
            for lab in labs:
                dl = lab.deadline.isoformat() if lab.deadline else "—"
                tags = ", ".join(sorted(lab.tags)) if lab.tags else "—"
                print(f"  {lab.laboratory_id} | {lab.title} | макс: {lab.max_score:.0f} | до: {dl} | теги: {tags}")

        case ["lab", "show", lab_id]:
            lab = course.get_lab(lab_id)
            print(f"ID: {lab.laboratory_id}")
            print(f"Название: {lab.title}")
            print(f"Описание: {lab.description or '—'}")
            print(f"Макс. балл: {lab.max_score:.2f}")
            print(f"Дедлайн: {lab.deadline.isoformat() if lab.deadline else '—'}")
            print(f"Теги: {', '.join(sorted(lab.tags)) if lab.tags else '—'}")

        case ["lab", "search", query]:
            found_labs = course.search_labs(query)
            if not found_labs:
                print("Лабораторные работы не найдены.")
            for lab in found_labs:
                tags = ", ".join(sorted(lab.tags)) if lab.tags else "—"
                print(f"  {lab.laboratory_id} | {lab.title} | теги: {tags}")

        # ---- Попытки сдачи ----
        case ["submit", student_id, lab_id, score_raw]:
            score = _parse_float(score_raw, "score")
            sub = _run_mutation(course, lambda: course.submit(student_id, lab_id, score))
            print(f"Сохранена попытка № {sub.attempt}.")

        case ["submit", student_id, lab_id, score_raw, comment]:
            score = _parse_float(score_raw, "score")
            sub = _run_mutation(
                course, lambda: course.submit(student_id, lab_id, score, comment)
            )
            print(f"Сохранена попытка № {sub.attempt}.")

        case ["submission", "accept", student_id, lab_id, attempt_raw]:
            attempt = _parse_int(attempt_raw, "attempt")
            _run_mutation(
                course,
                lambda: course.set_submission_status(student_id, lab_id, attempt, "accepted"),
            )
            print("Попытка принята.")

        case ["submission", "reject", student_id, lab_id, attempt_raw]:
            attempt = _parse_int(attempt_raw, "attempt")
            _run_mutation(
                course,
                lambda: course.set_submission_status(student_id, lab_id, attempt, "rejected"),
            )
            print("Попытка отклонена.")

        case ["submission", "reject", student_id, lab_id, attempt_raw, comment]:
            attempt = _parse_int(attempt_raw, "attempt")
            _run_mutation(
                course,
                lambda: course.set_submission_status(
                    student_id, lab_id, attempt, "rejected", comment
                ),
            )
            print("Попытка отклонена.")

        case ["history", student_id]:
            hist = course.history(student_id)
            if len(hist) == 0:
                print("Попыток нет.")
            for sub in hist:
                note = f" | {sub.comment}" if sub.comment else ""
                print(
                    f"  {sub.submitted_at.strftime('%Y-%m-%d %H:%M')} | "
                    f"{sub.laboratory_id} | попытка {sub.attempt} | "
                    f"{sub.score:.2f} | {sub.status}{note}"
                )

        # ---- Отчёты и рейтинг ----
        case ["report", "student", student_id]:
            rep = course.student_report(student_id)
            st = rep["student"]
            print(st.full_name)
            print(f"Выполнено работ: {rep['completed_labs']}/{rep['total_labs']}")
            print(f"Всего попыток: {rep['attempts_count']}")
            if rep["best_score"] is not None:
                print(f"Лучший результат: {rep['best_score']:.2f}/100")
            else:
                print("Лучший результат: —")
            if rep["average_score"] is not None:
                print(f"Средний результат: {rep['average_score']:.2f}")
            else:
                print("Средний результат: —")
            if rep["missing_labs"]:
                print(f"Несданные работы: {', '.join(rep['missing_labs'])}")
            else:
                print("Несданные работы: нет")

        case ["report", "group"]:
            rep = course.group_report()
            print(f"Студентов: {rep['students_total']} (активных: {rep['students_active']})")
            print(f"Лабораторных работ: {rep['labs_total']}")
            print(f"Всего попыток: {rep['submissions_total']}")
            avg_txt = f"{rep['group_average']:.2f}" if rep["group_average"] is not None else "—"
            best_txt = f"{rep['best_score']:.2f}" if rep["best_score"] is not None else "—"
            print(f"Средний балл группы: {avg_txt}")
            print(f"Лучший результат: {best_txt}")
            _print_distribution(rep["distribution"])

        case ["report", "lab", lab_id]:
            rep = course.lab_report(lab_id)
            lab = rep["lab"]
            print(f"{lab.laboratory_id}: {lab.title}")
            print(f"Сдавших студентов: {rep['students_submitted']}")
            print(f"Всего попыток: {rep['attempts_count']}")
            best_txt = f"{rep['best_score']:.2f}" if rep["best_score"] is not None else "—"
            avg_txt = f"{rep['average_score']:.2f}" if rep["average_score"] is not None else "—"
            print(f"Лучший результат: {best_txt}")
            print(f"Средний результат: {avg_txt}")
            _print_distribution(rep["distribution"])

        case ["report", "missing"]:
            missing = course.missing_report()
            if not missing:
                print("Активных студентов нет.")
            for sid, labs in missing.items():
                text = ", ".join(labs) if labs else "все сданы"
                print(f"  {sid}: {text}")

        case ["top"]:
            leaders = course.top_students(limit=5)
            if not leaders:
                print("Недостаточно данных для рейтинга.")
            for idx, (st, avg) in enumerate(leaders, start=1):
                print(f"  {idx}. {st.full_name} [{st.student_id}] — {avg:.2f}")

        case ["top", limit_raw]:
            limit = _parse_int(limit_raw, "limit")
            leaders = course.top_students(limit=limit)
            if not leaders:
                print("Недостаточно данных для рейтинга.")
            for idx, (st, avg) in enumerate(leaders, start=1):
                print(f"  {idx}. {st.full_name} [{st.student_id}] — {avg:.2f}")

        # ---- Импорт и экспорт ----
        case ["import", "students", path_str]:
            accepted, errors = _run_mutation(
                course, lambda: import_students_csv(course, Path(path_str))
            )
            _print_import_result(accepted, errors)

        case ["import", "submissions", path_str]:
            accepted, errors = _run_mutation(
                course, lambda: import_submissions_csv(course, Path(path_str))
            )
            _print_import_result(accepted, errors)

        case ["export", "json", path_str]:
            export_report_json(course, Path(path_str))
            print(f"Отчёт сохранён в {path_str}.")

        case ["export", "csv", path_str]:
            export_report_csv(course, Path(path_str))
            print(f"Отчёт сохранён в {path_str}.")

        # ---- Снимки и отмена ----
        case ["snapshot", "create"]:
            course.create_snapshot()
            print("Снимок состояния создан.")

        case ["snapshot", "restore"]:
            course.restore_snapshot()
            print("Состояние восстановлено из снимка.")

        case ["undo"]:
            course.undo()
            print("Последнее изменение отменено.")

        # ---- Анализ памяти ----
        case ["memory"]:
            _print_memory_summary(memory_summary(course))

        case ["memory", "profile"]:
            prof = profile_memory(course)
            _print_memory_summary(prof["summary"])
            print()
            _print_comparison("Текущий курс", prof["current_comparison"])
            if prof["synthetic_comparison"] is not None:
                print()
                _print_comparison("Демо-набор", prof["synthetic_comparison"])

        case _:
            print("Неизвестная команда или неверные аргументы. Введите help для справки.")

    return True


def run_cli(
    state_path: Path = Path("data/state.json"),
    log_path: Path = Path("logs/course_tracker.log"),
) -> None:
    """Запускает интерактивный консольный цикл CourseTracker."""
    tracemalloc.start()
    setup_logging(log_path)
    course = load_course(state_path)

    print(f"CourseTracker {__version__}")
    print("Введите help для просмотра команд.")

    while True:
        try:
            line = input("\ncourse-tracker> ").strip()
        except (EOFError, KeyboardInterrupt):
            save_course(course, state_path)
            print("\nРабота завершена.")
            break

        if not line:
            continue

        try:
            tokens = shlex.split(line)
        except ValueError as exc:
            print(f"Ошибка разбора команды: {exc}")
            continue

        try:
            keep_running = handle_command(course, tokens, state_path)
        except CourseTrackerError as exc:
            print(f"Ошибка: {exc}")
            continue

        if not keep_running:
            break
