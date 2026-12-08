"""Divide an expense between members so the parts always add up to the total."""

from .money import format_cents, to_hundredths

SPLIT_TYPES = ("equal", "exact", "percentage", "shares")
MAX_SHARES = 10_000


def allocate(total, weights):
    """Largest-remainder allocation of `total` cents in proportion to integer weights.

    Leftover cents go to the largest remainders; ties go to the earlier entry.
    """
    weight_sum = sum(weights)
    if weight_sum <= 0:
        raise ValueError("At least one person must have a share above zero.")
    parts = [total * w // weight_sum for w in weights]
    remainders = [total * w % weight_sum for w in weights]
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in order[: total - sum(parts)]:
        parts[i] += 1
    return parts


def compute_shares(total, split_type, values):
    """Return the cents owed by each participant.

    `values` has one entry per participant; its meaning depends on `split_type`
    (ignored for equal, amount for exact, percent for percentage, count for shares).
    """
    if not values:
        raise ValueError("Pick at least one participant.")
    if split_type == "equal":
        return allocate(total, [1] * len(values))
    if split_type not in SPLIT_TYPES:
        raise ValueError(f"Unknown split type '{split_type}'.")
    if any(v is None or str(v).strip() == "" for v in values):
        raise ValueError("Every participant needs a value.")
    if split_type == "exact":
        parts = [to_hundredths(v) for v in values]
        if sum(parts) != total:
            raise ValueError(
                f"Exact amounts add up to {format_cents(sum(parts))}, not {format_cents(total)}."
            )
        return parts
    if split_type == "percentage":
        basis_points = [to_hundredths(v) for v in values]
        if sum(basis_points) != 100 * 100:
            raise ValueError(f"Percentages add up to {format_cents(sum(basis_points))}, not 100.")
        return allocate(total, basis_points)
    counts = []
    for v in values:
        text = str(v).strip()
        if not (text.isascii() and text.isdigit()) or int(text) > MAX_SHARES:
            raise ValueError(f"Shares must be whole numbers from 0 to {MAX_SHARES}.")
        counts.append(int(text))
    return allocate(total, counts)
