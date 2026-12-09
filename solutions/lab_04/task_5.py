from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime, timedelta
from typing import TypeVar, overload

from task_4 import Course, Student, Submission

E = TypeVar("E", bound="CourseEvent")


# ============================================================
# 1. Абстрактный базовый класс CourseEvent и его наследники
# ============================================================
class CourseEvent(ABC):
    """Абстрактное базовое событие учебного курса."""

    def __init__(self, created_at: datetime | None = None) -> None:
        self._created_at: datetime = created_at or datetime.now()

    @property
    def created_at(self) -> datetime:
        """Время создания события."""
        return self._created_at

    @property
    @abstractmethod
    def student_id(self) -> str:
        """Идентификатор студента, к которому относится событие."""

    @abstractmethod
    def describe(self) -> str:
        """Возвращает человекочитаемое описание события."""


class SubmissionEvent(CourseEvent):
    """Событие сдачи лабораторной работы (композиция с Submission)."""

    def __init__(
        self, submission: Submission, created_at: datetime | None = None
    ) -> None:
        super().__init__(created_at)
        if not isinstance(submission, Submission):
            raise TypeError("ожидался объект Submission")
        self.submission: Submission = submission

    @property
    def student_id(self) -> str:
        return self.submission.student_id

    def describe(self) -> str:
        s = self.submission
        note = f" ({s.comment})" if s.comment else ""
        return (
            f"[Сдача] {s.student_id}: {s.laboratory_id}, "
            f"попытка {s.attempt}, балл {s.score:.1f}{note}"
        )


class AttendanceEvent(CourseEvent):
    """Событие посещения учебного занятия."""

    def __init__(
        self,
        student_id: str,
        lesson_topic: str,
        present: bool = True,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(created_at)
        if not student_id.strip():
            raise ValueError("student_id не может быть пустым")
        if not lesson_topic.strip():
            raise ValueError("тема занятия не может быть пустой")
        self._student_id: str = student_id
        self.lesson_topic: str = lesson_topic.strip()
        self.present: bool = present

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        status = "присутствовал(а)" if self.present else "отсутствовал(а)"
        return f"[Посещение] {self.student_id}: «{self.lesson_topic}» — {status}"


class CommentEvent(CourseEvent):
    """Событие текстовой обратной связи по работе студента."""

    def __init__(
        self,
        student_id: str,
        author: str,
        text: str,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(created_at)
        if not student_id.strip():
            raise ValueError("student_id не может быть пустым")
        if not author.strip() or not text.strip():
            raise ValueError("автор и текст комментария не могут быть пустыми")
        self._student_id: str = student_id
        self.author: str = author.strip()
        self.text: str = text.strip()

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        return f"[Комментарий] {self.student_id} от {self.author}: «{self.text}»"


class DeadlineEvent(CourseEvent):
    """Событие дедлайна по лабораторной (расширение без изменения render_timeline)."""

    def __init__(
        self,
        student_id: str,
        laboratory_id: str,
        due_date: str,
        on_time: bool = True,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__(created_at)
        if not student_id.strip() or not laboratory_id.strip():
            raise ValueError("student_id и laboratory_id не могут быть пустыми")
        self._student_id: str = student_id
        self.laboratory_id: str = laboratory_id.strip()
        self.due_date: str = due_date.strip()
        self.on_time: bool = on_time

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        mark = "в срок" if self.on_time else "просрочено"
        return (
            f"[Дедлайн] {self.student_id}: {self.laboratory_id} "
            f"(до {self.due_date}) — {mark}"
        )


# ============================================================
# 2. Класс CourseJournal (журнал событий курса)
# ============================================================
class CourseJournal:
    """Хранит события учебного курса и предоставляет протоколы последовательности."""

    def __init__(self, events: Iterable[CourseEvent] = ()) -> None:
        self._events: list[CourseEvent] = []
        for event in events:
            self.add_event(event)

    def add_event(self, event: CourseEvent) -> None:
        """Добавляет событие в конец журнала."""
        if not isinstance(event, CourseEvent):
            raise TypeError("ожидался объект CourseEvent")
        self._events.append(event)

    def __len__(self) -> int:
        return len(self._events)

    def __iter__(self) -> Iterator[CourseEvent]:
        return iter(self._events)

    @overload
    def __getitem__(self, index: int) -> CourseEvent: ...

    @overload
    def __getitem__(self, index: slice) -> "CourseJournal": ...

    def __getitem__(self, index: int | slice) -> "CourseEvent | CourseJournal":
        """Поддерживает доступ по индексу и срезу (срез возвращает новый CourseJournal)."""
        if isinstance(index, slice):
            return CourseJournal(self._events[index])
        return self._events[index]

    def events_for_student(self, student_id: str) -> Iterator[CourseEvent]:
        """Генератор: лениво выдаёт события указанного студента."""
        for event in self._events:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type: type[E]) -> Iterator[E]:
        """Генератор: лениво выдаёт события заданного типа."""
        for event in self._events:
            if isinstance(event, event_type):
                yield event

    def summary(self) -> dict[str, object]:
        """Возвращает агрегированную сводку без раскрытия внутреннего списка."""
        by_type: dict[str, int] = {}
        by_student: dict[str, int] = {}
        for event in self._events:
            type_name = type(event).__name__
            by_type[type_name] = by_type.get(type_name, 0) + 1
            by_student[event.student_id] = by_student.get(event.student_id, 0) + 1
        return {
            "total_events": len(self._events),
            "by_type": by_type,
            "by_student": by_student,
        }

    def __str__(self) -> str:
        return f"CourseJournal(событий: {len(self._events)})"

    def __repr__(self) -> str:
        return f"CourseJournal(events_count={len(self._events)})"


# ============================================================
# 3. Полиморфная обработка (без цепочки isinstance)
# ============================================================
def render_timeline(events: Iterable[CourseEvent]) -> str:
    """Формирует временную шкалу, вызывая describe() у каждого события."""
    lines = [
        f"{event.created_at.strftime('%Y-%m-%d %H:%M')} | {event.describe()}"
        for event in events
    ]
    return "\n".join(lines)


# ============================================================
# 4. Пользовательские ленивые представления (повторно итерируемые)
# ============================================================
class ScoreView:
    """Ленивое представление баллов из событий сдачи. Поддерживает повторный обход."""

    def __init__(self, journal: CourseJournal) -> None:
        self._journal = journal

    def __iter__(self) -> Iterator[float]:
        for event in self._journal.events_by_type(SubmissionEvent):
            yield event.submission.score

    def __repr__(self) -> str:
        return f"ScoreView({self._journal!r})"


class FilteredJournalView:
    """Ленивое фильтрованное представление журнала по произвольному предикату."""

    def __init__(
        self,
        journal: Iterable[CourseEvent],
        predicate: Callable[[CourseEvent], bool],
    ) -> None:
        self._journal = journal
        self._predicate = predicate

    def __iter__(self) -> Iterator[CourseEvent]:
        for event in self._journal:
            if self._predicate(event):
                yield event

    def __repr__(self) -> str:
        return f"FilteredJournalView(predicate={self._predicate.__name__})"


if __name__ == "__main__":
    # ============================================================
    # Демонстрационный сценарий: 3 студента, 11 событий разных типов
    # ============================================================
    course = Course("Основы программирования")
    for sid, full_name in [
        ("st_01", "анна смирнова"),
        ("st_02", "борис волков"),
        ("st_03", "дарья орлова"),
    ]:
        course.add_student(Student.from_full_name(sid, full_name))

    base_time = datetime(2026, 12, 1, 10, 0)
    journal = CourseJournal()

    sub_1 = Submission("st_01", "lab_04", attempt=1, score=72.0, comment="черновик")
    sub_2 = Submission("st_01", "lab_04", attempt=2, score=94.0, comment="доработано")
    sub_3 = Submission("st_02", "lab_04", attempt=1, score=81.0)
    sub_4 = Submission("st_03", "lab_04", attempt=1, score=98.0, comment="отлично")

    for sub in (sub_1, sub_2, sub_3, sub_4):
        course.submit(sub)

    events_to_add: list[CourseEvent] = [
        AttendanceEvent("st_01", "Итераторы и генераторы", True, base_time),
        AttendanceEvent("st_02", "Итераторы и генераторы", True, base_time + timedelta(minutes=5)),
        AttendanceEvent("st_03", "Итераторы и генераторы", False, base_time + timedelta(minutes=10)),
        SubmissionEvent(sub_1, base_time + timedelta(hours=2)),
        CommentEvent("st_01", "Преподаватель", "Нужно добавить __contains__", base_time + timedelta(hours=3)),
        SubmissionEvent(sub_2, base_time + timedelta(hours=5)),
        SubmissionEvent(sub_3, base_time + timedelta(hours=6)),
        CommentEvent("st_02", "Преподаватель", "Хорошая структура классов", base_time + timedelta(hours=7)),
        SubmissionEvent(sub_4, base_time + timedelta(hours=8)),
        DeadlineEvent("st_01", "lab_04", "2026-12-10", True, base_time + timedelta(hours=9)),
        DeadlineEvent("st_02", "lab_04", "2026-12-10", False, base_time + timedelta(hours=10)),
    ]
    for ev in events_to_add:
        journal.add_event(ev)

    assert len(journal) == 11
    print(journal)
    print("Сводка:", journal.summary())

    # 1. Выборка событий одного студента (генератор)
    print("\n--- События студента st_01 ---")
    st01_events = list(journal.events_for_student("st_01"))
    print(render_timeline(st01_events))
    assert len(st01_events) == 5

    # 2. Выборка событий одного типа (генератор)
    print("\n--- Только события сдачи (SubmissionEvent) ---")
    sub_events = list(journal.events_by_type(SubmissionEvent))
    print(render_timeline(sub_events))
    assert len(sub_events) == 4

    # 3. Индексирование и срез журнала
    print("\n--- Срез журнала journal[3:6] ---")
    sliced = journal[3:6]
    assert isinstance(sliced, CourseJournal)
    assert len(sliced) == 3
    assert journal[0] is events_to_add[0]
    print(render_timeline(sliced))

    # 4. Полная временная шкала (включая новый DeadlineEvent без правки render_timeline)
    print("\n--- Полная временная шкала ---")
    print(render_timeline(journal))

    # 5. ScoreView: ленивый обход, статистика и повторный обход
    print("\n--- Статистика по ScoreView ---")
    scores = ScoreView(journal)
    first_pass = list(scores)
    second_pass = list(scores)                # повторный обход даёт те же баллы
    assert first_pass == [72.0, 94.0, 81.0, 98.0]
    assert first_pass == second_pass
    avg_score = sum(scores) / len(first_pass)
    print(f"Баллы: {first_pass}, min={min(scores)}, max={max(scores)}, avg={avg_score:.2f}")

    # 6. FilteredJournalView: именованная функция, lambda и повторный обход
    print("\n--- FilteredJournalView ---")

    def is_high_score_submission(event: CourseEvent) -> bool:
        """Предикат: сдача работы с баллом >= 90."""
        return isinstance(event, SubmissionEvent) and event.submission.score >= 90.0

    high_scores_view = FilteredJournalView(journal, is_high_score_submission)
    assert len(list(high_scores_view)) == 2
    assert len(list(high_scores_view)) == 2   # повторный обход
    print("Сдачи с баллом >= 90 (именованная функция):")
    print(render_timeline(high_scores_view))

    deadlines_view = FilteredJournalView(
        journal, lambda ev: isinstance(ev, DeadlineEvent)
    )
    assert len(list(deadlines_view)) == 2
    assert len(list(deadlines_view)) == 2     # повторный обход
    print("\nСобытия дедлайнов (lambda):")
    print(render_timeline(deadlines_view))

    print("\ntask_5: все проверки пройдены")
