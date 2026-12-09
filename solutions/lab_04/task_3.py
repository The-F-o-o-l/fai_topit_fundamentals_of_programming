from collections import deque
from collections.abc import Iterable, Iterator
import tracemalloc
from typing import TypeVar

T = TypeVar("T")


# ============================================================
# 1. Генераторы ленивого конвейера
# ============================================================
def read_measurements(lines: Iterable[str]) -> Iterator[float]:
    """Преобразует непустые строки в вещественные числа."""
    for line in lines:
        text = line.strip()
        if text:
            yield float(text)


def filter_range(
    values: Iterable[float], minimum: float, maximum: float
) -> Iterator[float]:
    """Пропускает только значения из закрытого диапазона [minimum, maximum]."""
    for value in values:
        if minimum <= value <= maximum:
            yield value


def moving_average(values: Iterable[float], window_size: int) -> Iterator[float]:
    """Выдает скользящее среднее для заданного размера окна."""
    if window_size <= 0:
        raise ValueError("window_size must be positive")
    window: deque[float] = deque(maxlen=window_size)
    for value in values:
        window.append(value)
        if len(window) == window_size:
            yield sum(window) / len(window)


# ============================================================
# 2. Универсальные генераторы (практическое расширение)
# ============================================================
def take(n: int, iterable: Iterable[T]) -> Iterator[T]:
    """Лениво возвращает не более первых n элементов из iterable."""
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0:
        return
    count = 0
    for item in iterable:
        yield item
        count += 1
        if count >= n:
            break


def drop(n: int, iterable: Iterable[T]) -> Iterator[T]:
    """Лениво пропускает первые n элементов из iterable и выдает остальные."""
    if n < 0:
        raise ValueError("n must be non-negative")
    skipped = 0
    for item in iterable:
        if skipped < n:
            skipped += 1
            continue
        yield item


def batch(iterable: Iterable[T], size: int) -> Iterator[list[T]]:
    """Лениво разбивает iterable на пакеты (списки) длиной не более size."""
    if size <= 0:
        raise ValueError("size must be positive")
    chunk: list[T] = []
    for item in iterable:
        chunk.append(item)
        if len(chunk) == size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


# ============================================================
# 3. Сравнение памяти: ленивый конвейер vs списки (tracemalloc)
# ============================================================
def run_lazy_pipeline(count: int) -> float:
    """Обрабатывает count строк ленивым конвейером без промежуточных списков."""
    lines = (f"{10.0 + (i % 50) * 0.5}" if i % 7 != 0 else "" for i in range(count))
    numbers = read_measurements(lines)
    filtered = filter_range(numbers, 10.0, 30.0)
    averages = moving_average(filtered, window_size=5)
    total = 0.0
    for avg in averages:
        total += avg
    return total


def run_eager_pipeline(count: int) -> float:
    """Обрабатывает count строк, создавая новый список на каждом этапе."""
    lines = [f"{10.0 + (i % 50) * 0.5}" if i % 7 != 0 else "" for i in range(count)]
    numbers = [float(line.strip()) for line in lines if line.strip()]
    filtered = [x for x in numbers if 10.0 <= x <= 30.0]
    averages = [
        sum(filtered[i : i + 5]) / 5 for i in range(len(filtered) - 4)
    ]
    return sum(averages)


def measure_peak_memory(fn, *args) -> tuple[float, int]:
    """Запускает fn(*args) под tracemalloc и возвращает (результат, пик в байтах)."""
    tracemalloc.start()
    try:
        result = fn(*args)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, peak


if __name__ == "__main__":
    # ============================================================
    # 1. Ленивый конвейер: строки -> числа -> фильтр -> скользящее среднее
    # ============================================================
    raw_lines = ["10.0", "", "12.5", "100.0", "11.5", "13.0", "9.5"]
    original_copy = list(raw_lines)

    def build_pipeline(lines: Iterable[str]) -> Iterator[float]:
        numbers = read_measurements(lines)
        filtered = filter_range(numbers, 0.0, 50.0)
        return moving_average(filtered, window_size=3)

    pipeline = build_pipeline(raw_lines)

    first = next(pipeline)
    second = next(pipeline)
    rest = list(pipeline)
    after_exhausted = list(pipeline)

    print("--- ленивый конвейер ---")
    print(f"1-е значение (next): {first:.4f}")
    print(f"2-е значение (next): {second:.4f}")
    print("остаток (list):     ", [round(x, 4) for x in rest])
    print("повторный обход:    ", after_exhausted)

    fresh = list(build_pipeline(raw_lines))
    print("новый конвейер:     ", [round(x, 4) for x in fresh])

    assert abs(first - (10.0 + 12.5 + 11.5) / 3) < 1e-9
    assert abs(second - (12.5 + 11.5 + 13.0) / 3) < 1e-9
    assert len(rest) == 1 and abs(rest[0] - (11.5 + 13.0 + 9.5) / 3) < 1e-9
    assert after_exhausted == []
    assert fresh == [first, second, *rest]
    assert raw_lines == original_copy

    try:
        next(moving_average([1.0, 2.0], 0))
        assert False, "ValueError не возник"
    except ValueError as e:
        print("window_size=0 ->", e)

    # ============================================================
    # 2. Включения (comprehensions) и генераторное выражение
    # ============================================================
    print("\n--- включения и генераторное выражение ---")

    even_squares = [x**2 for x in range(1, 21) if x % 2 == 0]
    non_empty_lengths = {len(s) for s in raw_lines if s}
    squares_dict = {x: x**2 for x in range(1, 11)}
    big_sum_squares = sum(x**2 for x in range(1, 100_001))

    print("квадраты чётных (1..20):    ", even_squares)
    print("длины непустых строк (set): ", non_empty_lengths)
    print("словарь x: x**2 (1..10):    ", squares_dict)
    print("сумма квадратов 1..100_000: ", big_sum_squares)

    assert even_squares == [4, 16, 36, 64, 100, 144, 196, 256, 324, 400]
    assert non_empty_lengths == {3, 4, 5}
    assert squares_dict[7] == 49 and len(squares_dict) == 10
    assert big_sum_squares == 100_000 * 100_001 * 200_001 // 6

    # ============================================================
    # 3. Практическое расширение: take, drop, batch + конвейер
    # ============================================================
    print("\n--- take, drop, batch ---")

    assert list(take(3, range(100))) == [0, 1, 2]
    assert list(take(0, range(10))) == []
    assert list(drop(3, range(6))) == [3, 4, 5]
    assert list(drop(0, [1, 2])) == [1, 2]
    assert list(batch(range(7), 3)) == [[0, 1, 2], [3, 4, 5], [6]]
    assert list(batch([], 3)) == []

    # объединение с конвейером измерений: пропускаем 1, берём 5, режем на пакеты по 2
    extended_lines = [
        "10.0", "", "12.0", "14.0", "999.0", "16.0", "18.0", "20.0", "22.0", "24.0"
    ]
    stream = moving_average(
        filter_range(read_measurements(extended_lines), 0.0, 50.0),
        window_size=2,
    )
    packages = list(batch(take(5, drop(1, stream)), size=2))
    print("пакеты обработанных значений:", packages)
    assert packages == [[13.0, 15.0], [17.0, 19.0], [21.0]]

    # ============================================================
    # 4. Сравнение пиковой памяти (tracemalloc, 100 000 чисел)
    # ============================================================
    print("\n--- tracemalloc (100 000 элементов) ---")

    n_items = 100_000
    lazy_res, lazy_peak = measure_peak_memory(run_lazy_pipeline, n_items)
    eager_res, eager_peak = measure_peak_memory(run_eager_pipeline, n_items)

    assert abs(lazy_res - eager_res) < 1e-6
    print(f"Ленивый конвейер:   пик = {lazy_peak:>10,} байт ({lazy_peak / 1024:.1f} КБ)")
    print(f"Списочный вариант:  пик = {eager_peak:>10,} байт ({eager_peak / 1024:.1f} КБ)")
    print(f"Экономия памяти:    в {eager_peak / lazy_peak:.1f} раз(а)")

    print("\ntask_3: все проверки пройдены")
