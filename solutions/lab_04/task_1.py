def consume(iterable) -> list:
    """Собирает элементы iterable, вручную используя iter() и next()."""
    it = iter(iterable)
    result = []
    while True:
        try:
            result.append(next(it))
        except StopIteration:
            break
    return result


def my_enumerate(iterable, start=0):
    """Упрощённый аналог enumerate(): выдаёт пары (индекс, элемент)."""
    it = iter(iterable)
    count = start
    while True:
        try:
            item = next(it)
        except StopIteration:
            break
        yield count, item
        count += 1


def my_zip(first, second):
    """Упрощённый аналог zip() для двух источников.

    Завершается, когда закончился самый короткий из них.
    """
    it1 = iter(first)
    it2 = iter(second)
    while True:
        try:
            a = next(it1)
            b = next(it2)
        except StopIteration:
            break
        yield a, b


if __name__ == "__main__":
    # ============================================================
    # 1. Исследование протокола итерации
    # ============================================================
    values = [10, 20, 30]
    iterator = iter(values)

    print(iterator is values)            # False — итератор это отдельный объект
    print(iter(iterator) is iterator)    # True  — итератор возвращает сам себя
    print(next(iterator))                # 10
    print(next(iterator))                # 20
    print(next(iterator))                # 30
    # print(next(iterator))              # StopIteration — элементы закончились

    # ============================================================
    # 2. Проверка consume() на разных источниках
    # ============================================================
    print("\n--- consume ---")

    assert consume([1, 2, 3]) == [1, 2, 3]
    assert consume((4, 5, 6)) == [4, 5, 6]
    assert consume("abc") == ["a", "b", "c"]
    assert consume(range(4)) == [0, 1, 2, 3]
    assert consume([]) == []                  # пустой источник

    # частично использованный итератор: первый элемент уже «съеден»
    partial = iter([10, 20, 30, 40])
    first = next(partial)
    assert first == 10
    assert consume(partial) == [20, 30, 40]   # продолжает с текущей позиции

    print("consume: все проверки пройдены")

    # ============================================================
    # 3. Повторный обход: iterable vs iterator
    # ============================================================
    print("\n--- повторный обход ---")

    data = [1, 2, 3]
    print("список,   1-й обход:", consume(data))
    print("список,   2-й обход:", consume(data))

    it = iter(data)
    print("итератор, 1-й обход:", consume(it))
    print("итератор, 2-й обход:", consume(it))

    assert consume(data) == consume(data)     # список можно обходить снова
    it = iter(data)
    consume(it)
    assert consume(it) == []                  # итератор уже исчерпан

    print("повторный обход: все проверки пройдены")

    # ============================================================
    # 4. Практическое расширение: my_enumerate
    # ============================================================
    print("\n--- my_enumerate ---")

    def gen():
        yield "x"
        yield "y"

    assert list(my_enumerate(["a", "b", "c"])) == [(0, "a"), (1, "b"), (2, "c")]
    assert list(my_enumerate("hi")) == [(0, "h"), (1, "i")]
    assert list(my_enumerate(gen())) == [(0, "x"), (1, "y")]
    assert list(my_enumerate(["a", "b"], start=1)) == [(1, "a"), (2, "b")]
    assert list(my_enumerate([])) == []
    # совпадение со встроенным enumerate
    assert list(my_enumerate("abc", 5)) == list(enumerate("abc", 5))

    print(list(my_enumerate("abc", start=1)))
    print("my_enumerate: все проверки пройдены")

    # ============================================================
    # 5. Практическое расширение: my_zip
    # ============================================================
    print("\n--- my_zip ---")

    assert list(my_zip([1, 2, 3], ["a", "b", "c"])) == [(1, "a"), (2, "b"), (3, "c")]
    assert list(my_zip("abc", [1, 2, 3])) == [("a", 1), ("b", 2), ("c", 3)]
    assert list(my_zip(gen(), "ab")) == [("x", "a"), ("y", "b")]
    assert list(my_zip([1, 2, 3], ["a"])) == [(1, "a")]      # первый длиннее
    assert list(my_zip([1], ["a", "b", "c"])) == [(1, "a")]  # второй длиннее
    assert list(my_zip([], [1, 2])) == []
    # «ложные» значения не ломают синхронизацию (баг с оператором and)
    assert list(my_zip([0, 1], ["", "x"])) == [(0, ""), (1, "x")]
    # совпадение со встроенным zip
    assert list(my_zip(range(5), "abc")) == list(zip(range(5), "abc"))

    # работа с итератором: у более длинного источника «съедается» лишний элемент
    long_it = iter([1, 2, 3, 4])
    assert list(my_zip("ab", long_it)) == [("a", 1), ("b", 2)]
    print("остаток длинного итератора:", consume(long_it))

    print(list(my_zip([1, 2, 3], "ab")))
    print("my_zip: все проверки пройдены")

    # ============================================================
    # 6. Проверка my_enumerate и my_zip на StepRange (из задания 2)
    # ============================================================
    print("\n--- работа со StepRange ---")
    from task_2 import StepRange

    sr = StepRange(2, 11, 3)
    assert list(my_enumerate(sr, start=1)) == [(1, 2), (2, 5), (3, 8)]
    assert list(my_zip(sr, "abcd")) == [(2, "a"), (5, "b"), (8, "c")]
    print("my_enumerate(StepRange(2, 11, 3), 1):", list(my_enumerate(sr, start=1)))
    print("my_zip(StepRange(2, 11, 3), 'abcd'):", list(my_zip(sr, "abcd")))
    print("StepRange в task_1: все проверки пройдены")