submissions = [
    ("anna", "lab_01", 5),
    ("boris", "lab_01", 4),
    ("anna", "lab_02", 5),
    ("daria", "lab_01", 3),
    ("boris", "lab_02", 5),
    ("anna", "lab_01", 4),
]

# ---------- 1. Множество всех студентов ----------
students = {s for s, lab, res in submissions}
print("1. Студенты:", students)

# ---------- 2. Множество всех сданных работ ----------
labs = {lab for s, lab, res in submissions}
print("2. Работы:", labs)

# ---------- 3. Словарь: студент -> список попыток ----------
attempts = {}
for s, lab, res in submissions:
    attempts.setdefault(s, []).append((lab, res))
print("3. Попытки:", attempts)

# ---------- 4. Словарь: (student, lab) -> лучший результат ----------
best = {}
for s, lab, res in submissions:
    key = (s, lab)
    if key not in best or res > best[key]:
        best[key] = res
print("4. Лучшие результаты:", best)

# ---------- 5. Словарь: (student, lab) -> число попыток ----------
counts = {}
for s, lab, res in submissions:
    key = (s, lab)
    counts[key] = counts.get(key, 0) + 1
print("5. Число попыток:", counts)

# ---------- Студенты, сдавшие обе работы (через множества) ----------
students_per_lab = {}
for s, lab, res in submissions:
    students_per_lab.setdefault(lab, set()).add(s)

print("Сдавшие по работам:", students_per_lab)

both_labs = students_per_lab["lab_01"] & students_per_lab["lab_02"]
print("Сдали обе работы:", both_labs)



new_record = ("daria", "lab_02", 5)
submissions.append(new_record)

s, lab, res = new_record
key = (s, lab)

# 1. множество студентов
students.add(s)

# 2. множество работ
labs.add(lab)

# 3. попытки студента
attempts.setdefault(s, []).append((lab, res))

# 4. лучший результат
if key not in best or res > best[key]:
    best[key] = res

# 5. счётчик попыток
counts[key] = counts.get(key, 0) + 1

# студенты по работам
students_per_lab.setdefault(lab, set()).add(s)

# Пересчёт «сдали обе» — только пересечение, без обхода всех записей
both_labs = set.intersection(*students_per_lab.values())
print("После добавления сдали обе:", both_labs)
# {'anna', 'boris', 'daria'}


def handle(query):
    parts = query.strip().split()
    if not parts:
        return "пустой запрос"

    cmd, *args = parts
    cmd = cmd.lower()

    if cmd == "student":
        if len(args) != 1:
            return "использование: student <имя>"
        name = args[0]
        if name not in attempts:
            return f"студент '{name}' не найден"
        return attempts[name]

    elif cmd == "best":
        if len(args) != 2:
            return "использование: best <имя> <lab>"
        s, lab = args
        key = (s, lab)
        if key not in best:
            return f"нет результата для пары {key}"
        return best[key]

    elif cmd == "attempts":
        if len(args) != 2:
            return "использование: attempts <имя> <lab>"
        s, lab = args
        key = (s, lab)
        if key not in counts:
            return f"нет попыток для пары {key}"
        return counts[key]

    elif cmd == "completed":
        if len(args) != 1:
            return "использование: completed <lab>"
        lab = args[0]
        if lab not in students_per_lab:
            return f"работа '{lab}' не найдена"
        return sorted(students_per_lab[lab])

    elif cmd in ("exit", "quit"):
        return "выход"

    else:
        return (f"неизвестная команда: '{cmd}'. "
                "Доступно: student, best, attempts, completed, exit")


# Демонстрация работы команд
demo_queries = [
    "student anna",
    "best anna lab_01",
    "attempts boris lab_02",
    "completed lab_01",
    "student petya",
    "best anna lab_99",
    "completed lab_99",
    "student anna extra",
    "unknowncmd foo",
    "",
]

for q in demo_queries:
    print(f">>> {q!r}")
    print("   ", handle(q))
print()
