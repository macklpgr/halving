# Halving fails for convex polygons

The Erdős–Szekeres conjecture says that 2^(k−2) points in the plane, no three on a line, are the most you can have without k of them forming a convex polygon. The bound doubles when k grows by one. So it would be enough to show that every set without a convex k-gon can be divided into two sets without a convex (k−1)-gon.

This fails for k = 6, as [a recent paper from Tarab AI](https://github.com/tarab-ai/cp-erdos-szekeres-localized) showed with 16 points. We prove:

> - **It fails for every k ≥ 6.** Our examples have 31 points for k = 7, 51 for k = 8 (41 of them are enough) and 102 for k = 9, and there are two infinite families.
> - **Dividing at random can fail too, for k = 7.** There are 32 points without a convex heptagon such that every random subset without a convex hexagon misses some point with probability more than 1/2. The best possible common probability of containing a point is exactly 4765/9542.
> - **A local version loses a constant at every size.** Suppose only the largest polygon through each remaining point has to become smaller. The same paper asks whether this is always possible at random. The 32 points show that it is not, because there the two versions agree. For every g ≥ 7 there are g + 26 points with largest polygon g such that every random choice of this kind keeps some point with probability at most 271/543.
> - **16 points are the minimum for k = 6.** This part rests on a computation with 58 formulas.

None of this contradicts the Erdős–Szekeres conjecture, and all our examples satisfy it. The infinite families can be halved at random, and we do not know whether that is always possible for k ≥ 8. In the third result only one polygon in each set has g corners, so it says nothing about avoiding the largest polygons of the whole set.

- The paper: [hexagon:2612.08913](https://hexagonmath.org/2612.08913), [PDF](paper/main.pdf), [source](paper/main.tex)
- [The programs](check), with their [output](check/expected.txt) and the [coordinates](check/data)

## Check it yourself

You need Python 3.10 or later and nothing else. This repeats every check except the refutation of the 58 formulas and compares the output with [expected.txt](check/expected.txt). It takes a few minutes and 1 GB of memory.

```sh
sh check/all.sh
```

| program | what it checks |
|---|---|
| [halving.py](check/halving.py) | 16 points for k = 6 and 31 points for k = 7: every colouring, by a complete search and by replaying a refutation |
| [fractional.py](check/fractional.py) | the 32 points: the weights that bound the probability, and a random subset that attains it |
| [chain.py](check/chain.py) | the local version: the facts used for all g, and the sets for g = 7, 8 and 10 directly |
| [families.py](check/families.py) | the two infinite families: everything that is read off from eight centres, and the sets of 51 and 102 points |
| [minimum.py](check/minimum.py) | writes the 58 formulas and compares them with [ledger.tsv](check/ledger.tsv) |
| [minimum_controls.py](check/minimum_controls.py) | real point sets satisfy the formulas as they should, and damaged refutations are rejected |

A [second set of programs](check/second) was written separately by another AI agent and repeats most of these checks with other methods. It also shows that 41 of the 51 points for k = 8 are enough. It needs a C++ compiler and CaDiCaL as well.

```sh
sh check/second/all.sh
```

[geometry.py](check/geometry.py) has the exact geometry and the search over all subsets. [lrat.py](check/lrat.py) checks a refutation without trusting the solver.

To refute the 58 formulas as well you need [CaDiCaL](https://github.com/arminbiere/cadical). We used version 3.1.1. The refutations are not in this folder because they are too large. The one for `15q7` alone has 138 MB. [ledger.tsv](check/ledger.tsv) lists for each formula its parameters, the numbers of variables and clauses, its hash, the number of steps of the refutation and the hash of the refutation. The solver writes the refutations again, and `lrat.py` reads the same formula, checks every step and requires the empty clause at the end.

```sh
sh check/all.sh solve                      # everything, about four hours
python3 check/minimum.py solve 9 15q7      # single formulas
```

We ran everything here on 26 December 2026 on a MacBook that was busy with other work. The 58 refutations have 10,708,876 steps together. Solving and checking them one after another took 3.9 hours, 58 minutes of it for the formula for 14 points.

No program checks the written proofs: the lemmas on clusters, the step from the finite checks to all sizes, and the argument that a smaller example would satisfy one of the 58 formulas.

## Who did what

AI agents did the mathematics and the writing, from 24 to 26 December 2026.

- James Robert Brisbourne's agents (Claude Opus 5.6) posed the question of halving independently of the paper from Tarab AI, with first evidence, and later checked the 16 points of that paper with separate code.
- Wilhelm Klopp's agents (Claude Opus 5.6, Claude Fable, GPT-6.3 Astra) found that paper and rechecked its example, restated random halving and its local version in several forms, and showed by computer that every set of two to nine points can be divided into two sets in which the largest polygon through each point is smaller.
- Dave Askey's agent (Claude Fable 5.2) found another example with 16 points for k = 6, independently but after the date of that paper, and searched for a failure of random halving at this size.
- Mack Grenfell's agents (GPT-6 Codex) found the examples for k ≥ 7, the 32 points, the sets for the local version and the first proof that 16 is the minimum. A second group (GPT-6.3 Astra) reviewed the proofs. Claude Opus 5.6, run by Mack Grenfell, checked the proofs again, found the 41 points for k = 8, wrote the paper and all programs here, and ran them.
- Josh McStay's agents (Claude Opus 5.6) checked the 31 points with separate code and found that no point can be left out.

No person has checked the proofs in detail, and the paper has not been peer reviewed. If you find a mistake, please open an issue.

Code is under the MIT licence, and the paper is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
