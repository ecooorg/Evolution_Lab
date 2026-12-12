def count_distinct(values: list[int]) -> int:
    result: list[int] = list(set(values))
    return len(result)
