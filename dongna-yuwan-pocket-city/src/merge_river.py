"""Merge the west (v15 mask) + east (satellite/KML) river loops into a single
non-overlapping river polygon set, and add a water channel around the KML
boat ring in the west so the boats stay on water.

Semantics: river = (west | east0) - (east1 | east2) | ringBuffer(r=1.5, x<=58.5)
- west is now a LIST of loops (2026-11-28 rework: the west river comes from
  the aerial photo's water mask, warped by the new TPS fit; it is split into
  2 loops by a 0.81-unit tree-shadow gap at the island's west tip, plane
  ~(19.4,22.8) — the ring buffer bridges that gap in the merge, so all RW
  loops are OR-ed, not just RW[0]).
- west / east0 are the two river bodies (they overlap at the x 55-57 seam,
  which would punch an evenodd hole if drawn as-is).
- east1 / east2 are islands (holes) inside east0.
- ringBuffer is the channel around the boat route where the v15 mask misses
  the island's west/north shore (ring up to 6.5 units / 360 m outside the
  mask). The tube is centred on the ring, so the boat sails mid-channel.

Output: list of loops (plane coords), drawn with evenodd fill. The loops are
disjoint by construction, so evenodd only punches the real island holes.
"""
import json, math, os
import numpy as np
from scipy.spatial import cKDTree
from matplotlib.path import Path as MplPath
from contour import marching_squares, chaikin, resample

WORK = os.path.dirname(os.path.abspath(__file__))


def _loops_from_mask(mask, X0, Y0, step=0.1):
    """marching squares + chaikin + even resample -> disjoint loops."""
    loops = marching_squares(mask)
    out = []
    for lp in loops:
        p = np.column_stack([X0 + lp[:, 0] * step, Y0 + lp[:, 1] * step])
        p = chaikin(p, 2, closed=True)
        closed = np.vstack([p, p[:1]])
        per = float(np.sum(np.hypot(np.diff(closed[:, 0]), np.diff(closed[:, 1]))))
        n = max(8, int(per / 0.3))
        p = resample(p, n, closed=True)
        out.append([[round(float(x), 2), round(float(y), 2)] for x, y in p])

    def area(lp):
        a = np.asarray(lp)
        return abs(0.5 * np.sum(a[:, 0] * np.roll(a[:, 1], 1) - np.roll(a[:, 0], 1) * a[:, 1]))

    out = [l for l in out if area(l) > 0.5]
    out.sort(key=area, reverse=True)
    return out


def merge_river_kml3(chain_poly, step=0.1):
    """River from the KML3 bank chain (2026-11-28 terrain KML).

    chain_poly is ONE simple polygon: bank[0] + bank[1] + bank[2] (north
    chain, west->east) + bank[3] (south bank, east->west, as stored). It was
    verified to cover the whole KML boat ring 140/140 with 0 self-
    intersections, so no ring buffer or island holes are needed here — the
    islands are painted over the river by the template (D.islands). The
    grid is taller than merge_river's: bank[2] reaches y=-0.42 (north arm)
    and bank[3] reaches y=30.2 (south bank).
    """
    X0, X1, Y0, Y1 = -1.0, 147.0, -2.0, 32.0
    xs = np.arange(X0, X1 + 1e-9, step)
    ys = np.arange(Y0, Y1 + 1e-9, step)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel()])
    mask = MplPath(np.asarray(chain_poly, dtype=float)).contains_points(pts).reshape(XX.shape)
    return _loops_from_mask(mask, X0, Y0, step)


def merge_river(ring, work=WORK, step=0.1, buf=1.5, buf_xmax=58.5):
    RW = json.load(open(os.path.join(work, 'river_west.json')))['river_west']
    RE = json.load(open(os.path.join(work, 'river_east.json')))['river_east']
    X0, X1, Y0, Y1 = -1.0, 147.0, 6.0, 29.0
    xs = np.arange(X0, X1 + 1e-9, step)
    ys = np.arange(Y0, Y1 + 1e-9, step)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel()])

    def inside(loop):
        return MplPath(np.asarray(loop, dtype=float)).contains_points(pts).reshape(XX.shape)

    west_mask = np.zeros(XX.shape, dtype=bool)
    for _lp in RW:
        west_mask |= inside(_lp)
    mask = (west_mask | inside(RE[0])) & ~(inside(RE[1]) | inside(RE[2]))
    # ring buffer (west part only): dense resample of the ring segments with
    # both ends x <= buf_xmax, then a KD-tree distance query on the grid.
    ring = np.asarray(ring, dtype=float)
    dense = []
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        if a[0] <= buf_xmax and b[0] <= buf_xmax:
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(2, int(L / 0.1) + 1)
            for k in range(n):
                f = k / (n - 1)
                dense.append([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f])
    dense = np.array(dense)
    tree = cKDTree(dense)
    d, _ = tree.query(pts, k=1)
    mask |= (d.reshape(XX.shape) < buf)

    return _loops_from_mask(mask, X0, Y0, step)


def ring_coverage(river_loops, ring):
    """Fraction of ring points inside the river (evenodd over the loops)."""
    paths = [MplPath(np.asarray(l, dtype=float)) for l in river_loops]
    ring = np.asarray(ring, dtype=float)
    inside = np.zeros(len(ring), dtype=bool)
    for p in paths:
        inside ^= p.contains_points(ring)
    return inside


if __name__ == '__main__':
    ring = np.load(os.path.join(WORK, 'measure_ring.npy'))
    merged = merge_river(ring)
    print(f'merged river: {len(merged)} loops, '
          f'{sum(len(l) for l in merged)} pts')
    for i, l in enumerate(merged):
        a = np.asarray(l)
        area = abs(0.5 * np.sum(a[:, 0] * np.roll(a[:, 1], 1) - np.roll(a[:, 0], 1) * a[:, 1]))
        print(f'  loop {i}: n={len(l)} area={area:.1f} '
              f'x {a[:,0].min():.1f}-{a[:,0].max():.1f} y {a[:,1].min():.1f}-{a[:,1].max():.1f}')
    cov = ring_coverage(merged, ring)
    print(f'ring coverage: {cov.sum()}/{len(ring)} inside '
          f'({100*cov.mean():.1f}%)')
    print('  outside ring pts:',
          [(round(float(x), 1), round(float(y), 1)) for (x, y), c in zip(ring, cov) if not c])
    print('  west (x<55): %d/%d, east (x>=55): %d/%d' % (
        cov[ring[:, 0] < 55].sum(), (ring[:, 0] < 55).sum(),
        cov[ring[:, 0] >= 55].sum(), (ring[:, 0] >= 55).sum()))
    json.dump({'river_merged': merged},
              open(os.path.join(WORK, 'river_merged.json'), 'w'), ensure_ascii=False)
    print('wrote river_merged.json')
