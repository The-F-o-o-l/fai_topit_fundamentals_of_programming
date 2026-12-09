class StepRangeIterator:
    """Итератор, хранящий текущую позицию обхода StepRange."""

    def __init__(self, start: int, stop: int, step: int) -> None:
        self.current = start
        self.stop = stop
        self.step = step

    def __iter__(self) -> "StepRangeIterator":
        """Возвращает сам итератор."""
        return self

    def __next__(self) -> int:
        """Возвращает следующее значение диапазона или возбуждает StopIteration."""
        if self.step > 0 and self.current >= self.stop:
            raise StopIteration
        if self.step < 0 and self.current <= self.stop:
            raise StopIteration
        value = self.current
        self.current += self.step
        return value


class StepRange:
    """Итерируемый диапазон целых чисел с произвольным ненулевым шагом."""

    def __init__(self, start: int, stop: int, step: int) -> None:
        if step == 0:
            raise ValueError("step cannot be zero")
        self.start = start
        self.stop = stop
        self.step = step

    def __iter__(self) -> StepRangeIterator:
        """Создаёт новый независимый итератор для обхода диапазона."""
        return StepRangeIterator(self.start, self.stop, self.step)

    def __repr__(self) -> str:
        """Возвращает однозначное строковое представление диапазона."""
        return f"StepRange({self.start}, {self.stop}, {self.step})"

    def __len__(self) -> int:
        """Вычисляет количество элементов диапазона за O(1) без перебора."""
        if self.step > 0 and self.start >= self.stop:
            return 0
        if self.step < 0 and self.start <= self.stop:
            return 0
        return (abs(self.stop - self.start) - 1) // abs(self.step) + 1

    def __contains__(self, item: object) -> bool:
        """Проверяет принадлежность числа диапазону за O(1) без перебора."""
        # 1. Только целые числа (bool в Python — подкласс int, его исключаем)
        if not isinstance(item, int) or isinstance(item, bool):
            return False
        # 2. Проверка попадания в границы с учётом знака шага
        if self.step > 0:
            if not (self.start <= item < self.stop):
                return False
        else:
            if not (self.stop < item <= self.start):
                return False
        # 3. Проверка попадания в сетку шага
        return (item - self.start) % self.step == 0


if __name__ == "__main__":
    # ============================================================
    # 1. Случаи из задания
    # ============================================================
    print("--- случаи из задания ---")
    cases = [
        ((2, 11, 3), [2, 5, 8]),
        ((0, 5, 1), [0, 1, 2, 3, 4]),
        ((5, 0, -1), [5, 4, 3, 2, 1]),
        ((0, 0, 1), []),
        ((0, 5, -1), []),
        ((10, 5, -1), [10, 9, 8, 7, 6]),
        ((0, 5, 3), [0, 3]),
        ((10, 0, -4), [10, 6, 2]),
    ]
    for args, expected in cases:
        actual = list(StepRange(*args))
        print(f"StepRange{args} -> {actual}")
        assert actual == expected
        assert actual == list(range(*args))     # сверка со встроенным range

    # ============================================================
    # 2. Нулевой шаг отклоняется
    # ============================================================
    try:
        StepRange(0, 5, 0)
        assert False, "ValueError не возник"
    except ValueError as e:
        print("step=0 ->", e)

    # ============================================================
    # 3. Многократный обход одного объекта
    # ============================================================
    numbers = StepRange(2, 11, 3)
    assert list(numbers) == [2, 5, 8]
    assert list(numbers) == [2, 5, 8]           # второй обход не пустой

    # ============================================================
    # 4. Два независимых итератора одного диапазона
    # ============================================================
    print("\n--- два итератора ---")
    r = StepRange(0, 10, 2)
    it_a = iter(r)
    it_b = iter(r)
    assert it_a is not it_b
    print("a:", next(it_a))     # 0
    print("a:", next(it_a))     # 2
    print("b:", next(it_b))     # 0  (b не зависит от a)
    print("a:", next(it_a))     # 4
    print("b:", next(it_b))     # 2
    assert next(it_a) == 6
    assert next(it_b) == 4

    # итератор возвращает сам себя, исчерпанный итератор остаётся пустым
    it = iter(StepRange(0, 2, 1))
    assert iter(it) is it
    assert list(it) == [0, 1]
    assert list(it) == []

    # ============================================================
    # 5. Совместимость с my_enumerate и my_zip из задания 1
    # ============================================================
    from task_1 import my_enumerate, my_zip

    assert list(my_enumerate(StepRange(10, 0, -5))) == [(0, 10), (1, 5)]
    assert list(my_zip(StepRange(0, 10, 3), "abcdef")) == [
        (0, "a"), (3, "b"), (6, "c"), (9, "d")
    ]
    assert list(my_zip(StepRange(0, 3, 1), StepRange(10, 0, -5))) == [(0, 10), (1, 5)]

    # ============================================================
    # 6. Практическое расширение: __repr__, __len__, __contains__
    # ============================================================
    print("\n--- __repr__, __len__, __contains__ ---")

    assert repr(StepRange(2, 11, 3)) == "StepRange(2, 11, 3)"
    print("repr:", repr(StepRange(2, 11, 3)))

    # __len__ сверяем со встроенным range на всех случаях
    for args, _ in cases:
        assert len(StepRange(*args)) == len(range(*args)), f"len mismatch for {args}"

    # __contains__ для положительного шага: StepRange(2, 11, 3) -> [2, 5, 8]
    pos = StepRange(2, 11, 3)
    assert 2 in pos
    assert 5 in pos
    assert 8 in pos
    assert 11 not in pos          # stop не включается
    assert 6 not in pos           # не попадает в шаг
    assert -1 not in pos          # меньше start
    assert "5" not in pos         # не int
    assert 5.0 not in pos         # float не int
    assert True not in StepRange(0, 5, 1)  # bool не считаем целым

    # __contains__ для отрицательного шага: StepRange(10, 0, -4) -> [10, 6, 2]
    neg = StepRange(10, 0, -4)
    assert 10 in neg
    assert 6 in neg
    assert 2 in neg
    assert 0 not in neg
    assert 8 not in neg
    assert 14 not in neg

    # пустой диапазон
    assert 0 not in StepRange(0, 0, 1)
    assert 0 not in StepRange(0, 5, -1)

    # сравнение числа операций на большом диапазоне
    big = StepRange(0, 1_000_000, 3)
    target = 999_999              # последний элемент диапазона

    # через __contains__ (O(1) — фиксированное число проверок)
    found_fast = target in big
    fast_ops = 1                  # один вызов формулы (3 элементарные проверки)

    # через явный последовательный обход (O(n))
    linear_ops = 0
    found_linear = False
    for value in big:
        linear_ops += 1
        if value == target:
            found_linear = True
            break

    assert found_fast is True and found_linear is True
    print(f"Поиск {target} в {big!r} (всего элементов: {len(big)}):")
    print(f"  через __contains__:  найдено={found_fast}, шагов проверки={fast_ops}")
    print(f"  последовательный:    найдено={found_linear}, итераций цикла={linear_ops}")

    print("\nStepRange: все проверки пройдены")

