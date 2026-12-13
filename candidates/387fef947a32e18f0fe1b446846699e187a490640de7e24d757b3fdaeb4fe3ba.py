"""The deliberately simple, measurable object that the lab agent may improve."""


def unique_sorted(values: list[int]) -> list[int]:
    """Return sorted unique integers. This baseline intentionally uses a slow algorithm."""
    result: list[int] = list(set(values))
    result.sort()
    return result
