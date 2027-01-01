def can_add_item(current_count: int, capacity: int) -> bool:
    """Return True only if adding one item will not exceed capacity."""
    return current_count <= capacity
