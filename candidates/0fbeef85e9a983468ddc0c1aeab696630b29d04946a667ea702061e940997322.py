def elements_in_order(values: list[int]) -> list[int]:
    result: list[int] = []
    for value in values:
        if value not in result:
            result.append(value)
        else:
            result = result
    return result
