"""Check a refutation in LRAT format without trusting the solver.

    python3 lrat.py formula.cnf proof.lrat        (.gz files are read as well)

Every added clause comes with hints. Assume that all its literals are false and go through
the hinted clauses in order. Each of them must have exactly one literal that is not yet
false, which then becomes true, until one hinted clause has only false literals. Then the
added clause follows from the clauses before it. The formula is unsatisfiable if the empty
clause can be added.
"""
import gzip
import sys


class Rejected(Exception):
    pass


def read_cnf(path):
    """The clauses of a DIMACS file, numbered from 1."""
    clauses, header = {}, None
    with (gzip.open if str(path).endswith(".gz") else open)(path, "rt") as f:
        for line in f:
            word = line.split()
            if not word or word[0] == "c":
                continue
            if word[0] == "p":
                header = int(word[3])
                continue
            literals = [int(w) for w in word]
            if literals[-1] != 0 or 0 in literals[:-1]:
                raise Rejected("a clause does not end with its only 0")
            clauses[len(clauses) + 1] = tuple(literals[:-1])
    if header != len(clauses):
        raise Rejected("the header gives another number of clauses")
    return clauses


def replay(clauses, lines):
    """Follow the proof. Return the number of added clauses, or raise Rejected.
    The dictionary `clauses` is changed on the way."""
    added = 0
    for line in lines:
        word = line.split()
        if not word:
            continue
        if word[1] in ("d", b"d"):
            for w in word[2:-1]:
                clauses.pop(int(w), None)
            continue
        number = [int(w) for w in word]
        end = number.index(0, 1)
        new, hints = number[1:end], number[end + 1:-1]
        if number[-1] != 0 or number[0] in clauses:
            raise Rejected("malformed line")
        false = set(new)                       # a literal in this set is false
        for h in hints:
            if h not in clauses:
                raise Rejected("a hint is not a clause")
            free = [x for x in clauses[h] if x not in false]
            if not free:
                break
            if len(free) > 1:
                raise Rejected("a hinted clause is not unit")
            false.add(-free[0])
        else:
            raise Rejected("no contradiction")
        added += 1
        if not new:
            return added
        clauses[number[0]] = tuple(new)
    raise Rejected("the empty clause is missing")


def main(formula, proof):
    clauses = read_cnf(formula)
    size = len(clauses)
    with (gzip.open if proof.endswith(".gz") else open)(proof, "rb") as f:
        steps = replay(clauses, f)
    print("unsatisfiable:", size, "clauses,", steps, "added clauses, all checked")


if __name__ == "__main__":
    main(*sys.argv[1:])
