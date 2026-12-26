"""Compares formulas.py with ../minimum.py, clause by clause, and tests both on real point sets.

1. For each of the 58 cases, every clause that only one of the two programs writes must follow
   from the clauses of the other one, by unit propagation.
2. A real set, numbered as in the paper, must satisfy all clauses except those of type (4), and
   those of type (2) if it contains convex hexagons. The 16 points must satisfy all clauses.
"""
import json
import random
import sys
from functools import cmp_to_key
from itertools import combinations

import formulas
from common import HERE, det, heavy_sets, hull, polygons, table31

sys.path.insert(0, str(HERE.parent))
import minimum


def theirs(case):
    """The clauses of ../minimum.py in the notation of formulas.py, as sets of numbers, and the
    number of each variable."""
    f, _ = minimum.build(case)
    assert all(f.clauses), "an empty clause"
    number = {{3: ("t", *m), 5: ("z", m), 1: ("e", m[0] - 1)}[len(m)]: v for v, m in f.meaning.items()}
    return set(map(frozenset, f.clauses)), number


def translate(clauses, number):
    return {frozenset(s * number[v] for s, v in c) for c in clauses}


def propagate(clauses, true=()):
    """All literals that follow by unit propagation, or None if there is a contradiction."""
    true, size = set(true), -1
    while size < len(true):
        size = len(true)
        for c in clauses:
            if true.isdisjoint(c):
                free = [x for x in c if -x not in true]
                if not free:
                    return None
                if len(free) == 1:
                    true.add(free[0])
    return true


def local(clauses, given, points):
    """Each clause follows from the given clauses that speak only about the same points."""
    def place(c):
        return frozenset(p for x in c for p in points[abs(x)])
    near, groups = {}, {}
    for c in given:
        if len(place(c)) <= 6:
            near.setdefault(place(c), []).append(c)
    for c in clauses:
        groups.setdefault(place(c), []).append(c)
    for place, some in groups.items():
        around = [c for k in range(3, len(place) + 1) for p in combinations(sorted(place), k)
                  for c in near.get(frozenset(p), ())]
        if any(propagate(around, [-x for x in c]) is not None for c in some):
            return False
    return True


def follows(clauses, given, turns):
    """Each clause follows from the given ones after unit propagation in the clauses on turns."""
    true = propagate([c for c in given if len(c) <= 3] + turns)
    short = [frozenset(x for x in c if -x not in true) for c in given]
    return all(c & true or any(d <= c for d in short) for c in clauses)


class Comparison:
    """The clauses without the special ones of a case, for one number n of points."""

    def __init__(self, n, clauses, number):
        self.n = n
        mine = translate(formulas.base(n), number)
        self.common = mine & clauses
        points = {v: a[1] if a[0] == "z" else a[1:] for a, v in number.items() if a[0] != "e"}
        assert local(mine - clauses, self.common, points)
        self.all = mine
        self.turns = [c for c in translate(formulas.signs(n), number) if c in self.common]
        self.hexagons = translate(formulas.hexagons(n), number)
        self.divisions = translate(formulas.divisions(n), number)

    def same(self, clauses, number, extra):
        """Do the special clauses of ../minimum.py and those of formulas.py say the same?"""
        assert self.common <= clauses
        special, mine = clauses - self.common, translate(extra, number)
        # A variable that occurs only positively can be made true, so its clauses say nothing.
        unused = {v for a, v in number.items() if a[0] == "e" and not any(-v in c for c in special)}
        special = {c for c in special if not unused & c}
        return follows(special, mine, self.turns) and follows(mine, special, self.turns)


def numberings(points):
    """p_0 is a corner of the hull, the others follow counterclockwise. Also for the mirror image."""
    for image in (points, [(-x, y) for x, y in points]):
        for o in hull(image):
            yield [o] + sorted((p for p in image if p != o), key=cmp_to_key(lambda p, q: -det(o, p, q)))


def word(p):
    return [det(*p[i:i + 3]) > 0 for i in range(1, len(p) - 2)]


def case_of(p):
    """The case of the paper to which a numbered set belongs, or None."""
    small = word(p) <= word(p)[::-1]
    if len(p) < 15:
        return str(len(p)) if small else None
    outer = hull(p)
    outer = outer[outer.index(p[0]):] + outer[:outer.index(p[0])]
    inner = [y for y in p if y not in outer]
    if len(outer) == 3:
        def end(a, x):                          # 1 if x is the first point seen from a, -1 if the last
            seen = {det(a, x, y) > 0 for y in inner if y != x}
            return 0 if len(seen) == 2 else 1 if seen.pop() else -1
        for x in inner:
            before = sum(det(p[0], x, y) < 0 for y in inner)
            if before <= 5 and (end(p[1], x), end(p[14], x)) == (1, -1):
                return "15s%d" % before
            if 1 <= before <= 5 and (end(p[1], x), end(p[14], x)) == (-1, 1):
                return "15c%d" % before
        return None
    ears = [sum(det(outer[i - 1], outer[(i + 1) % len(outer)], y) < 0 for y in inner) for i in range(len(outer))]
    places = [p.index(c) for c in outer]
    if ears[1] > min(ears) or (len(outer) == 5 and places[2] + places[3] == 15 and not small):
        return None
    return "15" + "qp"[len(outer) - 4] + ".".join(map(str, places[2:-1]))


def violated(clauses, number, p):
    """The clauses that a numbered set does not satisfy."""
    value = [None] * (2 * max(number.values()) + 1)
    w = word(p)
    for a, v in number.items():
        if a[0] == "t":
            true = det(*(p[i] for i in a[1:])) > 0
        elif a[0] == "z":
            true = len(hull([p[i] for i in a[1]])) == 5
        else:
            true = all(w[i] == w[-1 - i] for i in range(a[1] + 1))
        value[v], value[-v] = true, not true
    return {c for c in clauses if not any(value[x] for x in c)}


def random_set(rng):
    """15 points: corners, and inner points near the edges or anywhere. May contain hexagons."""
    h = rng.choice((3, 4, 5, 5))
    outer = hull([(rng.randrange(10 ** 9), rng.randrange(10 ** 9)) for _ in range(h)])
    crowd = [rng.random() ** 2 for _ in outer]
    spread, inner = rng.choice((1, 2, 4)), []
    while len(inner) + h < 15 and len(outer) == h:
        weights = [int(10 ** 6 * rng.random() ** spread) + 1 for _ in outer]
        if h == 5 and rng.random() < .9:
            i = rng.choices(range(h), crowd)[0]
            weights = [w * 10 ** 5 if j in (i, (i + 1) % h) else w for j, w in enumerate(weights)]
        inner.append(tuple(sum(w * c[i] for w, c in zip(weights, outer)) // sum(weights) for i in (0, 1)))
    points = outer + inner
    if len(set(points)) < 15 or len(hull(points)) != h or (h == 3 and len(hull(inner)) > 5):
        return None
    return points if all(det(*t) for t in combinations(points, 3)) else None


def real_sets():
    """For every case some numbered sets, first those without convex hexagons."""
    rng, free, other = random.Random(2), {}, {}

    def add(found, points):
        cases = [(case_of(p), p) for p in numberings(points)]
        cases = [(c, p) for c, p in cases if c]
        assert cases and all(c in formulas.CASES for c, _ in cases), "a set that fits no case"
        for c, p in cases:
            found.setdefault(c, []).append(p)
    points = table31()
    sets = heavy_sets([1] * 31, polygons(points, 6), 16)
    for i in range(1000):
        s = rng.choice(sets)
        add(free, rng.sample([p for j, p in enumerate(points) if s >> j & 1], 15 if i % 5 else rng.randrange(9, 15)))
    empty = {"15p6.7", "15p6.8"}                # five ears with at least 4 points, at most 20 in all
    for tries in range(40000):
        if len(free.keys() | other.keys() | empty) == 58:
            break
        points = random_set(rng)
        if points:
            add(other, points)
    assert formulas.CASES.keys() - free.keys() - other.keys() == empty
    return free, other


def sixteen():
    points = [tuple(p) for p in json.loads((HERE.parent / "data" / "points16.json").read_text())["points"]]
    clauses, number = theirs("16")
    mine = translate(formulas.base(16) | set(formulas.mirror(16)), number)
    good = [p for p in numberings(points) if word(p) <= word(p)[::-1]]
    assert good and not any(violated(clauses | mine, number, p) for p in good)
    print("The 16 points satisfy all clauses of both programs for n = 16.")
    p = list(good[0])
    p[3], p[9] = p[9], p[3]
    print("  control: with two points exchanged they do not:", bool(violated(clauses, number, p)))


def main():
    assert list(formulas.CASES) == minimum.CASES
    free, other = real_sets()
    known, tested = None, 0
    for case, (n, extra) in formulas.CASES.items():
        clauses, number = theirs(case)
        if not known or known.n != n:
            known = Comparison(n, clauses, number)
        assert known.same(clauses, number, extra()), case
        if case == "15q4":
            assert not known.same(clauses, number, formulas.CASES["15q5"][1]())
            assert not known.same(clauses, number, formulas.CASES["15q3"][1]())
        everything = known.all | clauses | translate(extra(), number)
        for found, allowed in ((free, known.divisions), (other, known.divisions | known.hexagons)):
            for p in found.get(case, ())[:1]:
                wrong = violated(everything, number, p)
                assert wrong <= allowed and (found is other or wrong), case
                tested += 1
    print("In all 58 cases the two formulas are equivalent.")
    print("  control: the formula 15q4 is not equivalent to 15q3 or 15q5")
    print("Real sets without convex hexagons occur in %d cases, other real sets in all the rest" % len(free))
    print("  but 15p6.7 and 15p6.8, which describe no point set. %d of them satisfy all clauses of" % tested)
    print("  both programs, except those that they may violate.")
    sixteen()


if __name__ == "__main__":
    main()
