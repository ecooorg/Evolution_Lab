def count_repeated(values: list[int]) -> int:
    seen: set[int] = set()
    result: set[int] = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            result.add(value)
    return len(result)
