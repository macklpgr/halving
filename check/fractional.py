"""32 points without a convex heptagon that cannot be halved at random.

    python3 fractional.py

Every point lies on a convex hexagon, so a random subset has to avoid all convex hexagons.
1. Weights of total 967, for which a subset without a convex hexagon weighs at most 483.
   So such a random subset cannot contain every point with probability 1/2 or more.
2. Weights of total 9542, for which such a subset weighs at most 4765, and a random subset
   that contains every point with probability 4765/9542. So this is the exact optimum.
The largest weight is found by an exhaustive search, see FreeSets in geometry.py.
"""
from fractions import Fraction

import geometry
from halving import four_classes, free, polygons


def main():
    data = geometry.load("points32.json")
    given, size = polygons(data["points"])
    print("32 points, %d convex %d-gons through every point, none larger" % (len(given), size))
    assert size == 6

    for name in ("weights", "best_weights"):
        weight = data[name]
        assert len(weight) == 32 and min(weight) > 0
        sets = geometry.FreeSets(32, given, weight)
        heaviest = sets.heaviest()
        print("  weights of total %d: a set without a convex hexagon weighs at most %d"
              % (sum(weight), heaviest))
        assert 2 * heaviest < sum(weight)
        assert sets.of_weight(heaviest) and not sets.of_weight(heaviest + 1)
        bound = Fraction(heaviest, sum(weight))
        del sets

    mass = sum(m for _, m in data["random_set"])
    for numbers, m in data["random_set"]:
        assert m > 0 and free(geometry.mask(numbers), given)
    chance = {Fraction(sum(m for s, m in data["random_set"] if i in s), mass) for i in range(1, 33)}
    assert chance == {bound}
    print("  a random choice between %d such sets contains every point with probability %s"
          % (len(data["random_set"]), bound))

    four_classes(data, size)

    # Control: one more point in one of these sets, and the test finds a hexagon.
    numbers = data["random_set"][0][0]
    more = next(i for i in range(1, 33) if i not in numbers
                and not free(geometry.mask(numbers + [i]), given))
    print("  control: with point %d as well, the first of them contains a convex hexagon" % more)
    # Control: other weights prove nothing.
    assert geometry.FreeSets(32, given).heaviest() == 16
    print("  control: with equal weights the largest such set has 16 points, exactly half")


if __name__ == "__main__":
    main()
