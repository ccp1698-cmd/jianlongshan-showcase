#!/usr/bin/env python3
"""Build 峒那屿湾全景区 Pocket City 风格微缩版 v3 (single HTML).

v3 = v2 data, new flat illustration render (no base map at all):
- Spots (47, ALL at exact KML2 coords — user decision 2026-11-28 15:18:
  points not in the new KML file are DELETED, not retained), roads/trails ALL
  from the 2026-11-28 KML2 file (27 lines: 大路/大路2 through-road as the
  highway, entrance spur, 22 footpaths), bridges (婆皇吊桥 deck from the
  aerial; 十二官田桥 deck restored 2026-11-28 18:59 as a railed bridge
  along kml-trail-03),
  KML boat ring, trees, villages, props, parking, moored boats, flowers,
  forest, corr/affine for the location API.
- NO satellite, NO terrain grid, NO field colours: the ground is paper white.
  The river comes from the KML3 terrain file's 4 bank lines (one polygon,
  2026-11-28), the 15 islands from its island outlines; the KML boat-ring
  polygon's interior minus water = 婆皇岛 + 中段岛, plus a hand-traced
  east-bank green patch (from the official panorama reference, aligned via
  the two island landmarks) and the 37 forest ellipses.
- DATA['grid'] drops the heavy 'h'/'lake'/'fields' arrays (unused by the
  flat renderer) to keep the file small.
"""
import json, math, os, sys, xml.etree.ElementTree as ET
import numpy as np

# Paths are relative to this file (src/ layout in the repo):
#   src/build_full_v3.py, src/template_full_v3.html, src/data/...
# OUT lands next to src/ as pocket-city-dongna-yuwan-v3.html — copy it to
# index.html to deploy (the live file is NOT written by this script).
SRC = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SRC, 'data')
V15 = os.path.join(DATA_DIR, 'data_v15.json')
KML = os.path.join(DATA_DIR, 'dongna-yuwan-2.kml')  # 2026-11-28: latest file (76 Placemarks: 47 pts, 27 lines, 2 polys)
TPL = os.path.join(SRC, 'template_full_v3.html')
OUT = os.path.join(os.path.dirname(SRC), 'pocket-city-dongna-yuwan-v3.html')
NS = {'k': 'http://www.opengis.net/kml/2.2'}

d = json.load(open(V15))
t = ET.parse(KML); r = t.getroot()

# ---------- KML ----------
kml_pts = {}   # name -> (lon, lat); point names are unique in the file
kml_lines = [] # [(name, [(lon, lat)])] — a LIST: names repeat (several
               # '小路' and '景区路', two '大路'), a dict would drop all but one
kml_poly = {}  # name -> [(lon, lat)]
for pm in r.iter('{http://www.opengis.net/kml/2.2}Placemark'):
    nm = pm.find('k:name', NS).text
    pt = pm.find('.//k:Point/k:coordinates', NS)
    ls = pm.find('.//k:LineString/k:coordinates', NS)
    pg = pm.find('.//k:Polygon/k:outerBoundaryIs/k:LinearRing/k:coordinates', NS)
    if pt is not None:
        lon, lat, _ = map(float, pt.text.strip().split(','))
        kml_pts[nm] = (lon, lat)
    elif ls is not None:
        kml_lines.append((nm, [tuple(map(float, p.split(',')[:2])) for p in ls.text.split()]))
    elif pg is not None:
        kml_poly[nm] = [tuple(map(float, p.split(',')[:2])) for p in pg.text.split()]
_kml_line_by_name = {}
for _nm, _pts in kml_lines:
    _kml_line_by_name.setdefault(_nm, []).append(_pts)
print(f"KML: {len(kml_pts)} points, {len(kml_lines)} lines, {len(kml_poly)} polygons")

# ---------- KML3: terrain (2026-11-28 16:51, user-sent) ----------
# work/dongna-yuwan-3-terrain.kml = KML2 (47 pts, 27 lines, 2 polys) +
# terrain: 4 bank LineStrings ('河岸': 151/84/83/258 pts) + 15 island
# outlines ('岛': 11 closed Polygons + 4 unclosed LineStrings). The 4
# unclosed island lines have end gaps <=0.01 plane units (~1 m) — closed
# by joining the endpoints. Bank assignment (verified against the KML
# points + the boat ring, see the delivery report):
#   bank[0] (151) main-river north bank, west -> mid-east
#   bank[1] (84)  north-arm south bank: split -> south to y~18.5 -> east
#                 around the west tip of 那兰岛 -> north to (107.5, 2.9)
#   bank[2] (83)  north-arm east north bank + far-east north bank
#                 (y<0 at the head: the arm's north edge leaves the frame)
#   bank[3] (258) south bank, whole length (stored east -> west)
# The river polygon is bank[0]+bank[1]+bank[2] (north chain, west->east)
# + bank[3] as stored (east->west): one simple polygon, 0 self-
# intersections, boat-ring coverage 140/140 (the earlier 115/140 was a
# chaining bug — bank[3] had been reversed).
KML3 = os.path.join(DATA_DIR, 'dongna-yuwan-3-terrain.kml')
_t3 = ET.parse(KML3); _r3 = _t3.getroot()
kml3_banks = []   # [(lon, lat)] x4, in file order
kml3_islands = [] # [(kind, [(lon, lat)])]: 'P' = closed Polygon, 'L' = LineString
for pm in _r3.iter('{http://www.opengis.net/kml/2.2}Placemark'):
    nm = pm.find('k:name', NS).text
    ls = pm.find('.//k:LineString/k:coordinates', NS)
    pg = pm.find('.//k:Polygon/k:outerBoundaryIs/k:LinearRing/k:coordinates', NS)
    if nm == '河岸' and ls is not None:
        kml3_banks.append([tuple(map(float, p.split(',')[:2])) for p in ls.text.split()])
    elif nm == '岛' and pg is not None:
        kml3_islands.append(('P', [tuple(map(float, p.split(',')[:2])) for p in pg.text.split()]))
    elif nm == '岛' and ls is not None:
        kml3_islands.append(('L', [tuple(map(float, p.split(',')[:2])) for p in ls.text.split()]))
assert len(kml3_banks) == 4, f'expected 4 banks, got {len(kml3_banks)}'
assert len(kml3_islands) == 15, f'expected 15 islands, got {len(kml3_islands)}'
print(f"KML3 terrain: {len(kml3_banks)} banks "
      f"({', '.join(str(len(b)) for b in kml3_banks)} pts), "
      f"{len(kml3_islands)} islands "
      f"({', '.join(str(len(p)) for _, p in kml3_islands)} pts)")
# KML3 moved exactly ONE of the 47 points vs KML2: 相思阿秀 +39 m — onto
# its islet (the KML3 point is inside the KML3 相思阿秀 outline; the KML2
# point sits 89 m off it in open water). The user re-placed it in Google
# Earth; take the new point. All 27 lines and both polygons are identical.
_kml3_pts = {}
for pm in _r3.iter('{http://www.opengis.net/kml/2.2}Placemark'):
    nm = pm.find('k:name', NS).text
    pt = pm.find('.//k:Point/k:coordinates', NS)
    if pt is not None:
        lon, lat, _ = map(float, pt.text.strip().split(','))
        _kml3_pts[nm] = (lon, lat)
_old_xiu = kml_pts['相思阿秀']
kml_pts['相思阿秀'] = _kml3_pts['相思阿秀']
print(f"相思阿秀 point moved to KML3 position {_kml3_pts['相思阿秀']} "
      f"(was KML2 {_old_xiu}, +39 m, now on its islet)")

# ---------- v3 rework inputs (loaded up front: the trails section below
# needs _WR, and the rework block at the end needs the rest) ----------
WORK = DATA_DIR  # data files: west_routes.json, moored_ang.json, logo_b64.txt, base_map_b64.txt
_WR = json.load(open(f'{WORK}/west_routes.json'))                   # aerial west routes
# _EG (east_green_new.json) load DELETED 2026-11-28: the east-green
# landmass is removed entirely (user, live screenshot 图3) and nothing
# else used _EG.
_MA = json.load(open(f'{WORK}/moored_ang.json'))['moored_ang']     # moored boats + heading
_LOGO_B64 = open(f'{WORK}/logo_b64.txt').read().strip()
# base map bitmap (2026-11-28, user: "换上这张底图"): the clean map export
# at 2x (4800x1660), embedded as base64 like the logo. Plane rect of the
# captured viewport (fit-all at 4800x1660, cam 68.27/23.325/z 34.428833941022994):
# x0=-1.4390120481927795, x1=137.97901204819277, y0=-0.7827, y1=47.4327.
_BASEMAP_B64 = open(f'{WORK}/base_map_b64.txt').read().strip()
_BASEMAP_RECT = [-1.4390120481927795, -0.7827, 137.97901204819277, 47.4327]  # [x0, y0, x1, y1]

# ---------- affine v15 -> real, fit on exact-name matches ----------
wp = {w['label']: w for w in d['waypoints']}
for p in d['peaks']:
    wp.setdefault(p['name'], {'lon': p['lon'], 'lat': p['lat']})
for p in d['places']:
    wp.setdefault(p['name'], {'lon': p['lon'], 'lat': p['lat']})
for f in d['facilityModels']:
    wp.setdefault(f['name'], {'lon': f['lon'], 'lat': f['lat']})

def to_m(lon, lat):
    return ((lon - 107.03) * 102800, (lat - 22.715) * 111320)
def from_m(x, y):
    return (107.03 + x / 102800, 22.715 + y / 111320)

# KML2 (2026-11-28) adds 15 exact-name matches in the west/centre, so the
# fit grows from 25 to 42 pairs. Two more are the same place under a new
# spelling and join the fit via FIT_ALIAS: 候月台 (KML2, U+5019 候) for the
# v15 侯月台 (U+4FAF 侯), and 水林秘境 for the v15 水林迷境. The three
# KML names whose v15 counterpart is a DIFFERENT place stay OUT of the fit
# (their v15 positions are genuinely elsewhere): 岂零码头/岂零游客中心
# (v15 岜零… is ~600 m away) and 十二官田桥 (v15 十二生肖桥 is ~181 m away).
# Including them would tell the fit two far-apart places are one.
FIT_ALIAS = {'候月台': '侯月台', '水林秘境': '水林迷境'}
pairs = []
for nm, (ko, ka) in kml_pts.items():
    v15nm = FIT_ALIAS.get(nm, nm)
    if v15nm in wp:
        v = wp[v15nm]
        pairs.append((nm, to_m(v['lon'], v['lat']), to_m(ko, ka)))
X = np.array([[p[1][0], p[1][1], 1] for p in pairs])
Y = np.array([[p[2][0], p[2][1]] for p in pairs])
coef, _, _, _ = np.linalg.lstsq(X, Y, rcond=None)
pred = X @ coef
res = [float(np.hypot(*(pred[i] - Y[i]))) for i in range(len(pairs))]
print(f'affine fit: {len(pairs)} pairs, residual max {max(res):.0f}m mean {sum(res)/len(res):.0f}m')

def xf(lon, lat):  # global affine v15 -> real (kept as fallback + comparison)
    x, y = to_m(lon, lat)
    px, py = [x, y, 1] @ coef
    return from_m(px, py)

def _global_fwd_m(pts):
    """(N,2) v15 meters -> real meters, global affine."""
    pts = np.asarray(pts, dtype=float)
    return pts @ coef[:2, :] + coef[2, :]

def _global_inv_m(pts):
    """(N,2) real meters -> v15 meters, global affine inverse."""
    pts = np.asarray(pts, dtype=float)
    A = np.array([[coef[0][0], coef[1][0]], [coef[0][1], coef[1][1]]])
    return (pts - coef[2, :]) @ np.linalg.inv(A).T

def inv_xf2(lon, lat):  # global inverse, kept for the direct_affine sanity block
    vx, vy = _global_inv_m(np.array([to_m(lon, lat)]))[0]
    return from_m(vx, vy)

# ---------- v2 precision: global affine + IDW local correction ----------
_ctrl_src = np.array([p[1] for p in pairs], dtype=float)   # v15 meters
_ctrl_dst = np.array([p[2] for p in pairs], dtype=float)   # real meters
_ctrl_names = [p[0] for p in pairs]
_glo_err = res  # global-affine fit residuals (defined with the affine fit)
# Global affine leaves mean 55 m / max 127 m residuals — too coarse for a
# future GPS "my location" feature. Tested (leave-one-out) what actually
# helps: Delaunay piecewise (LOO mean 69 m — overfits hand-placement noise),
# quadratic/cubic polynomials (82/86 m), Gaussian NW (65-70 m). Best trade-off
# is IDW (p=2, eps=50 m) on the affine residuals: exact-ish at the 42 control
# points, smooth elsewhere, no skinny-triangle blowups, alias spots and the
# boat ring stay as good as global. The v15 residuals are mostly hand-placement
# noise, not a smooth warp, so no method beats ~57 m LOO for arbitrary points
# — that is the honest accuracy limit. Outside the control hull IDW decays
# to the mean residual (bounded, safe). (KML2 refit, 2026-11-28: 42 pairs,
# LOO mean 57 m / max 142 m, vs the 25-pair fit's 65 m / 634 m.)
_IDW_EPS = 50.0
_res_fwd = _ctrl_dst - _global_fwd_m(_ctrl_src)   # real minus global-predicted
_res_inv = _ctrl_src - _global_inv_m(_ctrl_dst)   # v15 minus global-predicted

def _idw_correct(pts_m, ctrl_m, res):
    d = np.hypot(pts_m[:, None, 0] - ctrl_m[None, :, 0],
                 pts_m[:, None, 1] - ctrl_m[None, :, 1])
    w = 1.0 / ((d + _IDW_EPS) ** 2)
    w = w / w.sum(axis=1, keepdims=True)
    return w @ res

def idw_fwd_m(pts_m):
    """v15 meters -> real meters (global affine + IDW residual correction)."""
    pts_m = np.asarray(pts_m, dtype=float)
    base = _global_fwd_m(pts_m)
    out = np.empty_like(base)
    for _i in range(0, len(pts_m), 100000):
        out[_i:_i + 100000] = base[_i:_i + 100000] + _idw_correct(
            pts_m[_i:_i + 100000], _ctrl_src, _res_fwd)
    return out

def idw_inv_m(pts_m):
    """real meters -> v15 meters (global affine inverse + IDW correction)."""
    pts_m = np.asarray(pts_m, dtype=float)
    base = _global_inv_m(pts_m)
    out = np.empty_like(base)
    for _i in range(0, len(pts_m), 100000):
        out[_i:_i + 100000] = base[_i:_i + 100000] + _idw_correct(
            pts_m[_i:_i + 100000], _ctrl_dst, _res_inv)
    return out

def idw_fwd_ll(lon, lat):
    r = idw_fwd_m(np.array([to_m(lon, lat)]))[0]
    return from_m(r[0], r[1])

def idw_inv_ll(lon, lat):
    v = idw_inv_m(np.array([to_m(lon, lat)]))[0]
    return from_m(v[0], v[1])

# leave-one-out validation of the IDW correction (affine refit on 24 + IDW
# on the 24 residuals, predict the held-out point).
_loo = []
for _i, _nm in enumerate(_ctrl_names):
    _keep = [j for j in range(len(pairs)) if j != _i]
    _Xk = np.array([[p[0], p[1], 1] for p in _ctrl_src[_keep]])
    _ck, _, _, _ = np.linalg.lstsq(_Xk, _ctrl_dst[_keep], rcond=None)
    _base = np.array([_ctrl_src[_i]]) @ _ck[:2, :] + _ck[2, :]
    _resk = _ctrl_dst[_keep] - (np.array(_ctrl_src[_keep]) @ _ck[:2, :] + _ck[2, :])
    _d = np.hypot(_ctrl_src[_i, 0] - _ctrl_src[_keep, 0],
                  _ctrl_src[_i, 1] - _ctrl_src[_keep, 1])
    _w = 1.0 / ((_d + _IDW_EPS) ** 2)
    _pred = _base[0] + (_w / _w.sum()) @ _resk
    _loo.append((_nm, float(np.hypot(*(_pred - _ctrl_dst[_i])))))
_loo_err = [e for _, e in _loo]
print(f'IDW LOO residuals: mean {np.mean(_loo_err):.1f}m max {max(_loo_err):.1f}m '
      f'(global affine fit residuals mean {np.mean(_glo_err):.1f}m max {max(_glo_err):.1f}m)')
for _nm, _e in sorted(_loo, key=lambda t: -t[1]):
    print(f'  LOO {_nm}: {_e:.0f}m' + ('  <-- >30m' if _e > 30 else ''))

# grid coords for the iso renderer: gx 0..140 (west->east), gy 0..45 (north->south)
# in the official-guide-map frame (the frame users know from the panorama).
def plane(lon, lat):
    return [round((lon - d['lon0']) / (d['lon1'] - d['lon0']) * cols, 2),
            round((d['lat1'] - lat) / (d['lat1'] - d['lat0']) * rows, 2)]

# height lookup in the v15 grid (stored row 0 = north)
cols, rows = d['cols'], d['rows']
hgrid = d['h']
HMAX = max(hgrid)
def height_at(lon, lat):
    c = int((lon - d['lon0']) / (d['lon1'] - d['lon0']) * cols)
    rr = int((d['lat1'] - lat) / (d['lat1'] - d['lat0']) * rows)
    c = min(max(c, 0), cols - 1); rr = min(max(rr, 0), rows - 1)
    return hgrid[rr * cols + c] / HMAX

def lift_of_v15(lon, lat):
    return round(height_at(lon, lat), 3)

# (global inverse inv_xf2 is defined above, next to xf)

# ---------- spots ----------
# KML point name for each v15 label that is spelled differently in the file
# (the display name follows the KML2 file, per the user's "全按这个去做"):
#   岜零码头 / 岜零游客中心 — KML still writes 岂零…; display stays 岜零
#     (official guide map), the conflict is unresolved, see NOTES.
#   十二生肖桥 -> 十二官田桥 (KML2 spelling, matches the guide panorama crop)
#   侯月台 -> 候月台 (KML2 writes 候 U+5019, v15 writes 侯 U+4FAF: same sound,
#     different character — flagged in NOTES, user to confirm)
#   水林迷境 -> 水林秘境 (KML2 spelling)
KML_FOR_V15 = {'岜零码头': '岂零码头', '岜零游客中心': '岂零游客中心',
               '十二生肖桥': '十二官田桥', '侯月台': '候月台', '水林迷境': '水林秘境'}
DISP_NAME = {'十二生肖桥': '十二官田桥', '侯月台': '候月台', '水林迷境': '水林秘境'}
# User decision 2026-11-28 15:18: the spot list follows the new KML file
# STRICTLY — v15 points not in the file are DELETED (not retained). The kept
# v15 labels are exactly those with a KML2 point (exact name, or via the
# alias map above). _DELETED_* are printed for the delivery report.
_V15_FOR_KML = {v: k for k, v in KML_FOR_V15.items()}
_KEEP_LABELS = {_V15_FOR_KML.get(nm, nm) for nm in kml_pts}
_DELETED_WP = [w['label'] for w in d['waypoints'] if w['label'] not in _KEEP_LABELS]
_DELETED_PK = [p['name'] for p in d['peaks'] if p['name'] not in _KEEP_LABELS]
print(f"deleted v15-only spots ({len(_DELETED_WP) + len(_DELETED_PK)}): "
      f"{_DELETED_WP + _DELETED_PK}")
# alias gaps under the piecewise correction (KML point placed in the v15 frame
# vs the v15-named spot): small = same place, different writing.
def _alias_gap(kml_name, v15_name):
    klo, kla = kml_pts[kml_name]
    vlo, vla = idw_inv_ll(klo, kla)
    w = wp.get(v15_name)
    if w is None:
        return None
    return math.hypot((vlo - w['lon']) * 102800, (vla - w['lat']) * 111320)
_gap_dock = _alias_gap('岂零码头', '岜零码头')
_gap_svc = _alias_gap('岂零游客中心', '岜零游客中心')
_gap_br = _alias_gap('十二官田桥', '十二生肖桥')
_gap_hou = _alias_gap('候月台', '侯月台')
_gap_shui = _alias_gap('水林秘境', '水林迷境')
print(f'alias gaps (IDW): 岜零码头 {_gap_dock:.0f}m, 岜零游客中心 {_gap_svc:.0f}m, '
      f'十二官田桥 {_gap_br:.0f}m, 候月台 {_gap_hou:.0f}m, 水林秘境 {_gap_shui:.0f}m')
NOTES = {
    '岜零码头': f'KML 中写作“岂零码头”，与 v15 同名点位相差约 {_gap_dock:.0f} 米，暂按一处，待确认用字。',
    '岜零游客中心': f'KML 中写作“岂零游客中心”，与 v15 同名点位相差约 {_gap_svc:.0f} 米，暂按一处，待确认用字。',
    '十二官田桥': f'KML（2026-11-28）写作“十二官田桥”，与导视图裁图一致；v15 写作“十二生肖桥”，与 v15 同名点位相差约 {_gap_br:.0f} 米，暂按一处。点位按新文件位置（在水里），桥面沿通向桥的那条路（kml-trail-03）斜跨西汊。',
    '候月台': f'KML（2026-11-28）写作“候月台”（候），v15 写作“侯月台”（侯），同音不同字，相差约 {_gap_hou:.0f} 米，暂按 KML 写法，待确认用字。',
    '水林秘境': f'KML（2026-11-28）写作“水林秘境”，v15 写作“水林迷境”，相差约 {_gap_shui:.0f} 米，暂按 KML 写法。',
    '入口': 'KML 新增点位，v15 无同名点；高德地图标注为“峒那屿湾（入口）”，地址：广西壮族自治区崇左市大新县雷平镇安平村峒那屿湾。',
    '鱼门': 'KML（2026-11-28）新增点位，暂无介绍。',
}
spots = []
def add_spot(name, text, major, kind, lon, lat, src, v15lon=None, v15lat=None):
    if v15lon is None:
        v15lon, v15lat = idw_inv_ll(lon, lat)
    p = plane(v15lon, v15lat)  # display in the guide-map frame
    spots.append({'name': name, 'text': text, 'major': bool(major), 'kind': kind,
                  'lon': round(lon, 5), 'lat': round(lat, 5), 'x': p[0], 'y': p[1],
                  'lift': lift_of_v15(v15lon, v15lat), 'src': src,
                  'note': NOTES.get(name, '')})

v15_by_label = {w['label']: w for w in d['waypoints']}
# 64 waypoints (v15 name + text verbatim; display name follows KML2 where
# the file renames a spot — see DISP_NAME above). Only the waypoints with a
# KML2 point are kept (user decision 2026-11-28 15:18); the rest are deleted.
for w in d['waypoints']:
    name = w['label']
    if name not in _KEEP_LABELS:
        continue
    kmlnm = KML_FOR_V15.get(name, name)
    if kmlnm in kml_pts:
        lon, lat = kml_pts[kmlnm]; src = 'kml'
    else:
        lon, lat = idw_fwd_ll(w['lon'], w['lat']); src = 'v15'
    # display position: KML coords mapped back into the guide-map frame
    # (== original v15 coords within the fit residual)
    dlon, dlat = idw_inv_ll(lon, lat) if src == 'kml' else (w['lon'], w['lat'])
    add_spot(DISP_NAME.get(name, name), w['text'], w.get('major'), 'spot', lon, lat, src,
             v15lon=dlon, v15lat=dlat)
# 3 peaks (only those with a KML2 point are kept — 南岸高峰 is deleted)
for p in d['peaks']:
    if p['name'] not in _KEEP_LABELS:
        continue
    if p['name'] in kml_pts:
        lon, lat = kml_pts[p['name']]; src = 'kml'
    else:
        lon, lat = idw_fwd_ll(p['lon'], p['lat']); src = 'v15'
    dlon, dlat = idw_inv_ll(lon, lat) if src == 'kml' else (p['lon'], p['lat'])
    add_spot(p['name'], p['text'], True, 'peak', lon, lat, src,
             v15lon=dlon, v15lat=dlat)
    spots[-1]['peakH'] = p['h']
# KML-only: 入口 (v15 入口牌坊 is a different, eastern gate, kept separately)
lon, lat = kml_pts['入口']
add_spot('入口', '景区入口（安平村一侧）。', False, 'gate', lon, lat, 'kml')
# KML2-only 鱼门 REMOVED 2026-11-28 (user: "把鱼门那个点位给去掉") — it was
# an out-of-bounds point with an empty intro; the add_spot call is deleted
# (not filtered later), so spots go 47 -> 46 and the selftest popup index
# 46 is re-pointed at 45 (入口). No road/trail segment serves only 鱼门
# (the KML lines are shared roads/trails; its route was a dashed straight
# line, which disappears with the spot).
# ---- 2026-11-28 17:53: user levels — 12 primary spots (numbered 1-12 in
# this order), the other 34 secondary. Two user names do not exist in the
# data: "官田花海" -> 养花田 (the flower field by 官田码头）, "科渡石林"
# -> 川字石林 (the only 石林 in the data). "官田码头" and "蚂拐稻田"
# were added by the user after the first 10 (11th and 12th). Names, text
# and positions are untouched; only level/lv are added.
_LV1 = ['养花田', '龙碧滩', '天空之镜', '瀑上圩场', '花千谷', '茶峒',
        '川字石林', '婆皇岛', '婆皇吊桥', '双鱼台', '官田码头', '蚂拐稻田']
for _s in spots:
    if _s['name'] in _LV1:
        _s['level'] = 1
        _s['lv'] = _LV1.index(_s['name']) + 1
    else:
        _s['level'] = 2
        _s['lv'] = 0
assert sum(1 for _s in spots if _s['level'] == 1) == 12, 'level-1 count != 12'

n_kml = sum(1 for s in spots if s['src'] == 'kml')
print(f'spots: {len(spots)} total, {n_kml} at exact KML coords, {len(spots)-n_kml} v15-transformed')
# v2 precision: fit residuals after IDW correction — for each of the 42 control
# points, distance between the placed marker and the v15 guide-map position,
# in ground meters (plane gap x 55 m x the affine's area scale ~0.48).
_scale = math.sqrt(abs(coef[0, 0] * coef[1, 1] - coef[1, 0] * coef[0, 1]))
_fit_res = []
for _nm, _s_m, _t_m in pairs:
    _placed = idw_inv_m(np.array([_t_m]))[0]
    _fit_res.append((_nm, float(np.hypot(*(_placed - _s_m))) * _scale))
_fit_err = [e for _, e in _fit_res]
print(f'IDW fit residuals (marker vs v15 position): mean {np.mean(_fit_err):.1f}m '
      f'max {max(_fit_err):.1f}m, {sum(1 for e in _fit_err if e > 30)} points >30m')
for _nm, _e in sorted(_fit_res, key=lambda t: -t[1]):
    print(f'  fit {_nm}: {_e:.0f}m' + ('  <-- >30m' if _e > 30 else ''))
print('major:', sum(1 for s in spots if s['major']))

# ---------- other geometry (transformed to plane coords) ----------
def plane_path(pts):
    return [plane(lo, la) for lo, la in pts]

def plane_path_kml(pts):
    """KML lon/lat -> plane coords (via the inverse affine+IDW)."""
    return [plane(*idw_inv_ll(lo, la)) for lo, la in pts]

# ---- roads + trails: ALL from KML2 (2026-11-28), replacing the v15 road,
# the v15 trails and the aerial west routes. The KML2 大路 IS the same
# southern through-road as the v15 road (they agree within ~1-2 plane units
# in the middle; the v15 schematic misplaces it by 100-350 m at the ends,
# where it has no control points) — the KML2 trace is the accurate one.
#   大路2 (25 pts, traced junction->west) + 大路 (28 pts, junction->east)
#     = the through road; the two share the junction point, so the road is
#     reversed(大路2) + 大路[1:]. It runs past the old map edge to plane
#     x~161 (real lon 107.068, lat 22.698 — south-east of the scenic area),
#     so the content bounds grow ~12% wider to the east.
#   大路 (13 pts) = the entrance spur, 入口 -> south-west; it ends 277 m
#     short of the junction, a dead end. Drawn as highway too (id
#     'kml-roadspur'), in the Dijkstra graph, but NOT in the cars' loop
#     (the cars run the through road only).
#   the other 22 lines are footpaths (incl. the 2-pt 景区路 on the island's
#     north shore — NOT the 十二官田桥 deck: both ends are on land — and the
#     2-pt 景区去官田码头 by the dock). 航线01/航行02 are the boat routes
#     (ring2/ring3 below), not land trails.
# The west aerial routes (west_routes.json) are dropped as trails — KML2
# covers the west with 9 lines that agree with the aerial within 1-3 units
# (the long 75-pt riverside 小路 is a different, complementary bankside
# path). The aerial is kept only for the 婆皇吊桥 deck geometry and the
# unnamed island pavilion (KML2 has no line/point for either).
_dalu2 = _kml_line_by_name['大路2'][0]
_dalu28 = [p for p in _kml_line_by_name['大路'] if len(p) == 28][0]
_dalu13 = [p for p in _kml_line_by_name['大路'] if len(p) == 13][0]
road = plane_path_kml(list(reversed(_dalu2)) + _dalu28[1:])
print(f"main road (KML2 大路2+大路): {len(road)} pts, plane x {min(p[0] for p in road):.1f}-{max(p[0] for p in road):.1f} y {min(p[1] for p in road):.1f}-{max(p[1] for p in road):.1f}")
# 2026-11-28 user (live screenshot 图2, red line): cut the highway east of
# 千层红山 (131.05) — the road east of x=134 runs into blank space with no
# point on it (easternmost spot is 千层红山 itself at 131.05; no spot is
# east of 134). Cut at x=134.0 (first vertex east of the peak is 134.01);
# the cut end is rounded by strokePath's round lineCap. The kml-trail-20
# footpath (to x=146.4) is separate and untouched, and the cars wrap via
# roadAt's modulo, so nothing else depends on the removed stretch.
# _cb (content bounds) shrinks with the road, so the panorama framing
# tightens automatically. Removed length ~29.2u (~1.6 km).
_CUT_X = 134.0
_cut = []
for _i, _p in enumerate(road):
    if _p[0] <= _CUT_X:
        _cut.append(_p)
    else:
        _a = road[_i - 1]
        _f = (_CUT_X - _a[0]) / (_p[0] - _a[0])
        _cut.append([_CUT_X, round(_a[1] + (_p[1] - _a[1]) * _f, 2)])
        break
print(f'road truncated at x={_CUT_X}: {len(road)} -> {len(_cut)} pts '
      f'(cut end { _cut[-1] }, removed {len(road) - len(_cut)} pts east of the cut)')
road = _cut
# 2026-11-28 user (18:09 screenshot, red diagonal line): cut the highway
# SW of 土司衙门 — the stretch SW of the line runs into blank space with
# no point on it (two cars on it). Cut point measured from the screenshot:
# the red line crosses the road at plane (30.26, 35.68), on segment
# 16->17 (pt16 [30.01,35.98], pt17 [30.66,35.19]); the line in plane
# coords is y-35.68 = 1.615*(x-30.26) (screenshot line (263,1408)->
# (411,1647) px, calibrated 57 px/unit, pin ⑧ at (572,560) = (34.75,19.31)).
# Keep the NE side; the cut end is rounded by strokePath's round lineCap.
# The cars wrap via roadAt's modulo, so nothing else depends on the
# removed stretch. Removed length ~29.5u (~1.6 km).
_CUT_W_PT = (30.26, 35.68)
_CUT_W_SLOPE = 1.615
def _sw_of_cut(p):
    return (p[1] - _CUT_W_PT[1]) - _CUT_W_SLOPE * (p[0] - _CUT_W_PT[0]) > 0
_cut_w = []
for _i, _p in enumerate(road):
    if _sw_of_cut(_p):
        continue
    if not _cut_w and _i > 0:
        _a = road[_i - 1]
        _fa = (_a[1] - _CUT_W_PT[1]) - _CUT_W_SLOPE * (_a[0] - _CUT_W_PT[0])
        _fb = (_p[1] - _CUT_W_PT[1]) - _CUT_W_SLOPE * (_p[0] - _CUT_W_PT[0])
        _t = _fa / (_fa - _fb)
        _cut_w.append([round(_a[0] + (_p[0] - _a[0]) * _t, 2),
                       round(_a[1] + (_p[1] - _a[1]) * _t, 2)])
    _cut_w.append(_p)
print(f'road truncated SW at {_CUT_W_PT}: {len(road)} -> {len(_cut_w)} pts '
      f'(cut end {_cut_w[0]}, removed {len(road) - len(_cut_w)} pts SW of the cut)')
road = _cut_w
trails = {}
trails['kml-roadspur'] = plane_path_kml(_dalu13)
# 2026-11-28 user (18:09 screenshot, red horizontal line): cut the
# entrance spur south of the line — the stretch south of it runs into
# blank space and ends in a rounded cap. Cut at plane y=37.4 (the red
# line at ~1595 px, calibrated 57 px/unit from pin ⑧ (572,560) =
# (34.75,19.31)), on segment 4->5 ([42.2,35.89]->[42.9,37.61]); the 入口
# junction at the spur's north end is untouched. Rounded by strokePath's
# round lineCap. Removed length ~10u.
_CUT_SPUR_Y = 37.4
_cut_s = []
for _i, _p in enumerate(trails['kml-roadspur']):
    if _p[1] <= _CUT_SPUR_Y:
        _cut_s.append(_p)
    else:
        _a = trails['kml-roadspur'][_i - 1]
        _f = (_CUT_SPUR_Y - _a[1]) / (_p[1] - _a[1])
        _cut_s.append([round(_a[0] + (_p[0] - _a[0]) * _f, 2), _CUT_SPUR_Y])
        break
print(f"entrance spur truncated at y={_CUT_SPUR_Y}: "
      f"{len(trails['kml-roadspur'])} -> {len(_cut_s)} pts (cut end {_cut_s[-1]})")
trails['kml-roadspur'] = _cut_s
_n_trail = 0
for _nm, _pts in kml_lines:
    if _nm in ('大路', '大路2', '航线01', '航行02'):
        continue
    _n_trail += 1
    trails[f'kml-trail-{_n_trail:02d}'] = plane_path_kml(_pts)
print(f"KML2 trails: {_n_trail} footpaths + 1 road spur (v15 trails + aerial west routes dropped)")
# 2026-11-28 user (18:29 screenshot, red vertical line): cut the riverside
# footpath kml-trail-20 east of the line — the stretch east of it turns
# south-east into blank space with no point on it (easternmost spot is
# 千层红山 at 131.05; no spot is east of the cut). Cut at plane x=136.6
# (red line at screen x=711px, calibrated 43.4 px/unit from 七星屿
# (123.34,11.13) at (133,892) and 千层红山 (131.05,27.65) at (465,1614)),
# on segment (135.79,14.73)->(137.32,14.56); the cut end is rounded by
# strokePath's round lineCap. The river/terrain are untouched (the red line
# also crosses the river, but only the trail is cut). No cars on trails
# (cars run D.road only), so nothing else depends on the removed stretch.
# Removed length ~14.2u (~780 m); 6 points. _cb shrinks with the trail, so
# the panorama framing tightens automatically.
_CUT_T20_X = 136.6
_t20 = trails['kml-trail-20']
_cut_t20 = []
for _i, _p in enumerate(_t20):
    if _p[0] <= _CUT_T20_X:
        _cut_t20.append(_p)
    else:
        _a = _t20[_i - 1]
        _f = (_CUT_T20_X - _a[0]) / (_p[0] - _a[0])
        _cut_t20.append([round(_CUT_T20_X, 2), round(_a[1] + (_p[1] - _a[1]) * _f, 2)])
        break
print(f"trail-20 truncated at x={_CUT_T20_X}: {len(_t20)} -> {len(_cut_t20)} pts "
      f"(cut end {_cut_t20[-1]}, removed {len(_t20) - len(_cut_t20)} pts east of the cut)")
trails['kml-trail-20'] = _cut_t20
# 2026-11-28 user (19:15 screenshot, red line): cut the riverside footpath
# kml-trail-01 at the red line — the stretch north of it (the zigzag +
# the south-east diagonal to (24.40,7.80)) is a dead-end spur into blank
# space with no point on it (no spot within 2u of segments [63]-[74]; the
# east end (24.40,7.80) has no other trail within 1.5u). The west-bank
# loop [0]-[62] (to 天空之镜 and the west bank, 10 spots) is kept. Red line
# calibrated 71 px/unit from 天空之镜 ③ (14.6,6.98) at screen (206,1350),
# 渡槽 (15.8,9.06), 龙碧滩 ② (12.18,13.56); line in plane coords
# y-5.97 = -0.18*(x-13.25); it crosses segment [62]->[63]
# (14.53,6.22)->(14.12,5.12) at (14.36,5.77) — the only crossing within
# the red line's own x-range. The cut end is rounded by strokePath's
# round lineCap. Routes: trail-01 [63]-[74] is on no spot's route, so
# routeStats should be unchanged (41 routed / 5 dashed). NOTE: the red
# line's west side is the long west-bank loop (62 pts, 10 spots), NOT a
# short tail — the dead-end spur is on the north/east side of the
# crossing, so that is what is cut. Removed length ~14.2u (~780 m);
# 12 points.
_CUT_T1_PT = (13.25, 5.97)
_CUT_T1_SLOPE = -0.18
def _t1_north(p):
    return (p[1] - _CUT_T1_PT[1]) - _CUT_T1_SLOPE * (p[0] - _CUT_T1_PT[0]) < 0
_t1 = trails['kml-trail-01']
_cut_t1 = []
for _i, _p in enumerate(_t1):
    if not _t1_north(_p):
        _cut_t1.append(_p)
    else:
        _a = _t1[_i - 1]
        _fa = (_a[1] - _CUT_T1_PT[1]) - _CUT_T1_SLOPE * (_a[0] - _CUT_T1_PT[0])
        _fb = (_p[1] - _CUT_T1_PT[1]) - _CUT_T1_SLOPE * (_p[0] - _CUT_T1_PT[0])
        _t = _fa / (_fa - _fb)
        _cut_t1.append([round(_a[0] + (_p[0] - _a[0]) * _t, 2),
                        round(_a[1] + (_p[1] - _a[1]) * _t, 2)])
        break
print(f"trail-01 truncated at red line {_CUT_T1_PT}: {len(_t1)} -> {len(_cut_t1)} pts "
      f"(cut end {_cut_t1[-1]}, removed {len(_t1) - len(_cut_t1)} pts north of the cut)")
trails['kml-trail-01'] = _cut_t1
bridges = [{'name': DISP_NAME.get(b['name'], b['name']), 'a': plane(*b['a']), 'b': plane(*b['b']),
            'susp': bool(b.get('suspension'))}
           for b in d['bridges']]
# ---------- v2: core-area roads/bridges from the 2026-11-28 aerial ----------
# ref-aerial-core-20261128.jpg (936x540, drone, near-nadir, ~2.5 m/px).
# Registered to the plane frame by a 6-param affine fit on 5 tie points
# (island W/E tips, N edge, S shore, KML 婆皇吊桥 midpoint), the plane side
# ---------- v3 rework (2026-11-28, 2nd round): west routes + bridge + pavilion
# from the re-registered aerial (thin-plate-spline fit on 8 tie points, all
# verified against the satellite/KML: bridge mid + dock from KML, island
# N/W/E/S tips + village from the satellite, rapids from KML).
# The 2026-11-28 1st-round affine (ICP of the aerial island onto the v15-mask
# island + 4 KML anchors) was WRONG: it was fit to the schematic v15 island,
# so it drifted ~250 m at the village, 144 m at the rapids, 54 m at the
# bridge — and it misread the bridge itself (the deck is at aerial px
# x≈628-640, not x≈592). The new TPS fit: affine residuals mean 95 m /
# max 208 m (W tip, a broad shoreline curve); TPS leave-one-out mean 154 m,
# max 634 m (rapids — isolated far-west point, exact-fit so the rapids
# itself is on); bridge/dock/village LOO 13/72/99 m. Ring check: of the
# 29 KML ring points inside the photo's coverage, 15 are on photo water and
# 14 are 9-73 m from water (near-shore; the merge's ring buffer covers them).
# The aerial is NOT orthorectified: used only for route alignments, never
# pasted as a base. Where it disagrees with KML/satellite, KML/satellite win.
# 婆皇吊桥: v15 draws it diagonally SE (34.5,23.5)->(38.2,28.9); the aerial
# shows the real bridge nearly N-S (aerial px (628,387)->(640,460)).
# Endpoints are the traced bridge ends (work/west_routes.json 'bridge');
# KML 婆皇吊桥 (35.69,26.01) is the traced deck's midpoint by construction.
# West river: rebuilt from the aerial water mask (warped by the TPS) —
# 2 loops (split by a 0.81-unit tree-shadow gap at the island's west tip,
# plane ~(19.4,22.8); merge_river OR-s all RW loops and the ring buffer
# bridges the gap). Photo-vs-KML disagreements are listed in the delivery
# report; the KML boat ring itself is untouched.
_BR = _WR['bridge']
for _b in bridges:
    if _b['name'] == '婆皇吊桥':
        _b['a'] = (round(_BR[0][0], 2), round(_BR[0][1], 2))
        _b['b'] = (round(_BR[-1][0], 2), round(_BR[-1][1], 2))
        print(f"bridge 婆皇吊桥 retraced to {_b['a']} -> {_b['b']} (was v15 diagonal (34.5,23.5) -> (38.2,28.9))")
# 十二官田桥 deck: RESTORED 2026-11-28 18:59 (user: draw it like a real
# bridge, aligned with the road). The old E-W deck (25.3,15.63)->(31.3,15.63)
# was removed 18:46 because it read as a stray bar: it did not follow the
# road and was ~3x longer than the fork is wide. The road to the bridge is
# kml-trail-03, which crosses the west fork at the KML spot (26.49,16.91)
# heading NW-SE at -144 deg; the water span along the trail is t=-0.2..+0.8
# (1.0 unit, measured on riverPath). New deck: 3.0 units along the trail,
# centred on the crossing (26.25,16.73), ends on the trail on both banks:
# (25.03,15.85)->(27.47,17.61). rails=True draws side rails + piers in
# drawBridge so it reads as a bridge, not a bar.
for _b in bridges:
    if _b['name'] == '十二官田桥':
        _b['a'] = (25.03, 15.85); _b['b'] = (27.47, 17.61); _b['rails'] = True
        print(f"bridge 十二官田桥 restored as railed bridge {_b['a']} -> {_b['b']} (trail-03, -144 deg)")
# white circular pavilion on the island (aerial px 597,205, TPS fit 2026-11-28;
# the old affine put it at (31.77,15.4) — that affine was fit to the schematic
# v15 island and was off by ~250 m at the village, so the pavilion moves)
_PAV_PLANE = (28.81, 19.06)
print(f'aerial pavilion at plane ({_PAV_PLANE[0]},{_PAV_PLANE[1]})')
# KML geometry -> v15 frame via the inverse affine (residuals <=127m, verified)
ring = [plane(*idw_inv_ll(lo, la)) for lo, la in kml_poly['航线主线']]
ring2 = [plane(*idw_inv_ll(lo, la)) for lo, la in _kml_line_by_name['航线01'][0]]
ring3 = [plane(*idw_inv_ll(lo, la)) for lo, la in _kml_line_by_name['航行02'][0]]
boundary = [plane(*idw_inv_ll(lo, la)) for lo, la in kml_poly['景区总面积']]

# roadside clear zone (2026-11-28 car fix): no tree within 1.5 plane units
# of the D.road centreline — the highway is ~1.6 wide (half-width 0.8) and a
# tree canopy reaches ~0.6, so 1.5 keeps every canopy off the road and well
# clear of the cars (which run on the centreline, half-width 0.30). The
# closest v15 tree was 0.08 units from the centreline — on the road itself.
# KML2: the clear zone covers the main road AND the entrance spur.
_road_polys = [np.array(road, dtype=float), np.array(trails['kml-roadspur'], dtype=float)]
def _dist_to_road(px, py):
    _best = 1e9
    for _rp in _road_polys:
        _a = _rp[:-1]; _b = _rp[1:]
        _ab = _b - _a; _ap = np.array([px, py]) - _a
        _t = np.clip((_ap * _ab).sum(1) / np.maximum((_ab * _ab).sum(1), 1e-9), 0, 1)
        _q = _a + _t[:, None] * _ab
        _best = min(_best, float(np.hypot(_q[:, 0] - px, _q[:, 1] - py).min()))
    return _best
trees = []
_n_cleared = 0
for lo, la, kind, sc in d['trees']:
    p = plane(lo, la)
    if _dist_to_road(p[0], p[1]) < 1.5:
        _n_cleared += 1
        continue
    trees.append([p[0], p[1], kind, sc, lift_of_v15(lo, la)])
print(f'trees: {len(trees)} kept, {_n_cleared} removed within 1.5 units of D.road')
flowers = []
for lo, la, k in d['flowers']:
    p = plane(lo, la)
    flowers.append([p[0], p[1], k])
villages = []
for v in d['villages']:
    p = plane(v['lon'], v['lat'])
    villages.append([p[0], p[1], v['n'], v.get('style', '')])
forest = []
for f in d['forest']:
    p = plane(f['lon'], f['lat'])
    forest.append([p[0], p[1], f['rx'], f['rz']])

# facility models -> small iso props (name kept for the legend/debug only)
KIND_PROP = {'service': 'house2', 'wc': 'wc', 'med': 'med', 'parking': 'park',
             'dock': 'dock', 'gate': 'gate', 'yamen': 'hall', 'temple': 'hall',
             'pavilion': 'pav', 'teahouse': 'pav', 'deck': 'deck', 'museum': 'hall',
             'farm': 'house2', 'corridor': 'corr', 'rapids': 'rapids', 'cave': 'cave',
             'hut': 'pav', 'purpledock': 'dock', 'mirror': 'mirror', 'bamboo': 'bamboo',
             'rocks': 'rocks', 'pillars': 'pillars', 'stairsdock': 'dock',
             'aqueduct': 'aqua', 'cafe': 'house', 'flowerhouse': 'house',
             'palms': 'palms', 'mound': 'mound'}
props = []
seen = set()
for f in d['facilityModels']:
    key = (f['kind'], round(f['lon'], 4), round(f['lat'], 4))
    if key in seen:
        continue
    seen.add(key)
    p = plane(f['lon'], f['lat'])
    props.append([p[0], p[1], KIND_PROP.get(f['kind'], 'house'),
                  f.get('name', ''), lift_of_v15(f['lon'], f['lat'])])
# aerial white circular pavilion (unnamed 'pav' prop; no name is invented)
_pav_lon = d['lon0'] + _PAV_PLANE[0]/cols*(d['lon1']-d['lon0'])
_pav_lat = d['lat1'] - _PAV_PLANE[1]/rows*(d['lat1']-d['lat0'])
props.append([_PAV_PLANE[0], _PAV_PLANE[1], 'pav', '',
              lift_of_v15(_pav_lon, _pav_lat)])
# 2026-11-28 user (18:12 "土司衙门的位置是不是错了？"): the hall model
# sits ~1.3u south of its KML marker — the v15 facility lon/lat
# (107.01697, 22.70718) is the old schematic position, while the KML
# marker (107.0447486514844, 22.72097969403871) -> plane (31.49, 33.02)
# agrees with the official guide map (SE of 出口, SW of 土司码头, N of
# the east-west road). The marker is right; only the house is off, so
# move the hall onto the marker (its south edge was overlapping the road).
_yamen_spot = next(s for s in spots if s['name'] == '土司衙门')
for _p in props:
    if _p[2] == 'hall' and _p[3] == '土司衙门':
        print(f"yamen hall moved: ({_p[0]}, {_p[1]}) -> "
              f"({_yamen_spot['x']}, {_yamen_spot['y']}) (KML marker)")
        _p[0], _p[1] = _yamen_spot['x'], _yamen_spot['y']
        _p[4] = lift_of_v15(107.0447486514844, 22.72097969403871)
parking = []
for pk in d['parking']:
    p = plane(pk['lon'], pk['lat'])
    parking.append(p)
moored = []
for m in d['moored']:
    p = plane(m['lon'], m['lat'])
    moored.append(p)

DATA = {
    'spots': spots,
    'trails': trails, 'road': road, 'bridges': bridges,
    'ring': ring, 'ring2': ring2, 'ring3': ring3, 'boundary': boundary,
    'trees': trees, 'flowers': flowers, 'villages': villages, 'forest': forest,
    'props': props, 'parking': parking, 'moored': moored,
    # terrain: v15 grid + affine (v15 lon/lat -> plane metres)
    'grid': {'cols': cols, 'rows': rows,
             'lon0': d['lon0'], 'lon1': d['lon1'], 'lat0': d['lat0'], 'lat1': d['lat1'],
             'h': hgrid,
             'lake': d['lake'], 'fields': d['fields'],
             'frame': 'guide-map (v15 lon/lat); KML points placed via inverse affine'},
}
# direct v15 lon/lat -> real lon/lat affine (kept for the report / sanity check):
def direct_affine():
    import numpy as np
    src = np.array([[107.0, 22.70193, 1], [107.076, 22.70193, 1],
                    [107.0, 22.72407, 1], [107.076, 22.72407, 1]], dtype=float)
    dst = np.array([[xf(lo, la)[0], xf(lo, la)[1]] for lo, la in
                    [(107.0, 22.70193), (107.076, 22.70193), (107.0, 22.72407), (107.076, 22.72407)]])
    c2, _, _, _ = np.linalg.lstsq(src, dst, rcond=None)
    return c2  # real_lon = c2[0][0]*lon + c2[1][0]*lat + c2[2][0]; real_lat likewise col 1
da = direct_affine()
# sanity: direct affine must reproduce xf() on the corners
for lo, la in [(107.0, 22.70193), (107.076, 22.72407), (107.02, 22.713)]:
    rlon = da[0][0] * lo + da[1][0] * la + da[2][0]
    rlat = da[0][1] * lo + da[1][1] * la + da[2][1]
    tlon, tlat = xf(lo, la)
    assert abs(rlon - tlon) < 1e-6 and abs(rlat - tlat) < 1e-6, (rlon, tlon, rlat, tlat)
print('direct affine verified against xf():', [round(float(v), 6) for v in da.flatten()])
# KML geometry in v15 frame: check the inverse placement of the ring/boundary
print('ring v15-frame lon %.5f-%.5f lat %.5f-%.5f' % (
    min(idw_inv_ll(lo, la)[0] for lo, la in kml_poly['航线主线']),
    max(idw_inv_ll(lo, la)[0] for lo, la in kml_poly['航线主线']),
    min(idw_inv_ll(lo, la)[1] for lo, la in kml_poly['航线主线']),
    max(idw_inv_ll(lo, la)[1] for lo, la in kml_poly['航线主线'])))
print('boundary v15-frame:', [(round(idw_inv_ll(lo, la)[0], 5), round(idw_inv_ll(lo, la)[1], 5)) for lo, la in kml_poly['景区总面积']])

# ---------- v3 rework (2026-11-28): vector river, KML middle/east terrain,
# west routes re-traced from the aerial, cars, boats, logo, views ----------
# river (2026-11-28, KML3 terrain): ONE polygon from the 4 KML3 bank
# lines — bank[0]+bank[1]+bank[2] (north chain, west->east) + bank[3]
# (south bank, east->west as stored). Replaces the merge of the v15 mask +
# the satellite east river + the ring buffer (work/merge_river.py), and
# the hand-traced satellite islands + north-arm channel below. The chain
# was verified to cover the boat ring 140/140 with 0 self-intersections.
sys.path.insert(0, SRC)  # merge_river.py + contour.py live in src/
from merge_river import merge_river_kml3, ring_coverage
_kml3_chain = (plane_path_kml(kml3_banks[0]) + plane_path_kml(kml3_banks[1])[1:]
               + plane_path_kml(kml3_banks[2])[1:] + plane_path_kml(kml3_banks[3]))
_merged = merge_river_kml3(_kml3_chain)
_cov = ring_coverage(_merged, ring)
print(f'KML3 river: {len(_merged)} loops, {sum(len(l) for l in _merged)} pts, '
      f'ring coverage {_cov.sum()}/{len(_cov)}')
assert _cov.all(), 'KML3 river does not cover the whole boat ring'
DATA['riverPath'] = _merged
DATA.pop('river', None); DATA.pop('riverRect', None)
# east green: REMOVED 2026-11-28 (user, live screenshot 图3 "这里为什么多出
# 一块绿色的地？"). The east-bank green landmass (north edge = KML3 south
# bank x 101.5-128.5, south edge y=30) read as an extra block of green land
# on the white paper — per the white-background rule that area is paper,
# not land. Cause verified by containment: test points (115,25), (120,22),
# (110,27), (125,25) are inside eastGreen but NOT inside the boat ring or
# the river — so this fill alone caused it (not the 景区总面积 boundary,
# which is never filled). The islands in the river stay green (D.islands);
# only this south-bank block goes white.
DATA['eastGreen'] = []
print('east green: removed (0 pts) — south-bank block back to paper white')
# ---------- 2026-11-28 terrain (KML3): 15 island outlines ----------
# The KML3 '岛' outlines replace the 5 satellite-traced islands (伦岛,
# 那兰岛, 星屿湾/七星屿, 海马岛, 蓬莱岛) and the north-arm channel patch:
# the arm is part of the river now, so 文阁桥 is on water by construction.
# Outlines are named by the KML point they contain (婆皇岛, 伦岛, 那兰岛,
# 七星屿, 海马岛, 蓬莱岛, 相思阿秀); the rest are small islets named by
# their nearest island point. Unclosed LineStrings are closed by joining
# their endpoints (gaps <=0.01u, ~1 m). Resampled to ~1 pt per 0.4u.
from contour import resample as _resample, chaikin as _chaikin
from matplotlib.path import Path as _MplPath
_ISL_NAMES = {}
_ISL_POINT_NAMES = ('婆皇岛', '伦岛', '那兰岛', '七星屿', '星屿湾', '海马岛', '蓬莱岛', '相思阿秀')
def _isl_name(_poly, _i):
    _path = _MplPath(np.asarray(_poly, dtype=float))
    _inside = []
    for _nm, (_lo, _la) in kml_pts.items():
        _p = plane(*idw_inv_ll(_lo, _la))
        if _path.contains_point(_p):
            _inside.append(_nm)
    # prefer an island point name (an outline can also contain halls,
    # bridges or docks, e.g. 婆皇岛 holds 四面厅); else any contained point
    for _nm in _ISL_POINT_NAMES:
        if _nm in _inside:
            return _nm
    if _inside:
        return _inside[0]
    _cx = sum(p[0] for p in _poly) / len(_poly)
    _cy = sum(p[1] for p in _poly) / len(_poly)
    _near = min(kml_pts.items(),
                key=lambda kv: math.hypot(plane(*idw_inv_ll(*kv[1]))[0] - _cx,
                                          plane(*idw_inv_ll(*kv[1]))[1] - _cy))
    return f"{_near[0]}旁小岛{_i}"
DATA['islands'] = {}
for _i, (_kind, _pts) in enumerate(kml3_islands):
    _pp = plane_path_kml(_pts)
    if _kind == 'L':
        _pp = _pp + [_pp[0]]  # close the unclosed island line
    _closed = np.vstack([np.asarray(_pp, dtype=float), np.asarray(_pp[0], dtype=float)])
    _per = float(np.sum(np.hypot(np.diff(_closed[:, 0]), np.diff(_closed[:, 1]))))
    _n = max(6, int(_per / 0.4))
    _rs = _resample(np.asarray(_pp, dtype=float), _n, closed=True)
    # 2026-11-28 user (18:17 "地形的轮廓…圆润一些…像老鼠"): the KML
    # island outlines have hard corners. Chaikin corner-cutting, 2 iters
    # (same as the river loops in merge_river), then resample back to
    # ~0.4u spacing so the point count stays the same. Corners are cut by
    # <=0.04u and areas change by <2.5% on the smoothed islands — shape
    # and position barely move, shorelines just go smooth. Only islands
    # >=2u^2 are smoothed: the tiny sandbars would shrink proportionally
    # far more (up to 24%), and the 相思阿秀 spot sits exactly ON its
    # 0.8u^2 island's southern tip (0.0u from the edge), so cutting that
    # tip would push the spot into the water. The river is NOT touched
    # here (already Chaikin-smoothed in the merge), so the 140/140 ring
    # coverage cannot drop from this.
    _area_pre = abs(0.5 * sum(_rs[i][0] * _rs[(i + 1) % len(_rs)][1]
                              - _rs[(i + 1) % len(_rs)][0] * _rs[i][1]
                              for i in range(len(_rs))))
    if _area_pre >= 2.0:
        _rs = _resample(_chaikin(_rs, 2, closed=True), _n, closed=True)
    _nm = _isl_name(_pp, _i)
    assert _nm not in DATA['islands'], f'duplicate island name {_nm}'
    DATA['islands'][_nm] = [[round(float(x), 2), round(float(y), 2)] for x, y in _rs]
# the north arm is part of the KML3 river now — no separate channel patch
DATA['channels'] = {}
print(f"islands (KML3): {', '.join(f'{k} {len(v)}pts' for k, v in DATA['islands'].items())}; "
      f"channels: none (north arm is in the river)")
# trees standing in open water (the v15 trees predate the v3 river, and the
# new islands only cover some of them): nudge each to the nearest land
# point (not in the river, not in a channel). Island trees stay put.
def _pip(_x, _y, _poly):
    _inside = False; _n = len(_poly)
    for _i in range(_n):
        _x1, _y1 = _poly[_i]; _x2, _y2 = _poly[(_i + 1) % _n]
        if ((_y1 > _y) != (_y2 > _y)) and (_x < (_x2 - _x1) * (_y - _y1) / (_y2 - _y1) + _x1):
            _inside = not _inside
    return _inside
def _in_river(_x, _y):
    _ins = False
    for _lp in _merged:
        if _pip(_x, _y, _lp):
            _ins = not _ins
    return _ins
_n_nudged = 0
for _t in DATA['trees']:
    _x, _y = _t[0], _t[1]
    _on_isl = any(_pip(_x, _y, _p) for _p in DATA['islands'].values())
    if _in_river(_x, _y) and not _on_isl:
        _found = None
        for _r in (0.5, 1, 1.5, 2, 2.5, 3, 4, 5):
            for _k in range(16):
                _a = _k / 16 * 2 * math.pi
                _nx, _ny = _x + math.cos(_a) * _r, _y + math.sin(_a) * _r
                if not _in_river(_nx, _ny) and not any(
                        _pip(_nx, _ny, _c) for _c in DATA['channels'].values()):
                    _found = (_nx, _ny)
                    break
            if _found:
                break
        if _found:
            _t[0], _t[1] = round(_found[0], 2), round(_found[1], 2)
            _n_nudged += 1
print(f'trees nudged out of open water: {_n_nudged}')
# plant trees on the new KML3 islands that came out bare (2026-11-28,
# KML3 round): target ~0.25 trees per unit^2, the density of the big
# islands (婆皇岛 26/137, 伦岛 15/62, 那兰岛 34/73). Only islands >=1u^2
# and below 0.15/u^2 get trees; tiny sandbars stay bare. Deterministic
# (seeded per island), >=0.5u from the shore, >=1.0u from any spot, >=0.8u
# from other trees; kind/scale sampled from the big islands' trees.
def _dist_to_poly(_x, _y, _poly):
    _best = 1e9
    for _i in range(len(_poly)):
        _ax, _ay = _poly[_i]; _bx, _by = _poly[(_i + 1) % len(_poly)]
        _abx, _aby = _bx - _ax, _by - _ay
        _t = max(0.0, min(1.0, ((_x - _ax) * _abx + (_y - _ay) * _aby)
                          / max(_abx * _abx + _aby * _aby, 1e-9)))
        _qx, _qy = _ax + _t * _abx, _ay + _t * _aby
        _best = min(_best, math.hypot(_x - _qx, _y - _qy))
    return _best
_big_isl = [DATA['islands'][k] for k in ('婆皇岛', '伦岛', '那兰岛') if k in DATA['islands']]
_big_trees = [t for t in DATA['trees']
              if any(_pip(t[0], t[1], _p) for _p in _big_isl)]
_kind_pool = [(t[2], t[3]) for t in _big_trees] or [(0, 1.0)]
_n_planted = 0
for _nm, _poly in DATA['islands'].items():
    _area = abs(0.5 * sum(_poly[i][0] * _poly[(i + 1) % len(_poly)][1]
                          - _poly[(i + 1) % len(_poly)][0] * _poly[i][1]
                          for i in range(len(_poly))))
    if _area < 1.0:
        continue
    _have = sum(1 for t in DATA['trees'] if _pip(t[0], t[1], _poly))
    _want = int(round(_area * 0.25))
    if _have >= _want or _have / max(_area, 0.1) >= 0.15:
        continue
    _rng = np.random.default_rng(abs(hash(_nm)) % (2 ** 31))
    _xs = [p[0] for p in _poly]; _ys = [p[1] for p in _poly]
    _tries = 0
    while _have < _want and _tries < 200:
        _tries += 1
        _x = _rng.uniform(min(_xs), max(_xs)); _y = _rng.uniform(min(_ys), max(_ys))
        if not _pip(_x, _y, _poly):
            continue
        if _dist_to_poly(_x, _y, _poly) < 0.5:
            continue
        if any(math.hypot(_x - s['x'], _y - s['y']) < 1.0 for s in spots):
            continue
        if any(math.hypot(_x - t[0], _y - t[1]) < 0.8 for t in DATA['trees']):
            continue
        _kind, _sc = _kind_pool[int(_rng.integers(0, len(_kind_pool)))]
        _lo = d['lon0'] + _x / cols * (d['lon1'] - d['lon0'])
        _la = d['lat1'] - _y / rows * (d['lat1'] - d['lat0'])
        DATA['trees'].append([round(float(_x), 2), round(float(_y), 2),
                              _kind, float(_sc), lift_of_v15(_lo, _la)])
        _have += 1; _n_planted += 1
print(f'island trees planted: {_n_planted} (total trees now {len(DATA["trees"])})')
# flowers in open water (the KML3 river is wider than the old one in
# places, so 25 bank flowers now sit in the water): nudge to the nearest
# land point, same rule as the trees. Flowers on islands stay put.
_n_fl = 0
for _f in DATA['flowers']:
    _x, _y = _f[0], _f[1]
    _on_isl = any(_pip(_x, _y, _p) for _p in DATA['islands'].values())
    if _in_river(_x, _y) and not _on_isl:
        _found = None
        for _r in (0.5, 1, 1.5, 2, 2.5, 3, 4, 5):
            for _k in range(16):
                _a = _k / 16 * 2 * math.pi
                _nx, _ny = _x + math.cos(_a) * _r, _y + math.sin(_a) * _r
                if not _in_river(_nx, _ny):
                    _found = (_nx, _ny)
                    break
            if _found:
                break
        if _found:
            _f[0], _f[1] = round(_found[0], 2), round(_found[1], 2)
            _n_fl += 1
print(f'flowers nudged out of open water: {_n_fl} (total flowers {len(DATA["flowers"])})')
# moored boats carry their heading (nearest KML ring segment)
DATA['moored'] = _MA
# ---------- 2026-11-28 user removals (17:30-17:32, live screenshots) ----------
# (1) red circles 图1: the 37 soft-sage forest blobs (D.forest) and the 4
# dark-semicircle 'cave' props (燕子洞/水林迷境石洞/潮音洞/茶峒) go.
# (2) "把树和房子也全部去掉": all trees (377 built + the island plantings
# above) and all houses go — the 18 village clusters (55 box houses) and
# the house-like props (house/house2/wc/med). (3) 17:41, live screenshot:
# the 9 diagonal wooden dock planks ('dock': brown #7a5c3e + cream stripe,
# 24 flat px, sticking into the water — the "杆子" circled by 潮音洞, and
# the same planks at 百辣码头/桃花渡码头/滨河步道/十二官田桥/官田码头, plus
# 4 more at the deleted 仙家渡口) go too. The dock SPOTS (markers/labels)
# stay — only the plank graphics are removed. (4) 17:52 + 17:58, live
# screenshots: the flat green "eye" (diamond/lens with a lighter triangular
# facet) in the river on the boat route — it is the 'mound' prop (low-poly
# bump: flat sage ellipse + lighter facet, template drawProp 'mound'), NOT
# an island and NOT a hill model. There were 2: 相思阿秀 (45.54,21.97,
# just north of the 相思阿秀 spot/island) and 蓬莱岛 (37.98,24.13, west end
# of 蓬莱岛）. The user first asked for only the 相思阿秀 one (17:52),
# then for ALL of them everywhere (17:58), so the whole 'mound' kind goes.
# The islands (incl. 蓬莱岛/相思阿秀） and the spots/labels stay.
# (5) 18:16, live screenshot: the small "comb" of thin vertical dark-green
# lines on the riverbank — it is the 'bamboo' prop (template drawProp
# 'bamboo': 1.6px #5d8a62 vertical stalks). There were 3: 水林竹林
# (13.5,19.49, by 水林秘境）, 龙碧滩竹林 (10.68,11.32, by 瀑上圩场）,
# 茶峒竹林 (17.13,11.32, by 农文旅观光产业园） — the three circled
# spots in the screenshot. The whole 'bamboo' kind goes, everywhere.
# Kept props: gate/hall/pav/corr/mirror/rocks/pillars/park (gates, halls,
# pavilions, corridors, peaks, parking, flowers, boats, cars, bridges).
# The 'deck' and 'aqua' kinds now have 0 instances left (their only props,
# 观景台 and 渡槽, were removed by name 2026-11-28 18:46 — see (7) below).
# These removals happen after all building, so the island planting above
# cannot re-add trees; the earlier "nudged/planted" prints describe the
# pre-removal state.
# (7) 18:46, live screenshot: two more of the three circled bars —
#   the small tan rectangle in the blank area NW of 渡槽 is the 'deck'
#   prop "观景台" (18.14,6.4; template drawProp 'deck': 18x8 #c2b28e
#   rect, measured on the screenshot at plane (18.18,6.60));
#   the short bar right of the 渡槽 label is the 'aqua' prop "渡槽"
#   (16.93,9.67; drawProp 'aqua': 24-wide #9a8a6a line, measured at
#   plane (17.28,9.49)). Removed by NAME, not by kind — each kind has
#   only this one instance, but the removal is scoped to these two
#   props, not the kinds. (The third bar, the 十二官田桥 bridge deck,
#   is removed from `bridges` above.)
_REMOVED_PROP_NAMES = {'观景台', '渡槽'}
_REMOVED_PROP_KINDS = {'cave', 'palms', 'house', 'house2', 'wc', 'med', 'dock', 'mound', 'bamboo', 'rapids'}
_n_rm_trees = len(DATA['trees']); DATA['trees'] = []
_n_rm_vil = len(DATA['villages']); DATA['villages'] = []
_n_rm_forest = len(DATA['forest']); DATA['forest'] = []
_n_props_before = len(DATA['props'])
DATA['props'] = [p for p in DATA['props'] if p[2] not in _REMOVED_PROP_KINDS and p[3] not in _REMOVED_PROP_NAMES]
print(f"removals (user 2026-11-28): trees {_n_rm_trees}->0, "
      f"villages {_n_rm_vil}->0, forest blobs {_n_rm_forest}->0, "
      f"props {_n_props_before}->{len(DATA['props'])} "
      f"(removed kinds {sorted(_REMOVED_PROP_KINDS)}, "
      f"removed names {sorted(_REMOVED_PROP_NAMES)}); "
      f"kept {len(DATA['flowers'])} flowers")
# ---------- 2026-11-28 user (18:19): flowers + trees ON THE ISLANDS ----------
# Cube trees (15:58 model: isometric cube canopy, thin brown trunk, soft
# elliptical shadow, 3 size tiers) and sprite flowers (17:02 model: thin
# green stem + 5 petals + warm yellow centre), restored on the 15 islands
# only — the mainland stays tree-free (user 17:30) and the flower-field
# flowers are untouched. Trees scattered, flowers in clusters; keep clear
# of spots (>=1.0u), trails/roads/bridges (>=0.5u), props (>=1.0u),
# shore (>=0.5u) and other trees (>=0.8u); tiny sandbars (<1u^2) get no
# trees and no flower clusters. Deterministic (crc32 seed per island).
# Runs AFTER the removals above, so these are the only trees in DATA.
import zlib as _zlib
def _dist_to_lines(_x, _y, _lines):
    _best = 1e9
    for _ln in _lines:
        for _i in range(len(_ln) - 1):
            _ax, _ay = _ln[_i]; _bx, _by = _ln[_i + 1]
            _abx, _aby = _bx - _ax, _by - _ay
            _t = max(0.0, min(1.0, ((_x - _ax) * _abx + (_y - _ay) * _aby)
                              / max(_abx * _abx + _aby * _aby, 1e-9)))
            _best = min(_best, math.hypot(_x - (_ax + _t * _abx), _y - (_ay + _t * _aby)))
    return _best
_isl_lines = [road, trails['kml-roadspur']] + list(trails.values()) + \
    [[b['a'], b['b']] for b in bridges]
_n_isl_trees = 0; _n_isl_flowers = 0
for _nm, _poly in DATA['islands'].items():
    _area = abs(0.5 * sum(_poly[i][0] * _poly[(i + 1) % len(_poly)][1]
                          - _poly[(i + 1) % len(_poly)][0] * _poly[i][1]
                          for i in range(len(_poly))))
    _rng = np.random.default_rng(_zlib.crc32(_nm.encode('utf-8')))
    _xs = [p[0] for p in _poly]; _ys = [p[1] for p in _poly]
    # trees: ~0.2/u^2, scattered
    if _area >= 1.0:
        _want_t = int(round(_area * 0.2))
        _have_t = 0; _tries = 0
        while _have_t < _want_t and _tries < 400:
            _tries += 1
            _x = _rng.uniform(min(_xs), max(_xs)); _y = _rng.uniform(min(_ys), max(_ys))
            if not _pip(_x, _y, _poly):
                continue
            if _dist_to_poly(_x, _y, _poly) < 0.5:
                continue
            if any(math.hypot(_x - s['x'], _y - s['y']) < 1.0 for s in spots):
                continue
            if _dist_to_lines(_x, _y, _isl_lines) < 0.5:
                continue
            if any(math.hypot(_x - p[0], _y - p[1]) < 1.0 for p in DATA['props']):
                continue
            if any(math.hypot(_x - f[0], _y - f[1]) < 0.6 for f in DATA['flowers']):
                continue
            if any(math.hypot(_x - t[0], _y - t[1]) < 0.8 for t in DATA['trees']):
                continue
            _kind = str(_rng.choice(['broad', 'spruce', 'bloom'], p=[0.49, 0.45, 0.06]))
            _sc = float(_rng.choice([0.9, 1.0, 1.1, 1.2, 1.35, 1.5]))
            _lo = d['lon0'] + _x / cols * (d['lon1'] - d['lon0'])
            _la = d['lat1'] - _y / rows * (d['lat1'] - d['lat0'])
            DATA['trees'].append([round(float(_x), 2), round(float(_y), 2),
                                  _kind, _sc, lift_of_v15(_lo, _la)])
            _have_t += 1; _n_isl_trees += 1
    # flowers: clusters of 6-9, ~1 cluster per 20u^2
    if _area >= 2.0:
        _n_cl = max(1, int(round(_area / 20.0)))
        _centres = []
        for _c in range(_n_cl):
            _cx = _cy = None; _tries = 0
            while _tries < 200:
                _tries += 1
                _x = _rng.uniform(min(_xs), max(_xs)); _y = _rng.uniform(min(_ys), max(_ys))
                if not _pip(_x, _y, _poly):
                    continue
                if _dist_to_poly(_x, _y, _poly) < 0.8:
                    continue
                if any(math.hypot(_x - s['x'], _y - s['y']) < 1.2 for s in spots):
                    continue
                if _dist_to_lines(_x, _y, _isl_lines) < 0.8:
                    continue
                if any(math.hypot(_x - p[0], _y - p[1]) < 1.0 for p in DATA['props']):
                    continue
                if any(math.hypot(_x - c[0], _y - c[1]) < 3.0 for c in _centres):
                    continue
                _cx, _cy = _x, _y
                break
            if _cx is None:
                continue
            _centres.append((_cx, _cy))
            for _k in range(int(_rng.integers(6, 10))):
                _a = _rng.uniform(0, 2 * math.pi); _r = _rng.uniform(0, 0.7)
                _fx, _fy = _cx + math.cos(_a) * _r, _cy + math.sin(_a) * _r
                if not _pip(_fx, _fy, _poly) or _dist_to_poly(_fx, _fy, _poly) < 0.4:
                    continue
                if any(math.hypot(_fx - s['x'], _fy - s['y']) < 1.0 for s in spots):
                    continue
                _fk = int(_rng.choice([0, 0, 1, 3, 3, 5, 4]))
                DATA['flowers'].append([round(float(_fx), 2), round(float(_fy), 2), _fk])
                _n_isl_flowers += 1
print(f'island trees+flowers: {_n_isl_trees} trees, {_n_isl_flowers} flowers '
      f'(total trees {len(DATA["trees"])}, total flowers {len(DATA["flowers"])})')
# ---------- 2026-11-28 user (23:52): reference-style models + peripheral greenery ----------
# The user sent the official guide-map panorama as the style reference
# (bright cyan river, pale green land, green conical hills, dense round /
# conical trees, small brown houses, blue P + WC icons) and asked to
# generate, in that style: spot models, peripheral greenery, toilets and
# parking. Terrain (river/islands/roads/spots) and labels are NOT touched
# — only models/greenery are added to DATA, and they are baked into the
# base-map bitmap by the clean export (the live template draws no ground
# models any more). Runs AFTER the removals above, so nothing here is
# stripped. All placement is deterministic (seeded RNG) and keeps clear
# of spots (>=1.0u), roads/trails/bridges (>=0.5u), props (>=1.0u) and
# the river (land test = not in the merged river, not in a channel).
def _on_land2(_x, _y):
    if _in_river(_x, _y):
        return False
    if any(_pip(_x, _y, _c) for _c in DATA['channels'].values()):
        return False
    return True
def _on_island2(_x, _y):
    return any(_pip(_x, _y, _p) for _p in DATA['islands'].values())
# (1) toilets + medical point: the v15 facilityModels HAVE 7 wc + 1 med
# (they were stripped by the 17:30 removal because they rendered as
# little houses; the user now wants them as blue WC icons, so restore
# them here from the same source — no positions are invented).
_n_wc = 0
for _f in d['facilityModels']:
    if _f['kind'] not in ('wc', 'med'):
        continue
    _p = plane(_f['lon'], _f['lat'])
    DATA['props'].append([round(float(_p[0]), 2), round(float(_p[1]), 2),
                          KIND_PROP.get(_f['kind'], 'house'), _f.get('name', ''),
                          lift_of_v15(_f['lon'], _f['lat'])])
    _n_wc += 1
print(f'reference-style toilets restored: {_n_wc} (7 wc + 1 med from v15 facilityModels)')
# (2) villages: small brown house clusters (v15 source, stripped 17:30).
# The reference panorama is dotted with them; restore as-is.
_n_vil = 0
for _v in d['villages']:
    _p = plane(_v['lon'], _v['lat'])
    DATA['villages'].append([round(float(_p[0]), 2), round(float(_p[1]), 2),
                             _v['n'], _v.get('style', '')])
    _n_vil += 1
print(f'reference-style villages restored: {_n_vil} clusters')
# (3) spot models: a small pavilion/house beside every spot that has no
# prop within 2u. Try west-side directions first (labels sit east of the
# dot), then the rest; the model must land on land, clear of roads/spots/
# props/trees. Spots that find no legal spot keep no model (dot+label only).
_ref_lines = [road, trails['kml-roadspur']] + list(trails.values()) + \
    [[b['a'], b['b']] for b in bridges]
_n_spot_models = 0
for _s in spots:
    if any(math.hypot(_s['x'] - _p[0], _s['y'] - _p[1]) < 2.0 for _p in DATA['props']):
        continue
    _kind = 'pav' if _s.get('major') else 'house'
    _placed = None
    for _r in (1.2, 1.8):
        for _a in (math.pi, math.pi * 0.75, math.pi * 1.25, math.pi / 2, -math.pi / 2,
                   math.pi * 0.25, -math.pi * 0.25, 0.0):
            _x = _s['x'] + math.cos(_a) * _r; _y = _s['y'] + math.sin(_a) * _r
            if not (-1.0 <= _x <= 138.0 and -0.5 <= _y <= 47.5):
                continue
            # land = mainland OR island: _in_river is True inside the
            # river loop, which also covers island interiors (the loop
            # has no holes), so island points must be accepted via
            # _on_island2 — otherwise island spots never get a model.
            if not (_on_land2(_x, _y) or _on_island2(_x, _y)):
                continue
            if _dist_to_lines(_x, _y, _ref_lines) < 0.5:
                continue
            if any(math.hypot(_x - _q['x'], _y - _q['y']) < 1.0 for _q in spots):
                continue
            if any(math.hypot(_x - _p[0], _y - _p[1]) < 1.0 for _p in DATA['props']):
                continue
            if any(math.hypot(_x - _t[0], _y - _t[1]) < 0.8 for _t in DATA['trees']):
                continue
            _placed = (_x, _y)
            break
        if _placed:
            break
    if _placed:
        _lo = d['lon0'] + _placed[0] / cols * (d['lon1'] - d['lon0'])
        _la = d['lat1'] - _placed[1] / rows * (d['lat1'] - d['lat0'])
        DATA['props'].append([round(float(_placed[0]), 2), round(float(_placed[1]), 2),
                              _kind, '', lift_of_v15(_lo, _la)])
        _n_spot_models += 1
print(f'reference-style spot models: {_n_spot_models} added (spots without a prop nearby)')
# (4) peripheral greenery: mainland trees + forest groves + conical hills.
# Mainland trees: rejection sampling on land (not river/channel/island),
# clear of roads (>=1.0u), spots (>=1.5u), props (>=1.0u), other trees
# (>=1.5u). Forest groves: soft light-green blobs in open land.
# Conical hills ('hill' props, drawn as layered green triangles like the
# reference peaks): scattered along the map periphery (within 12u of an
# edge), on land, clear of roads/spots/props.
_rng2 = np.random.default_rng(20261128)
_n_main_trees = 0; _tries = 0
while _n_main_trees < 140 and _tries < 20000:
    _tries += 1
    _x = float(_rng2.uniform(0, 137)); _y = float(_rng2.uniform(0, 47))
    if not _on_land2(_x, _y):
        continue
    if _on_island2(_x, _y):
        continue
    if _dist_to_lines(_x, _y, _ref_lines) < 1.0:
        continue
    if any(math.hypot(_x - _s['x'], _y - _s['y']) < 1.5 for _s in spots):
        continue
    if any(math.hypot(_x - _p[0], _y - _p[1]) < 1.0 for _p in DATA['props']):
        continue
    if any(math.hypot(_x - _t[0], _y - _t[1]) < 1.5 for _t in DATA['trees']):
        continue
    _kind = str(_rng2.choice(['broad', 'spruce', 'bloom'], p=[0.5, 0.44, 0.06]))
    _sc = float(_rng2.choice([0.9, 1.0, 1.1, 1.2, 1.35, 1.5]))
    _lo = d['lon0'] + _x / cols * (d['lon1'] - d['lon0'])
    _la = d['lat1'] - _y / rows * (d['lat1'] - d['lat0'])
    DATA['trees'].append([round(_x, 2), round(_y, 2), _kind, _sc, lift_of_v15(_lo, _la)])
    _n_main_trees += 1
print(f'peripheral mainland trees: {_n_main_trees} (total trees {len(DATA["trees"])})')
# forest groves REMOVED 2026-11-29 (user: red-circled pale-green blobs all
# go). The loop still runs with the same RNG draws and accept/reject logic
# so the conical-hill sampling below lands in exactly the same spots, but
# the groves go into a throwaway list instead of DATA['forest'] (which
# stays [] — it was cleared above). Nothing green-blob is drawn any more.
_groves_tmp = []
_n_groves = 0; _tries = 0
while _n_groves < 12 and _tries < 5000:
    _tries += 1
    _x = float(_rng2.uniform(2, 135)); _y = float(_rng2.uniform(2, 45))
    _rx = float(_rng2.uniform(1.5, 3.5)); _rz = float(_rng2.uniform(1.5, 3.0))
    if not _on_land2(_x, _y) or _on_island2(_x, _y):
        continue
    if _dist_to_lines(_x, _y, _ref_lines) < _rx:
        continue
    if any(math.hypot(_x - _s['x'], _y - _s['y']) < 2.0 for _s in spots):
        continue
    if any(math.hypot(_x - _p[0], _y - _p[1]) < 2.0 for _p in DATA['props']):
        continue
    if any(math.hypot(_x - _g[0], _y - _g[1]) < 6.0 for _g in _groves_tmp):
        continue
    _groves_tmp.append([round(_x, 2), round(_y, 2), round(_rx, 2), round(_rz, 2)])
    _n_groves += 1
print(f'peripheral forest groves: 0 (12 generated but discarded by user request)')
_n_hills = 0; _tries = 0
while _n_hills < 10 and _tries < 5000:
    _tries += 1
    _x = float(_rng2.uniform(0, 137)); _y = float(_rng2.uniform(0, 47))
    if min(_x, 137 - _x, _y, 47 - _y) > 12:
        continue
    if not _on_land2(_x, _y) or _on_island2(_x, _y):
        continue
    if _dist_to_lines(_x, _y, _ref_lines) < 1.0:
        continue
    if any(math.hypot(_x - _s['x'], _y - _s['y']) < 2.0 for _s in spots):
        continue
    if any(math.hypot(_x - _p[0], _y - _p[1]) < 2.0 for _p in DATA['props']):
        continue
    if any(math.hypot(_x - _t[0], _y - _t[1]) < 1.5 for _t in DATA['trees']):
        continue
    _lo = d['lon0'] + _x / cols * (d['lon1'] - d['lon0'])
    _la = d['lat1'] - _y / rows * (d['lat1'] - d['lat0'])
    DATA['props'].append([round(_x, 2), round(_y, 2), 'hill', '', lift_of_v15(_lo, _la)])
    _n_hills += 1
print(f'peripheral conical hills: {_n_hills} (kind hill)')
# ---------- 2026-11-29 user (00:14): riverside boardwalk, west river east bank ----------
# The user sent 图一 (wooden boardwalk: light wood planks + posts/rails
# along the water) and 图二 (red line on the west river's east bank, from
# the 龙碧滩 bend south to just past 霞客栈道）. The path follows the KML3
# river polygon's east-bank chain (27-pt run (14.25,17.85)->(11.69,11.14)),
# offset 0.25u west so the deck sits on the water's edge like 图一.
# Clearance (checked): 霞客栈道 dot 0.68u, 花千谷 dot 1.60u, no trees
# within 0.8u; 花千谷怪石 0.42u and the pavilion 0.55u draw above it (top
# layer). Baked into the base-map bitmap by the clean export.
DATA['boardwalk'] = [[12.11, 11.71], [12.32, 11.92], [12.53, 12.13], [12.74, 12.34], [12.9, 12.58], [13.1, 12.81], [13.2, 13.08], [13.3, 13.34], [13.4, 13.61], [13.48, 13.88], [13.56, 14.16], [13.6, 14.44], [13.6, 14.74], [13.6, 15.04], [13.6, 15.34], [13.63, 15.63], [13.7, 15.91]]
print(f"riverside boardwalk: {len(DATA['boardwalk'])} pts, 龙碧滩 bend -> past 霞客栈道")
# view centres: geometric centre of each section on the river midline;
# z = fit multiplier so the section fills ~85% of the screen width.
# (The previous views_mid_east.json had mid/east plane+ll inconsistent with
# each other and mid pointing at the east, so the centres are recomputed
# here from the section geometry instead.)
_cb_x = ([s['x'] for s in spots] + [p[0] for p in ring] + [p[0] for p in road]
         + [p[0] for t in trails.values() for p in t])
_cb_w = max(_cb_x) - min(_cb_x)
def _mkview(cx, cy, w):
    lon = d['lon0'] + cx/cols*(d['lon1']-d['lon0'])
    lat = d['lat1'] - cy/rows*(d['lat1']-d['lat0'])
    return {'ll': [round(lon, 5), round(lat, 5)],
            'plane': [round(cx, 1), round(cy, 1)],
            'z': round(0.85*_cb_w/w, 2)}
DATA['views'] = {
    'west': _mkview(27.5, 19.5, 55),
    'mid': _mkview(75.0, 19.0, 40),
    'east': _mkview(120.0, 17.5, 51),
}
DATA['logo'] = 'data:image/png;base64,' + _LOGO_B64
DATA['baseMap'] = 'data:image/png;base64,' + _BASEMAP_B64
DATA['baseMapRect'] = _BASEMAP_RECT
print(f"baseMap: {len(_BASEMAP_B64)} base64 chars (clean export 4800x1660, rect {_BASEMAP_RECT})")
print(f"views (content width {_cb_w:.0f}): " +
      ', '.join(f"{k} plane {v['plane']} z {v['z']}" for k, v in DATA['views'].items()))
print(f'logo: {len(_LOGO_B64)} base64 chars (cropped 610x156 transparent PNG)')
# slim the grid payload: the flat renderer needs only the frame, not the
# height grid, the raw lake mask or the field colours
del DATA['grid']['h']
del DATA['grid']['lake']
del DATA['grid']['fields']

DATA['corr'] = {
    'eps': _IDW_EPS,
    'names': _ctrl_names,
    'fwd': {'pts': [[round(float(v), 1) for v in p] for p in _ctrl_src],
            'res': [[round(float(v), 1) for v in r] for r in _res_fwd]},
    'inv': {'pts': [[round(float(v), 1) for v in p] for p in _ctrl_dst],
            'res': [[round(float(v), 1) for v in r] for r in _res_inv]},
}
DATA['affine'] = {'o': [107.03, 22.715],
                  'c': [[round(float(v), 8) for v in row] for row in coef]}

tpl = open(TPL, encoding='utf-8').read()
html = tpl.replace('__DATA_JSON__', json.dumps(DATA, ensure_ascii=False, separators=(',', ':')))
open(OUT, 'w', encoding='utf-8').write(html)
import os, hashlib
b = open(OUT, 'rb').read()
print(f'wrote {OUT}: {len(b)} bytes md5 {hashlib.md5(b).hexdigest()}')
