"""What the programs in this folder share: the tables of the paper, exact geometry, and the
calls of search.cpp and of the solver CaDiCaL. Points are numbered from 0 here."""
import atexit
import re
import shutil
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEX = (HERE.parent.parent / "paper" / "main.tex").read_text()


def between(start, end):
    a = TEX.index(start)
    return TEX[a:TEX.index(end, a)]


def table32():
    """The points, and the weights w, w* and u."""
    rows = re.findall(r"^(\d+)&(\d+)&(\d+)&(\d+)&(\d+)&(\d+)\\\\", between("&$w^*$&$u$", r"\label{t32}"), re.M)
    rows = [tuple(map(int, r)) for r in rows]
    assert [r[0] for r in rows] == list(range(1, 33))
    return [r[1:3] for r in rows], [r[3] for r in rows], [r[4] for r in rows], [r[5] for r in rows]


def table31():
    text = between("$i$&$x$&$y$&$i$&$x$&$y$", r"\label{t31}").replace("$", "")
    rows = sorted(tuple(map(int, r)) for r in re.findall(r"(\d+)&(-?\d+)&(\d+)(?=&|\\\\)", text))
    assert [r[0] for r in rows] == list(range(1, 32))
    return [r[1:] for r in rows]


def det(p, q, r):
    """Positive if p, q, r turn left."""
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def hull(points):
    """The corners of the convex hull, counterclockwise."""
    points, corners = sorted(points), []
    for row in (points, points[::-1]):
        chain = []
        for p in row:
            while len(chain) > 1 and det(chain[-2], chain[-1], p) <= 0:
                chain.pop()
            chain.append(p)
        corners += chain[:-1]
    return corners


def run(command, text, codes=(0,)):
    r = subprocess.run(command, input=text, capture_output=True, text=True)
    if r.returncode not in codes:
        sys.exit("%s failed: %s" % (command[0], r.stderr))
    return r


def tool(*names):
    for name in names:
        if shutil.which(name):
            return name
    sys.exit("ERROR: this check needs %s, which is not installed" % " or ".join(names))


def search(*words):
    """Run search.cpp, which is compiled into a temporary folder."""
    text = words[-1]
    if not hasattr(search, "folder"):
        compiler = tool("c++", "g++", "clang++")
        search.folder = tempfile.TemporaryDirectory()
        atexit.register(search.folder.cleanup)
        run([compiler, "-O3", "-std=c++11", "-o", search.folder.name + "/search", str(HERE / "search.cpp")], "")
    return run([search.folder.name + "/search", *map(str, words[:-1])], text).stdout.split()


def polygons(points, k):
    """All sets of k points in convex position."""
    turns = [det(*t) for t in combinations(points, 3)]
    assert all(turns), "three points on a line"
    text = "%d %s\n" % (len(points), "".join("+" if t > 0 else "-" for t in turns))
    return [int(x, 16) for x in search("polygons", k, text)]


def problem(weights, forbidden):
    return "%d\n%s\n%s\n" % (len(weights), " ".join(map(str, weights)), "\n".join("%x" % f for f in forbidden))


def heaviest(weights, forbidden):
    return int(search("heaviest", problem(weights, forbidden))[0])


def heavy_sets(weights, forbidden, least):
    return [int(x, 16) for x in search("list", least, problem(weights, forbidden))]


def satisfiable(clauses):
    """The answer of CaDiCaL. It is not checked here."""
    clauses = list(clauses)
    lines = ["p cnf %d %d" % (max(abs(x) for c in clauses for x in c), len(clauses))]
    lines += [" ".join(map(str, c)) + " 0" for c in clauses]
    return run([tool("cadical"), "-q", "-n"], "\n".join(lines) + "\n", (10, 20)).returncode == 10


def can_be_divided(n, given):
    """Is there a colouring of n points with two colours in which no given set has one colour?
    By symmetry the first point gets the first colour."""
    sets = [[i + 1 for i in range(n) if g >> i & 1] for g in given]
    return satisfiable([[1]] + [[s * i for i in g] for g in sets for s in (1, -1)])
