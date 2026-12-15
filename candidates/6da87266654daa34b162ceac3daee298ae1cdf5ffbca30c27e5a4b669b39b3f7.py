def count_repeated(values: list[int]) -> int:
    seen: list[int] = []
    result: list[int] = []
    for value in values:
        if value not in seen:
            seen.append(value)
        else:
            if value not in result:
                result.append(value)
    return len(result)
