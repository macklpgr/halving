"""The two infinite families: eight centres, a directed line and two numbers at each.

    python3 families.py

A centre stands for a small flat cluster E(a, b). In the direction of its line, the longest
cup has a points and the longest cap has b. If all other corners of a polygon lie to the
left of the line, the polygon can use a cup of the cluster, and a cap if they lie to the
right. Then the centre is supported. Otherwise it can use only one point.

The program checks everything the paper reads off from the eight centres. Then it tests two
explicit sets with 51 and 102 points.
"""
import random
from fractions import Fraction
from itertools import combinations, product
from math import comb

import geometry
from geometry import turn

# For each centre: the point, the direction of the line, a, b.
EVEN = [((0, 0), (2, 1), 2, 3), ((10000, 0), (3, -1), 3, 3),
        ((0, 10000), (1, -5), 3, 4), ((235, 4059), (2, -1), 3, 3),
        ((929, 2566), (1, 1), 2, 3), ((1570, 3357), (1, 0), 4, 3),
        ((3992, 2588), (2, 1), 3, 4), ((1324, 1128), (1, 0), 2, 3)]
ODD = [((0, 0), (1, 2), 3, 3), ((10000, 0), (5, -1), 3, 5),
       ((0, 10000), (1, -2), 4, 4), ((4778, 1504), (4, -1), 4, 4),
       ((47, 2435), (5, -1), 3, 5), ((2130, 4845), (1, -1), 4, 3),
       ((1083, 4483), (47, -24), 3, 3), ((2940, 3534), (47, -24), 3, 4)]

# Sides of centres that cannot all have the same colour. "3" is the left side of centre 3,
# "3'" its right side, and brackets mean that the centre is not supported.
EVEN_ROWS = """2 7' | 3' 4 | 3 6 | 4' 6 | 1 3' (4') | 1 3' (5) | 1 3' (8) | 1 7' (8) | 2 (3) 4
2 4 (7) | 2 6' (7) | 3' (4') 5 | 3' (4') 8 | 3' (5') 8 | (3) 4 7 | 3 (6') 7
1 (5') 6' (7') | 1 (5) 6' (8) | (5) 6' (7') 8"""
ODD_ROWS = """1 5' | 2 5' | 3 4 | 3' 6 | 4 8' | 1 3' (5) | 1 3' (6') | 1 3' (7) | 3' 5 (8) | 3' (6') 7
3' (6') 8 | 3' (7) 8 | 4 6' (8) | 2 (3) (6) 8 | 2 (6) (7) 8 | (4) 5 6' (7) | 5 6' (7) (8')"""

# What a random subset does with the clusters 1 to 8, one word chosen uniformly.
# 0 drop it, 1 leave no longest cup or cap, 2 no longest cup, 3 no longest cap, 4 keep it.
EVEN_WORDS = ["01114344", "01422042", "42343200", "44110403"]
ODD_WORDS = ["12324403", "14240120", "41303344"]

# A division into four classes. At each centre the first digit is the colour of the right part
# E(a, b-1) of the cluster, the second digit that of the left part E(a-1, b).
EVEN_FOUR = "21 20 10 31 31 23 01 23"
ODD_FOUR = "23 21 01 21 30 30 21 30"


def rows(text):
    """Pairs (centre, side) with side 1 for left, and the set of those in brackets."""
    for row in text.replace("\n", "|").split("|"):
        chosen, single = {}, set()
        for word in row.split():
            c = int(word.strip("()'"))
            assert c not in chosen
            chosen[c] = 0 if "'" in word else 1
            if "(" in word:
                single.add(c)
        yield chosen, single


def supports(centres, chosen):
    """The supported centres in a set, with the side on which the others lie."""
    found = {}
    for c in chosen:
        p, (u, v), _, _ = centres[c - 1]
        side = {turn(p, (p[0] + u, p[1] + v), centres[d - 1][0]) > 0 for d in chosen if d != c}
        if len(side) == 1:
            found[c] = int(side.pop())
    return found


def convex_sets(centres):
    """All convex sets of at least two centres."""
    points = [c[0] for c in centres]
    left = geometry.signs(points)
    for size in range(2, 9):
        if size > 3:
            yield from map(geometry.members, geometry.polygons(8, left, size))
        else:
            yield from map(list, combinations(range(1, 9), size))


def tight_sets(centres, w):
    """Check that no polygon has more than w corners. Return the sets that attain w."""
    for p, (u, v), a, b in centres:
        assert a + b - 2 < w and min(a, b) >= 2
        assert all(turn(p, (p[0] + u, p[1] + v), q[0]) for q in centres if q[0] != p)
    count, tight = {}, {}
    for chosen in convex_sets(centres):
        s = supports(centres, chosen)
        assert len(s) <= 2, "three supported centres"
        size = len(chosen) - len(s) + sum(centres[c - 1][2 if left else 3] for c, left in s.items())
        assert size <= w, "a larger polygon"
        count[len(s), size] = count.get((len(s), size), 0) + 1
        if size == w:
            tight[frozenset(chosen)] = s
    for s in range(3):
        print("  %d supported: " % s + ", ".join("%d of size %d" % (count[s, z], z)
              for z in range(3, w + 1) if (s, z) in count))
    # Every centre lies in a set that stays tight when all numbers grow by one and w by two.
    assert all(any(c in q and len(s) == 2 for q, s in tight.items()) for c in range(1, 9))
    return tight


def colouring(centres, tight, text):
    """Every colouring of the 16 sides makes all sides of one row equal."""
    masks = []
    for chosen, single in rows(text):
        s = tight[frozenset(chosen)]
        assert len(s) == 2 and set(s) == set(chosen) - single
        for c in s:
            assert s[c] == chosen[c]
            # The lemma on colourings needs at least 3 on the other side.
            assert centres[c - 1][3 if s[c] else 2] >= 3
        masks.append(sum(1 << (2 * c - 2 + side) for c, side in chosen.items()))
    good = [x for x in range(1 << 16) if all(x & m not in (0, m) for m in masks)]
    assert not good
    without = [x for x in range(1 << 16) if all(x & m not in (0, m) for m in masks[:-1])]
    print("  %d rows, no colouring of the sides avoids them all. Without the last row, %d do"
          % (len(masks), len(without)))
    assert without


def keep(digit, a, b):
    """The probability with which the points of a cluster are kept."""
    a, b = a - 1, b - 1
    n = a + b
    return [Fraction(0), Fraction(a * b, n * (n - 1)), Fraction(a, n), Fraction(b, n), Fraction(1)][int(digit)]


def blocks(word, chosen, s):
    """No polygon with these centres reaches the size w."""
    return any(word[c - 1] == "0" for c in chosen) or any(
        word[c - 1] in ("1", "2" if left else "3") for c, left in s.items())


def halving(centres, tight, words):
    for word in words:
        assert all(blocks(word, q, s) for q, s in tight.items())
    assert not all(blocks("4" * 8, q, s) for q, s in tight.items())
    assert not all(blocks("22222222", q, s) for q, s in tight.items())
    polynomials = []
    for c, (_, _, a, b) in enumerate(centres):
        # For numbers a + t and b + t, multiply by n(n-1) to get a quadratic function of t.
        def excess(t):
            n = a + b + 2 * t - 2
            return n * (n - 1) * sum(2 * keep(word[c], a + t, b + t) - 1 for word in words)
        c0, c1, c2 = excess(0), excess(1), excess(2)
        square = (c2 - 2 * c1 + c0) / 2
        assert min(c0, square, c1 - c0 - square) >= 0
        assert all(excess(t) == c0 + (c1 - c0 - square) * t + square * t * t for t in range(9))
        terms = [(square, "t^2"), (c1 - c0 - square, "t"), (c0, "")]
        polynomials.append("+".join("%d%s" % (x, t) for x, t in terms if x) or "0")
    print("  %d words keep each point with probability at least 1/2 for all sizes. The excess is" % len(words))
    print("    " + ", ".join(polynomials))


def four_classes(centres, w, text):
    """In each class a polygon has at most w - 2 corners. This also holds when all numbers grow
    by one and w by two, because at most two centres are supported."""
    parts = text.split()
    for colour in "0123":
        inside = []
        for c, (p, v, a, b) in enumerate(centres):
            if colour in parts[c]:
                right = parts[c][0] == colour
                a, b = (a, b - 1) if right else (a - 1, b)
                assert a + b - 2 <= w - 2
                inside.append((c + 1, a, b))
        size = {c: (b, a) for c, a, b in inside}
        for chosen in convex_sets(centres):
            if set(chosen) <= set(size):
                s = supports(centres, chosen)
                assert len(chosen) - len(s) + sum(size[c][left] for c, left in s.items()) <= w - 2
    print("  four classes in which polygons have at most two corners less")


def cluster(a, b):
    """Names of the points of E(a, b) from left to right. In a triple x < y < z that splits at
    some letter for the first time, y goes with x if it turns left."""
    if min(a, b) == 1:
        return [""]
    return ["0" + s for s in cluster(a - 1, b)] + ["1" + s for s in cluster(a, b - 1)]


def example(name, centres, w):
    points = geometry.load(name)["points"]
    names = [(c, s) for c in range(1, 9) for s in cluster(*centres[c - 1][2:])]
    assert len(points) == len(names) == sum(comb(a + b - 2, a - 1) for _, _, a, b in centres)
    where = [c[0] for c in centres]

    def beside(c, d):
        p, (u, v) = centres[c - 1][:2]
        return turn(p, (p[0] + u, p[1] + v), where[d - 1]) > 0
    for (i, (c, x)), (j, (d, y)), (k, (e, z)) in combinations(enumerate(names), 3):
        if c == e:
            split = next(t for t in range(len(x)) if x[t] != z[t])
            left = y[split] == "0"
        elif c == d:
            left = beside(c, e)
        elif d == e:
            left = beside(d, c)
        else:
            left = turn(where[c - 1], where[d - 1], where[e - 1]) > 0
        t = turn(points[i], points[j], points[k])
        assert t != 0 and (t > 0) == left
    assert geometry.largest_polygon(points) == w
    # A test that uses nothing but the coordinates.
    rng = random.Random(w)
    smallest = w
    for trial in range(200):
        if trial % 2:
            red = [rng.random() < 0.5 for _ in names]
        else:                                  # colour the first two levels of each cluster
            table = {}
            red = [table.setdefault((c, s[:2]), rng.random() < 0.5) for c, s in names]
        smallest = min(smallest, max(geometry.largest_polygon(
            [p for p, r in zip(points, red) if r == side]) for side in (True, False)))
    assert smallest == w
    assert len({x for x, _ in points}) == len(points)
    print("  %d points with integer coordinates: all triples turn as they should," % len(points))
    print("  the largest convex polygon has %d corners, also in one colour in 200 random colourings" % w)


def main():
    for k, name, centres, text, words, four in (
            (8, "points51.json", EVEN, EVEN_ROWS, EVEN_WORDS, EVEN_FOUR),
            (9, "points102.json", ODD, ODD_ROWS, ODD_WORDS, ODD_FOUR)):
        print("k = %d, %d, %d, ..." % (k, k + 2, k + 4))
        tight = tight_sets(centres, k - 1)
        colouring(centres, tight, text)
        halving(centres, tight, words)
        four_classes(centres, k - 1, four)
        example(name, centres, k - 1)
    try:
        tight_sets(ODD, 7)
    except AssertionError as reason:
        print("control: the second family has polygons with more than 7 corners (%s)" % reason)
    else:
        raise SystemExit("the control did not fail")


if __name__ == "__main__":
    main()
