"""Debt simplification: turn net balances into as few transfers as possible.

A set of n people with non-zero balances can always be settled in n - 1 transfers.
If they can be partitioned into k independent groups that each sum to zero, only
n - k transfers are needed. So the minimum number of transfers comes from the
partition with the most zero-sum groups. Finding it is NP-hard, so we solve it
exactly with a bitmask DP for up to EXACT_LIMIT people and fall back to the
greedy largest-debtor / largest-creditor matching (at most n - 1) beyond that.
"""

import heapq

EXACT_LIMIT = 16


def _greedy(balances):
    """Settle one zero-sum set of (member, cents) pairs."""
    creditors = [(-amount, member) for member, amount in balances if amount > 0]
    debtors = [(amount, member) for member, amount in balances if amount < 0]
    heapq.heapify(creditors)
    heapq.heapify(debtors)
    transfers = []
    while creditors and debtors:
        credit, creditor = heapq.heappop(creditors)
        debt, debtor = heapq.heappop(debtors)
        amount = min(-credit, -debt)
        transfers.append((debtor, creditor, amount))
        if -credit > amount:
            heapq.heappush(creditors, (credit + amount, creditor))
        if -debt > amount:
            heapq.heappush(debtors, (debt + amount, debtor))
    return transfers


def _zero_sum_groups(balances):
    """Partition into the maximum number of zero-sum groups."""
    n = len(balances)
    size = 1 << n
    totals = [0] * size
    best = [0] * size  # most zero-sum groups completed while building up `mask`
    previous = [0] * size
    for mask in range(1, size):
        low = mask & -mask
        totals[mask] = totals[mask ^ low] + balances[low.bit_length() - 1][1]
        score, parent, rest = -1, 0, mask
        while rest:
            bit = rest & -rest
            rest ^= bit
            if best[mask ^ bit] > score:
                score, parent = best[mask ^ bit], mask ^ bit
        best[mask] = score + (totals[mask] == 0)
        previous[mask] = parent

    # Walk back down the best chain; each zero-sum mask on it closes a group.
    groups = []
    mask = size - 1
    boundary = mask
    while mask:
        mask = previous[mask]
        if totals[mask] == 0:
            difference = boundary ^ mask
            groups.append([balances[i] for i in range(n) if difference >> i & 1])
            boundary = mask
    return groups


def simplify_debts(balances):
    """Given {member: net_cents} (positive = is owed), return [(from, to, cents)]."""
    if sum(balances.values()) != 0:
        raise ValueError("Balances must sum to zero.")
    active = sorted((m, a) for m, a in balances.items() if a != 0)
    if not active:
        return []
    groups = _zero_sum_groups(active) if len(active) <= EXACT_LIMIT else [active]
    transfers = [t for group in groups for t in _greedy(group)]
    return sorted(transfers, key=lambda t: (-t[2], t[0], t[1]))
