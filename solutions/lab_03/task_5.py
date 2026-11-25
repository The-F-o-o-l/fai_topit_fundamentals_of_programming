students = {
    "Анна":  [78, 91, 84, 88],
    "Борис": [60, 72, 68],
    "Дарья": [95, 93, 97, 90],
    "Илья":  [55, 61],
}

# Пороги категорий (используются в classify и в тестах)
CATEGORIES = (
    ("отлично",              90),
    ("хорошо",               75),
    ("удовлетворительно",    60),
    ("неудовлетворительно",   0),
)


# ============================================================
# 1. Примитивы
# ============================================================
def mean(values):
    if not values:
        return None
    return sum(values) / len(values)


def minimum(values):
    if not values:
        return None
    result = values[0]
    for v in values[1:]:
        if v < result:
            result = v
    return result


def maximum(values):
    if not values:
        return None
    result = values[0]
    for v in values[1:]:
        if v > result:
            result = v
    return result


# ============================================================
# 2. Категория по среднему
# ============================================================
def classify(score):
    if score is None:
        return "нет данных"
    for name, threshold in CATEGORIES:
        if score >= threshold:
            return name
    return "неудовлетворительно"


# ============================================================
# 3. Сводка одного студента
# ============================================================
def student_summary(name, results):
    avg = mean(results)
    return {
        "name":     name,
        "avg":      avg,
        "min":      minimum(results),
        "max":      maximum(results),
        "count":    len(results),
        "category": classify(avg),
    }


# ============================================================
# 4. Общая статистика группы
# ============================================================
def group_summary(students):
    per_student = {}
    category_counts = {}
    all_values = []

    for name, results in students.items():
        s = student_summary(name, results)
        per_student[name] = s
        category_counts[s["category"]] = category_counts.get(s["category"], 0) + 1
        all_values.extend(results)

    group = {
        "avg":            mean(all_values),
        "min":            minimum(all_values),
        "max":            maximum(all_values),
        "total":          len(all_values),
        "count_students": len(students),
        "category_counts": category_counts,
    }
    return {"students": per_student, "group": group}


# ============================================================
# 5. Лидеры (может быть несколько с одинаковым средним)
# ============================================================
def find_top_students(students):
    averages = {name: mean(r) for name, r in students.items()}
    valid = {name: a for name, a in averages.items() if a is not None}
    if not valid:
        return []
    best = maximum(list(valid.values()))
    eps = 1e-9
    return [name for name, a in valid.items() if abs(a - best) < eps]


# ============================================================
# 6. Итоговый текстовый отчёт
# ============================================================
def format_report(student_data, group_data, *, precision=2):
    assert isinstance(student_data, dict)
    assert isinstance(group_data, dict)
    assert isinstance(precision, int) and precision >= 0

    def fmt(v):
        return "—" if v is None else f"{v:.{precision}f}"

    lines = ["=" * 54, "ОТЧЁТ ПО ГРУППЕ", "=" * 54]

    # по студентам
    for name, s in student_data.items():
        lines.append(
            f"{name:<10} ср={fmt(s['avg']):<7} "
            f"min={str(s['min']):<4} max={str(s['max']):<4} "
            f"n={s['count']:<3} {s['category']}"
        )

    # группа
    lines.append("-" * 54)
    lines.append(f"Средний балл группы: {fmt(group_data['avg'])}")
    lines.append(
        f"min={group_data['min']} max={group_data['max']} "
        f"всего={group_data['total']} студентов={group_data['count_students']}"
    )

    # категории
    lines.append("-" * 54)
    lines.append("Категории:")
    for cat, n in group_data["category_counts"].items():
        lines.append(f"  {cat:<22} {n}")

    # рейтинг (копия, исходный словарь не трогаем)
    lines.append("-" * 54)
    lines.append("Рейтинг:")
    ranked = sorted(
        student_data.items(),
        key=lambda item: (item[1]["avg"] is None, -(item[1]["avg"] or 0)),
    )
    for place, (name, s) in enumerate(ranked, 1):
        lines.append(f"  {place}. {name:<10} {fmt(s['avg'])}")

    return "\n".join(lines)


# ============================================================
# Драйвер
# ============================================================
def main(students):
    summary = group_summary(students)
    print(format_report(summary["students"], summary["group"]))
    print("\nЛидер(ы):", find_top_students(students) or "—")


if __name__ == "__main__":
    main(students)

def run_tests():
    # 1. Обычный набор
    s = {"Анна": [78, 91, 84, 88], "Борис": [60, 72, 68],
         "Дарья": [95, 93, 97, 90], "Илья": [55, 61]}
    r = group_summary(s)
    assert find_top_students(s) == ["Дарья"]
    assert r["group"]["avg"] == (78+91+84+88+60+72+68+95+93+97+90+55+61) / 13
    assert r["group"]["min"] == 55 and r["group"]["max"] == 97

    # 2. Один студент
    s = {"Один": [80, 90]}
    assert find_top_students(s) == ["Один"]
    r = group_summary(s)
    assert r["group"]["count_students"] == 1
    assert r["students"]["Один"]["avg"] == 85.0

    # 3. Несколько лидеров с одинаковым средним
    s = {"A": [80, 90], "B": [85, 85], "C": [70, 70]}
    tops = find_top_students(s)
    assert set(tops) == {"A", "B"}, tops
    assert "C" not in tops

    # 4. Пустая группа
    r = group_summary({})
    assert r["group"]["avg"] is None
    assert r["group"]["total"] == 0
    assert find_top_students({}) == []

    # 5. Студент без результатов
    s = {"Анна": [90], "Пустой": []}
    r = group_summary(s)
    assert r["students"]["Пустой"]["avg"] is None
    assert r["students"]["Пустой"]["category"] == "нет данных"
    assert find_top_students(s) == ["Анна"]   # пустой не лидер
    assert r["group"]["count_students"] == 2  # но в группе учтён
    assert r["group"]["total"] == 1           # в среднее не попал

    # 6. Граничные значения категорий
    assert classify(90)    == "отлично"
    assert classify(89.99) == "хорошо"
    assert classify(75)    == "хорошо"
    assert classify(74.99) == "удовлетворительно"
    assert classify(60)    == "удовлетворительно"
    assert classify(59.99) == "неудовлетворительно"
    assert classify(None)  == "нет данных"

    print("Все 6 сценариев прошли")

run_tests()