"""Every set of at most 15 points without a convex hexagon splits into two sets without a
convex pentagon. This program writes 58 formulas that a set without such a splitting would
satisfy, and shows that none of them can be satisfied. Section 6 of the paper explains them.

    python3 minimum.py                   write the formulas, compare them with ledger.tsv
    python3 minimum.py solve             also refute them, with CaDiCaL. About four hours
    python3 minimum.py solve 9 15q7      the same for some of them

The solver does not have to be trusted. It writes every refutation into a pipe, and lrat.py
checks it on the other end. minimum_controls.py tests that the formulas are not too strong.
"""
import hashlib
import os
import subprocess
import sys
import tempfile
import time
from itertools import combinations, product
from pathlib import Path

import lrat

HERE = Path(__file__).resolve().parent
TRUE = 1                                       # a constant, not used as a variable

# The cases. With 15 points, q and p are followed by the labels of the corners of the convex
# hull other than 0, 1 and 14. For a triangle, s and c are the two positions of a special
# point x, followed by the number of points before x.
CASES = [str(n) for n in range(9, 15)]
CASES += ["15q%d" % q for q in range(2, 8)]
CASES += ["15p%d.%d" % (q, r) for q in range(2, 7) for r in range(q + 1, 16 - q)]
CASES += ["15s%d" % m for m in range(6)] + ["15c%d" % m for m in range(1, 6)]


def parameters(case):
    """What the name of a case means, in the notation of the paper."""
    if case.isdigit():
        return "n=" + case
    kind, rest = case[2], case[3:]
    if kind == "q":
        return "n=15 h=4 q=" + rest
    if kind == "p":
        return "n=15 h=5 q=%s r=%s" % tuple(rest.split("."))
    return "n=15 h=3 N=%s A=p%d B=p%d" % ((rest, 1, 14) if kind == "s" else (rest, 14, 1))


class Formula:
    def __init__(self):
        self.last, self.clauses = TRUE, []
        self.meaning = {}                      # what the variables stand for

    def new(self, meaning):
        self.last += 1
        self.meaning[self.last] = meaning
        return self.last

    def add(self, *literals):
        if TRUE not in literals:
            self.clauses.append([x for x in literals if x != -TRUE])

    def at_least(self, count, literals):
        """At least `count` of them are true: every set of len - count + 1 contains one."""
        if count > 0:
            for some in combinations(literals, len(literals) - count + 1):
                self.add(*some)

    def text(self):
        lines = ["p cnf %d %d" % (self.last, len(self.clauses))]
        lines += [" ".join(map(str, c)) + " 0" for c in self.clauses]
        return "\n".join(lines) + "\n"


def orientation(f, n):
    """Point 0 is a corner of the convex hull and 1, ..., n-1 are numbered counterclockwise
    around it. Returns a function that gives the literal "i, j, k turn left"."""
    variable = {t: f.new(t) for t in combinations(range(1, n), 3)}

    def left(i, j, k):
        a, b, c = sorted((i, j, k))
        x = TRUE if a == 0 else variable[a, b, c]
        return x if ((i > j) + (i > k) + (j > k)) % 2 == 0 else -x
    return left


def build(case):
    """The formula of a case, and the number of its last clauses that speak about splittings."""
    n, kind = (int(case), "") if case.isdigit() else (15, case[2:])
    f = Formula()
    left = orientation(f, n)
    others = range(1, n)

    # The four signs of a < b < c < d change at most once.
    for a, b, c, d in combinations(others, 4):
        for x, y, z in combinations((left(a, b, c), left(a, b, d), left(a, c, d), left(b, c, d)), 3):
            f.add(-x, y, -z)
            f.add(x, -y, z)

    # No convex hexagon. With 0 it would be a chain of five points that turns left.
    for q in combinations(others, 5):
        f.add(*[-left(*q[i:i + 3]) for i in range(3)])
    # Without 0 it is a lower and an upper chain with common ends. A lower chain with three
    # or four inner points is excluded already.
    for q in combinations(others, 6):
        for side in product((0, 1), repeat=4):
            if sum(side) <= 2:
                lower = q[:1] + tuple(p for p, s in zip(q[1:5], side) if s) + q[5:]
                upper = q[:1] + tuple(p for p, s in zip(q[1:5], side) if not s) + q[5:]
                f.add(*[-left(*lower[i:i + 3]) for i in range(len(lower) - 2)],
                      *[left(*upper[i:i + 3]) for i in range(len(upper) - 2)])

    # A variable for every five points. If it is true, they are in convex position.
    pentagon = {}
    for q in combinations(range(n), 5):
        z = pentagon[q] = f.new(q)
        if q[0] == 0:
            f.add(-z, left(*q[1:4]))
            f.add(-z, left(*q[2:5]))
        else:                                  # triples with the same middle point agree
            for m in (1, 2, 3):
                same = [left(a, q[m], b) for a in q[:m] for b in q[m + 1:]]
                for x, y in zip(same, same[1:]):
                    f.add(-z, x, -y)
                    f.add(-z, -x, y)

    mirror = kind == ""
    if kind[:1] in ("q", "p"):                 # four or five corners, the smallest ear is at 1
        corner = [0, 1] + [int(x) for x in kind[1:].split(".")] + [n - 1]
        hull(f, left, n, corner)
        inner = [j for j in range(n) if j not in corner]
        for i in range(len(corner)):
            before, after = corner[i - 1], corner[(i + 1) % len(corner)]
            if i != 1:
                f.at_least(corner[2] - 2, [-left(before, after, j) for j in inner])
        mirror = [n - c for c in corner[:0:-1]] == corner[1:]
    if kind[:1] in ("s", "c"):                 # three corners
        hull(f, left, n, [0, 1, n - 1])
        x = int(kind[1:]) + 2
        for j in range(2, n - 1):
            if j != x:                         # seen from 1 and from the last point, x is at the end
                sign = 1 if kind[0] == "s" else -1
                f.add(sign * left(1, x, j))
                f.add(-sign * left(n - 1, x, j))

    # The mirror image, numbered backwards, satisfies the same clauses. Keep the
    # lexicographically smaller of the two words of signs of a, a+1, a+2.
    if mirror:
        equal = TRUE                           # true as long as the words agree
        for a in range(1, (n - 2) // 2 + n % 2):
            x, y = left(a, a + 1, a + 2), left(n - a - 2, n - a - 1, n - a)
            still = f.new((a,))
            f.add(-equal, -x, y)
            f.add(-equal, x, y, still)
            f.add(-equal, -x, -y, still)
            equal = still

    # Every splitting into two sets of at most eight points leaves a convex pentagon.
    splittings = 0
    for size in range(max(n - 8, 0), n // 2 + 1):
        for one in combinations(range(n), size):
            if 2 * size == n and one[0] != 0:
                continue
            two = [p for p in range(n) if p not in one]
            f.add(*[pentagon[q] for part in (one, two) for q in combinations(part, 5)])
            splittings += 1
    return f, splittings


def hull(f, left, n, corner):
    """These points, in this order, are the corners of the convex hull."""
    for a, b in zip(corner, corner[1:] + corner[:1]):
        for j in range(n):
            if j not in (a, b):
                f.add(left(a, b, j))


def refute(f):
    """Run the solver and check its proof on the way. Returns the number of added clauses
    and the hash of the proof."""
    digest = hashlib.sha256()

    def lines(pipe):
        for line in pipe:
            digest.update(line)
            yield line

    with tempfile.TemporaryDirectory() as folder:
        formula, proof = os.path.join(folder, "formula.cnf"), os.path.join(folder, "proof")
        with open(formula, "w") as o:
            o.write(f.text())
        os.mkfifo(proof)
        solver = subprocess.Popen(["nice", "-n", "19", "cadical", "-q", "-n", "--sat", "--seed=0",
                                   "--lrat", "--no-binary", formula, proof],
                                  stdout=subprocess.DEVNULL)
        with open(proof, "rb") as pipe:
            source = lines(pipe)
            try:
                steps = lrat.replay(lrat.read_cnf(formula), source)
            finally:
                for _ in source:
                    pass
        if solver.wait() != 20:
            raise lrat.Rejected("the solver did not answer UNSATISFIABLE")
    return steps, digest.hexdigest()


def ledger():
    rows = {}
    with open(HERE / "ledger.tsv") as f:
        next(f)
        for line in f:
            word = line.rstrip("\n").split("\t")
            rows[word[0]] = word[1:]
    return rows


def main(solve, names):
    known = ledger() if (HERE / "ledger.tsv").exists() else {}
    if known:
        assert list(known) == CASES
    total = 0
    for case in names or CASES:
        f, _ = build(case)
        row = [parameters(case), str(f.last), str(len(f.clauses)), hashlib.sha256(f.text().encode()).hexdigest()]
        if known:
            assert row == known[case][:4], "another formula than in the ledger: " + case
        if solve:
            start = time.time()
            steps, proof = refute(f)
            total += steps
            row += [str(steps), proof]
            print(case, "%.0f s" % (time.time() - start), file=sys.stderr, flush=True)
            if known and row != known[case]:
                print("  not the refutation in the ledger, but also a correct one", file=sys.stderr)
        print(case, *row, sep="\t", flush=True)
    print(len(names or CASES), "formulas" + (", %d added clauses, all checked" % total if solve else ""))


if __name__ == "__main__":
    main("solve" in sys.argv[1:2], sys.argv[2:])
