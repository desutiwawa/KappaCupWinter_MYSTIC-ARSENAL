"""MYSTIC ARSENAL - close-range enemy "Wraith Knight" generator.
Outputs OBJ/MTL (Y-up, front = +Z, units = cm) + palette texture (PNG/DDS)."""
import math, struct, os, sys
import numpy as np
from PIL import Image, ImageDraw

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- palette
# swatch id -> (bottom color, top color)
SW = {
    'navy':    ('#060920', '#1c2a70'),
    'purple':  ('#1a0a44', '#6234c8'),
    'silver':  ('#5e6678', '#f2f5fa'),
    'crystal': ('#071f86', '#52bcff'),
    'glow':    ('#2a7dff', '#c4f6ff'),
    'eye':     ('#d0209c', '#ffd6f6'),
    'black':   ('#07070b', '#2c2f3c'),
    'leather': ('#26140c', '#5e3c26'),
    'trim':    ('#343a4a', '#a3abbf'),
    'cloth':   ('#0e0526', '#3c1c86'),
}
NAMES = list(SW)
# Layout: 8 columns x 4 rows of 64px cells. Rows are mirrored top/bottom (row0 == row3, row1 == row2)
# and each swatch's gradient runs horizontally, so the texture looks the same whichever way the
# engine treats the V axis (bottom-up like 3ds Max or top-down like DirectX).
CELL, COLS, ROWS = 64, 8, 4
TEXW, TEXH = COLS * CELL, ROWS * CELL

def hexc(h): return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)

def cell_of(i):          # swatch index -> (column, unique row 0/1)
    return i % COLS, i // COLS

def build_texture():
    img = np.full((TEXH, TEXW, 3), 128.0)
    for i, n in enumerate(NAMES):
        cx, r = cell_of(i)
        a, b = hexc(SW[n][0]), hexc(SW[n][1])
        grad = a + (b - a) * (np.arange(CELL) / (CELL - 1))[:, None]   # left dark -> right light
        for row in (r, ROWS - 1 - r):
            img[row * CELL:(row + 1) * CELL, cx * CELL:(cx + 1) * CELL] = grad[None, :, :]
    return np.clip(img, 0, 255).astype(np.uint8)

def swatch_uv(name, g, s=0.5):
    cx, r = cell_of(NAMES.index(name))
    m = 0.12
    u = (cx + m + (1 - 2 * m) * g) / COLS
    v = (r + 0.5) / ROWS          # centre row of the cell; mirrored row has the same swatch
    return u, 1 - v

# ---------------------------------------------------------------- math
def norm(v):
    v = np.asarray(v, float); l = np.linalg.norm(v); return v / l if l > 1e-9 else v
def rot(axis, deg):
    a = math.radians(deg); x, y, z = norm(axis); c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s],
                     [y*x*C+z*s, c+y*y*C, y*z*C-x*s],
                     [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])

class Part:
    def __init__(s, name, swatch, smooth=40):
        s.name, s.sw, s.smooth = name, swatch, smooth
        s.v, s.g, s.f = [], [], []
    def add(s, p, g=None):
        s.v.append(np.asarray(p, float)); s.g.append(g); return len(s.v) - 1
    def face(s, *idx): s.f.append(tuple(idx))
    def xform(s, M=np.eye(3), t=(0, 0, 0), about=(0, 0, 0)):
        about = np.asarray(about, float)
        s.v = [M @ (p - about) + about + np.asarray(t, float) for p in s.v]; return s
    def mirror_x(s, name):
        m = Part(name, s.sw, s.smooth)
        m.v = [p * np.array([-1, 1, 1]) for p in s.v]; m.g = list(s.g)
        m.f = [tuple(reversed(f)) for f in s.f]; return m

PARTS = []
def P(name, sw, smooth=40):
    p = Part(name, sw, smooth); PARTS.append(p); return p
def merge(dst, src):
    o = len(dst.v); dst.v += src.v; dst.g += src.g
    dst.f += [tuple(i + o for i in f) for f in src.f]

def lathe(part, prof, segs=10, c=(0, 0, 0), sx=1, sz=1, M=None, phase=0.0, arc=360, gaxis=True):
    """prof: [(r, y)] bottom->top. r==0 -> single pole vertex."""
    c = np.asarray(c, float); M = np.eye(3) if M is None else M
    full = arc >= 360; n = segs if full else segs + 1
    ys = [y for _, y in prof]; y0, y1 = min(ys), max(ys)
    rings = []
    for r, y in prof:
        g = (y - y0) / (y1 - y0 + 1e-9) if gaxis else None
        if r == 0:
            rings.append([part.add(c + M @ np.array([0, y, 0]), g)]); continue
        ring = []
        for k in range(n):
            a = math.radians(phase + arc * k / segs)
            ring.append(part.add(c + M @ np.array([math.sin(a) * r * sx, y, math.cos(a) * r * sz]), g))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        m = n if full else n - 1
        for k in range(m):
            k2 = (k + 1) % n
            if len(A) == 1: part.face(A[0], B[k], B[k2]) if False else part.face(A[0], B[k2], B[k])
            elif len(B) == 1: part.face(A[k], A[k2], B[0])
            else: part.face(A[k], A[k2], B[k2], B[k])
    return rings

def cap(part, ring, top):
    if len(ring) < 3: return
    c = part.add(sum(part.v[i] for i in ring) / len(ring), part.g[ring[0]])
    n = len(ring)
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        part.face(c, a, b) if top else part.face(c, b, a)

DIAMOND = [(-1, 0), (0, 1), (1, 0), (0, -1)]
HEX = [(-1, 0), (-0.5, 1), (0.5, 1), (1, 0), (0.5, -1), (-0.5, -1)]

def sweep(part, path, wt, sec=DIAMOND, up=(0, 1, 0), basecap=True, tip=True, twist=0):
    """Sweep cross-section along path. wt: [(w, t)] per station. last station collapses to tip if tip."""
    path = [np.asarray(p, float) for p in path]; n = len(path)
    L = [0.0]
    for a, b in zip(path, path[1:]): L.append(L[-1] + np.linalg.norm(b - a))
    up = norm(up); rings = []
    for i, p in enumerate(path):
        T = norm((path[min(i + 1, n - 1)] - path[max(i - 1, 0)]))
        S = np.cross(up, T)
        if np.linalg.norm(S) < 1e-6: S = np.cross((1, 0, 0), T)
        S = norm(S); N = np.cross(T, S)
        if twist:
            R = rot(T, twist * L[i] / L[-1]); S, N = R @ S, R @ N
        g = L[i] / L[-1]
        if tip and i == n - 1:
            rings.append([part.add(p, g)]); continue
        w, t = wt[i]
        rings.append([part.add(p + S * sx * w + N * sy * t, g) for sx, sy in sec])
    m = len(sec)
    for A, B in zip(rings, rings[1:]):
        for k in range(m):
            k2 = (k + 1) % m
            if len(B) == 1: part.face(B[0], A[k2], A[k])
            else: part.face(B[k], B[k2], A[k2], A[k])
    if basecap: cap(part, rings[0], top=True)
    return rings

def box(part, c, size, M=None, taper=1.0, gy=True):
    c = np.asarray(c, float); M = np.eye(3) if M is None else M
    hx, hy, hz = np.asarray(size, float) / 2
    vs = []
    for y in (-hy, hy):
        k = taper if y > 0 else 1
        for x, z in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
            vs.append(part.add(c + M @ np.array([x * k, y, z * k]), 1.0 if y > 0 else 0.0))
    b, t = vs[:4], vs[4:]
    part.face(b[0], b[1], b[2], b[3]); part.face(t[3], t[2], t[1], t[0])
    for k in range(4):
        k2 = (k + 1) % 4; part.face(b[k], t[k], t[k2], b[k2])

def curve(p0, p1, bend, n=6):
    """quadratic bezier with control = mid + bend"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); c = (p0 + p1) / 2 + np.asarray(bend, float)
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t * t * p1 for t in np.linspace(0, 1, n)]

def spike(part, base, direction, length, width, bend=(0, 0, 0), n=5, thick=None, up=(0, 1, 0)):
    d = norm(direction); path = curve(base, np.asarray(base) + d * length, np.asarray(bend), n)
    thick = width * 0.55 if thick is None else thick
    wt = [(width * (1 - i / (n - 1)) ** 0.8, thick * (1 - i / (n - 1)) ** 0.8) for i in range(n)]
    sweep(part, path, wt, up=up)

# ================================================================ MODEL
# ---- boots / legs (short, mostly under the robe)
for sx, side in ((1, 'L'), (-1, 'R')):   # +X = character's left (front = +Z)
    x = 15 * sx
    leg = P(f'Upper_Leg_{side}', 'navy'); lathe(leg, [(8, 0), (9, 8), (8, 16)], 8, c=(x, 30, 0))
    low = P(f'Lower_Leg_{side}', 'black'); lathe(low, [(7, 0), (8, 10), (7.5, 18)], 8, c=(x, 12, 0))
    foot = P(f'Foot_{side}', 'silver', 30)
    box(foot, (x, 5, 5), (15, 10, 22), taper=0.8)
    toe = P(f'Toes_{side}', 'trim', 30)
    sweep(toe, curve((x, 4, 15), (x, 1, 30), (0, 2, 0), 4), [(7, 5), (6, 4), (4, 3), (0, 0)], sec=HEX)
    # shin guard with crystal fin
    gd = P(f'Armor_Leg_{side}', 'crystal', 25)
    spike(gd, (x, 16, 7), (0, 0.9, 0.45), 18, 5, bend=(0, 0, 3))

# ---- robe skirt (Hips)
hips = P('Hips', 'cloth', 50)
r = lathe(hips, [(33, 20), (31, 30), (27, 45), (24, 58)], 14, c=(0, 0, 2), sz=0.85)
# flame-like hem tips (crystal blue)
hem = P('Hips_Flame', 'crystal', 20)
for k in range(14):
    a = math.radians(360 * k / 14 + 13)
    b = np.array([math.sin(a) * 31, 22, math.cos(a) * 31 * 0.85 + 2])
    out = norm([math.sin(a), -1.1, math.cos(a)])
    spike(hem, b, out, 11 + 4 * (k % 2), 6, bend=(0, 2, 0), up=(math.sin(a), 0, math.cos(a)))
# glow trim ring
trim = P('Hips_Glow', 'glow', 60)
lathe(trim, [(33.4, 25), (32.6, 29), (31.8, 29.5), (32.6, 25.3)], 14, c=(0, 0, 2), sz=0.86)
# belt
belt = P('Belt', 'leather', 60)
lathe(belt, [(25, 56), (26, 59), (25.5, 64), (24, 66)], 14, c=(0, 0, 2), sz=0.86)
buckle = P('Belt_Buckle', 'silver', 20)
box(buckle, (0, 61, 24.5), (10, 9, 3), taper=0.85)
gem = P('Belt_Gem', 'eye', 20)
lathe(gem, [(0, -2.4), (2.6, 0), (0, 2.4)], 6, c=(0, 61, 26.5), M=rot((1, 0, 0), 90))

# ---- torso (Spine)
spine = P('Spine', 'navy', 45)
lathe(spine, [(23, 62), (25, 72), (30, 88), (27, 98), (16, 106)], 12, c=(0, 0, 0), sz=0.78)
# ribbed chest armour - stacked chevrons (silver) like the Lich's faceplate
chest = P('Chest_Armor', 'silver', 25)
for i in range(6):
    y = 68 + i * 6.2
    w = 9.5 + i * 1.6 - (2.5 if i == 5 else 0)
    zc = 19 + min(i, 3) * 1.4
    for s in (1, -1):
        M = rot((0, 0, 1), -22 * s) @ rot((0, 1, 0), 18 * s)
        box(chest, (s * w * 0.48, y, zc - abs(w) * 0.12), (w, 4.2, 4), M=M, taper=0.9)
# chest crystal core
core = P('Chest_Core', 'glow', 20)
lathe(core, [(0, -5), (3.5, 0), (0, 5)], 4, c=(0, 92, 24.5), M=rot((1, 0, 0), 12))
# back cape (purple, tattered) hanging from shoulders
cape = P('Cape', 'purple', 55)
cols, rows = 9, 6
grid = []
for j in range(rows):
    t = j / (rows - 1); y = 104 - t * 70
    row = []
    for i in range(cols):
        s = i / (cols - 1) * 2 - 1
        ang = math.radians(s * (75 + 25 * t))
        rad = 25 + 14 * t
        x = math.sin(ang) * rad
        z = -math.cos(ang) * rad * 0.8 - 6 - 6 * t
        if j == rows - 1: y_ = y - (8 if i % 2 == 0 else 0); row.append(cape.add((x, y_, z - 2), 1 - t))
        else: row.append(cape.add((x, y, z), 1 - t))
    grid.append(row)
for j in range(rows - 1):
    for i in range(cols - 1):
        cape.face(grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1])
# give the cape a back side so it is visible from both sides
back = Part('tmp', 'purple'); back.v = [p + norm((p[0], 0, p[2])) * 1.2 for p in cape.v]; back.g = list(cape.g)
back.f = [tuple(reversed(f)) for f in cape.f]; merge(cape, back)
capetip = P('Cape_Flame', 'crystal', 20)
for i in range(0, cols, 2):
    p = cape.v[grid[rows - 1][i]]
    spike(capetip, p + (0, 3, 0), (0, -1, -0.2), 9, 5, up=(0, 0, 1))

# ---- head: horned helm + hood
head = P('Head', 'silver', 30)
# helmet dome
lathe(head, [(10, 104), (14.5, 110), (15, 120), (12.5, 129), (7, 134), (0, 136)], 10, c=(0, 0, 2), sz=1.05)
# pointed faceplate (ribbed)
face = P('Head_Faceplate', 'silver', 20)
for i in range(4):
    y = 104 + i * 4.0
    w = 7 + i * 1.5
    for s in (1, -1):
        M = rot((0, 0, 1), -28 * s) @ rot((0, 1, 0), 22 * s)
        box(face, (s * w * 0.45, y, 15.5 + i * 0.4), (w, 3.4, 3), M=M, taper=0.85)
# chin spike
sweep(face, [(0, 106, 15), (0, 98, 19), (0, 92, 21)], [(6, 3), (3, 2), (0, 0)])
# brow plate (dark trim) + eye slits
brow = P('Head_Brow', 'trim', 20)
for s in (1, -1):
    box(brow, (s * 6.5, 126, 15.2), (12, 3.2, 3.5), M=rot((0, 0, 1), 18 * s) @ rot((0, 1, 0), 25 * s))
eyes = P('Head_Eyes', 'eye', 15)
for s in (1, -1):
    box(eyes, (s * 6.0, 122.5, 15.6), (7.5, 2.8, 2.4), M=rot((0, 0, 1), 15 * s) @ rot((0, 1, 0), 25 * s))
# hood (purple shell behind / over helmet)
hood = P('Head_Hood', 'purple', 55)
lathe(hood, [(15, 100), (19, 112), (19, 124), (15, 136), (8, 142), (0, 143)], 12,
      c=(0, 0, -3), sz=1.1, phase=90, arc=180)  # back half only
hood2 = Part('tmp', 'purple'); hood2.v = [p * np.array([0.93, 1, 0.93]) + np.array([0, -0.6, -0.2]) for p in hood.v]
hood2.g = list(hood.g); hood2.f = [tuple(reversed(f)) for f in hood.f]; merge(hood, hood2)
# hood rim (silver trim) around the face opening
rim = P('Head_HoodRim', 'trim', 30)
rim_path = []
for k in range(9):
    a = math.radians(90 + 180 * k / 8)
    rim_path.append((math.sin(a) * 19.5 * (1 if True else 1), 100 + (1 - abs(math.cos(a))) * 0 + 0, 0))
rp = []
for k in range(11):
    t = k / 10; a = math.pi * t
    rp.append((math.cos(a) * 18.5, 104 + math.sin(a) * 37, -2 + math.sin(a) * 2))
sweep(rim, rp, [(3.0, 2.2)] * len(rp), sec=HEX, up=(0, 0, 1), tip=False)
# big crystal horns (signature shape shared with the Lich)
horn = P('Head_Horns', 'crystal', 20)
for s in (1, -1):
    spike(horn, (s * 12, 126, 6), (s * 1.0, 0.55, 0.15), 30, 6.5, bend=(s * 2, -9, 0), n=7, thick=3.2,
          up=(0, 0, 1))
    spike(horn, (s * 9, 132, 3), (s * 0.35, 1.0, -0.25), 16, 4, bend=(s * 2, 0, -2), n=5, thick=2.2,
          up=(0, 0, 1))

# ---- shoulders (Armor_L / Armor_R)
for sx, side in ((1, 'L'), (-1, 'R')):
    x = 33 * sx
    pad = P(f'Armor_{side}', 'navy', 45)
    lathe(pad, [(14, 0), (16, 5), (14, 11), (8, 16), (0, 17)], 10, c=(x, 88, -1), sz=0.95,
          M=rot((0, 0, 1), -22 * sx))
    edge = P(f'Armor_{side}_Trim', 'silver', 35)
    lathe(edge, [(14.2, -1), (16.8, 2), (16.6, 5.5), (14.5, 4)], 10, c=(x, 88, -1), sz=0.95,
          M=rot((0, 0, 1), -22 * sx))
    sp = P(f'Armor_{side}_Spikes', 'crystal', 20)
    spike(sp, (x + 4 * sx, 102, 0), (sx * 0.55, 1, -0.15), 22, 5.5, bend=(sx * 3, -3, 0), n=6, up=(0, 0, 1))
    spike(sp, (x + 9 * sx, 97, 5), (sx * 1, 0.5, 0.35), 14, 4.2, bend=(0, 2, 0), n=5, up=(0, 0, 1))
    spike(sp, (x + 9 * sx, 97, -7), (sx * 1, 0.4, -0.45), 12, 3.8, bend=(0, 2, 0), n=5, up=(0, 0, 1))
    rune = P(f'Armor_{side}_Rune', 'glow', 20)
    box(rune, (x + 6.5 * sx, 95, 11), (7, 1.6, 1.4), M=rot((0, 1, 0), 30 * sx) @ rot((0, 0, 1), -25 * sx))

# ---- arms
def arm(side, sx, sh, el, wr):
    up_ = P(f'Upper_Arm_{side}', 'navy', 45)
    sweep(up_, [sh, el], [(8, 8), (7, 7)], sec=HEX, tip=False, up=(0, 0, 1))
    lo = P(f'Lower_Arm_{side}', 'navy', 40)
    d = norm(np.asarray(wr) - el)
    sweep(lo, [np.asarray(el) - d * 2, np.asarray(el) + d * 6, wr], [(8, 8), (11, 10.5), (9.5, 9)],
          sec=HEX, tip=False, up=(0, 0, 1))
    band = P(f'Lower_Arm_{side}_Trim', 'silver', 30)
    for t in (0.35, 0.88):
        p = np.asarray(el) + (np.asarray(wr) - el) * t
        sweep(band, [p - d * 1.4, p + d * 1.4], [(11.2 - 2 * t, 10.8 - 2 * t)] * 2, sec=HEX, tip=False,
              up=(0, 0, 1))
    rn = P(f'Lower_Arm_{side}_Rune', 'glow', 20)
    mid = np.asarray(el) + (np.asarray(wr) - el) * 0.62
    side_v = norm(np.cross(d, (0, 0, 1)))
    sweep(rn, [mid - d * 4 + side_v * -0 + np.array([0, 0, 9.8]), mid + d * 4 + np.array([0, 0, 9.8])],
          [(1.2, 0.6), (1.2, 0.6)], tip=False, up=(0, 0, 1))
    # elbow fin
    fin = P(f'Lower_Arm_{side}_Fin', 'crystal', 20)
    spike(fin, np.asarray(el) + np.array([sx * 4, 0, -4]), (sx * 0.4, -0.2, -1), 14, 4, bend=(0, -3, 0),
          up=(0, 1, 0))
    return d

# Right arm (character's right = -X): holds greatsword
dR = arm('R', -1, (-34, 84, 0), (-42, 66, 4), (-42, 50, 14))
handR = P('Hand_R', 'black', 30)
lathe(handR, [(0, -5), (6.5, -3), (7, 2), (5, 5.5), (0, 6.5)], 8, c=(-42, 47, 16))
fingR = P('Index_Proximal_R', 'trim', 30)
box(fingR, (-42, 47, 22), (8, 9, 4), taper=0.85)

# Left arm (+X): claw gauntlet, raised forward
dL = arm('L', 1, (34, 84, 0), (43, 70, 8), (40, 62, 26))
handL = P('Hand_L', 'black', 30)
lathe(handL, [(0, -4.5), (7, -2), (7.5, 2), (5, 5), (0, 6)], 8, c=(40, 61, 30), M=rot((1, 0, 0), 70))
claws = P('Index_Proximal_L', 'crystal', 15)
for k, ox in enumerate((-4.5, 0, 4.5)):
    spike(claws, (40 + ox, 59 + abs(ox) * 0.2, 34), (ox * 0.05, -0.55, 1), 17 - abs(ox) * 0.6, 2.8,
          bend=(0, -4, 0), n=6, thick=1.8, up=(0, 1, 0))
spike(claws, (34, 62, 30), (-0.6, -0.3, 0.8), 10, 2.5, bend=(0, -2, 0), n=5, thick=1.6, up=(0, 1, 0))

# ---- greatsword (Weapon): straight, held low in right hand, point forward (lunge-ready)
grip_c = np.array([-42, 47, 16.0])
bd = norm((0.06, -0.18, 1.0))                 # sword axis (pommel -> tip)
sw_hilt = P('Weapon_Grip', 'black', 30)
sweep(sw_hilt, [grip_c - bd * 12, grip_c + bd * 7], [(2.2, 2.2)] * 2, sec=HEX, tip=False, up=(0, 1, 0))
pom = P('Weapon_Pommel', 'eye', 20)
lathe(pom, [(0, -3), (3.2, 0), (0, 3)], 6, c=grip_c - bd * 14)
guard_c = grip_c + bd * 8
guard = P('Weapon_Guard', 'silver', 25)
gs = norm(np.cross((0, 0, 1), bd) + np.array([0, 1, 0]))   # guard spans vertically (blade edge up/down)
gs = norm(np.array([0, 1, 0]) - bd * np.dot((0, 1, 0), bd))
sweep(guard, [guard_c - gs * 12, guard_c + gs * 12], [(3, 2.5)] * 2, sec=HEX, tip=False, up=bd)
for s_ in (1, -1):
    spike(guard, guard_c + gs * 11 * s_, gs * s_ + bd * 0.9, 11, 3, bend=bd * 2, n=5, up=(1, 0, 0))
b0 = guard_c + bd * 1.5
blade_path = [b0 + bd * (68 * t) for t in np.linspace(0, 1, 9)]
L = len(blade_path)
wt = []
for i in range(L):
    t = i / (L - 1)
    w = 7.5 + 3.5 * math.sin(t * math.pi * 0.9) if t < 0.86 else 7.5 * (1 - t) / 0.14 * 1.3
    wt.append((max(w, 0.1), 2.2 * (1 - t * 0.6)))
blade = P('Weapon_Blade', 'crystal', 15)
sweep(blade, blade_path, wt, up=(1, 0, 0))   # edges face up/down
fuller = P('Weapon_Fuller', 'black', 15)
fp = blade_path[1:-2]
sweep(fuller, fp, [(1.8, 2.5)] * (len(fp) - 1) + [(0, 0)], up=(1, 0, 0))
runes = P('Weapon_Rune', 'glow', 15)
for i in (2, 4, 6):
    box(runes, blade_path[i], (3.2, 3.2, 3.2), M=rot(bd, 45) @ rot((1, 0, 0), 45))

# ================================================================ export
def face_normal(vs):
    n = np.zeros(3)
    for i in range(len(vs)):
        a, b = vs[i], vs[(i + 1) % len(vs)]
        n += np.cross(a, b)
    return norm(n)

def compute(part):
    V = part.v
    ys = np.array([p[1] for p in V]); y0, y1 = ys.min(), ys.max()
    G = [g if g is not None else (p[1] - y0) / (y1 - y0 + 1e-9) for g, p in zip(part.g, V)]
    FN = [face_normal([V[i] for i in f]) for f in part.f]
    adj = {}
    for fi, f in enumerate(part.f):
        for i in f: adj.setdefault(i, []).append(fi)
    cosT = math.cos(math.radians(part.smooth))
    CN = []
    for fi, f in enumerate(part.f):
        cn = []
        for i in f:
            acc = np.zeros(3)
            for fj in adj[i]:
                if np.dot(FN[fi], FN[fj]) >= cosT: acc += FN[fj]
            cn.append(norm(acc) if np.linalg.norm(acc) > 0 else FN[fi])
        CN.append(cn)
    return G, FN, CN

def export():
    tex = build_texture()
    Image.fromarray(tex).save(f'{OUT}/WraithKnight_Color.png')
    write_dds(f'{OUT}/WraithKnight_Color.dds', tex)
    with open(f'{OUT}/WraithKnight.mtl', 'w') as m:
        m.write('newmtl M_WraithKnight\nKa 0 0 0\nKd 1 1 1\nKs 0.1 0.1 0.1\nNs 20\nillum 2\n'
                'map_Kd WraithKnight_Color.png\n')
    lines = ['# MYSTIC ARSENAL - Wraith Knight (close-range enemy)',
             '# Y-up, front=+Z, units=cm. In 3ds Max import with "Flip ZY-axis" ON.',
             'mtllib WraithKnight.mtl']
    vo = vto = vno = 1; tris = 0; geo = []
    for part in PARTS:
        if not part.f: continue
        G, FN, CN = compute(part)
        lines.append(f'o {part.name}'); lines.append('usemtl M_WraithKnight'); lines.append('s off')
        for p in part.v: lines.append('v %.4f %.4f %.4f' % tuple(p))
        # uv: spread s by vertex index for slight variation within the swatch
        for k, g in enumerate(G):
            u, v = swatch_uv(part.sw, min(max(g, 0), 1), 0.35 + 0.3 * ((k * 0.618) % 1))
            lines.append('vt %.5f %.5f' % (u, v))
        nidx = 0
        for cn in CN:
            for n in cn: lines.append('vn %.4f %.4f %.4f' % tuple(n))
        for fi, f in enumerate(part.f):
            parts_ = []
            for c, i in enumerate(f):
                parts_.append(f'{i + vo}/{i + vto}/{vno + nidx}'); nidx += 1
            lines.append('f ' + ' '.join(parts_))
            tris += len(f) - 2
            geo.append(([part.v[i] for i in f], [swatch_uv(part.sw, min(max(G[i], 0), 1)) for i in f], CN[fi]))
        vo += len(part.v); vto += len(part.v); vno += nidx
    open(f'{OUT}/WraithKnight.obj', 'w').write('\n'.join(lines) + '\n')
    return tris, geo, tex

def write_dds(path, rgb):
    h, w, _ = rgb.shape
    bgra = np.dstack([rgb[..., 2], rgb[..., 1], rgb[..., 0], np.full((h, w), 255, np.uint8)])
    hdr = struct.pack('<4s7I44s8I5I', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000, h, w,
                      w * 4, 0, 1, b'\0' * 44,
                      32, 0x41, 0, 32, 0x00ff0000, 0x0000ff00, 0x000000ff, 0xff000000,
                      0x1000, 0, 0, 0, 0)
    open(path, 'wb').write(hdr + bgra.tobytes())

if __name__ == '__main__':
    tris, geo, tex = export()
    allv = np.array([p for part in PARTS for p in part.v])
    print('parts', len([p for p in PARTS if p.f]), 'tris', tris)
    print('bbox min', allv.min(0).round(1), 'max', allv.max(0).round(1))
    import pickle; pickle.dump((geo, tex), open(f'{OUT}/_geo.pkl', 'wb'))
