"""Two sets that cannot be split: 16 points without a convex hexagon (Tarab AI), and 31
points without a convex heptagon.

    python3 halving.py

Let w be the size of the largest convex polygon. We show that every colouring with two
colours has a convex w-gon in one colour, in two ways.
1. Search. In a colouring without such a polygon the larger class has at least half of the
   points. We list all sets of this size without a convex w-gon. There is none with one more
   point, and the complement of each of them contains a convex w-gon.
2. Refutation. The formula says that every convex w-gon has points of both colours. lrat.py
   replays a proof that it cannot be satisfied.
"""
import gzip

import geometry
import lrat


def polygons(points):
    """All largest convex polygons, their size, and a proof that no larger one exists."""
    n, left = len(points), geometry.signs(points)
    assert len({x for x, _ in points}) == n
    size = geometry.largest_polygon(points)
    assert not geometry.polygons(n, left, size + 1)
    found = geometry.polygons(n, left, size)
    covered = 0
    for g in found:
        covered |= g
    assert covered == (1 << n) - 1, "a point lies on no largest polygon"
    return found, size


def free(m, given):
    return all(g & m != g for g in given)


def search(n, given):
    """All colour classes of at least n/2 points, and those whose complement is allowed."""
    half = (n + 1) // 2
    large = geometry.FreeSets(n, given).of_weight(half)
    assert all(m.bit_count() == half for m in large), "a larger class"
    everything = (1 << n) - 1
    return large, [m for m in large if free(everything ^ m, given)]


def four_classes(data, size):
    """Four classes whose convex polygons have at most size - 2 corners."""
    points, classes = data["points"], data["four_classes"]
    assert sorted(sum(classes, [])) == list(range(1, len(points) + 1))
    assert max(geometry.largest_polygon([points[i - 1] for i in c]) for c in classes) == size - 2
    print("  four classes without a convex %d-gon" % (size - 1))


def formula(n, given):
    """Variable i says that point i is red."""
    clauses = [[s * i for i in geometry.members(g)] for g in given for s in (1, -1)]
    return clauses + [[1]]                     # point 1 is red, by symmetry


def dimacs(n, clauses):
    return "p cnf %d %d\n" % (n, len(clauses)) + "".join(
        " ".join(map(str, c)) + " 0\n" for c in clauses)


def examine(name, proof):
    data = geometry.load(name)
    points = data["points"]
    n = len(points)
    given, size = polygons(points)
    print("%d points, %d convex %d-gons through every point, none larger" % (n, len(given), size))
    large, good = search(n, given)
    print("  %d sets of %d points without such a polygon, none larger" % (len(large), (n + 1) // 2))
    assert not good
    print("  none of them has an allowed complement")
    clauses = formula(n, given)
    with gzip.open(geometry.DATA / proof, "rb") as f:
        steps = lrat.replay(dict(enumerate(map(tuple, clauses), 1)), f)
    print("  refutation of %d clauses replayed, %d added clauses" % (len(clauses), steps))
    four_classes(data, size)
    return data, given, size


def main():
    data, given, _ = examine("points16.json", "points16.lrat.gz")
    # Control: without the last point the same search finds a colouring.
    rest = [g for g in given if not g >> 15]
    assert search(15, rest)[1]
    print("  control: the first 15 points alone can be split")

    data, given, _ = examine("points31.json", "points31.lrat.gz")
    for i, red in enumerate(data["red_after_deletion"], 1):
        rest = geometry.mask(j for j in range(1, 32) if j != i)
        r = geometry.mask(red) & rest
        assert free(r, given) and free(rest ^ r, given)
    print("  control: every 30 of the points can be split")
    cover = [geometry.mask(s) for s in data["half_cover"]]
    assert len(cover) == 4 and all(free(m, given) for m in cover)
    assert all(sum(m >> i & 1 for m in cover) == 2 for i in range(31))
    print("  four sets without a convex hexagon contain every point exactly twice")


if __name__ == "__main__":
    main()
