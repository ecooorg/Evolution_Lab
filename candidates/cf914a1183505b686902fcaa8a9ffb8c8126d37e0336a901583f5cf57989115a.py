def count_repeated(values: list[int]) -> int:
    """How many distinct values occur more than once. Baseline uses slow list membership tests."""
    seen: set = set()
    result: set = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in result:
                result.add(value)
    return len(result)
