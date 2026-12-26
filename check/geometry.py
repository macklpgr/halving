"""Exact integer geometry, and an exhaustive search over the subsets of a small set.
Points are numbered from 1. A set of points is a list of numbers or a bit mask, in which
bit i-1 stands for point i. Python's integers have no size limit, so nothing is rounded.
"""
import json
from itertools import combinations
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def load(name):
    return json.loads((DATA / name).read_text())


def mask(numbers):
    return sum(1 << (i - 1) for i in numbers)


def members(m):
    return [i + 1 for i in range(m.bit_length()) if m >> i & 1]


def turn(p, q, r):
    """Positive if p, q, r turn left, negative if they turn right."""
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def signs(points):
    """The turns of all triples i < j < k. Fails if three points lie on a line."""
    left = {}
    for i, j, k in combinations(range(1, len(points) + 1), 3):
        t = turn(points[i - 1], points[j - 1], points[k - 1])
        assert t != 0, "three points on a line"
        left[i, j, k] = t > 0
    return left


def polygons(n, left, size):
    """All sets of `size` points in convex position, as bit masks.

    A set is in convex position if all its 4-subsets are, because a point inside the hull of
    others lies in a triangle of three of them. Four points a < b < c < d are in convex
    position if an even number of the triples abc, abd, acd, bcd turn left.
    """
    fits = dict.fromkeys(combinations(range(1, n + 1), 3), 0)
    for a, b, c, d in combinations(range(1, n + 1), 4):
        if (left[a, b, c] + left[a, b, d] + left[a, c, d] + left[b, c, d]) % 2 == 0:
            fits[a, b, c] |= 1 << (d - 1)
    found = []

    def grow(chosen, candidates, m):
        if len(chosen) == size:
            found.append(m)
            return
        for d in members(candidates):
            rest = candidates >> d << d
            for a, b in combinations(chosen, 2):
                rest &= fits[a, b, d]
            grow(chosen + (d,), rest, m | 1 << (d - 1))
    grow((), (1 << n) - 1, 0)
    return found


def largest_polygon(points):
    """The size of a largest set in convex position, in another way that also works for
    larger sets. Walking counterclockwise around a convex polygon from its lowest point, the
    direction of the edges only turns left, by less than a full turn. So sort all directed
    edges by direction and extend walks edge by edge."""
    from functools import cmp_to_key
    n = len(points)

    def compare(e, f):
        (a, b), (c, d) = e, f
        x, y = points[b][0] - points[a][0], points[b][1] - points[a][1]
        u, v = points[d][0] - points[c][0], points[d][1] - points[c][1]
        lower, lower2 = (y, x) < (0, 0), (v, u) < (0, 0)
        return lower - lower2 or (y * u > x * v) - (y * u < x * v)
    edges = sorted(((a, b) for a in range(n) for b in range(n) if a != b), key=cmp_to_key(compare))
    best = 0
    for start in range(n):
        longest = [0] * n
        longest[start] = 1
        for a, b in edges:
            if longest[a]:
                if b == start:
                    best = max(best, longest[a])
                elif longest[a] >= longest[b]:
                    longest[b] = longest[a] + 1
    return best


class FreeSets:
    """All subsets of {1, ..., n} that contain none of the given sets.

    Cut the points into a low and a high half. List the high parts y that contain no given
    set, by decreasing weight. For every low part x the table holds the set of all y for
    which x and y together are allowed, as an integer with one bit for each y. A given set
    with parts a and b rules out y if x contains a and y contains b. So start with the
    condition for a = x and then collect the conditions of all subsets a of x, one point at
    a time.
    """

    def __init__(self, n, given, weight=None):
        self.n, self.low = n, n // 2
        self.weight = weight or [1] * n
        low, high = self.low, n - self.low
        inside = bytearray(1 << high)
        for g in given:
            if g & ((1 << low) - 1) == 0:
                inside[g >> low] = 1
        for i in range(high):
            for y in range(1 << high):
                if y >> i & 1 and inside[y ^ (1 << i)]:
                    inside[y] = 1
        self.high = [y for y in range(1 << high) if not inside[y]]
        self.high.sort(key=lambda y: -self.weigh(y << low))
        everything = (1 << len(self.high)) - 1
        contains = []
        for i in range(high):
            digits = bytearray(b"0") * len(self.high)
            for k, y in enumerate(self.high):
                if y >> i & 1:
                    digits[-1 - k] = 49
            contains.append(int(digits, 2))
        self.table = [everything] * (1 << low)
        for g in given:
            a, b = g & ((1 << low) - 1), g >> low
            bad = everything
            for i in range(high):
                if b >> i & 1:
                    bad &= contains[i]
            self.table[a] &= ~bad
        for i in range(low):
            for x in range(1 << low):
                if x >> i & 1:
                    self.table[x] &= self.table[x ^ (1 << i)]

    def weigh(self, m):
        return sum(self.weight[i - 1] for i in members(m))

    def heaviest(self):
        """The largest weight of an allowed set."""
        return max(self.weigh(x) + self.weigh(self.high[(t & -t).bit_length() - 1] << self.low)
                   for x, t in enumerate(self.table) if t)

    def of_weight(self, w):
        """All allowed sets of weight at least w."""
        value = [self.weigh(y << self.low) for y in self.high]
        found = []
        for x, t in enumerate(self.table):
            own = self.weigh(x)
            while t:
                k = (t & -t).bit_length() - 1
                if own + value[k] < w:
                    break
                found.append(x | self.high[k] << self.low)
                t &= t - 1
        return found
