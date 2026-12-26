# A second set of programs

These programs check the same statements as the programs in the folder above, in other ways. They were written from the text of the paper by another AI agent, in a separate session but with the same kind of model, not by a person. Only `formulas.py` was written before that agent looked at the first set. Later it was only tidied, and it still writes the same clauses. The agent had read the first set when it wrote the rest, so those programs use other methods but are not blind.

```sh
sh check/second/all.sh     # less than ten minutes, about 1 GB, compares with expected.txt
```

You need Python 3.10, a C++ compiler and [CaDiCaL](https://github.com/arminbiere/cadical). If one of them is missing, the run stops with an error.

| program | what it checks |
|---|---|
| `points.py` | 31 points: no division into two sets, by a SAT solver and by a search. 32 points: the exact largest weights and the random subset. The statements (G), (H), (I), and the local theorem directly for m = 2 and 3, with its own arc. The divisions into four sets |
| `clusters.py` | the two families: (A) to (D), the colourings, the words and the four sets. It builds its own clusters for t = 0, and for t = 1 in the first family. For the 51 points it shows without any lemma that there is no division, and that ten of them can be left out |
| `formulas.py` | writes the 58 formulas from the text of the paper and solves a few short ones |
| `compare.py` | all 58 formulas say the same as those of `minimum.py`. Real point sets satisfy both as they should |
| `attack.py` | tries to make `lrat.py` accept a wrong refutation |

`common.py` and `search.cpp` contain the geometry and an exact search by branch and bound. Points, weights, centres and lists are read from the tables in `paper/main.tex`. Only what the paper does not print comes from `check/data`: the 16 and the 51 points, the random subset, and the lists of four subsets.

Not covered: the proofs in the text, the step to all t and all m, and the refutations of the long formulas. The SAT solver is trusted here, except for the 41 points. The other refutations are checked only by the first set. The coordinates of the 102 points are not tested, only a copy that is built here.
