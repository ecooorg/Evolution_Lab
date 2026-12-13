def distinct_in_order(values: list[int]) -> list[int]:
    seen: set[int] = set()
    result: list[int] = []
    for v in values:
        if v not in seen:
            seen.add(v)
            result.append(v)
    return result
