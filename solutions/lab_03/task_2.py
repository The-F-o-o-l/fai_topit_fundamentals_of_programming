measurements = [12, 15, 11, 18, 18, 9, 21, 15, 7, 18]

total = 0
minimum = measurements[0]
maximum = measurements[0]
even_count = 0

for x in measurements:
    total += x
    if x < minimum:
        minimum = x
    if x > maximum:
        maximum = x
    if x % 2 == 0:
        even_count += 1

mean = total / len(measurements)

above_mean = 0
for x in measurements:
    if x > mean:
        above_mean += 1

print("Сумма:       ", total)
print("Минимум:     ", minimum)
print("Максимум:    ", maximum)
print("Чётных:      ", even_count)
print("Среднее:     ", mean)
print("Больше ср.:  ", above_mean)

target = int(input("Введите число для поиска: "))

index = -1
for i in range(len(measurements)):
    if measurements[i] == target:
        index = i
        break

print(index)


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    d = 2
    while d * d <= n:          # эквивалент d <= sqrt(n), но без плавающей точки
        if n % d == 0:
            return False
        d += 1
    return True


for value in [1, 2, 3, 4, 17, 18, 97, 100, 997]:
    print(value, is_prime(value))

import random

def selection_sort_count(arr):
    """Сортировка выбором. Возвращает (отсортированный список, число сравнений)."""
    a = arr.copy()
    n = len(a)
    comparisons = 0
    for i in range(n - 1):
        min_idx = i
        for j in range(i + 1, n):
            comparisons += 1
            if a[j] < a[min_idx]:
                min_idx = j
        a[i], a[min_idx] = a[min_idx], a[i]
    return a, comparisons

def linear_search_count(arr, target):
    """Линейный поиск. Возвращает (индекс или -1, число сравнений)."""
    for i, x in enumerate(arr):
        if x == target:
            return i, i + 1
    return -1, len(arr)

def binary_search_count(arr, target):
    """Бинарный поиск в отсортированном массиве. Возвращает (индекс или -1, число сравнений)."""
    lo, hi = 0, len(arr) - 1
    comparisons = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        comparisons += 1
        if arr[mid] == target:
            return mid, comparisons
        elif arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons

def run_experiment(n, seed=42):
    random.seed(seed + n)  # свой seed для каждого размера
    arr = random.sample(range(1, 10 * n), n)  # уникальные числа
    sorted_arr, sort_comps = selection_sort_count(arr)

    # Цели: все элементы (есть в массиве) + одно отсутствующее число
    absent = 10 * n + 1
    targets = sorted_arr + [absent]

    lin_comps = []
    bin_comps = []
    for t in targets:
        _, c_lin = linear_search_count(sorted_arr, t)
        _, c_bin = binary_search_count(sorted_arr, t)
        lin_comps.append(c_lin)
        bin_comps.append(c_bin)

    return {
        "n": n,
        "sort": sort_comps,
        "lin_avg": sum(lin_comps) / len(lin_comps),
        "lin_max": max(lin_comps),
        "bin_avg": sum(bin_comps) / len(bin_comps),
        "bin_max": max(bin_comps),
    }

# Запуск для 10, 100, 1000 элементов
sizes = [10, 100, 1000]
rows = [run_experiment(n) for n in sizes]

# Вывод таблицы
print(f"{'n':>5} | {'сорт. (сравн.)':>15} | {'лин. сред.':>11} | {'лин. макс.':>11} | {'бин. сред.':>11} | {'бин. макс.':>11}")
print("-" * 85)
for r in rows:
    print(f"{r['n']:>5} | {r['sort']:>15} | {r['lin_avg']:>11.1f} | {r['lin_max']:>11} | {r['bin_avg']:>11.1f} | {r['bin_max']:>11}")