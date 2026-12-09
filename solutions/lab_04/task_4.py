from collections.abc import Iterator
from dataclasses import dataclass


# ============================================================
# 1. Класс Submission (сдача лабораторной работы)
# ============================================================
@dataclass
class Submission:
    """Представляет одну попытку сдачи лабораторной работы.

    Сравнение по содержимому (__eq__) генерируется dataclass автоматически.
    """

    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.student_id, str) or not self.student_id.strip():
            raise ValueError("student_id не может быть пустым")
        if not isinstance(self.laboratory_id, str) or not self.laboratory_id.strip():
            raise ValueError("laboratory_id не может быть пустым")
        if (
            not isinstance(self.attempt, int)
            or isinstance(self.attempt, bool)
            or self.attempt <= 0
        ):
            raise ValueError("номер попытки attempt должен быть положительным целым")
        if (
            not isinstance(self.score, (int, float))
            or isinstance(self.score, bool)
            or not (0.0 <= self.score <= 100.0)
        ):
            raise ValueError("результат score должен быть в диапазоне от 0 до 100")
        self.score = float(self.score)


# ============================================================
# 2. Класс Student (студент и его работы)
# ============================================================
class Student:
    """Студент курса с защищённым списком попыток сдачи работ."""

    def __init__(self, student_id: str, name: str) -> None:
        if not self.is_valid_id(student_id):
            raise ValueError(f"некорректный идентификатор студента: {student_id!r}")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("имя студента не может быть пустым")
        self.student_id: str = student_id
        self.name: str = name.strip()
        self._submissions: list[Submission] = []

    @staticmethod
    def is_valid_id(student_id: str) -> bool:
        """Проверяет, что идентификатор — непустая строка из букв, цифр, '_' и '-'."""
        if not isinstance(student_id, str) or not student_id:
            return False
        return all(ch.isalnum() or ch in ("_", "-") for ch in student_id)

    @classmethod
    def from_full_name(cls, student_id: str, full_name: str) -> "Student":
        """Альтернативный конструктор: нормализует ФИО (убирает лишние пробелы и регистр)."""
        if not isinstance(full_name, str) or not full_name.strip():
            raise ValueError("полное имя не может быть пустым")
        normalized = " ".join(part.capitalize() for part in full_name.split())
        return cls(student_id=student_id, name=normalized)

    def add_submission(self, submission: Submission) -> None:
        """Добавляет попытку сдачи, проверяя соответствие student_id."""
        if not isinstance(submission, Submission):
            raise TypeError("ожидался объект Submission")
        if submission.student_id != self.student_id:
            raise ValueError(
                f"student_id работы ({submission.student_id!r}) "
                f"не совпадает со студентом ({self.student_id!r})"
            )
        self._submissions.append(submission)

    @property
    def submissions(self) -> tuple[Submission, ...]:
        """Возвращает неизменяемый кортеж работ (защита внутреннего списка)."""
        return tuple(self._submissions)

    @property
    def average_score(self) -> float | None:
        """Средний балл по всем попыткам студента, либо None, если попыток нет."""
        if not self._submissions:
            return None
        return sum(s.score for s in self._submissions) / len(self._submissions)

    def best_score(self, laboratory_id: str) -> float | None:
        """Максимальный балл по указанной лабораторной или None, если попыток нет."""
        scores = [
            s.score for s in self._submissions if s.laboratory_id == laboratory_id
        ]
        return max(scores) if scores else None

    def sorted_submissions(self) -> list[Submission]:
        """Возвращает новый список работ, отсортированный по (attempt, score).

        Исходный порядок внутреннего списка не изменяется.
        """
        return sorted(self._submissions, key=lambda s: (s.attempt, s.score))

    def __len__(self) -> int:
        """Количество попыток сдачи работ."""
        return len(self._submissions)

    def __iter__(self) -> Iterator[Submission]:
        """Обход работ студента в порядке добавления."""
        return iter(self._submissions)

    def __str__(self) -> str:
        """Человекочитаемое представление студента."""
        avg = f"{self.average_score:.1f}" if self.average_score is not None else "—"
        return f"{self.name} [{self.student_id}] (работ: {len(self)}, ср. балл: {avg})"

    def __repr__(self) -> str:
        """Однозначное отладочное представление студента."""
        return f"Student(student_id={self.student_id!r}, name={self.name!r})"


# ============================================================
# 3. Класс Course (учебный курс)
# ============================================================
class Course:
    """Учебный курс, хранящий студентов по их идентификатору."""

    def __init__(self, title: str = "Основы программирования") -> None:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("название курса не может быть пустым")
        self.title: str = title.strip()
        self._students: dict[str, Student] = {}

    def add_student(self, student: Student) -> None:
        """Регистрирует студента на курсе (дубликаты student_id запрещены)."""
        if not isinstance(student, Student):
            raise TypeError("ожидался объект Student")
        if student.student_id in self._students:
            raise ValueError(f"студент {student.student_id!r} уже зарегистрирован")
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Student:
        """Возвращает студента по идентификатору или возбуждает KeyError."""
        if student_id not in self._students:
            raise KeyError(f"студент {student_id!r} не найден на курсе")
        return self._students[student_id]

    def submit(self, submission: Submission) -> None:
        """Регистрирует сдачу работы для соответствующего студента."""
        student = self.get_student(submission.student_id)
        student.add_submission(submission)

    def top_students(self, limit: int = 3) -> list[Student]:
        """Возвращает до limit лучших студентов по убыванию среднего балла."""
        if limit < 0:
            raise ValueError("limit не может быть отрицательным")
        with_scores = [
            s for s in self._students.values() if s.average_score is not None
        ]
        ranked = sorted(
            with_scores,
            key=lambda s: (-s.average_score, s.student_id),  # type: ignore[operator]
        )
        return ranked[:limit]

    def __contains__(self, student_id: object) -> bool:
        """Проверяет, зарегистрирован ли студент с таким идентификатором."""
        return student_id in self._students

    def __len__(self) -> int:
        """Количество зарегистрированных студентов."""
        return len(self._students)

    def __iter__(self) -> Iterator[Student]:
        """Обход зарегистрированных студентов."""
        return iter(self._students.values())

    def __str__(self) -> str:
        return f"Курс «{self.title}» (студентов: {len(self)})"

    def __repr__(self) -> str:
        return f"Course(title={self.title!r})"


if __name__ == "__main__":
    # ============================================================
    # 1. Проверка инвариантов Submission и сравнения по содержимому
    # ============================================================
    print("--- Submission ---")
    s1 = Submission("st_01", "lab_01", attempt=2, score=92.5, comment="исправлено")
    s1_copy = Submission("st_01", "lab_01", attempt=2, score=92.5, comment="исправлено")
    s2 = Submission("st_01", "lab_01", attempt=1, score=75.0)

    assert s1 == s1_copy
    assert s1 != s2
    print("равенство по содержимому:", s1 == s1_copy)

    for bad_args in [
        ("", "lab_01", 1, 80),
        ("st_01", "   ", 1, 80),
        ("st_01", "lab_01", 0, 80),
        ("st_01", "lab_01", 1, -5),
        ("st_01", "lab_01", 1, 105),
    ]:
        try:
            Submission(*bad_args)
            assert False, f"инвариант не сработал для {bad_args}"
        except ValueError:
            pass

    # ============================================================
    # 2. Student: альтернативный конструктор, валидация ID, инкапсуляция
    # ============================================================
    print("\n--- Student ---")
    assert Student.is_valid_id("st_01") is True
    assert Student.is_valid_id("st-02") is True
    assert Student.is_valid_id("bad id") is False
    assert Student.is_valid_id("") is False

    anna = Student.from_full_name("st_01", "  анна   смирнова ")
    boris = Student.from_full_name("st_02", "борис волков")
    daria = Student.from_full_name("st_03", "дарья орлова")
    ilya = Student("st_04", "Илья Кузнецов")

    assert anna.name == "Анна Смирнова"
    assert repr(anna) == "Student(student_id='st_01', name='Анна Смирнова')"

    # ============================================================
    # 3. Course: регистрация, сдачи, протоколы len/iter/in, рейтинг
    # ============================================================
    print("\n--- Course ---")
    course = Course("Основы программирования")
    for st in (anna, boris, daria, ilya):
        course.add_student(st)

    assert len(course) == 4
    assert "st_01" in course
    assert "st_99" not in course

    # добавляем работы в произвольном порядке попыток
    course.submit(Submission("st_01", "lab_01", attempt=2, score=92.0, comment="хорошо"))
    course.submit(Submission("st_01", "lab_01", attempt=1, score=74.0))
    course.submit(Submission("st_01", "lab_02", attempt=1, score=88.0))
    course.submit(Submission("st_02", "lab_01", attempt=1, score=68.0))
    course.submit(Submission("st_02", "lab_02", attempt=1, score=72.0))
    course.submit(Submission("st_03", "lab_01", attempt=1, score=95.0))
    course.submit(Submission("st_03", "lab_02", attempt=1, score=97.0))

    print(course)
    for st in course:
        print(" ", st)

    # защита внутреннего списка submissions (кортеж нельзя изменить)
    assert isinstance(anna.submissions, tuple)
    assert len(anna) == 3
    assert anna.best_score("lab_01") == 92.0
    assert anna.best_score("lab_99") is None
    assert ilya.average_score is None

    # сортировка работ по (attempt, score) без изменения исходного порядка
    before_order = list(anna)
    sorted_works = anna.sorted_submissions()
    assert list(anna) == before_order
    assert [(w.attempt, w.score) for w in sorted_works] == [
        (1, 74.0),
        (1, 88.0),
        (2, 92.0),
    ]
    print("\nОтсортированные работы Анны (attempt, score):")
    for w in sorted_works:
        print(f"  {w.laboratory_id}: попытка {w.attempt}, балл {w.score}")

    # рейтинг top_students
    top = course.top_students(limit=2)
    print("\nТоп-2 студента:")
    for st in top:
        print(" ", st)
    assert [st.student_id for st in top] == ["st_03", "st_01"]

    # попытка добавить чужую работу студенту отклоняется
    try:
        anna.add_submission(Submission("st_02", "lab_01", 1, 50.0))
        assert False, "чужая работа не должна добавляться"
    except ValueError:
        pass

    print("\ntask_4: все проверки пройдены")
