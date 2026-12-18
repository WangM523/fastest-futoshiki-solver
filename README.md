# fastest-futoshiki-solver

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/WangM523/fastest-futoshiki-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/WangM523/fastest-futoshiki-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Entry for the make.fun bounty "Futoshiki Blitz: Fastest Inequality Grid Solver".

`main.py` (Python 3.13, standard library only) reads a batch of Futoshiki
puzzles from the single file in `/input` and writes the solved grids to
`/output/<id>.out`. Run by hand with no `/input`, it reads stdin and
writes stdout instead.

Input: line 1 is `T` (1-32 puzzles). Each puzzle is `N K` (grid size
4-8, number of inequalities), then N lines of N integers (0 = empty,
1..N = given), then K lines `r1 c1 r2 c2` meaning the number at
(r1, c1) is less than the number at (r2, c2). Output: each solved grid,
N lines of N space-separated numbers, in input order.

## How it is fast

- Each cell's possible values are a bitmask; propagation is queue-driven.
- A singleton cell removes its value from its row/column peers.
- Each inequality `a < b` trims `a` below `max(b)` and `b` above
  `min(a)` — exact arc consistency for `<`, so bounds travel through
  chains of empty cells instead of only checking filled neighbours.
- Rows/columns whose cells changed are scanned for hidden singles
  (a value that fits in only one cell of the unit must go there);
  untouched units are not rescanned.
- Search branches on a fewest-values cell (MRV), ties broken by dynamic
  degree (open peers, inequality neighbours counted double), trying the
  most-constraining value first. On minimal-clue 8x8 puzzles this keeps
  the search tree tiny where plain backtracking explodes.

## Run it

```sh
python3 -P -s main.py < sample.txt
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>
