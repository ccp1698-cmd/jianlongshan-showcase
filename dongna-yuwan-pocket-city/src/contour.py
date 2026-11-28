"""Contour helpers: marching squares on a binary mask + smoothing.

Pure functions (no side effects) so both the registration script and the
v3 build script can import them. Coordinates are grid coords: x = column,
y = row, origin at the top-left corner of cell (0,0).
"""
import numpy as np


def marching_squares(mask):
    """Return list of loops (np arrays Nx2, x=col, y=row) tracing the
    boundary between True and False cells at the 0.5 level."""
    m = np.asarray(mask, dtype=bool)
    rows, cols = m.shape
    # edge midpoints: T=(x+0.5,y), R=(x+1,y+0.5), B=(x+0.5,y+1), L=(x,y+0.5)
    # case index bits: TL=1, TR=2, BR=4, BL=8
    table = {
        1: [('L', 'T')], 2: [('T', 'R')], 3: [('L', 'R')],
        4: [('R', 'B')], 5: [('L', 'T'), ('R', 'B')], 6: [('T', 'B')],
        7: [('L', 'B')], 8: [('B', 'L')], 9: [('T', 'B')],
        10: [('T', 'R'), ('B', 'L')], 11: [('R', 'B')],
        12: [('L', 'R')], 13: [('T', 'R')], 14: [('L', 'T')],
    }
    segs = []  # (p1, p2) as tuples of floats
    for y in range(rows - 1):
        for x in range(cols - 1):
            tl, tr = m[y, x], m[y, x + 1]
            br, bl = m[y + 1, x + 1], m[y + 1, x]
            case = (1 if tl else 0) | (2 if tr else 0) | (4 if br else 0) | (8 if bl else 0)
            if case in (0, 15):
                continue
            mid = {'T': (x + 0.5, y), 'R': (x + 1.0, y + 0.5),
                   'B': (x + 0.5, y + 1.0), 'L': (x, y + 0.5)}
            for e1, e2 in table[case]:
                segs.append((mid[e1], mid[e2]))
    # stitch segments into loops
    from collections import defaultdict
    adj = defaultdict(list)
    for i, (a, b) in enumerate(segs):
        adj[a].append(i)
        adj[b].append(i)
    used = [False] * len(segs)
    loops = []
    for i in range(len(segs)):
        if used[i]:
            continue
        used[i] = True
        a, b = segs[i]
        loop = [a, b]
        # walk forward from b
        while True:
            nxt = None
            for j in adj[b]:
                if not used[j]:
                    nxt = j
                    break
            if nxt is None:
                break
            used[nxt] = True
            a2, b2 = segs[nxt]
            nb = b2 if a2 == b else a2
            loop.append(nb)
            b = nb
            if b == loop[0]:
                break
        # walk backward from loop[0] (in case the start segment was mid-loop)
        b = loop[0]
        while True:
            nxt = None
            for j in adj[b]:
                if not used[j]:
                    nxt = j
                    break
            if nxt is None:
                break
            used[nxt] = True
            a2, b2 = segs[nxt]
            nb = b2 if a2 == b else a2
            loop.insert(0, nb)
            b = nb
            if b == loop[-1]:
                break
        loops.append(np.array(loop, dtype=float))
    return loops


def _chaikin_once(pts, closed):
    pts = np.asarray(pts, dtype=float)
    n = len(pts)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p = pts[i]
        q = pts[(i + 1) % n] if closed else pts[i + 1]
        out.append(0.75 * p + 0.25 * q)
        out.append(0.25 * p + 0.75 * q)
    if not closed:
        out = [pts[0]] + out + [pts[-1]]
    return np.array(out)


def chaikin(pts, iters=1, closed=True):
    for _ in range(iters):
        pts = _chaikin_once(pts, closed)
    return pts


def simplify(pts, tol):
    """Douglas-Peucker (iterative) on an open polyline; for closed loops,
    call with the loop's points and re-close afterwards."""
    pts = np.asarray(pts, dtype=float)
    n = len(pts)
    if n <= 2:
        return pts
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        ab = pts[b] - pts[a]
        L = np.hypot(*ab)
        if L == 0:
            d = np.hypot(*(pts[a + 1:b] - pts[a]).T)
        else:
            d = np.abs(np.cross(ab, pts[a + 1:b] - pts[a])) / L
        i = int(np.argmax(d)) + a + 1
        if d.max() > tol:
            keep[i] = True
            stack.append((a, i))
            stack.append((i, b))
    return pts[keep]


def resample(pts, n, closed=True):
    """Resample a polyline to n evenly spaced points by arc length."""
    pts = np.asarray(pts, dtype=float)
    if closed:
        pts = np.vstack([pts, pts[:1]])
    seg = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    cum = np.concatenate([[0], np.cumsum(seg)])
    total = cum[-1]
    if total == 0:
        return pts[:n]
    targets = np.linspace(0, total, n, endpoint=False)
    out = []
    j = 0
    for t in targets:
        while j < len(cum) - 2 and cum[j + 1] < t:
            j += 1
        f = (t - cum[j]) / max(cum[j + 1] - cum[j], 1e-9)
        out.append(pts[j] * (1 - f) + pts[j + 1] * f)
    return np.array(out)
