def duplicates_sorted(values: list[int]) -> list[int]:
    seen: set[int] = set()
    result: set[int] = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            result.add(value)
    result = sorted(result)
    return result
