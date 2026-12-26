"""Tries to make ../lrat.py accept something false. The true refutations come from ../data."""
import gzip
import random
import sys
from itertools import product

from common import HERE

sys.path.insert(0, str(HERE.parent))
import geometry
import halving
import lrat


def accepted(clauses, proof):
    """`clauses` is a dictionary from the number of a clause to the clause."""
    try:
        lrat.replay(dict(clauses), proof)
        return True
    except (lrat.Rejected, ValueError, IndexError):
        return False


def numbered(clauses):
    return dict(enumerate(map(tuple, clauses), 1))


def possible(n, clauses):
    return any(all(any((x > 0) == v[abs(x) - 1] for x in c) for c in clauses)
               for v in product((False, True), repeat=n))


def random_proofs(rng):
    count = 0
    for _ in range(60000):
        n = rng.randrange(1, 5)
        clauses = [[rng.choice((1, -1)) * v for v in rng.sample(range(1, n + 1), rng.randrange(1, min(n, 3) + 1))]
                   for _ in range(rng.randrange(1, 9))]
        last, proof = len(clauses), []
        for _ in range(rng.randrange(1, 6)):
            if rng.random() < .1:
                proof.append("%d d %d 0" % (last, rng.randrange(1, last + 1)))
                continue
            last += rng.random() < .9           # sometimes a number is used twice
            new = [rng.choice((1, -1)) * rng.randrange(1, n + 1) for _ in range(rng.choice((0, 0, 1, 1, 2)))]
            hints = [rng.choice((1, 1, 1, 1, -1)) * rng.randrange(1, last + 1) for _ in range(rng.randrange(5))]
            proof.append(" ".join(map(str, [last, *new, 0, *hints, 0])))
        if accepted(numbered(clauses), proof):
            count += 1
            assert not possible(n, clauses), "a false refutation was accepted"
    assert count > 100
    print("60000 random proofs: the accepted ones all belong to formulas that cannot be satisfied")


def true_proof(n):
    """The formula and the refutation of ../halving.py for 16 or 31 points."""
    points = geometry.load("points%d.json" % n)["points"]
    given = geometry.polygons(n, geometry.signs(points), {16: 5, 31: 6}[n])
    with gzip.open(geometry.DATA / ("points%d.lrat.gz" % n), "rt") as f:
        return numbered(halving.formula(n, given)), f.read().splitlines()


def main():
    rng = random.Random(5)
    random_proofs(rng)
    (clauses, proof), (clauses31, proof31) = true_proof(16), true_proof(31)
    assert accepted(clauses, proof) and accepted(clauses31, proof31)
    print("The refutations for 16 and 31 points are accepted.")
    assert not accepted(clauses, proof31) and not accepted(clauses31, proof)
    print("  rejected: each of them for the formula of the other")
    steps = [line.split() for line in proof]
    used = {int(h) for s in steps if s[1] != "d" for h in s[s.index("0", 1) + 1:-1]} & set(clauses)
    for i in used:
        rest = {j: c for j, c in clauses.items() if j != i}
        assert not accepted(rest, proof) and not accepted(numbered(rest.values()), proof)
    print("  rejected: any one of the %d clauses that are used is missing" % len(used))
    assert not accepted(clauses, [" ".join(s) for s in steps if s[1] != "0"])
    print("  rejected: no empty clause")
    assert not accepted(clauses, proof[-1:]) and not accepted(clauses, ["%d 0 0" % (len(clauses) + 1)])
    print("  rejected: only the empty clause")
    for i, s in enumerate(steps):
        if s[1] != "d":
            for j in range(s.index("0", 1) + 1, len(s) - 1):
                damaged = s[:j] + s[j + 1:]     # every hint in these proofs is needed
                assert not accepted(clauses, proof[:i] + [" ".join(damaged)] + proof[i + 1:]), (i, j)
    print("  rejected: any one hint is missing")


if __name__ == "__main__":
    main()
