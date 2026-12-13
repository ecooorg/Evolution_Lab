def distinct_in_order(values: list[int]) -> list[int]:
    result: list[int] = []
    for v in values:
        if v not in result:
            result.append(v)
    return result
