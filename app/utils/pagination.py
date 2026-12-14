"""Small reusable pagination helpers."""

DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100


def resolve_pagination(page: int, size: int) -> tuple[int, int]:
    """Clamp user-supplied paging values and return ``(offset, limit)``.

    Guards against negative pages / oversized pages coming from the query
    string so repositories always receive sane values.
    """
    page = max(page, 1)
    size = min(max(size, 1), MAX_PAGE_SIZE)
    offset = (page - 1) * size
    return offset, size


def total_pages(total: int, size: int) -> int:
    """Number of pages for ``total`` records of ``size`` items each."""
    if size <= 0:
        return 0
    return (total + size - 1) // size
