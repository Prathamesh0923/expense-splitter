Greedy "biggest debtor pays biggest creditor" does not always give the fewest payments.

Take net balances of +6, +4, -3, -3, -4. Greedy settles them in 4 transfers. But {+4, -4} and {+6, -3, -3} each sum to zero on their own, so 3 are enough.

That is the core of an expense splitter I built with Django REST Framework and Next.js. With n people who have a non-zero balance, split into k zero-sum groups, you need n - k transfers. So the job is to maximise k.

That problem is NP-hard. The app solves it exactly with a bitmask DP for up to 16 people, then falls back to greedy for larger groups, which still needs at most n - 1 transfers. A test compares the transfer count with a brute-force search on 300 random cases.

The other detail was rounding. Money is stored as integer cents, and leftover cents from a split go to the largest remainders, so the parts always add up to the total.

#Algorithms #Django #Python #NextJS #DynamicProgramming
