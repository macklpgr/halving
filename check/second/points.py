"""The sets of 31 and 32 points, and the local theorem. Points and weights are read from the
tables in the paper. The 16 points, the random subset and the lists of four subsets, which the
paper does not print, come from ../data."""
import json
from fractions import Fraction
from itertools import combinations

from common import HERE, can_be_divided, det, heaviest, heavy_sets, polygons, table31, table32


def mask(numbers):
    return sum(1 << (i - 1) for i in numbers)


def free(s, given):
    return all(g & ~s for g in given)


def data(n):
    return json.loads((HERE.parent / "data" / ("points%d.json" % n)).read_text())


def four_sets(n, size):
    d = data(n)
    sets = list(map(mask, d["four_classes"]))
    assert len(sets) == 4 and sum(sets) == (1 << n) - 1 and sum(map(len, d["four_classes"])) == n
    small = polygons(d["points"], size - 1)
    assert all(free(s, small) for s in sets)
    print("  %d points: divided into four sets without a convex %d-gon" % (n, size - 1))


def thirty_one():
    points, everything = table31(), (1 << 31) - 1
    assert points == [tuple(p) for p in data(31)["points"]]
    hexagons = polygons(points, 6)
    print("31 points: %d convex hexagons, %d convex heptagons" % (len(hexagons), len(polygons(points, 7))))
    assert not can_be_divided(31, hexagons)
    print("  no division into two sets without a convex hexagon, by a SAT solver")
    large = heavy_sets([1] * 31, hexagons, 16)
    assert all(bin(s).count("1") == 16 for s in large)
    assert not any(free(everything ^ s, hexagons) for s in large)
    print("  the same by a search: %d sets of 16 points without a convex hexagon, none of 17," % len(large))
    print("  and none of them has a complement without a convex hexagon")
    cover = list(map(mask, data(31)["half_cover"]))
    assert len(cover) == 4 and all(free(s, hexagons) for s in cover)
    assert all(sum(s >> i & 1 for s in cover) == 2 for i in range(31))
    print("  four sets without a convex hexagon contain each point twice")
    assert all(can_be_divided(31, [g for g in hexagons if not g >> i & 1]) for i in range(31))
    print("  control: without any one of the points there is a division")


def thirty_two():
    points, w, best, _ = table32()
    d = data(32)
    assert points == [tuple(p) for p in d["points"]]
    hexagons = polygons(points, 6)
    print("32 points: %d convex hexagons, %d convex heptagons" % (len(hexagons), len(polygons(points, 7))))
    assert all(any(g >> i & 1 for g in hexagons) for i in range(32))
    for weights in (w, best):
        print("  a set without a convex hexagon has weight at most %d of %d" % (heaviest(weights, hexagons), sum(weights)))
    chosen = [(mask(s), m) for s, m in d["random_set"]]
    assert all(m > 0 and free(s, hexagons) for s, m in chosen)
    total = sum(m for _, m in chosen)
    chance = {Fraction(sum(m for s, m in chosen if s >> i & 1), total) for i in range(32)}
    print("  a random one of %d such sets contains each point with probability %s" % (len(chosen), *map(str, chance)))
    print("  control: with equal weights the largest weight is %d of 32" % heaviest([1] * 32, hexagons))


def local():
    points, _, _, u = table32()
    q = 23                                      # point 24 of the paper
    side = [43 * (y - points[q][1]) - 42 * (x - points[q][0]) for x, y in points]
    assert all(side[i] for i in range(32) if i != q)
    l, r = (sum(1 << i for i in range(32) if s * side[i] > 0) for s in (1, -1))
    assert r == mask([16, *range(26, 33)])
    hexagons, h = polygons(points, 6), mask([24, 27, 29, 30, 31, 32])
    assert [g for g in hexagons if not g & l] == [h]
    assert not [g for g in hexagons if g >> q & 1 and not g & r]
    print("(G) holds")
    others = [g for g in hexagons if g != h]
    pentagons = [g for g in polygons(points, 5) if g >> q & 1 and not g & r]
    with_q = [heaviest(u[:q] + [x] + u[q + 1:], others) for x in (0, 13)]
    print("(H) largest weights %d and %d of %d" % (*with_q, sum(u)))
    print("(I) largest weight %d" % heaviest(u, others + pentagons))
    print("  control: without the condition on pentagons it is %d" % heaviest(u, others))
    for m in (2, 3):
        arc(points, u, q, side, m)


def arc(points, u, q, side, m):
    """The theorem itself for one m: replace q by m points q + s(43, 42) + s^2(42, -43) with
    small s, compute G(p) for all points, and find the heaviest good subset."""
    big = 10 ** 25
    x, y = (c * big ** 2 for c in points[q])
    steps = [2 * i - m + 1 for i in range(m)]
    new = [(x + 43 * s * big + 42 * s * s, y + 42 * s * big - 43 * s * s) for s in steps]
    rest = [i for i in range(32) if i != q]
    old = [(points[i][0] * big ** 2, points[i][1] * big ** 2) for i in rest]
    assert all((det(k, a, b) > 0) == (det((x, y), a, b) > 0) for a, b in combinations(old, 2) for k in new)
    assert all((det(j, k, p) > 0) == (side[i] > 0) for j, k in combinations(new, 2) for i, p in zip(rest, old))
    n, largest, layers = m + 31, [1] * (m + 31), {}
    for k in range(2, m + 7):
        layers[k] = polygons(old + new, k)
        for g in layers[k]:
            largest = [k if g >> i & 1 else x for i, x in enumerate(largest)]
    assert not layers[m + 6] and max(largest) == m + 5
    assert all(largest[j] == 6 for j, i in enumerate(rest) if side[i] > 0)
    # A subset is good if it contains no polygon that is largest for one of its points.
    lost = [g for k in layers for g in layers[k] if any(g >> i & 1 and largest[i] == k for i in range(n))]
    weights = [m * u[i] for i in rest] + [26] * m
    top = heaviest(weights, lost)
    assert top * 543 <= 271 * sum(weights)
    print("m = %d: %d points, largest polygon %d, a good subset has weight at most %d of %d"
          % (m, n, m + 5, top, sum(weights)))


if __name__ == "__main__":
    thirty_one()
    thirty_two()
    local()
    print("the divisions of the last proposition")
    for case in ((16, 5), (31, 6), (32, 6)):
        four_sets(*case)
