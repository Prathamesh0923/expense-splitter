import random
from itertools import combinations

from django.test import SimpleTestCase

from splitter.money import to_hundredths
from splitter.settlement import EXACT_LIMIT, simplify_debts
from splitter.splits import allocate, compute_shares


def apply(balances, transfers):
    result = dict(balances)
    for debtor, creditor, amount in transfers:
        assert amount > 0 and debtor != creditor
        result[debtor] += amount
        result[creditor] -= amount
    return result


def max_zero_groups(values):
    """Brute force reference: most zero-sum parts the values can be split into."""
    if not values:
        return 0
    first, rest = values[0], values[1:]
    best = float("-inf")
    for size in range(len(rest) + 1):
        for chosen in combinations(range(len(rest)), size):
            if first + sum(rest[i] for i in chosen) == 0:
                left = [v for i, v in enumerate(rest) if i not in chosen]
                best = max(best, 1 + max_zero_groups(left))
    return best


class SettlementTests(SimpleTestCase):
    def test_chain_collapses_to_one_transfer(self):
        # A owes B 10 and B owes C 10, so A pays C directly.
        self.assertEqual(simplify_debts({1: -1000, 2: 0, 3: 1000}), [(1, 3, 1000)])

    def test_beats_greedy(self):
        # Pure greedy needs 4 transfers; the {6,-3,-3} + {4,-4} split needs 3.
        balances = {1: 600, 2: 400, 3: -300, 4: -300, 5: -400}
        transfers = simplify_debts(balances)
        self.assertEqual(len(transfers), 3)
        self.assertTrue(all(v == 0 for v in apply(balances, transfers).values()))

    def test_matches_brute_force_minimum(self):
        rng = random.Random(7)
        for _ in range(300):
            values = [rng.randint(-6, 6) for _ in range(rng.randint(1, 6))]
            values.append(-sum(values))
            balances = dict(enumerate(values))
            transfers = simplify_debts(balances)
            nonzero = [v for v in values if v]
            self.assertEqual(len(transfers), len(nonzero) - max_zero_groups(nonzero), values)
            self.assertTrue(all(v == 0 for v in apply(balances, transfers).values()))

    def test_large_group_uses_greedy_fallback(self):
        balances = {i: 100 + i for i in range(EXACT_LIMIT + 5)}
        balances[999] = -sum(balances.values())
        transfers = simplify_debts(balances)
        self.assertLessEqual(len(transfers), len(balances) - 1)
        self.assertTrue(all(v == 0 for v in apply(balances, transfers).values()))

    def test_unbalanced_input_rejected(self):
        with self.assertRaises(ValueError):
            simplify_debts({1: 5})


class SplitTests(SimpleTestCase):
    def test_equal_split_keeps_every_cent(self):
        self.assertEqual(compute_shares(1000, "equal", ["", "", ""]), [334, 333, 333])

    def test_percentage_and_shares(self):
        self.assertEqual(compute_shares(999, "percentage", ["50", "25", "25"]), [499, 250, 250])
        self.assertEqual(compute_shares(900, "shares", ["2", "1", "0"]), [600, 300, 0])

    def test_invalid_splits(self):
        for split_type, values in [
            ("exact", ["1.00", "1.00"]),
            ("percentage", ["50", "40"]),
            ("shares", ["0", "0"]),
            ("shares", ["1.5", "1"]),
            ("shares", ["²", "1"]),
        ]:
            with self.subTest(split_type=split_type, values=values), self.assertRaises(ValueError):
                compute_shares(1000, split_type, values)

    def test_allocation_always_sums_to_total(self):
        rng = random.Random(3)
        for _ in range(200):
            weights = [rng.randint(1, 50) for _ in range(rng.randint(1, 9))]
            total = rng.randint(1, 10**8)
            self.assertEqual(sum(allocate(total, weights)), total)

    def test_money_parsing(self):
        self.assertEqual(to_hundredths("12.5"), 1250)
        for bad in ["1.001", "-1", "abc", "NaN", "1e30"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                to_hundredths(bad)
