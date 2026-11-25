def get_level(score, absences):
    if not 0 <= score <= 100:
        return "Ошибка: результат вне диапазона"
    if not 0 <= absences <= 5:
        return "Ошибка: количество пропущенных занятий вне диапазона"
    if score >= 90:
        lvl = "отличный"
    elif 75 <= score:
        lvl = "хороший"
    elif 60 <= score:
        lvl = "удовлетворительный"
    else:
        lvl = "недостаточный"
    if absences > 3:
        if lvl == "отличный":
            lvl = "хороший"
        elif lvl == "хороший":
            lvl = "удовлетворительный"
        elif lvl == "удовлетворительный":
            lvl = "недостаточный"
    return lvl

def classify_record(score, work_type, absences):
    lvl = get_level(score, absences)
    if lvl == "Ошибка: результат вне диапазона" or lvl == "Ошибка: количество пропущенных занятий вне диапазона":
        return lvl
    match work_type:
        case "exam":
            dsc = "экзаменационная работа: "
        case "project":
            dsc = "проектная работа: "
        case "practice":
            dsc = "практическая работа: "
        case _:
            dsc = "неизвестный тип работы: "
    res = f"{dsc}результат {score}, уровень {lvl}"
    return res

records = [
    (95, "exam", 0),
    (91, "project", 4),
    (88, "practice", 1),
    (75, "exam", 2),
    (79, "project", 5),
    (64, "practice", 0),
    (60, "exam", 3),
    (61, "practice", 4),
    (42, "project", 1),
    (100, "lab", 0),
    (20, "exam", 0),
]

for score, work_type, absences in records:
    print("Результаты:")
    print(classify_record(score, work_type, absences))

cnt = {}

#for score, work_type, absences in records:
#    get_level(score, absences)
#    cnt.get(lvl, 0) + 1

print("Сводка:")

score = int(input("результат студента: "))
work_type = input("тип работы: ")
absences = int(input("количество пропущенных занятий: "))

print(classify_record(score, work_type, absences))

assert get_level(80, 0) == "хороший"
assert get_level(95, 4) == "хороший"
assert get_level(10, 5) == "недостаточный"

# Границы уровней (без пропусков)
assert classify_record(0, "exam", 0) == "экзаменационная работа: результат 0, уровень недостаточный"
assert classify_record(59, "project", 0) == "проектная работа: результат 59, уровень недостаточный"
assert classify_record(60, "practice", 0) == "практическая работа: результат 60, уровень удовлетворительный"
assert classify_record(74, "exam", 0) == "экзаменационная работа: результат 74, уровень удовлетворительный"
assert classify_record(75, "project", 0) == "проектная работа: результат 75, уровень хороший"
assert classify_record(89, "practice", 0) == "практическая работа: результат 89, уровень хороший"
assert classify_record(90, "exam", 0) == "экзаменационная работа: результат 90, уровень отличный"
assert classify_record(100, "project", 0) == "проектная работа: результат 100, уровень отличный"

# Понижение уровня при пропусках
assert classify_record(90, "exam", 3) == "экзаменационная работа: результат 90, уровень отличный"
assert classify_record(90, "exam", 4) == "экзаменационная работа: результат 90, уровень хороший"
assert classify_record(75, "practice", 5) == "практическая работа: результат 75, уровень удовлетворительный"
assert classify_record(60, "project", 4) == "проектная работа: результат 60, уровень недостаточный"
assert classify_record(0, "exam", 5) == "экзаменационная работа: результат 0, уровень недостаточный"

# Неизвестный тип работы
assert classify_record(80, "lab", 0) == "неизвестный тип работы: результат 80, уровень хороший"

# Ошибки диапазона
assert classify_record(-1, "exam", 0) == "Ошибка: результат вне диапазона"
assert classify_record(101, "exam", 0) == "Ошибка: результат вне диапазона"
assert classify_record(50, "exam", -1) == "Ошибка: количество пропущенных занятий вне диапазона"
assert classify_record(50, "exam", 6) == "Ошибка: количество пропущенных занятий вне диапазона"

print("Все тесты пройдены")

