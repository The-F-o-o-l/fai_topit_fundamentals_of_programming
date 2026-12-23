"""Сервисный слой: класс Course, поиск, отчёты, генераторы, снимки и undo."""

from collections.abc import Iterator
import copy
from typing import Any

from .exceptions import DuplicateError, NotFoundError, ValidationError
from .models import Laboratory, Student, Submission, VALID_STATUSES


class SubmissionHistory:
    """Многоразовая итерируемая история попыток (поддерживает независимый обход)."""

    def __init__(self, submissions: list[Submission]) -> None:
        self._items: tuple[Submission, ...] = tuple(submissions)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[Submission]:
        """Каждый вызов iter() создаёт новый независимый генератор."""
        for item in self._items:
            yield item

    def __repr__(self) -> str:
        return f"SubmissionHistory(count={len(self._items)})"


class Course:
    """Учебный курс: студенты, лабораторные работы, попытки, статистика и undo."""

    def __init__(self) -> None:
        self._students: dict[str, Student] = {}
        self._labs: dict[str, Laboratory] = {}
        self._submissions: list[Submission] = []
        self._undo_stack: list[dict[str, Any]] = []
        self._manual_snapshot: dict[str, Any] | None = None

    # ============================================================
    # 1. Управление студентами
    # ============================================================
    def add_student(self, student: Student) -> None:
        """Регистрирует нового студента (дубликат student_id запрещён)."""
        if student.student_id in self._students:
            raise DuplicateError(f"Студент {student.student_id!r} уже зарегистрирован")
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Student:
        """Возвращает студента по идентификатору или бросает NotFoundError."""
        if student_id not in self._students:
            raise NotFoundError(f"Студент {student_id!r} не найден")
        return self._students[student_id]

    def set_student_active(self, student_id: str, active: bool) -> Student:
        """Активирует или деактивирует студента, сохраняя его в истории."""
        student = self.get_student(student_id)
        student.is_active = active
        return student

    def list_students(self, sort_by: str = "student_id") -> list[Student]:
        """Возвращает список студентов, отсортированный по id, имени или группе."""
        key_map = {
            "id": lambda s: s.student_id.lower(),
            "student_id": lambda s: s.student_id.lower(),
            "name": lambda s: s.full_name.lower(),
            "full_name": lambda s: s.full_name.lower(),
            "group": lambda s: (s.group.lower(), s.full_name.lower()),
        }
        if sort_by not in key_map:
            raise ValidationError(
                f"Неизвестное поле сортировки {sort_by!r}; допустимы: id, name, group"
            )
        return sorted(self._students.values(), key=key_map[sort_by])

    def search_students(self, query: str) -> list[Student]:
        """Регистронезависимый поиск студентов по id, имени и группе."""
        q = query.strip().lower()
        if not q:
            return []
        return [
            s
            for s in self._students.values()
            if q in s.student_id.lower()
            or q in s.full_name.lower()
            or q in s.group.lower()
        ]

    # ============================================================
    # 2. Управление лабораторными работами
    # ============================================================
    def add_lab(self, lab: Laboratory) -> None:
        """Добавляет новую лабораторную работу (дубликат laboratory_id запрещён)."""
        if lab.laboratory_id in self._labs:
            raise DuplicateError(f"Лабораторная {lab.laboratory_id!r} уже существует")
        self._labs[lab.laboratory_id] = lab

    def get_lab(self, lab_id: str) -> Laboratory:
        """Возвращает лабораторную работу по идентификатору или бросает NotFoundError."""
        if lab_id not in self._labs:
            raise NotFoundError(f"Лабораторная {lab_id!r} не найдена")
        return self._labs[lab_id]

    def list_labs(self) -> list[Laboratory]:
        """Возвращает список лабораторных работ, отсортированный по ID."""
        return sorted(self._labs.values(), key=lambda lab: lab.laboratory_id.lower())

    def search_labs(self, query: str) -> list[Laboratory]:
        """Регистронезависимый поиск лабораторных по названию, описанию и тегам."""
        q = query.strip().lower()
        if not q:
            return []
        return [
            lab
            for lab in self._labs.values()
            if q in lab.laboratory_id.lower()
            or q in lab.title.lower()
            or q in lab.description.lower()
            or any(q in tag for tag in lab.tags)
        ]

    # ============================================================
    # 3. Попытки сдачи и генераторы (итерационная модель)
    # ============================================================
    def submit(
        self,
        student_id: str,
        laboratory_id: str,
        score: float,
        comment: str = "",
    ) -> Submission:
        """Регистрирует новую попытку сдачи, автоматически вычисляя её номер."""
        self.get_student(student_id)
        lab = self.get_lab(laboratory_id)
        if not (0.0 <= score <= lab.max_score):
            raise ValidationError(
                f"Результат {score} вне допустимого диапазона [0, {lab.max_score}]"
            )
        existing = sum(
            1
            for s in self._submissions
            if s.student_id == student_id and s.laboratory_id == laboratory_id
        )
        submission = Submission(
            student_id=student_id,
            laboratory_id=laboratory_id,
            attempt=existing + 1,
            score=score,
            comment=comment,
        )
        self._submissions.append(submission)
        return submission

    def set_submission_status(
        self,
        student_id: str,
        laboratory_id: str,
        attempt: int,
        status: str,
        comment: str = "",
    ) -> Submission:
        """Меняет статус попытки (accepted / rejected) и опционально комментарий."""
        if status not in VALID_STATUSES:
            raise ValidationError(f"Некорректный статус: {status!r}")
        for sub in self._submissions:
            if (
                sub.student_id == student_id
                and sub.laboratory_id == laboratory_id
                and sub.attempt == attempt
            ):
                sub.status = status
                if comment.strip():
                    sub.comment = comment.strip()
                return sub
        raise NotFoundError(
            f"Попытка № {attempt} студента {student_id!r} по работе {laboratory_id!r} не найдена"
        )

    def iter_submissions(self) -> Iterator[Submission]:
        """Генератор: лениво выдаёт все попытки сдачи."""
        for sub in self._submissions:
            yield sub

    def iter_student_submissions(self, student_id: str) -> Iterator[Submission]:
        """Генератор: лениво выдаёт попытки конкретного студента."""
        self.get_student(student_id)
        for sub in self._submissions:
            if sub.student_id == student_id:
                yield sub

    def iter_lab_submissions(self, laboratory_id: str) -> Iterator[Submission]:
        """Генератор: лениво выдаёт попытки по конкретной лабораторной."""
        self.get_lab(laboratory_id)
        for sub in self._submissions:
            if sub.laboratory_id == laboratory_id:
                yield sub

    def history(self, student_id: str) -> SubmissionHistory:
        """Возвращает многоразовую итерируемую историю попыток студента."""
        return SubmissionHistory(list(self.iter_student_submissions(student_id)))

    # ============================================================
    # 4. Статистика, отчёты и рейтинг
    # ============================================================
    def best_score(self, student_id: str, laboratory_id: str) -> float | None:
        """Лучший результат студента по указанной лабораторной или None."""
        self.get_student(student_id)
        self.get_lab(laboratory_id)
        scores = [
            s.score
            for s in self._submissions
            if s.student_id == student_id and s.laboratory_id == laboratory_id
        ]
        return max(scores) if scores else None

    def student_average_score(self, student_id: str) -> float | None:
        """Средний результат студента по лучшим баллам его сданных работ."""
        self.get_student(student_id)
        best_by_lab: dict[str, float] = {}
        for sub in self._submissions:
            if sub.student_id == student_id:
                prev = best_by_lab.get(sub.laboratory_id)
                if prev is None or sub.score > prev:
                    best_by_lab[sub.laboratory_id] = sub.score
        if not best_by_lab:
            return None
        return sum(best_by_lab.values()) / len(best_by_lab)

    def missing_labs(self, student_id: str) -> list[Laboratory]:
        """Список лабораторных работ, по которым у студента нет ни одной попытки."""
        self.get_student(student_id)
        submitted_ids = {
            sub.laboratory_id
            for sub in self._submissions
            if sub.student_id == student_id
        }
        return [
            lab
            for lab in self.list_labs()
            if lab.laboratory_id not in submitted_ids
        ]

    @staticmethod
    def score_distribution(scores: list[float]) -> dict[str, int]:
        """Распределение результатов по стандартным диапазонам баллов."""
        buckets = {"90-100": 0, "75-89": 0, "60-74": 0, "<60": 0}
        for s in scores:
            if s >= 90:
                buckets["90-100"] += 1
            elif s >= 75:
                buckets["75-89"] += 1
            elif s >= 60:
                buckets["60-74"] += 1
            else:
                buckets["<60"] += 1
        return buckets

    def student_report(self, student_id: str) -> dict[str, Any]:
        """Формирует подробный отчёт по студенту."""
        student = self.get_student(student_id)
        attempts = [s for s in self._submissions if s.student_id == student_id]
        best_by_lab: dict[str, float] = {}
        for sub in attempts:
            prev = best_by_lab.get(sub.laboratory_id)
            if prev is None or sub.score > prev:
                best_by_lab[sub.laboratory_id] = sub.score
        best_scores = list(best_by_lab.values())
        missing = [lab.laboratory_id for lab in self.missing_labs(student_id)]
        return {
            "student": student,
            "attempts_count": len(attempts),
            "completed_labs": len(best_by_lab),
            "total_labs": len(self._labs),
            "best_score": max(best_scores) if best_scores else None,
            "average_score": (
                sum(best_scores) / len(best_scores) if best_scores else None
            ),
            "best_by_lab": best_by_lab,
            "missing_labs": missing,
        }

    def iter_student_reports(self) -> Iterator[dict[str, Any]]:
        """Генератор: лениво выдаёт отчёты по всем студентам (для сравнения памяти)."""
        for student_id in self._students:
            yield self.student_report(student_id)

    def group_report(self) -> dict[str, Any]:
        """Формирует сводную статистику по всей группе."""
        averages: list[float] = []
        for sid in self._students:
            avg = self.student_average_score(sid)
            if avg is not None:
                averages.append(avg)
        all_scores = [s.score for s in self._submissions]
        return {
            "students_total": len(self._students),
            "students_active": sum(1 for s in self._students.values() if s.is_active),
            "labs_total": len(self._labs),
            "submissions_total": len(self._submissions),
            "group_average": sum(averages) / len(averages) if averages else None,
            "best_score": max(all_scores) if all_scores else None,
            "distribution": self.score_distribution(all_scores),
        }

    def lab_report(self, laboratory_id: str) -> dict[str, Any]:
        """Формирует отчёт по конкретной лабораторной работе."""
        lab = self.get_lab(laboratory_id)
        subs = [s for s in self._submissions if s.laboratory_id == laboratory_id]
        best_per_student: dict[str, float] = {}
        for sub in subs:
            prev = best_per_student.get(sub.student_id)
            if prev is None or sub.score > prev:
                best_per_student[sub.student_id] = sub.score
        scores = list(best_per_student.values())
        return {
            "lab": lab,
            "attempts_count": len(subs),
            "students_submitted": len(best_per_student),
            "best_score": max(scores) if scores else None,
            "average_score": sum(scores) / len(scores) if scores else None,
            "distribution": self.score_distribution(scores),
        }

    def missing_report(self) -> dict[str, list[str]]:
        """Словарь {student_id: [несданные lab_id]} для всех активных студентов."""
        return {
            s.student_id: [lab.laboratory_id for lab in self.missing_labs(s.student_id)]
            for s in self.list_students()
            if s.is_active
        }

    def top_students(self, limit: int = 5) -> list[tuple[Student, float]]:
        """Возвращает рейтинг студентов по среднему баллу.

        Если несколько студентов разделяют пограничное место с одинаковым баллом,
        включает всех равных лидеров.
        """
        if limit <= 0:
            raise ValidationError("Параметр limit должен быть положительным")
        scored: list[tuple[Student, float]] = []
        for student in self._students.values():
            avg = self.student_average_score(student.student_id)
            if avg is not None:
                scored.append((student, avg))
        scored.sort(key=lambda pair: (-pair[1], pair[0].student_id))
        if len(scored) <= limit:
            return scored
        cutoff = scored[limit - 1][1]
        return [pair for pair in scored if pair[1] >= cutoff - 1e-9]

    # ============================================================
    # 5. Снимки состояния и отмена (copy.deepcopy)
    # ============================================================
    def _capture_state(self) -> dict[str, Any]:
        """Создаёт глубокую независимую копию текущего состояния курса."""
        return {
            "students": copy.deepcopy(self._students),
            "labs": copy.deepcopy(self._labs),
            "submissions": copy.deepcopy(self._submissions),
        }

    def _apply_state(self, state: dict[str, Any]) -> None:
        """Восстанавливает состояние курса из глубокой копии снимка."""
        self._students = copy.deepcopy(state["students"])
        self._labs = copy.deepcopy(state["labs"])
        self._submissions = copy.deepcopy(state["submissions"])

    def push_undo_snapshot(self) -> None:
        """Сохраняет текущее состояние в стек undo перед изменяющей операцией."""
        self._undo_stack.append(self._capture_state())

    def undo(self) -> None:
        """Отменяет последнее успешное изменение состояния."""
        if not self._undo_stack:
            raise ValidationError("Нет изменений для отмены")
        previous = self._undo_stack.pop()
        self._apply_state(previous)

    def create_snapshot(self) -> None:
        """Создаёт пользовательский снимок состояния (snapshot create)."""
        self._manual_snapshot = self._capture_state()

    def restore_snapshot(self) -> None:
        """Восстанавливает пользовательский снимок состояния (snapshot restore)."""
        if self._manual_snapshot is None:
            raise ValidationError("Снимок ещё не создан")
        self._apply_state(self._manual_snapshot)

    # ============================================================
    # 6. Специальные методы Python Data Model
    # ============================================================
    def __len__(self) -> int:
        return len(self._students)

    def __iter__(self) -> Iterator[Student]:
        return iter(self._students.values())

    def __contains__(self, student_id: object) -> bool:
        return student_id in self._students

    def __repr__(self) -> str:
        return (
            f"Course(students={len(self._students)}, "
            f"labs={len(self._labs)}, submissions={len(self._submissions)})"
        )
