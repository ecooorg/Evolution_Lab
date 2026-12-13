def count_distinct(values: list[int]) -> int:
    result: list[int] = []
    for value in values:
        if value not in result:
            result.append(value)
        else:
            result = result
    return len(list(set(result)))
