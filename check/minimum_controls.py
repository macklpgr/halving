"""Tests that the formulas of minimum.py are not too strong, and that lrat.py can say no.

    python3 minimum_controls.py

1. The 16 points of Tarab AI have no convex hexagon and no splitting. They must satisfy
   every clause of the formula for 16 points.
2. Any 15 points without a convex hexagon have a splitting, so they must violate some of the
   clauses about splittings. But they must satisfy all other clauses of one of the 52
   formulas for 15 points, if they are numbered as the paper says. We number many real sets
   in this way, and test one set for every case that occurs.
3. The list of cases is tested on random sets that have three to five corners, and at most
   five on the hull of the other points if there are three. They may contain hexagons.
4. The clauses that compare a set with its mirror image are allowed in 11 formulas only.
   Every real set must keep a numbering that satisfies them where they are used. In all
   formulas they would be wrong, and some real sets have to show this.
5. Damaged refutations must be rejected.
"""
import gzip
import random
from functools import cmp_to_key
from itertools import combinations

import geometry
import halving
import lrat
import minimum


def numberings(points):
    """All ways to number the points as in the paper: a corner of the hull, then the others
    counterclockwise around it. Also for the mirror image."""
    for image in (points, [(-x, y) for x, y in points]):
        for o in image:
            rest = [p for p in image if p != o]
            for first in rest:
                if all(geometry.turn(o, first, p) > 0 for p in rest if p != first):
                    rest.sort(key=cmp_to_key(lambda p, q: -1 if geometry.turn(o, p, q) > 0 else 1))
                    yield [o] + rest


def left(points, i, j, k):
    return geometry.turn(points[i], points[j], points[k]) > 0


def case_of(p):
    """The case to which a numbering of 15 points belongs, or None."""
    n = len(p)
    corners = [0]
    while True:
        nxt = next(j for j in range(n) if j != corners[-1] and all(
            left(p, corners[-1], j, k) for k in range(n) if k not in (corners[-1], j)))
        if nxt == 0:
            break
        corners.append(nxt)
    assert corners[1] == 1 and corners[-1] == n - 1
    h = len(corners)
    if h == 3:
        for x in range(2, 8):
            others = [j for j in range(2, n - 1) if j != x]
            seen = {(left(p, 1, x, j), left(p, n - 1, x, j)) for j in others}
            if seen == {(True, False)}:
                return "15s%d" % (x - 2)
            if seen == {(False, True)} and x > 2:
                return "15c%d" % (x - 2)
        return None
    inner = [j for j in range(n) if j not in corners]
    ear = [sum(not left(p, corners[i - 1], corners[(i + 1) % h], j) for j in inner) for i in range(h)]
    if ear[1] > min(ear):
        return None
    return "15" + "qp"[h - 4] + ".".join(map(str, corners[2:-1]))


def small(p):
    """The word of the signs of a, a+1, a+2 is not larger than the one for the mirror image."""
    word = [left(p, a, a + 1, a + 2) for a in range(1, len(p) - 2)]
    return word <= word[::-1]


def violated(formula, p):
    """The number of violated clauses, those about splittings counted separately."""
    f, splittings = formula
    n = len(p)
    turns = {t: left(p, *t) for t in combinations(range(n), 3)}
    value = {}
    for v, m in f.meaning.items():
        if len(m) == 3:
            value[v] = turns[m]
        elif len(m) == 5:
            value[v] = all(sum(turns[t] for t in combinations(q, 3)) % 2 == 0
                           for q in combinations(m, 4))
        else:                                  # the two words agree up to this place
            value[v] = all(turns[a, a + 1, a + 2] == turns[n - a - 2, n - a - 1, n - a]
                           for a in range(1, m[0] + 1))
    bad = [not any(value[abs(x)] == (x > 0) for x in c) for c in f.clauses]
    return sum(bad[:-splittings]), sum(bad[-splittings:])


def test(case, numbered):
    """One of the numberings must satisfy all clauses but those about splittings. Returns the
    number of splittings."""
    formula = minimum.build(case)
    found = [bad for other, bad in (violated(formula, p) for p in numbered) if other == 0]
    assert found, "no numbering fits"
    return found[0]


def real_sets():
    """Sets of 15 points without a convex hexagon, from the files with 16, 31 and 32 points."""
    rng = random.Random(1)
    sixteen = [tuple(p) for p in geometry.load("points16.json")["points"]]
    yield from ([p for p in sixteen if p != q] for q in sixteen)
    for n in (32, 31):
        points = [tuple(p) for p in geometry.load("points%d.json" % n)["points"]]
        hexagons = geometry.polygons(n, geometry.signs(points), 6)
        for m in rng.sample(geometry.FreeSets(n, hexagons).of_weight(16), 1000):
            s = geometry.members(m)
            s.remove(rng.choice(s))
            yield [points[i - 1] for i in s]


def corners(points):
    return sum(any(all(geometry.turn(p, q, r) > 0 for r in points if r not in (p, q))
                   for q in points if q != p) for p in points)


def random_sets(count):
    """Points in a random triangle, quadrilateral or pentagon, together with its corners."""
    rng = random.Random(5)
    while count:
        h = rng.choice((3, 3, 3, 4, 5))
        outer = [(rng.randrange(10 ** 7), rng.randrange(10 ** 7)) for _ in range(h)]
        if corners(outer) != h:
            continue
        inner = []
        for _ in range(15 - h):
            w = [rng.randrange(1, 1000) ** 2 for _ in outer]
            inner.append(tuple(sum(a * p[i] for a, p in zip(w, outer)) // sum(w) for i in (0, 1)))
        points = outer + inner
        if (h == 3 and corners(inner) > 5) or corners(points) != h or any(
                geometry.turn(*t) == 0 for t in combinations(points, 3)):
            continue
        count -= 1
        yield points


def main():
    sixteen = [tuple(p) for p in geometry.load("points16.json")["points"]]
    assert test("16", numberings(sixteen)) == 0
    print("The 16 points satisfy every clause of the formula for 16 points.")

    compared = [c for c in minimum.CASES
                if any(len(m) == 1 for m in minimum.build(c)[0].meaning.values())]
    assert compared == "9 10 11 12 13 14 15p2.13 15p3.12 15p4.11 15p5.10 15p6.9".split()
    count, example, excluded = 0, {}, {3: 0, 4: 0, 5: 0}
    for s in real_sets():
        cases = {}
        for p in numberings(s):
            cases.setdefault(case_of(p), []).append(p)
        cases.pop(None, None)
        assert cases, "no case fits"
        for c in cases:
            assert c in minimum.CASES
            example.setdefault(c, cases[c])
        count += 1
        assert any(c not in compared or small(p) for c in cases for p in cases[c])
        if not any(small(p) for c in cases for p in cases[c]):
            excluded[corners(s)] += 1
    print(count, "real sets of 15 points all belong to one of the cases.")
    print("They pass the comparison with the mirror image where it is used. If it were used in")
    print("every case, it would exclude %d sets with 3 corners, %d with 4 and %d with 5."
          % tuple(excluded.values()))
    assert all(excluded.values())
    for c in example:
        assert test(c, example[c]) > 0
    print("In %d cases a real set satisfies all clauses but some about splittings:" % len(example))
    print("  " + " ".join(sorted(example, key=minimum.CASES.index)))

    seen = set()
    for s in random_sets(1500):
        cases = {case_of(p) for p in numberings(s)} - {None}
        assert cases and cases <= set(minimum.CASES), "no case fits"
        seen |= cases
    print("1500 random sets belong to %d cases, among them %d of the 11 with three corners."
          % (len(seen), sum(c[:3] in ("15s", "15c") for c in seen)))

    p = next(numberings(sixteen))
    p[3], p[9] = p[9], p[3]
    assert violated(minimum.build("16"), p)[0] > 0
    print("A wrong numbering violates the formula.")

    given, _ = halving.polygons(sixteen)
    clauses = [tuple(c) for c in halving.formula(16, given)]
    with gzip.open(geometry.DATA / "points16.lrat.gz", "rt") as f:
        lines = f.readlines()

    def replay(proof):
        return lrat.replay(dict(enumerate(clauses, 1)), proof)
    word = lines[-1].split()
    i = next(i for i, x in enumerate(lines) if x.split().index("0", 1) > 2)
    first = lines[i].split()
    damage = {"the last line is missing": lines[:-1],
              "the last line has no hints": lines[:-1] + [word[0] + " 0 0"],
              "the first line is the empty clause": [str(len(clauses) + 1) + " 0 1 2 3 0"],
              "a literal is dropped": lines[:i] + [" ".join(first[:1] + first[2:])] + lines[i + 1:]}
    for name, wrong in damage.items():
        try:
            replay(wrong)
        except lrat.Rejected as reason:
            print("Rejected, %s: %s." % (name, reason))
        else:
            raise SystemExit("a damaged proof was accepted: " + name)
    print("The undamaged proof has %d added clauses." % replay(lines))


if __name__ == "__main__":
    main()
