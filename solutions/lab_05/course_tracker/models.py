from dataclasses import dataclass, field
from datetime import date, datetime

from .exceptions import ValidationError

@dataclass
class Student:
    student_id: str
    full_name: str
    group: str
    registered_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.student_id, str) or not self.student_id:
            raise ValidationError("Идентификатор студента не может быть пустым")
        if any(ch.isspace() for ch in self.student_id):
            raise ValidationError("Идентификатор студента не должен содержать пробелов")
        if not isinstance(self.full_name, str) or not self.full_name.strip():
            raise ValidationError("Имя не может быть пустым")
        self.full_name = self.full_name.strip()
        if not isinstance(self.group, str) or not self.group.strip():
            raise ValidationError("Группа не может быть пустой")
        self.group = self.group.strip()

@dataclass
class Laboratory:
    """Модель лабораторной работы курса."""

    laboratory_id: str
    title: str
    description: str = ""
    max_score: float = 100.0
    deadline: date | None = None
    tags: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not isinstance(self.laboratory_id, str) or not self.laboratory_id:
            raise ValidationError("Идентификатор лабораторной не может быть пустым")
        if any(ch.isspace() for ch in self.laboratory_id):
            raise ValidationError("Идентификатор лабораторной не должен содержать пробелов")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValidationError("Название лабораторной не может быть пустым")
        self.title = self.title.strip()
        self.description = self.description.strip() if isinstance(self.description, str) else ""
        if (
            not isinstance(self.max_score, (int, float))
            or isinstance(self.max_score, bool)
            or self.max_score <= 0
        ):
            raise ValidationError("Максимальный результат должен быть положительным числом")
        self.max_score = float(self.max_score)
        if self.deadline is not None and not isinstance(self.deadline, date):
            raise ValidationError("Дата дедлайна должна быть объектом date или None")
        self.tags = {
            t.strip().lower()
            for t in self.tags
            if isinstance(t, str) and t.strip()
        }


VALID_STATUSES = {"submitted", "accepted", "rejected"}


@dataclass
class Submission:
    """Модель одной попытки сдачи лабораторной работы."""

    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    submitted_at: datetime = field(default_factory=datetime.now)
    comment: str = ""
    status: str = "submitted"

    def __post_init__(self) -> None:
        if not isinstance(self.student_id, str) or not self.student_id.strip():
            raise ValidationError("Идентификатор студента не может быть пустым")
        if not isinstance(self.laboratory_id, str) or not self.laboratory_id.strip():
            raise ValidationError("Идентификатор лабораторной не может быть пустым")
        if (
            not isinstance(self.attempt, int)
            or isinstance(self.attempt, bool)
            or self.attempt <= 0
        ):
            raise ValidationError("Номер попытки должен быть положительным целым числом")
        if (
            not isinstance(self.score, (int, float))
            or isinstance(self.score, bool)
            or not (0.0 <= self.score <= 100.0)
        ):
            raise ValidationError("Результат должен находиться в диапазоне от 0 до 100")
        self.score = float(self.score)
        if self.status not in VALID_STATUSES:
            raise ValidationError(
                f"Некорректный статус {self.status!r}; допустимы: {sorted(VALID_STATUSES)}"
            )
        self.comment = self.comment.strip() if isinstance(self.comment, str) else ""