def repeated_in_order(values: list[int]) -> list[int]:
    seen: set[int] = set()
    done: set[int] = set()
    result: list[int] = []
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in done:
                done.add(value)
                result.append(value)
    return result
