def distinct_in_order(values: list[int]) -> list[int]:
    result: list[int] = []
    seen: set[int] = set()
    for v in values:
        if v not in seen:
            seen.add(v)
            result.append(v)
        else:
            result = result
    return result
