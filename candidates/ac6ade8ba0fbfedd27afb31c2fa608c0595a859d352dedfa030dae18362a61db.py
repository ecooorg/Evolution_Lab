def singles_sorted(values: list[int]) -> list[int]:
    seen: set = set()
    repeated: set = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in repeated:
                repeated.add(value)
    result: list[int] = []
    for value in seen:
        if value not in repeated:
            result.append(value)
    result.sort()
    return result
