# Лабораторная работа № 5. Итоговое консольное приложение «CourseTracker»

**Выполнил:** Лебедев Владислав

---

## 1. Цель работы

Объединить все разделы курса (базовые типы, ссылочную модель и копирование, алгоритмы и коллекции, итераторы и генераторы, объектную модель, исключения, работу с JSON/CSV, декораторы, контекстные менеджеры, логирование, модульное тестирование и анализ памяти) в одном многофайловом консольном приложении **CourseTracker**.

Работа выполнена на **Python 3.14.5** без сторонних библиотек в самом приложении; для модульных тестов используется **pytest 9.2.0**.

---

## 2. Диаграмма классов

```mermaid
classDiagram
    class Exception
    class CourseTrackerError
    class ValidationError
    class DuplicateError
    class NotFoundError
    class StorageError

    Exception <|-- CourseTrackerError
    CourseTrackerError <|-- ValidationError
    CourseTrackerError <|-- DuplicateError
    CourseTrackerError <|-- NotFoundError
    CourseTrackerError <|-- StorageError

    class Student {
        +str student_id
        +str full_name
        +str group
        +datetime registered_at
        +bool is_active
        +__post_init__() None
    }

    class Laboratory {
        +str laboratory_id
        +str title
        +str description
        +float max_score
        +date | None deadline
        +set~str~ tags
        +__post_init__() None
    }

    class Submission {
        +str student_id
        +str laboratory_id
        +int attempt
        +float score
        +datetime submitted_at
        +str comment
        +str status
        +__post_init__() None
    }

    class SubmissionHistory {
        -tuple~Submission~ _items
        +__len__() int
        +__iter__() Iterator~Submission~
        +__repr__() str
    }

    class Course {
        -dict~str, Student~ _students
        -dict~str, Laboratory~ _labs
        -list~Submission~ _submissions
        -list~dict~ _undo_stack
        -dict | None _manual_snapshot
        +add_student(student) None
        +get_student(student_id) Student
        +set_student_active(student_id, active) Student
        +list_students(sort_by) list~Student~
        +search_students(query) list~Student~
        +add_lab(lab) None
        +get_lab(lab_id) Laboratory
        +list_labs() list~Laboratory~
        +search_labs(query) list~Laboratory~
        +submit(student_id, lab_id, score, comment) Submission
        +set_submission_status(...) Submission
        +iter_submissions() Iterator~Submission~
        +iter_student_submissions(student_id) Iterator~Submission~
        +iter_lab_submissions(lab_id) Iterator~Submission~
        +history(student_id) SubmissionHistory
        +best_score(student_id, lab_id) float | None
        +student_average_score(student_id) float | None
        +missing_labs(student_id) list~Laboratory~
        +student_report(student_id) dict
        +iter_student_reports() Iterator~dict~
        +group_report() dict
        +lab_report(lab_id) dict
        +missing_report() dict
        +top_students(limit) list
        +create_snapshot() None
        +restore_snapshot() None
        +push_undo_snapshot() None
        +undo() None
        +__len__() int
        +__iter__() Iterator~Student~
        +__contains__(student_id) bool
    }

    Course "1" *-- "0..*" Student : _students
    Course "1" *-- "0..*" Laboratory : _labs
    Course "1" *-- "0..*" Submission : _submissions
    Course ..> SubmissionHistory : создаёт в history()
    SubmissionHistory "1" o-- "0..*" Submission : _items
```

---

## 3. Диаграмма зависимостей модулей

```mermaid
flowchart TD
    Main["__main__.py"] --> CLI["cli.py"]
    CLI --> Services["services.py"]
    CLI --> Storage["storage.py"]
    CLI --> Memory["memory.py"]
    CLI --> Log["logging_utils.py"]
    CLI --> Models["models.py"]
    CLI --> Exc["exceptions.py"]
    Storage --> Services
    Storage --> Models
    Storage --> Exc
    Memory --> Services
    Memory --> Models
    Services --> Models
    Services --> Exc
    Models --> Exc
```

Зависимости строго однонаправленные (нет циклических импортов): нижний слой `exceptions.py` не зависит ни от кого, `models.py` опирается только на исключения, `services.py` — на модели и исключения, а `cli.py` объединяет ввод/вывод с сервисным и инфраструктурным слоями.

---

## 4. Обоснование выбора коллекций

| Место в проекте | Коллекция | Почему выбрана | Сложность основных операций |
|---|---|---|---|
| `Course._students` | `dict[str, Student]` | Уникальный доступ по строковому `student_id`, мгновенная проверка дубликатов | Поиск / вставка / `in`: `O(1)` в среднем |
| `Course._labs` | `dict[str, Laboratory]` | Аналогичный доступ по `laboratory_id` без перебора | Поиск / вставка / `in`: `O(1)` в среднем |
| `Course._submissions` | `list[Submission]` | Попытки могут повторяться по одной паре `(student, lab)`; важен порядок добавления | Добавление `append`: `O(1)` амортиз., перебор: `O(M)` |
| `Course._undo_stack` | `list[dict]` | Поведение стека LIFO (`append` / `pop`) для отмены последнего изменения | `append` / `pop`: `O(1)` |
| `Laboratory.tags` | `set[str]` | Автоматическое удаление дубликатов тегов и быстрая проверка принадлежности | Добавление / `in`: `O(1)` в среднем |
| `submitted_ids` в `missing_labs()` | `set[str]` | Проверка «сдана ли работа» для каждой лабы без вложенного перебора попыток | Построение `O(M)`, проверка `O(1)` |
| `SubmissionHistory._items` | `tuple[Submission, ...]` | Неизменяемый снимок истории: снаружи нельзя повредить список попыток, поддерживает повторный и независимый обход | `len()`: `O(1)`, обход: `O(k)` |

---

## 5. Псевдокод и сложность двух алгоритмов

Обозначим: `S` — число студентов, `L` — число лабораторных работ, `M` — общее число попыток сдачи.

### 5.1. Построение рейтинга `top_students(limit)`

```text
АЛГОРИТМ top_students(limit):
    ЕСЛИ limit <= 0 ТО
        ВОЗБУДИТЬ ValidationError
    scored <- []
    ДЛЯ КАЖДОГО student ИЗ _students.values():
        avg <- student_average_score(student.student_id)
        ЕСЛИ avg != None ТО
            добавить (student, avg) в scored
    отсортировать scored по ключу (-avg, student_id)
    ЕСЛИ длина(scored) <= limit ТО
        ВЕРНУТЬ scored
    cutoff <- scored[limit - 1].avg
    ВЕРНУТЬ все пары (student, avg) из scored, где avg >= cutoff - 1e-9
```

- **Временная сложность:** для каждого студента `student_average_score()` просматривает `_submissions` (`O(M)`), суммарно цикл даёт `O(S * M)` в текущей реализации (при предварительной группировке попыток по студенту — `O(S + M)`); сортировка занимает `O(S log S)`. Итого: **`O(S * M + S log S)`** (при малом `M` близко к линейно-логарифмическому).
- **Пространственная сложность:** **`O(S + L)`** (список `scored` размера не более `S` и временный словарь `best_by_lab` размера не более `L`).
- Включение всех равных лидеров на пограничной позиции `cutoff` учитывает погрешность чисел с плавающей точкой (`1e-9`).

### 5.2. Поиск несданных работ `missing_labs(student_id)`

```text
АЛГОРИТМ missing_labs(student_id):
    проверить существование student_id (иначе NotFoundError)
    submitted_ids <- пустое множество
    ДЛЯ КАЖДОЙ sub ИЗ _submissions:
        ЕСЛИ sub.student_id == student_id ТО
            добавить sub.laboratory_id в submitted_ids
    labs_sorted <- отсортировать _labs.values() по laboratory_id
    ВЕРНУТЬ [lab ДЛЯ lab ИЗ labs_sorted ЕСЛИ lab.laboratory_id НЕ В submitted_ids]
```

- **Временная сложность:** сбор множества `submitted_ids` — `O(M)`; сортировка лабораторных — `O(L log L)`; фильтрация с проверкой `in` в `set` (`O(1)`) — `O(L)`. Итого: **`O(M + L log L)`**.
- **Пространственная сложность:** **`O(L)`** для множества `submitted_ids` и отсортированного списка лабораторных.

---

## 6. Схема ссылок текущего состояния и снимка

При поверхностном копировании (`_students.copy()`) сам словарь стал бы новым, но **ссылки внутри него указывали бы на те же самые объекты `Student`**. Изменение `student.is_active = False` испортило бы снимок.

В `Course._capture_state()` и `_apply_state()` используется **`copy.deepcopy()`**, поэтому создаётся полностью независимое дерево объектов:

```text
  Текущий курс (course)                   Снимок (snapshot / _undo_stack[-1])
  ┌─────────────────────────┐             ┌─────────────────────────┐
  │ _students  ──► dict A   │             │ "students" ──► dict A'  │
  │   "s001"   ──► Student1 │     X       │   "s001"   ──► Student1'│
  │                (id=X1)  │  (нет общих │                (id=X2)  │
  │ _labs      ──► dict B   │   ссылок!)  │ "labs"     ──► dict B'  │
  │ _submissions ► list C   │             │ "submissions"► list C'  │
  │   [0]      ──► Sub1     │             │   [0]      ──► Sub1'    │
  └─────────────────────────┘             └─────────────────────────┘
```

При восстановлении (`undo()` или `snapshot restore`) также выполняется `copy.deepcopy()` из снимка, поэтому последующие изменения снова не затрагивают сохранённый снимок.

---

## 7. Анализ потребления памяти (`sys.getsizeof` и `tracemalloc`)

### 7.1. Изолированный замер (`memory.py`, без фоновой трассировки)

На синтетическом наборе из **500 студентов** и **1 500 попыток** сравнивались два способа обработки всех индивидуальных отчётов:
- **списком:** `reports = list(course.iter_student_reports())` (все словари одновременно находятся в памяти);
- **генератором:** поочерёдный обход `for rep in course.iter_student_reports():` (в памяти живёт только один текущий отчёт).

| Сценарий замера | Студентов | Попыток | Пик списком (байт) | Пик генератором (байт) | Выигрыш |
|---|---:|---:|---:|---:|---:|
| Текущий курс (1 студент, изолированно) | 1 | 1 | 1 031 | 911 | 1.13× |
| Демо-набор (изолированно) | 500 | 1 500 | **270 757** | **1 389** | **194.9×** |
| Демо-набор внутри работающего CLI (`tracemalloc` запущен со старта) | 500 | 1 500 | 976 800 | 722 408 | 1.35× |

Во втором варианте (внутри CLI) `tracemalloc` уже включён при запуске приложения, поэтому в пик попадает и сам курс в памяти (`~722 КБ`), но разница в ~254 КБ на списке отчётов точно соответствует изолированному замеру (~269 КБ).

### 7.2. Размеры внешних коллекций (`sys.getsizeof`) в сценарии CLI

После импорта 4 студентов, 1 лабораторной и 6 попыток:
- `_students` (`dict`): `184` байт;
- `_labs` (`dict`): `184` байт;
- `_submissions` (`list`): `120` байт;
- текущая память процесса по `tracemalloc`: `176 084` байт, пиковая: `442 453` байт.

---

## 8. Иерархия исключений

Все ошибки приложения наследуются от общего базового класса `CourseTrackerError` (`course_tracker/exceptions.py`):

| Класс | Родитель | Назначение | Пример |
|---|---|---|---|
| `CourseTrackerError` | `Exception` | Общий базовый класс (перехватывается одной веткой в CLI) | `except CourseTrackerError as exc:` |
| `ValidationError` | `CourseTrackerError` | Нарушение инвариантов моделей и параметров | Пустой ID, пробел в ID, балл `150.0` |
| `DuplicateError` | `CourseTrackerError` | Повторная регистрация уже существующего ID | Повторный `student add s001` |
| `NotFoundError` | `CourseTrackerError` | Сущность не найдена в хранилище курса | `student show s999`, попытка несуществующей работы |
| `StorageError` | `CourseTrackerError` | Ошибки чтения/записи JSON и CSV | Отсутствует CSV, битый JSON |

Благодаря единой иерархии `cli.py` перехватывает все ожидаемые ошибки предметной области одним блоком `except CourseTrackerError`, не завершая программу аварийно.

---

## 9. Атомарное сохранение и транзакция

### Атомарное сохранение (`save_course`, `export_report_json`, `export_report_csv`)

1. Создаётся родительская директория (`path.parent.mkdir(parents=True, exist_ok=True)`).
2. Данные записываются во временный файл рядом (`state.json.tmp`) в кодировке `utf-8`.
3. Выполняются `f.flush()` и `os.fsync(f.fileno())`, чтобы ОС гарантированно записала данные на диск.
4. После закрытия файла выполняется атомарная замена `os.replace(tmp_path, path)`.
5. При любой ошибке временный файл удаляется (`tmp_path.unlink(missing_ok=True)`), возбуждается `StorageError`, а прежний `state.json` остаётся целым.

### Транзакция (`@contextmanager def course_transaction(course)`)

- До `yield` сохраняется глубокий снимок `snapshot = course._capture_state()`.
- Внутри блока `with` выполняется операция над курсом.
- При любом исключении вызывается `course._apply_state(snapshot)` и ошибка пробрасывается дальше (`raise`).
- В `cli.py` обёртка `_run_mutation()` добавляет снимок в `_undo_stack` только после успешного завершения транзакции.

Проверка отката: при добавлении студента `s999` и искусственном `RuntimeError("boom")` внутри `with course_transaction(course):` после перехвата исключения `s999` в курсе отсутствует, число студентов не изменилось.

---

## 10. Таблица тестовых сценариев

| № | Файл | Тест / сценарий | Проверяемое условие | Итог |
|---:|---|---|---|---|
| 1 | `test_models.py` | `test_student_is_created` | Создание корректного `Student` | PASSED |
| 2 | `test_models.py` | `test_student_rejects_empty_id_or_name` | Отклонение пустого ID, ID с пробелом, пробельного имени | PASSED |
| 3 | `test_models.py` | `test_laboratory_is_created_with_normalized_tags` | Нормализация тегов (нижний регистр, без пустых и дубликатов) | PASSED |
| 4 | `test_models.py` | `test_laboratory_rejects_non_positive_max_score` | Отклонение `max_score <= 0` | PASSED |
| 5 | `test_models.py` | `test_submission_rejects_out_of_range_score` | Отклонение баллов `101` и `-1` | PASSED |
| 6 | `test_models.py` | `test_submission_rejects_invalid_attempt_and_status` | Отклонение `attempt=0` и неизвестного статуса | PASSED |
| 7 | `test_services.py` | `test_duplicate_student_is_rejected` | `DuplicateError` при повторном `student_id` | PASSED |
| 8 | `test_services.py` | `test_multiple_attempts_and_best_score` | Автонумерация попыток и расчёт лучшего балла | PASSED |
| 9 | `test_services.py` | `test_student_average_score` | Среднее по лучшим баллам сданных работ (`None`, если работ нет) | PASSED |
| 10 | `test_services.py` | `test_missing_labs_for_student` | Корректный список несданных работ | PASSED |
| 11 | `test_services.py` | `test_submit_rejects_score_above_lab_max_and_unknown_ids` | Отклонение балла выше `lab.max_score` и неизвестного студента | PASSED |
| 12 | `test_services.py` | `test_top_students_includes_tied_leaders` | Включение всех лидеров при одинаковом среднем | PASSED |
| 13 | `test_services.py` | `test_course_protocols_and_independent_history_iteration` | `len`/`in`/`iter` для `Course`, независимый и повторный обход `SubmissionHistory` | PASSED |
| 14 | `test_services.py` | `test_snapshot_and_undo_are_independent_of_mutations` | Независимость `snapshot`/`undo` от последующих изменений | PASSED |
| 15 | CLI E2E | `python -m course_tracker` (38 команд) | Полный цикл: неизвестная команда, студенты, лабы, попытки, статусы, отчёты, `top`, `undo`, `snapshot`, импорт CSV с битыми строками, экспорт JSON/CSV, `memory`/`memory profile`, `save`, `exit` | OK (`exit=0`) |

Итог `pytest -v`: **14 passed in 0.05s**.

---

## 11. Два найденных и исправленных дефекта

1. **Пропущенные скобки у `.strip` в `Student.__post_init__` (`models.py`):**
   - *Симптом:* проверка `if not isinstance(self.full_name, str) or not self.full_name.strip:` пропускала пустое имя `""` без исключения `ValidationError`.
   - *Причина:* обращение к методу `strip` без вызова `()` возвращает объект метода, который в булевом контексте всегда истинен (`not <method>` → `False`).
   - *Исправление:* заменено на `self.full_name.strip()` и `self.group.strip()` с понятными текстами ошибок.

2. **Засорение стека `undo` при неудачной изменяющей команде (`cli.py`):**
   - *Симптом:* вызов `course.push_undo_snapshot()` до выполнения команды клал снимок в `_undo_stack` даже тогда, когда команда завершалась ошибкой (например, `DuplicateError` при повторном добавлении `s001`).
   - *Последствие:* последующая команда `undo` «отменяла» пустую попытку вместо предыдущего реального изменения.
   - *Исправление:* введена вспомогательная функция `_run_mutation()`, которая делает снимок до транзакции `with course_transaction(course):`, а в `_undo_stack` добавляет его **только после успешного** завершения блока.

---

## 12. Итоговый вывод

В ходе создания **CourseTracker** все темы курса объединились в целостной архитектуре:
- **Типы данных и инварианты:** `@dataclass` и `__post_init__` гарантируют корректность `Student`, `Laboratory` и `Submission` на этапе создания.
- **Ссылочная модель и копирование:** `copy.deepcopy` обеспечил полную независимость снимков состояния и корректную работу `undo` и транзакций.
- **Коллекции и алгоритмы:** осознанный выбор `dict`, `list`, `set` и `tuple` дал `O(1)`-поиск по идентификаторам, отсутствие дубликатов тегов и аккуратные алгоритмы рейтинга и поиска долгов.
- **Итераторы и генераторы:** `SubmissionHistory` поддерживает повторный и независимый обход, а генератор `iter_student_reports()` в изолированном замере на 500 студентах сократил пиковую память почти в **195 раз**.
- **Надёжность и инженерия:** иерархия `CourseTrackerError`, атомарная запись JSON/CSV, `@contextmanager`-транзакция, устойчивый построчный импорт CSV, декоратор `@log_action` с файловым `logging`, модульные тесты на `pytest` и чистый CLI с `shlex.split()` и `match/case` делают приложение удобным, предсказуемым и расширяемым.
