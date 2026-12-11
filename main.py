"""Exact 0/1 knapsack solver, Python 3.13, standard library only.

Contract (kit RULES.txt): read the batch from /input/<id>.in, write one
optimal integer per case to /output/<id>.out; stdin/stdout fallback when
no /input directory is present. Weights are >= 1, values >= 0,
0 <= W <= 10**18. Every case meets at least one of four bounds:
n*W <= 2_000_000, n*total_value <= 2_000_000, n <= 30, or every usable
item fits. The solver dispatches on exactly those bounds, so every
path below is exact and every case has a fast path.

Speed design: parse once with map(int, ...split()); filter usable
items in one pass; for tiny capacities collapse duplicate weights to
their best few values before any DP; do the DP work with packed
bigint lanes (one big-int operation per item instead of one Python
operation per capacity), which is what makes the many-item / tiny-W
cases cheap.
"""

import math
import os
import sys
from bisect import bisect_right

_PACKED_CACHE = {}


def _weight_dp(pairs, cap, vtot):
    """Max value per capacity, packed one lane per capacity in a bigint.

    Lane width holds the largest reachable value plus a guard bit, so
    a lane can never carry or borrow into its neighbour. For each
    item, `cand` is the old state with v added to every lane and then
    shifted up by w lanes; the lane-wise maximum of old and cand is
    taken with the guard-bit trick. The width leaves two spare bits
    above the largest total value: one for the guard, one so that
    adding one more item's value can never set the guard bit itself
    and borrow across lanes.
    """
    width = vtot.bit_length() + 2
    if width < 3:
        width = 3
    key = (cap, width)
    ent = _PACKED_CACHE.get(key)
    if ent is None:
        full = (1 << ((cap + 1) * width)) - 1
        ones = full // ((1 << width) - 1)
        guard = ones << (width - 1)
        ent = (full, ones, guard, (1 << width) - 1, width - 1)
        _PACKED_CACHE[key] = ent
    full, ones, guard, field, top = ent
    state = 0
    for w, v in pairs:
        cand = ((state + v * ones) << (w * width)) & full
        mark = ((state | guard) - cand) & guard
        keep = (mark >> top) * field
        state = cand ^ ((state ^ cand) & keep)
    return (state >> (cap * width)) & field


def _value_dp(pairs, cap, vtot):
    """Min weight per value, packed one lane per value in a bigint.

    Lanes start at cap+1 (unreachable); each item shifts the state by
    its value and adds its weight lane-wise, taking the lane-wise
    minimum. The answer is the largest value whose lane fits cap.
    The width must clear unreachable plus one more item's weight, so
    the per-item addition can never set a lane's guard bit.
    """
    unreachable = cap + 1
    maxw = 0
    for w, _ in pairs:
        if w > maxw:
            maxw = w
    width = (unreachable + maxw).bit_length() + 1
    full = (1 << ((vtot + 1) * width)) - 1
    ones = full // ((1 << width) - 1)
    guard = ones << (width - 1)
    field = (1 << width) - 1
    state = unreachable * ones - unreachable
    low_cache = {}
    for w, v in pairs:
        low = low_cache.get(v)
        if low is None:
            low = unreachable * (((1 << (v * width)) - 1) // field)
            low_cache[v] = low
        cand = (((state + w * ones) << (v * width)) & full) | low
        mark = ((cand | guard) - state) & guard
        keep = (mark >> (width - 1)) * field
        state = cand ^ ((state ^ cand) & keep)
    fits = (cap * ones + guard - state) & guard
    return (fits.bit_length() - 1) // width if fits else 0


def _mitm(pairs, cap):
    """Meet in the middle for n <= 30: enumerate both halves, prune
    the second to its Pareto frontier, bisect it for every subset of
    the first."""
    half = len(pairs) // 2

    # Enumerate plainly: keep (weight, value) pairs together so the
    # pruning below cannot desync the two lists.
    def enum_pairs(part):
        subs = [(0, 0)]
        for w, v in part:
            subs = subs + [(a + w, b + v) for a, b in subs
                           if a + w <= cap]
        return subs

    left = enum_pairs(pairs[:half])
    right = sorted(enum_pairs(pairs[half:]))
    rw = []
    rv = []
    best = -1
    for w, v in right:
        if v > best:
            best = v
            rw.append(w)
            rv.append(v)
    ans = 0
    for w, v in left:
        j = bisect_right(rw, cap - w) - 1
        if j >= 0 and v + rv[j] > ans:
            ans = v + rv[j]
    return ans


def _pareto(pairs, cap):
    """Exact sparse frontier merge; safety net for any case whose
    bound the dispatcher misjudged. Never used on the guaranteed
    bounds, but exact if reached."""
    front = [(0, 0)]
    for w, v in pairs:
        cand = [(x + w, y + v) for x, y in front if x + w <= cap]
        merged = []
        i = j = 0
        top = -1
        lf = len(front)
        lc = len(cand)
        while i < lf or j < lc:
            if j >= lc or (i < lf and front[i][0] < cand[j][0]):
                x, y = front[i]
                i += 1
            elif i >= lf or cand[j][0] < front[i][0]:
                x, y = cand[j]
                j += 1
            else:
                x = front[i][0]
                y = front[i][1] if front[i][1] > cand[j][1] else cand[j][1]
                i += 1
                j += 1
            if y > top:
                top = y
                merged.append((x, y))
        front = merged
    return front[-1][1]


def _collapse_tiny_cap(ws, vs, cap):
    """Many items, tiny capacity: an optimum never takes more than
    cap//w items of weight w, so keep only the best that many values
    per weight and run the packed weight DP on the survivors."""
    buckets = [[] for _ in range(cap + 1)]
    for w, v in zip(ws, vs):
        if w <= cap and v:
            buckets[w].append(v)
    pairs = []
    for w in range(1, cap + 1):
        bk = buckets[w]
        if not bk:
            continue
        k = cap // w
        if len(bk) > k:
            bk = sorted(bk, reverse=True)[:k] if k > 1 else [max(bk)]
        pairs.extend((w, v) for v in bk)
    if not pairs:
        return 0
    return _weight_dp(pairs, cap, sum(v for _, v in pairs))


def _solve_case(nums, p, n, cap):
    """Solve one case starting at nums[p] (n, cap already read).
    Returns (answer, next_p). Items are (weight, value) pairs."""
    end = p + 2 * n
    if n == 0 or cap == 0:
        return 0, end
    ws = nums[p:end:2]
    vs = nums[p + 1:end:2]
    # Fast path: everything fits.
    if sum(ws) <= cap:
        return sum(vs), end
    # Tiny capacity with very many items: collapse first.
    if cap <= 256 and n > 600:
        return _collapse_tiny_cap(ws, vs, cap), end
    pairs = []
    wtot = 0
    vtot = 0
    for w, v in zip(ws, vs):
        if w <= cap and v:
            pairs.append((w, v))
            wtot += w
            vtot += v
    if not pairs:
        return 0, end
    if wtot <= cap:
        return vtot, end
    nn = len(pairs)
    # GCD scaling: divides every weight and the capacity.
    g = 0
    for w, _ in pairs:
        g = math.gcd(g, w)
    if g > 1:
        cap //= g
        pairs = [(w // g, v) for w, v in pairs]
    if nn <= 30:
        return _mitm(pairs, cap), end
    if nn * cap <= 2_000_000:
        return _weight_dp(pairs, cap, vtot), end
    if nn * vtot <= 2_000_000:
        return _value_dp(pairs, cap, vtot), end
    return _pareto(pairs, cap), end


def solve_data(data):
    nums = list(map(int, data.split()))
    if not nums:
        return []
    t = nums[0]
    p = 1
    out = []
    for _ in range(t):
        n = nums[p]
        cap = nums[p + 1]
        p += 2
        ans, p = _solve_case(nums, p, n, cap)
        out.append(ans)
    return out


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as fh:
            data = fh.read()
        answers = solve_data(data)
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + out_name, "w") as fh:
            fh.write("\n".join(map(str, answers)))
            if answers:
                fh.write("\n")
    else:
        answers = solve_data(sys.stdin.buffer.read())
        sys.stdout.write("\n".join(map(str, answers)))
        if answers:
            sys.stdout.write("\n")


if __name__ == "__main__":
    main()
