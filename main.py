import os
import sys

# Futoshiki solver: fill an N x N grid with 1..N so every row and column
# holds each number once, givens are kept, and every inequality holds.
#
# Each cell's possible values are a bitmask (bit v set <=> value v+1 is
# still possible). Propagation is queue-driven:
#   * a singleton cell removes its value from its row/column peers;
#   * an inequality a < b trims a below max(b) and b above min(a),
#     which is exact arc consistency for "<", so bounds travel through
#     chains of empty cells;
#   * rows/columns whose cells changed ("dirty" units) are scanned for
#     hidden singles: a value that fits in only one cell of the unit
#     must go there.
# Search branches on a cell with the fewest remaining values (MRV),
# ties broken by dynamic degree (open peers, inequality neighbours
# counted double), and tries the most-constraining value first (the
# value still present in the most peer domains). That combination
# keeps the search tree small on minimal-clue 8x8 puzzles, where plain
# backtracking explodes.
#
# Input: the single file in /input (T puzzles; each "N K", the grid,
# then K lines "r1 c1 r2 c2" meaning grid[r1][c1] < grid[r2][c2]).
# Output: /output/<id>.out with each solved grid, N lines of N numbers.
# With no /input (run by hand) it reads stdin and writes stdout.

_cache = {}


def _tables(n):
    t = _cache.get(n)
    if t is not None:
        return t
    m = n * n
    peers = []
    units = []
    cell_units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    for i in range(m):
        r, c = divmod(i, n)
        peers.append(tuple([r * n + cc for cc in range(n) if cc != c] +
                           [rr * n + c for rr in range(n) if rr != r]))
        cell_units.append((r, n + c))
    full = (1 << n) - 1
    # below[k]: bits of values < k; above[k]: bits of values > k
    below = tuple((1 << k) - 1 for k in range(n + 1))
    above = tuple(full & ~((1 << (k + 1)) - 1) for k in range(n))
    t = (peers, units, cell_units, full, below, above)
    _cache[n] = t
    return t


def solve(n, givens, ineqs):
    peers, units, cell_units, full, below, above = _tables(n)
    m = n * n
    greater = [[] for _ in range(m)]  # greater[i]: cells that must exceed i
    smaller = [[] for _ in range(m)]  # smaller[i]: cells that must be below i
    for a, b in ineqs:
        greater[a].append(b)
        smaller[b].append(a)
    greater = [tuple(x) for x in greater]
    smaller = [tuple(x) for x in smaller]
    nunits = 2 * n

    def propagate(dom, queue):
        inq = bytearray(m)
        dirty = bytearray(nunits)
        for i in queue:
            inq[i] = 1
            u1, u2 = cell_units[i]
            dirty[u1] = 1
            dirty[u2] = 1
        head = 0
        while True:
            while head < len(queue):
                i = queue[head]
                head += 1
                inq[i] = 0
                d = dom[i]
                if d == 0:
                    return False
                if d & (d - 1) == 0:
                    nd = ~d
                    for p in peers[i]:
                        pd = dom[p]
                        if pd & d:
                            pd &= nd
                            if pd == 0:
                                return False
                            dom[p] = pd
                            u1, u2 = cell_units[p]
                            dirty[u1] = 1
                            dirty[u2] = 1
                            if not inq[p]:
                                inq[p] = 1
                                queue.append(p)
                if greater[i]:
                    keep = above[(d & -d).bit_length() - 1]
                    for g in greater[i]:
                        gd = dom[g]
                        ng = gd & keep
                        if ng != gd:
                            if ng == 0:
                                return False
                            dom[g] = ng
                            u1, u2 = cell_units[g]
                            dirty[u1] = 1
                            dirty[u2] = 1
                            if not inq[g]:
                                inq[g] = 1
                                queue.append(g)
                if smaller[i]:
                    keep = below[d.bit_length() - 1]
                    for s in smaller[i]:
                        sd = dom[s]
                        ns = sd & keep
                        if ns != sd:
                            if ns == 0:
                                return False
                            dom[s] = ns
                            u1, u2 = cell_units[s]
                            dirty[u1] = 1
                            dirty[u2] = 1
                            if not inq[s]:
                                inq[s] = 1
                                queue.append(s)
            # Hidden singles, in dirty rows/columns only. A unit scanned
            # here can become dirty again through a perpendicular unit;
            # the outer loop rescans until queue and dirty set are empty.
            scanned = False
            for ui in range(nunits):
                if not dirty[ui]:
                    continue
                dirty[ui] = 0
                scanned = True
                unit = units[ui]
                once = 0
                twice = 0
                for i in unit:
                    d = dom[i]
                    twice |= once & d
                    once |= d
                if once != full:
                    return False
                hidden = once & ~twice
                if hidden:
                    for i in unit:
                        d = dom[i]
                        h = d & hidden
                        if h and h != d:
                            if h & (h - 1):
                                return False
                            dom[i] = h
                            u1, u2 = cell_units[i]
                            dirty[u1] = 1
                            dirty[u2] = 1
                            if not inq[i]:
                                inq[i] = 1
                                queue.append(i)
            if head >= len(queue) and not (scanned and any(dirty)):
                return True

    def search(dom):
        best_size = n + 1
        cand = []
        for i in range(m):
            sz = dom[i].bit_count()
            if 1 < sz < best_size:
                best_size = sz
                cand = [i]
            elif sz == best_size:
                cand.append(i)
        if not cand:
            return dom
        if len(cand) == 1:
            best = cand[0]
        else:
            best = cand[0]
            best_deg = -1
            for i in cand:
                deg = 0
                for p in peers[i]:
                    d = dom[p]
                    if d & (d - 1):
                        deg += 1
                for p in greater[i]:
                    d = dom[p]
                    if d & (d - 1):
                        deg += 2
                for p in smaller[i]:
                    d = dom[p]
                    if d & (d - 1):
                        deg += 2
                if deg > best_deg:
                    best_deg = deg
                    best = i
        d = dom[best]
        bits = []
        while d:
            b = d & -d
            d ^= b
            bits.append(b)
        if len(bits) > 1:
            counts = [0] * n
            cand_mask = dom[best]
            for p in peers[best]:
                pd = dom[p] & cand_mask
                while pd:
                    b = pd & -pd
                    pd ^= b
                    counts[b.bit_length() - 1] += 1
            bits.sort(key=lambda b: -counts[b.bit_length() - 1])
        for bit in bits:
            nd = dom[:]
            nd[best] = bit
            if propagate(nd, [best]):
                r = search(nd)
                if r is not None:
                    return r
        return None

    dom = [full] * m
    init = []
    seen = bytearray(m)
    for i, v in enumerate(givens):
        if v:
            dom[i] = 1 << (v - 1)
            init.append(i)
            seen[i] = 1
    for a, b in ineqs:
        if not seen[a]:
            seen[a] = 1
            init.append(a)
        if not seen[b]:
            seen[b] = 1
            init.append(b)
    if not propagate(dom, init):
        return None
    return search(dom)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = os.listdir(input_dir)
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(input_dir, name), "rb") as f:
            data = f.read()
        out_name = (name[:-3] if name.endswith(".in") else name) + ".out"
        out_path = os.path.join(output_dir, out_name)
    else:
        data = sys.stdin.buffer.read()
        out_path = None
    nums = list(map(int, data.split()))
    pos = 1
    out_lines = []
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        givens = nums[pos:pos + m]
        pos += m
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos], nums[pos + 1], nums[pos + 2], nums[pos + 3]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        dom = solve(n, givens, ineqs)
        # Every puzzle has exactly one solution, so dom is never None.
        vals = [d.bit_length() for d in dom]
        for r in range(n):
            out_lines.append(" ".join(map(str, vals[r * n:(r + 1) * n])))
    text = "\n".join(out_lines) + "\n"
    if out_path is not None:
        with open(out_path, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
