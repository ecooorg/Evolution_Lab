def unique_sorted(values: list[int]) -> list[int]:
    result: list[int] = list(set(values))
    result.sort()
    return result
