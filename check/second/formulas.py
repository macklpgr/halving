"""The 58 formulas of the section "At most fifteen points", written from the text of the paper
and not from ../minimum.py. compare.py compares the two programs.

    python3 formulas.py             solve a few short cases with CaDiCaL
    python3 formulas.py 13 15q7     solve these cases (names as in ../ledger.tsv)

A literal is a pair (sign, variable) with sign 1 or -1, and a clause is a frozenset of them.
Variables: ("t", i, j, k) says that p_i p_j p_k turns left, for 1 <= i < j < k.
           ("z", Q) says that the five points Q are in convex position.
           ("e", i) says that the two words of the mirror comparison agree up to place i.
"""
import sys
from itertools import combinations

from common import satisfiable


def signs(n):
    """(1) The orientations of ijk, ijl, ikl, jkl change at most once."""
    for i, j, k, l in combinations(range(1, n), 4):
        four = ("t", i, j, k), ("t", i, j, l), ("t", i, k, l), ("t", j, k, l)
        for a, b, c in combinations(four, 3):
            for s in (1, -1):
                yield frozenset([(s, a), (-s, b), (s, c)])


def chain(points, sign):
    """Literals that are all false if the points form a cup (sign -1) or a cap (sign 1)."""
    return [(sign, ("t", *points[i:i + 3])) for i in range(len(points) - 2)]


def hexagons(n):
    """(2) No cup of five points, no six points on a cup and a cap with common ends."""
    for q in combinations(range(1, n), 5):
        yield frozenset(chain(q, -1))
    for a, *inner, b in combinations(range(1, n), 6):
        for size in range(5):
            for low in combinations(inner, size):
                high = [x for x in inner if x not in low]
                yield frozenset(chain((a, *low, b), -1) + chain((a, *high, b), 1))


def pentagons(n):
    """(3) What follows if z_Q holds."""
    for q in combinations(range(n), 5):
        z = -1, ("z", q)
        if q[0] == 0:
            for t in combinations(q[1:], 3):
                yield frozenset([z, (1, ("t", *t))])
        else:
            for m in (1, 2, 3):
                same = [("t", a, q[m], b) for a in q[:m] for b in q[m + 1:]]
                for x, y in combinations(same, 2):
                    yield frozenset([z, (1, x), (-1, y)])
                    yield frozenset([z, (-1, x), (1, y)])


def divisions(n):
    """(4) Every division into two sets of at most eight points leaves a convex pentagon."""
    for size in range(n - 8, n // 2 + 1):
        for one in combinations(range(n), size):
            two = [p for p in range(n) if p not in one]
            if size < len(two) or one[0] == 0:
                yield frozenset((1, ("z", q)) for part in (one, two) for q in combinations(part, 5))


def base(n):
    return {*signs(n), *hexagons(n), *pentagons(n), *divisions(n)}


def mirror(n):
    """The word of the orientations of 123, 234, ... is not larger than the reversed word."""
    word = [("t", i, i + 1, i + 2) for i in range(1, n - 2)]
    half, agree = len(word) // 2, []            # after the middle nothing new is compared
    for i in range(half):
        x, y = word[i], word[-1 - i]
        yield frozenset(agree + [(-1, x), (1, y)])
        if i < half - 1:
            yield frozenset(agree + [(1, ("e", i)), (1, x), (1, y)])
            yield frozenset(agree + [(1, ("e", i)), (-1, x), (-1, y)])
            agree = [(-1, ("e", i))]


def left(i, j, k):
    """The literal "p_i p_j p_k turns left" for points in any order."""
    sign = 1 if ((i > j) + (i > k) + (j > k)) % 2 == 0 else -1
    return sign, ("t", *sorted((i, j, k)))


def right(i, j, k):
    return left(i, k, j)


def at_least(count, literals):
    if count > 0:
        yield from map(frozenset, combinations(literals, len(literals) - count + 1))


def corners(*low):
    """h = 4 or 5: the hull is p_0 and `low`, that is p_1, p_q, (p_r,) p_14. Seen from p_0 these
    points form a cup, and the points between two neighbours are above it. The other ears have
    at least as many inner points as the ear of p_1."""
    for t in combinations(low, 3):
        yield frozenset([left(*t)])
    for a, b in zip(low, low[1:]):
        for y in range(a + 1, b):
            yield frozenset([right(a, y, b)])
    few = low[1] - 2
    inner = [y for y in range(2, 14) if y not in low]
    assert 13 - low[-2] >= few                  # the ear of p_14
    yield from at_least(few, [right(1, y, 14) for y in inner])              # the ear of p_0
    for a, b in zip(low, low[2:]):              # the ear of the corner between a and b
        yield from at_least(few, [left(a, y, b) for y in inner if a < y < b])


def triangle(before, a, b):
    """h = 3: the inner point x is the first one seen from p_a and the last one seen from p_b."""
    x = before + 2
    for y in range(2, 14):
        yield frozenset([right(1, y, 14)])
        if y != x:
            yield frozenset([left(a, x, y)])
            yield frozenset([right(b, x, y)])


CASES = {str(n): (n, lambda n=n: mirror(n)) for n in range(9, 15)}
CASES.update(("15q%d" % q, (15, lambda q=q: corners(1, q, 14))) for q in range(2, 8))
CASES.update(("15p%d.%d" % (q, r), (15, lambda q=q, r=r: [
    *corners(1, q, r, 14), *(mirror(15) if q + r == 15 else ())])) for q in range(2, 7) for r in range(q + 1, 16 - q))
CASES.update(("15s%d" % k, (15, lambda k=k: triangle(k, 1, 14))) for k in range(6))
CASES.update(("15c%d" % k, (15, lambda k=k: triangle(k, 14, 1))) for k in range(1, 6))
assert len(CASES) == 58


def solve(clauses):
    number = {}
    return satisfiable([s * number.setdefault(v, len(number) + 1) for s, v in c] for c in clauses)


if __name__ == "__main__":
    for case in sys.argv[1:] or "9 10 11 12 15q7* 15s5* 15p3.4 15p5.7 15p6.9".split():
        n, extra = CASES[case.strip("*")]
        clauses = base(n) | set(extra())
        if "*" in case:                         # a control: too long to refute here
            assert solve(clauses - set(divisions(n)))
            print("%s: control: %d clauses, satisfiable without those of type (4)" % (case.strip("*"), len(clauses)))
        else:
            assert not solve(clauses)
            print("%s: %d clauses, unsatisfiable" % (case, len(clauses)))
