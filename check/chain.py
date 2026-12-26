"""The local form of halving loses a constant at every level.

    python3 chain.py

In the 32 points, point 24 is replaced by m points on a very short and flat arc in the
direction (43, 42) that turns right. The program checks the facts about the 32 points that
the paper uses for all m at once. Then it builds the sets for some m and tests the claims
about them directly from the coordinates. For m = 2 it also repeats the last step of the
proof without the shortcuts in the paper.
"""
import geometry
from halving import polygons

Q = 24
DIRECTION = (43, 42)
ONLY = {24, 27, 29, 30, 31, 32}


def sides(points, direction=DIRECTION):
    """The points to the right and to the left of the line through point 24."""
    x, y = points[Q - 1]
    ahead = (x + direction[0], y + direction[1])
    t = {i: geometry.turn((x, y), ahead, p) for i, p in enumerate(points, 1) if i != Q}
    assert all(t.values())
    return {i for i in t if t[i] < 0}, {i for i in t if t[i] > 0}


def facts(points, weight):
    given, size = polygons(points)
    right, left = sides(points)
    print("right of the line:", sorted(right))
    r, q = geometry.mask(right), 1 << (Q - 1)
    l = geometry.mask(left)
    assert [set(geometry.members(g)) for g in given if not g & l] == [ONLY]
    print("only one convex hexagon has no point on the left:", sorted(ONLY))
    assert not any(g & q and not g & r for g in given)
    print("no convex hexagon consists of point 24 and points on the left")

    others = [g for g in given if g & l]
    pentagons = [g for g in geometry.polygons(32, geometry.signs(points), 5) if g & q and not g & r]
    print(len(pentagons), "convex pentagons consist of point 24 and points on the left")
    total = sum(weight)
    assert weight[Q - 1] % 2 == 0
    light = list(weight)
    light[Q - 1] //= 2
    one = geometry.FreeSets(32, others, light).heaviest()
    two = geometry.FreeSets(32, others + pentagons, weight).heaviest()
    print("total weight %d, at most %d with one point of the arc, at most %d with more"
          % (total, one, two))
    assert 2 * max(one, two) < total
    # Control: without the condition on pentagons the bound is false.
    assert 2 * geometry.FreeSets(32, others, weight).heaviest() > total
    print("control: without the condition on pentagons the second bound fails")
    return max(one, two), total


def build(points, m):
    """Point 24 becomes m points. The new ones get the numbers 24, 33, 34, ..."""
    big = 10 ** 20 * m
    u, v = DIRECTION
    new = [(big * big * x, big * big * y) for x, y in points]
    x, y = new[Q - 1]
    arc = [(x + big * s * u + s * s * v, y + big * s * v - s * s * u) for s in range(1, m + 1)]
    new[Q - 1] = arc[0]
    return new + arc[1:], [Q] + list(range(33, 32 + m))


def direct(points, weight, m, bound):
    new, arc = build(points, m)
    n, left = len(new), geometry.signs(new)
    _, b = sides(points)
    top = geometry.largest_polygon(new)
    assert top == m + 5
    size = [0] * (n + 1)
    layers = {}
    for k in range(4, top + 1):
        layers[k] = geometry.polygons(n, left, k)
        for g in layers[k]:
            for i in geometry.members(g):
                size[i] = k
    assert len(layers[top]) == 1
    assert set(geometry.members(layers[top][0])) == ONLY | set(arc)
    assert all(size[i] == 6 for i in b) and all(size[i] == top for i in arc)
    print("m = %d: %d points, one largest polygon with %d corners, 6 for all points on the left"
          % (m, n, top))
    if m == 2:
        # All sets that a good subset must not contain, straight from the definition.
        given = [g for k in layers for g in layers[k] if any(size[i] == k for i in geometry.members(g))]
        double = [2 * w for w in weight] + [weight[Q - 1]]
        double[Q - 1] = weight[Q - 1]
        heaviest = geometry.FreeSets(n, given, double).heaviest()
        print("       good subsets weigh at most %d of %d" % (heaviest, sum(double)))
        assert heaviest <= 2 * bound and 2 * heaviest < sum(double)


def main():
    data = geometry.load("points32.json")
    points, weight = data["points"], data["chain_weights"]
    bound, _ = facts(points, weight)
    for m in (2, 3, 5):
        direct(points, weight, m, bound)


if __name__ == "__main__":
    main()
