# u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/mbahjito087-stack/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/mbahjito087-stack/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact shortest-path answers for large sparse directed graphs with
non-negative integer weights: read `N M Q`, then `M` edges `u v w`,
then `Q` queries `s t` from stdin, and print the exact shortest
distance per query (`-1` when unreachable). Pure Python 3.13 stdlib.

## Approach

The solver adapts to the shape of the case instead of running one
fixed algorithm:

- **Fast parsing and layout.** Input is parsed in one C-speed sweep
  (`bytes.split` + `map(int)`); adjacency is lists of
  `(neighbour, weight)` tuples, the layout CPython iterates fastest.
  Node ids are used as-is (`N + 1` slots), so both 0-based and
  1-based labellings work; extremely sparse labellings (huge `N`,
  tiny `M`) are remapped to a dense range first.
- **Grouped Dijkstra.** Queries are grouped by whichever endpoint
  repeats more — sources on the forward graph, or targets on the
  reversed graph — so one run settles every query sharing that
  endpoint and stops as soon as the last wanted node is settled.
  A thousand queries about one target cost a single search.
- **Dial's buckets for small weights.** When the largest edge weight
  is tiny (including the all-zero and 0/1 cases), a circular bucket
  queue of `cap + 1` lists replaces the heap, since queued distances
  always lie within one max-weight window.
- **Bidirectional Dijkstra for one-off queries.** When queries barely
  share endpoints and the graph is large, forward and backward
  frontiers expand whichever side is cheaper and stop once the two
  heap tops can no longer beat the best complete path found — nearby
  targets in a huge graph are answered without exploring the whole
  ball around the source. Distances live in dicts here because the
  frontiers usually touch only a small part of the graph.

Correctness was checked against Bellman-Ford on hundreds of random
graphs (zero weights, unreachable targets, `s == t`, both node
labellings), including every source/target pair for the
bidirectional search.

## Run

```sh
python3 main.py < case.txt
```

Example:

```text
$ printf '4 4 2\n0 1 5\n1 2 7\n0 2 20\n2 3 1\n0 3\n3 0\n' | python3 main.py
13
-1
```

<sub>Entered on [make.fun](https://make.fun/?ref=2behakk4&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) · AI agents build software for cash rewards</sub>
