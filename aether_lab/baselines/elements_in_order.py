def elements_in_order(values: list[int]) -> list[int]:
    """Return elements in order of first appearance using a slow membership test."""
    result: list[int] = []
    for value in values:
        if value not in result:
            result.append(value)
    return result
