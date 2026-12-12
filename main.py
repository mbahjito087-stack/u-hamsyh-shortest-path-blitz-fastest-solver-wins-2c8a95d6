#!/usr/bin/env python3
"""Exact shortest-path answers for sparse directed graphs.

The input is one case: ``N M Q``, then ``M`` directed edges ``u v w``
with non-negative integer weights, then ``Q`` queries ``s t``.  One
answer is printed per query: the exact shortest distance, or ``-1``
when the target cannot be reached.

Strategy
--------
Parsing is done in one C-speed sweep (``bytes.split`` + ``map(int)``)
and adjacency is stored as lists of ``(neighbour, weight)`` tuples,
which is the layout CPython iterates fastest.

Queries are grouped by whichever endpoint repeats more -- sources on
the forward graph, or targets on the reversed graph -- so a single
Dijkstra run settles every query sharing that endpoint, stopping as
soon as the last wanted node is popped from the heap.  When the
largest edge weight is tiny, Dial's bucket queue replaces the heap:
queued distances always lie within one max-weight window, so a small
circular array of buckets gives O(1) pushes and pops (this also
covers the all-zero and 0/1-weight cases).  When almost every query
has its own endpoints and the graph is large, a one-directional run
would explore the whole ball around the source even for a nearby
target, so those queries are answered with bidirectional Dijkstra
instead: two frontiers (forward from ``s``, backward from ``t`` over
reversed edges) expand whichever side currently has the smaller heap
top, and the search stops once the two tops can no longer beat the
best complete path seen so far.
"""

import sys
from heapq import heappop, heappush

INF = 10 ** 30


def dijkstra(adj, source, targets, size):
    """Distances from ``source`` to every node in ``targets``.

    ``targets`` is a set; the search stops early once all of them have
    been settled (popped with their final distance).  Returns the full
    distance list, with INF for unreached nodes.
    """
    dist = [INF] * size
    dist[source] = 0
    heap = [(0, source)]
    remaining = len(targets)
    pop = heappop
    push = heappush
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        if u in targets:
            remaining -= 1
            if remaining == 0:
                break
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd, v))
    return dist


def dial(adj, source, targets, size, cap):
    """Dijkstra with a circular bucket queue for small integer weights.

    ``cap`` is the largest edge weight.  Every queued distance lies in
    ``[current, current + cap]``, so ``cap + 1`` buckets suffice and
    each push/pop is a plain list operation.  Same contract as
    :func:`dijkstra`.
    """
    dist = [INF] * size
    dist[source] = 0
    buckets = [[] for _ in range(cap + 1)]
    buckets[0].append(source)
    remaining = len(targets)
    queued = 1
    current = 0
    slot = 0
    while queued:
        bucket = buckets[slot]
        if not bucket:
            current += 1
            slot += 1
            if slot > cap:
                slot = 0
            continue
        u = bucket.pop()
        queued -= 1
        if dist[u] != current:
            continue
        if u in targets:
            remaining -= 1
            if remaining == 0:
                break
        for v, w in adj[u]:
            nd = current + w
            if nd < dist[v]:
                dist[v] = nd
                j = slot + w
                if j > cap:
                    j -= cap + 1
                buckets[j].append(v)
                queued += 1
    return dist


def bidirectional(adj, radj, source, target):
    """Exact distance source -> target, or -1 when unreachable.

    Distances live in dicts because the two frontiers usually touch
    only a small part of a large graph; allocating full arrays per
    query would cost more than the search itself.
    """
    if source == target:
        return 0
    dist_f = {source: 0}
    dist_b = {target: 0}
    heap_f = [(0, source)]
    heap_b = [(0, target)]
    best = INF
    pop = heappop
    push = heappush
    get_f = dist_f.get
    get_b = dist_b.get
    while heap_f and heap_b:
        # Neither frontier can produce a path shorter than the sum of
        # its two cheapest unsettled entries; once that sum reaches
        # the best complete path found, that path is optimal.  (A
        # stale heap top only makes the sum smaller, never unsafe.)
        if heap_f[0][0] + heap_b[0][0] >= best:
            break
        if heap_f[0][0] <= heap_b[0][0]:
            d, u = pop(heap_f)
            if d != get_f(u):
                continue
            other = get_b(u)
            if other is not None and d + other < best:
                best = d + other
            for v, w in adj[u]:
                nd = d + w
                if nd < get_f(v, INF):
                    dist_f[v] = nd
                    push(heap_f, (nd, v))
                    other = get_b(v)
                    if other is not None and nd + other < best:
                        best = nd + other
        else:
            d, u = pop(heap_b)
            if d != get_b(u):
                continue
            other = get_f(u)
            if other is not None and d + other < best:
                best = d + other
            for v, w in radj[u]:
                nd = d + w
                if nd < get_b(v, INF):
                    dist_b[v] = nd
                    push(heap_b, (nd, v))
                    other = get_f(v)
                    if other is not None and nd + other < best:
                        best = nd + other
    return best if best < INF else -1


def build_graph(nums, edge_count, size, need_forward, need_reverse):
    """Adjacency (and optionally reversed adjacency) from flat ints.

    Edges start at ``nums[3]`` as consecutive ``u v w`` triples.  Node
    ids are used as-is: ``size`` is ``N + 1`` so both 0-based and
    1-based labellings index safely.
    """
    adj = [[] for _ in range(size)] if need_forward else None
    radj = [[] for _ in range(size)] if need_reverse else None
    stop = 3 + 3 * edge_count
    if need_forward and need_reverse:
        for i in range(3, stop, 3):
            u = nums[i]
            v = nums[i + 1]
            w = nums[i + 2]
            adj[u].append((v, w))
            radj[v].append((u, w))
    elif need_forward:
        for i in range(3, stop, 3):
            adj[nums[i]].append((nums[i + 1], nums[i + 2]))
    else:
        for i in range(3, stop, 3):
            radj[nums[i + 1]].append((nums[i], nums[i + 2]))
    return adj, radj


def solve() -> None:
    data = sys.stdin.buffer.read()
    if not data:
        return
    nums = list(map(int, data.split()))
    if len(nums) < 3:
        return
    n, m, q = nums[0], nums[1], nums[2]
    size = n + 1

    # Collect queries, answering trivial s == t on the spot and
    # remembering where each remaining answer belongs.
    answers = [0] * q
    pending = []  # (source, target, answer_index)
    base = 3 + 3 * m
    for k in range(q):
        s = nums[base + 2 * k]
        t = nums[base + 2 * k + 1]
        if s != t:
            pending.append((s, t, k))
    if not pending:
        sys.stdout.write("\n".join(map(str, answers)))
        if q:
            sys.stdout.write("\n")
        return

    if n > 2000000 and n > 8 * (m + q):
        # Extremely sparse labelling: most ids never appear, so
        # allocating one adjacency list per id would dwarf the actual
        # graph.  Remap the ids that do appear to a dense range.
        ids = set(nums[3:3 + 3 * m:3])
        ids.update(nums[4:3 + 3 * m:3])
        for s, t, _ in pending:
            ids.add(s)
            ids.add(t)
        remap = {node: i for i, node in enumerate(ids)}
        size = len(remap)
        for i in range(3, 3 + 3 * m, 3):
            nums[i] = remap[nums[i]]
            nums[i + 1] = remap[nums[i + 1]]
        pending = [(remap[s], remap[t], k) for s, t, k in pending]

    sources = {s for s, _, _ in pending}
    targets = {t for _, t, _ in pending}
    # Grouping by the rarer endpoint needs the fewest runs: many
    # sources asking about one target are one run on the reversed
    # graph.  Bidirectional search pays for building both graphs, so
    # it is only chosen when queries barely share either endpoint and
    # the graph is big enough for the smaller search ball to matter.
    fewest_runs = min(len(sources), len(targets))
    use_bidirectional = len(pending) < 3 * fewest_runs and m > 30000

    if use_bidirectional:
        adj, radj = build_graph(nums, m, size, True, True)
        del nums
        seen = {}
        for s, t, k in pending:
            key = (s, t)
            ans = seen.get(key)
            if ans is None:
                ans = bidirectional(adj, radj, s, t)
                seen[key] = ans
            answers[k] = ans
    else:
        # Largest weight decides heap vs buckets.  Slicing the weight
        # column and taking max() is a C-speed scan, cheap next to the
        # search it can speed up several-fold when weights are small.
        cap = max(nums[5:3 + 3 * m:3], default=0) if m else 0
        use_dial = cap <= 1 or (cap <= 16 and m >= 4 * max(size, 1))
        flip = len(targets) < len(sources)
        adj, radj = build_graph(nums, m, size, not flip, flip)
        del nums
        graph = radj if flip else adj
        grouped = {}
        for s, t, k in pending:
            if flip:
                grouped.setdefault(t, []).append((s, k))
            else:
                grouped.setdefault(s, []).append((t, k))
        for start, asked in grouped.items():
            wanted = {node for node, _ in asked}
            if use_dial:
                dist = dial(graph, start, wanted, size, cap)
            else:
                dist = dijkstra(graph, start, wanted, size)
            for node, k in asked:
                d = dist[node]
                answers[k] = d if d < INF else -1

    sys.stdout.write("\n".join(map(str, answers)))
    sys.stdout.write("\n")


if __name__ == "__main__":
    solve()
