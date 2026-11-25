def arithmetic_mean(values: list[float]) -> float:
    assert isinstance(values, list), "values должен быть list"
    assert all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values), \
        "все элементы должны быть числами (bool не считается числом)"

    if not values:
        return 0.0

    return sum(values) / len(values)

def normalize_name(name: str) -> str:
    assert isinstance(name, str), "name должен быть str"
    assert len(name) < 10_000, "name слишком длинный"

    if not name.strip():
        return ""

    result = " ".join(part.capitalize() for part in name.split())
    assert result == result.strip(), "в результате не должно быть крайних пробелов"
    assert "  " not in result, "в результате не должно быть двойных пробелов"
    return result

def build_report(
    student: str,
    results: list[int],
    *,
    precision: int = 2,
    prefix: str = "Результат",
) -> str:

    assert isinstance(student, str), "student должен быть str"
    assert isinstance(results, list), "results должен быть list"
    assert isinstance(precision, int) and not isinstance(precision, bool) and precision >= 0, \
        "precision должен быть целым >= 0"
    assert isinstance(prefix, str), "prefix должен быть str"

    if not student.strip():
        return f"{prefix}: имя студента не задано"

    if not results:
        return f"{prefix} для {student}: нет результатов"

    mean = sum(results) / len(results)
    return f"{prefix} {student}: {mean:.{precision}f}"

def collect_tags(*tags: str, lowercase: bool = True) -> tuple[str, ...]:
    assert all(isinstance(t, str) for t in tags), "все теги должны быть str"
    assert isinstance(lowercase, bool), "lowercase должен быть bool"
    assert all("\x00" not in t for t in tags), "теги не должны содержать NUL"

    seen = set()
    result = []
    for tag in tags:
        cleaned = tag.strip()
        if not cleaned:                  # ранний пропуск пустых
            continue
        if lowercase:
            cleaned = cleaned.lower()
        if cleaned in seen:
            continue
        seen.add(cleaned)
        result.append(cleaned)

    return tuple(result)

# --- позиционные аргументы ---
print(arithmetic_mean([1, 2, 3, 4]))
print(normalize_name("  ivan   petrov  "))
print(collect_tags(" python ", "backend", "python"))
print(build_report("anna", [5, 4, 3], precision=1, prefix="Оценка"))

# --- именованные аргументы ---
print(build_report("anna", [5, 4, 3], precision=1, prefix="Оценка"))
print(collect_tags("Python", "Backend", lowercase=False))

# --- смешанный вызов ---
print(build_report("anna", [5, 4, 3], prefix="Средний балл", precision=3))

# ============================================================
# Распаковка списка через * при вызове
# ============================================================
report_args = ["anna", [5, 4, 3]]
print(build_report(*report_args, precision=1))
# Результат anna: 4.0

tag_list = [" python ", "", "backend", " python "]
print(collect_tags(*tag_list))
# ('python', 'backend')  — пустой отброшен, дубликат убран

# ============================================================
# Распаковка словаря через ** при вызове
# ============================================================
report_opts = {"precision": 1, "prefix": "Оценка"}
print(build_report("anna", [5, 4, 3], **report_opts))
# Оценка anna: 4.0

# ============================================================
# Комбинация * и ** в одном вызове
# ============================================================
args = ["boris", [3, 5, 4]]
opts = {"precision": 2, "prefix": "Среднее"}
print(build_report(*args, **opts))
# Среднее boris: 4.00

def check(name, fn, *a, **kw):
    try:
        print(f"OK   {name}: {fn(*a, **kw)!r}")
    except AssertionError as e:
        print(f"FAIL {name}: assert — {e}")

check("mean list",        arithmetic_mean, [1, 2, 3])
check("mean tuple",       arithmetic_mean, (1, 2, 3))     # assert: не list
check("mean with str",    arithmetic_mean, [1, "x", 3])   # assert: не число
check("mean bool",        arithmetic_mean, [1, True])     # assert: bool

check("name ok",          normalize_name, "  ivan  petrov ")
check("name non-str",     normalize_name, 123)            # assert: не str
check("name NUL",         normalize_name, "a\x00b")       # assert: NUL

check("report positional kw", build_report, "anna", [5, 4], precision=-1)  # assert: precision < 0
check("report prefix",        build_report, "anna", [5, 4], prefix=123)    # assert: prefix не str

check("tags ok",          collect_tags, " python ", "python", " ")
check("tags non-str",     collect_tags, "ok", 42)         # assert: не str
check("tags lowercase",   collect_tags, "a", lowercase="yes")  # assert: не bool

# ============================================================
# Глобальное имя — не трогаем
# ============================================================
course = "Python для начинающих"


# ============================================================
# Внешняя функция: создаёт «группу» и умеет её переименовывать
# ============================================================
def make_group(default_name: str):
    group_name = default_name      # ← имя из объёмлющей области

    def rename(new_name: str) -> None:
        nonlocal group_name        # ← меняем ИМЕННО group_name из make_group
        group_name = new_name

    def show() -> str:
        return group_name          # ← читаем то же имя

    return rename, show


# ============================================================
# Демонстрация
# ============================================================
rename, show = make_group("Группа A")

print("до:      ", show())          # Группа A
rename("Группа B")
print("после:   ", show())          # Группа B

print("course:  ", course)          # Python для начинающих — не изменился
assert course == "Python для начинающих", "глобальное имя не должно меняться"


def add_result(value, results=None):
    if results is None:
        results = []          # новый список на каждый вызов
    results.append(value)
    return results



def apply_to_results(operation, values):
    """Возвращает список результатов operation(value) для каждого value из values."""
    return [operation(v) for v in values]


# --- именованная функция ---
def is_passed(score: int) -> bool:
    """Сдал ли студент: результат >= 60."""
    return score >= 60


# --- lambda (анонимная функция) ---
scale = lambda score: score / 10      # переводим 100-балльную в 10-балльную

def make_threshold_checker(threshold):
    """Возвращает функцию, которая проверяет, что результат >= threshold."""
    def check(score: int) -> bool:
        return score >= threshold
    return check


values = [42, 75, 58, 90, 60, 100]

# именованная функция
print("Сдал (>=60):       ", apply_to_results(is_passed, values))
# [False, True, False, True, True, True]

# lambda
print("В 10-балльной:     ", apply_to_results(scale, values))
# [4.2, 7.5, 5.8, 9.0, 6.0, 10.0]

# --- две независимые проверки с разными порогами ---
check_60 = make_threshold_checker(60)
check_85 = make_threshold_checker(85)

print("Порог 60:          ", apply_to_results(check_60, values))
# [False, True, False, True, True, True]

print("Порог 85:          ", apply_to_results(check_85, values))
# [False, False, False, True, False, True]

# это РАЗНЫЕ функции, у каждой свой порог
print("одна и та же?      ", check_60 is check_85)   # False