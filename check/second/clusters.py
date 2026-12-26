"""The two infinite families. The centres, the lists of sides, the words and the pairs of
colours are read from the paper. The clusters are built here. Only the coordinates of the 51
points come from ../data."""
import json
import random
import re
import sys
import tempfile
from functools import cmp_to_key
from itertools import combinations
from math import comb
from pathlib import Path

from common import HERE, TEX, between, can_be_divided, det, hull, polygons, run, tool

sys.path.append(str(HERE.parent))
import lrat


def centres():
    """For both families the point, the direction, a and b of the eight centres."""
    text = between("$i$&$p_i$&$v_i$", r"\label{centres}")
    found = [], []
    for row in re.findall(r"^\d&\$.*", text, re.M):
        z = list(map(int, re.findall(r"-?\d+", row)))[1:]
        for family, (x, y, u, v, a, b) in zip(found, (z[:6], z[6:])):
            family.append(((x, y), (u, v), a, b))
    assert [len(f) for f in found] == [8, 8]
    return found


def side(c, d):
    """1 if the centre d is to the left of the directed line at c, otherwise 0."""
    (x, y), (u, v) = c[:2]
    t = det((x, y), (x + u, y + v), d[0])
    assert t != 0
    return int(t > 0)


def convex_sets(family):
    """Every set of centres in convex position with its supported centres, the side on which
    the others lie, and the size |Q|_0."""
    found = {}
    for k in range(2, 9):
        for q in combinations(range(8), k):
            if len(hull([family[i][0] for i in q])) == k:
                sides = {i: {side(family[i], family[j]) for j in q if j != i} for i in q}
                s = {i: x.pop() for i, x in sides.items() if len(x) == 1}
                found[q] = s, sum(family[i][3 - s[i]] if i in s else 1 for i in q)
    return found


def lists(which):
    """The sets of sides in the paper: triples (centre, side, is it in brackets?)."""
    text = between("First family:\n\\begin{gather*}", "Each set contains sides of different lines")
    text = text.split("Second family")[which]
    rows = re.findall(r"((?:\(?\\b?s\d\)?)+)(?=\\quad|\\\\|\n)", text)
    return [[(int(d) - 1, 0 if b else 1, bool(o)) for o, b, d in re.findall(r"(\(?)\\(b?)s(\d)", r)] for r in rows]


def colourings(rows):
    """The colourings of the 16 sides in which every row has both colours."""
    masks = [sum(1 << (2 * i + s) for i, s, _ in r) for r in rows]
    return sum(all(x & m not in (0, m) for m in masks) for x in range(1 << 16))


def times(p, q):
    return [sum(p[i] * q[k - i] for i in range(len(p)) if 0 <= k - i < len(q)) for k in range(len(p) + len(q) - 1)]


def excess(letters, a, b):
    """Twice the sum of the probabilities minus the number of words, times n(n-1), as the
    coefficients of 1, t, t^2. Numbers a + t and b + t."""
    a, b = [a - 1, 1], [b - 1, 1]
    n = [a[0] + b[0], 2]
    m = [n[0] - 1, 2]
    parts = {"0": [0, 0, 0], "1": times(a, b), "2": times(a, m), "3": times(b, m), "4": times(n, m)}
    return tuple(sum(2 * parts[x][i] - parts["4"][i] for x in letters) for i in range(3))


def table(family, which):
    w, sets = 7 + which, convex_sets(family)
    assert all(a + b - 2 < w for _, _, a, b in family)
    assert all(len(s) <= 2 and size <= w for s, size in sets.values())
    for k in range(3):
        sizes = [size for s, size in sets.values() if len(s) == k]
        print("  %d supported:" % k, ", ".join("%d of size %d" % (sizes.count(z), z) for z in sorted(set(sizes))))
    tight = {q: s for q, (s, size) in sets.items() if size == w}
    assert all(any(i in q and len(s) == 2 for q, s in tight.items()) for i in range(8))
    rows = lists(which)
    for r in rows:
        s = tight[tuple(sorted(i for i, _, _ in r))]
        assert len(s) == 2 and s == {i: x for i, x, bracket in r if not bracket}
        assert all(family[i][2 + x] >= 3 for i, x in s.items())
    assert colourings(rows) == 0
    print("  (A) to (D) hold, and no colouring of the sides gives both colours to all %d sets" % len(rows))
    print("  control: without the first of them there are %d such colourings" % colourings(rows[1:]))
    # Random subsets
    label = ("First", "Second")[which] + " family:&$"
    words = re.search(re.escape(label) + r"((?:[0-4]{8}(?:\\quad)?)+)\$", TEX).group(1).split(r"\quad")

    def stopped(word, q, s):
        return any(word[i] == "0" for i in q) or any(word[i] in "1" + "32"[x] for i, x in s.items())
    assert all(stopped(word, q, s) for word in words for q, s in tight.items())
    assert not all(stopped("22222222", q, s) for q, s in tight.items())
    extra = [excess([word[i] for word in words], *family[i][2:]) for i in range(8)]
    assert min(map(min, extra)) >= 0
    print("  %d words leave no largest polygon. Excess (1, t, t^2):" % len(words), *(str(x).replace(" ", "") for x in extra))
    # Four sets
    pairs = re.search(re.escape(label) + r"((?:[0-3]{2}(?:\\ )?)+)\$", TEX).group(1).split(r"\ ")
    for colour in "0123":
        part = {i: ((a, b - 1) if pairs[i][0] == colour else (a - 1, b))
                for i, (_, _, a, b) in enumerate(family) if colour in pairs[i]}
        assert all(a + b - 2 <= w - 2 for a, b in part.values()) and all(p[0] != p[1] for p in pairs)
        assert all(sum(part[i][1 - s[i]] if i in s else 1 for i in q) <= w - 2
                   for q, (s, _) in sets.items() if set(q) <= set(part))
    print("  in the four sets every polygon has at most %d corners" % (w - 2))


def cluster(a, b):
    """E(a, b) with integer coordinates."""
    if a == 1 or b == 1:
        return [(0, 0)]
    x, y = cluster(a - 1, b), cluster(a, b - 1)
    width = x[-1][0] + y[-1][0] + 2
    height = max(q for _, q in x + y) + 1       # no line inside a part is steeper than this
    return x + [(p + x[-1][0] + 1, q + 2 * height * width) for p, q in y]


def example(family, t):
    """The set for one t, with tiny flat clusters, and the number of the centre of each point."""
    points, where = [], []
    big = 10 ** 60
    for i, ((x, y), (u, v), a, b) in enumerate(family):
        inside = cluster(a + t, b + t)
        assert max(len(hull(inside)), 2) <= a + b + 2 * t - 2
        f = big // (inside[-1][0] + 1) // 10 ** 12
        g = big // (max(q for _, q in inside) + 1) // 10 ** 27
        points += [(x * big + u * p * f - v * q * g, y * big + v * p * f + u * q * g) for p, q in inside]
        where += [i] * len(inside)
    return points, where


def largest(points):
    """The size of a largest polygon. Around a polygon the directions of the edges turn once,
    so sort all edges by direction and extend paths that start in a fixed point."""
    n = len(points)

    def turn(e, f):
        (x, y), (u, v) = e[0], f[0]
        return ((y, x) < (0, 0)) - ((v, u) < (0, 0)) or (y * u > x * v) - (y * u < x * v)
    edges = [((q[0] - p[0], q[1] - p[1]), i, j) for i, p in enumerate(points) for j, q in enumerate(points) if i != j]
    edges = [e[1:] for e in sorted(edges, key=cmp_to_key(turn))]
    best = 0
    for start in range(n):
        length = [-1] * n
        length[start] = 0
        for i, j in edges:
            if length[i] >= 0 and j == start:
                best = max(best, length[i] + 1)
            elif length[i] >= 0 and length[i] >= length[j]:
                length[j] = length[i] + 1
    return best


def sample(family, which, t, trials):
    points, where = example(family, t)
    w, rng = 7 + which + 2 * t, random.Random(t)
    assert largest(points) == w
    for _ in range(trials):                     # cut each cluster somewhere, colour the parts
        cut = [rng.random() for _ in family]
        flip = [rng.random() < .5 for _ in family]
        red = [(where[:k].count(i) < cut[i] * where.count(i)) != flip[i] for k, i in enumerate(where)]
        assert w == max(largest([p for p, r in zip(points, red) if r == c]) for c in (True, False))
    print("  t = %d: %d points, largest polygon %d, also in one colour in %d random colourings"
          % (t, len(points), w, trials))


def fifty_one(family):
    """No lemma is used here, only the coordinates."""
    points = json.loads((HERE.parent / "data" / "points51.json").read_text())["points"]
    seven = polygons(points, 7)
    print("51 points of the repository: %d convex 7-gons, %d convex 8-gons" % (len(seven), len(polygons(points, 8))))
    assert len(points) == 51 and not can_be_divided(51, seven)
    print("  no division into two sets without a convex 7-gon, by a SAT solver")
    start = 0
    for _, _, a, b in family:                   # the clusters follow each other in the file
        some = (1 << comb(a + b - 2, a - 1)) - 1 << start
        start += comb(a + b - 2, a - 1)
        assert can_be_divided(51, [g for g in seven if not g & some])
    print("  control: without any one of the eight clusters there is a division")
    forty_one(points)


def forty_one(points):
    """Ten of the 51 points can be left out. Here the refutation is checked as well."""
    points = [p for i, p in enumerate(points, 1) if i not in (28, 36, 37, 38, 44, 45, 46, 47, 48, 51)]
    seven = polygons(points, 7)
    print("without ten of them: %d points, %d convex 7-gons, %d convex 8-gons"
          % (len(points), len(seven), len(polygons(points, 8))))
    sets = [[i + 1 for i in range(41) if g >> i & 1] for g in seven]
    clauses = [[1]] + [[s * i for i in g] for g in sets for s in (1, -1)]
    text = "p cnf 41 %d\n" % len(clauses) + "".join(" ".join(map(str, c)) + " 0\n" for c in clauses)
    with tempfile.TemporaryDirectory() as folder:
        formula, proof = Path(folder) / "formula.cnf", Path(folder) / "proof.lrat"
        formula.write_text(text)
        run([tool("cadical"), "-q", "-n", "--lrat", "--no-binary", str(formula), str(proof)], "", (20,))
        with open(proof, "rb") as lines:
            assert lrat.replay(lrat.read_cnf(formula), lines) > 0
    print("  no division into two sets without a convex 7-gon, with a checked refutation")
    assert all(can_be_divided(41, [g for g in seven if not g >> i & 1]) for i in range(41))
    print("  control: without any one of the 41 points there is a division")


if __name__ == "__main__":
    for which, family in enumerate(centres()):
        print(("first", "second")[which], "family")
        table(family, which)
        sample(family, which, 0, 20)
        if which == 0:
            sample(family, which, 1, 3)
    fifty_one(centres()[0])
