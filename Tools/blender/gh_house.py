# Small Works Guild House, built to the GuildHall.cs layout (same numbers, so
# the runtime collision matches). Run:  blender -b -P gh_house.py [-- render]
import bpy, math, sys, os
sys.path.append(os.path.dirname(__file__))
import importlib, gh_lib
importlib.reload(gh_lib)
from gh_lib import *
from mathutils import Vector, Matrix

ROOT = "D:/Unity Games/tiny-giant-problems"
HX, HZ, W, EAVE, RIDGE, GAL, LOFT = 11.0, 8.0, .5, 9.0, 13.0, 4.0, 8.0
DH, DOORH = 1.7, 4.2
I, K = HX - W, HZ - W
RISE = RIDGE - EAVE


def roof_y(z):
    return EAVE + (HZ - abs(z)) * RISE / HZ

# ------------------------------------------------------------------ windows
FRONT_LOW = [(-9, 2.5, 1.8), (-5.5, 2.5, 1.8), (5.5, 2.5, 1.8), (9, 2.5, 1.8)]
FRONT_UP = [(-9, 6.1, 1.6), (-5.5, 6.1, 1.6), (5.5, 6.1, 1.6), (9, 6.1, 1.6)]
BACK_UP = [(-9, 6.1, 1.6), (-5.5, 6.1, 1.6), (5.5, 6.1, 1.6), (9, 6.1, 1.6)]
BACK_LOW = [(-9, 2.2, 1.4), (5.5, 2.2, 1.4), (9, 2.2, 1.4)]
SIDE_LOW = [(-6, 2.4, 1.6), (6, 2.4, 1.6)]
SIDE_UP = [(-2.4, 6.1, 1.4), (2.4, 6.1, 1.4)]


def holes(ws):
    return [(c - s / 2, c + s / 2, y - s / 2, y + s / 2) for c, y, s in ws]


def window(g, along_x, c, y, s, plane_out, plane_in, outside_sign, shutters=False, planter=False):
    """Frame, glass, mullions and sill for a hole of size s centred at c (x or z), y."""
    h = s / 2
    mid = (plane_out + plane_in) / 2
    t_out = plane_out + outside_sign * .1
    t_in = plane_in - outside_sign * .06

    def B(a0, a1, y0, y1, p0, p1, mat, bev=.025):
        if along_x:
            box(g, mat, (a0, y0, p0), (a1, y1, p1), bev)
        else:
            box(g, mat, (p0, y0, a0), (p1, y1, a1), bev)
    fw = .16
    # Outer and inner frames.
    for p0, p1 in ((plane_out - outside_sign * .05, t_out), (t_in, plane_in + outside_sign * .03)):
        B(c - h - fw, c + h + fw, y + h, y + h + fw, p0, p1, "TimberDark")
        B(c - h - fw, c + h + fw, y - h - fw, y - h, p0, p1, "TimberDark")
        B(c - h - fw, c - h, y - h, y + h, p0, p1, "TimberDark")
        B(c + h, c + h + fw, y - h, y + h, p0, p1, "TimberDark")
    # Reveal lining.
    B(c - h, c + h, y - h - .01, y - h + .03, plane_out, plane_in, "Timber", 0)
    # Glass and glazing bars.
    B(c - h, c + h, y - h, y + h, mid - .02, mid + .02, "Glass", 0)
    B(c - .04, c + .04, y - h, y + h, mid - .05, mid + .05, "TimberDark", .01)
    B(c - h, c + h, y - .04, y + .04, mid - .05, mid + .05, "TimberDark", .01)
    # Sill outside, ledge inside.
    B(c - h - .3, c + h + .3, y - h - .28, y - h - .14, plane_out - outside_sign * .05, plane_out + outside_sign * .28, "Timber")
    B(c - h - .15, c + h + .15, y - h - .2, y - h - .1, plane_in - outside_sign * .2, plane_in + outside_sign * .02, "Timber")
    if shutters:
        for side in (-1, 1):
            a0 = c + side * (h + fw + .02)
            a1 = a0 + side * h * .95
            lo, hi = min(a0, a1), max(a0, a1)
            p0, p1 = plane_out + outside_sign * .1, plane_out + outside_sign * .17
            B(lo, hi, y - h, y + h, min(p0, p1), max(p0, p1), "Teal", .02)
            for n in range(1, 4):
                a = lo + (hi - lo) * n / 4
                B(a - .02, a + .02, y - h + .05, y + h - .05, min(p0, p1), max(p0, p1) + outside_sign * .012, "RoofDark", .005)
            # Z brace and cut-out heart.
            B(lo + .05, hi - .05, y - .06, y + .06, min(p0, p1), max(p0, p1) + outside_sign * .02, "TimberDark", .01)
    if planter:
        p0, p1 = plane_out + outside_sign * .28, plane_out + outside_sign * .75
        lo, hi = min(p0, p1), max(p0, p1)
        yb = y - h - .75
        B(c - h - .1, c + h + .1, yb, yb + .42, lo, hi, "Timber", .03)
        B(c - h - .05, c + h + .05, yb + .38, yb + .44, lo + .05, hi - .05, "Soil", 0)
        for n in range(9):
            a = c - h + (n + .5) * s / 9
            pz = (lo + hi) / 2 + R.uniform(-.1, .1)
            yy = yb + .5 + R.uniform(0, .12)
            pos = (a, yy, pz) if along_x else (pz, yy, a)
            blob(g, pick("Green", "LeafDark"), pos, (.32, .28, .3), .25)
            fp = (a + R.uniform(-.08, .08), yy + .16, pz + R.uniform(-.08, .08))
            fpos = fp if along_x else (fp[2], fp[1], fp[0])
            blob(g, pick("Pink", "Yellow", "Red", "Cream", "Purple"), fpos, (.1, .1, .1), .1, 0)
        # Brackets.
        for s_ in (-1, 1):
            a = c + s_ * h * .8
            B(a - .04, a + .04, yb - .3, yb, lo, hi - .1, "TimberDark", .01)

# ------------------------------------------------------------------- shell


def stones_band(g, face, a0, a1, y0, y1, plane, outward, depth=.18, course=.45, mats=("Stone", "StoneLight", "StoneDark")):
    """Individual stones laid in courses on a wall face. face 'z' = wall normal along z."""
    y = y0
    row = 0
    while y < y1 - .05:
        hh = min(course * R.uniform(.85, 1.15), y1 - y)
        a = a0 - (R.uniform(0, .4) if row % 2 else 0)
        while a < a1 - .05:
            L = min(R.uniform(.55, 1.1), a1 - a)
            lo, hi = max(a, a0), min(a + L, a1)
            if hi - lo > .08:
                d = depth * R.uniform(.7, 1.1)
                p0, p1 = plane, plane + outward * d
                mat = R.choice(mats)
                if face == 'z':
                    box(g, mat, (lo + .025, y + .025, min(p0, p1)), (hi - .025, y + hh - .025, max(p0, p1)), .05)
                else:
                    box(g, mat, (min(p0, p1), y + .025, lo + .025), (max(p0, p1), y + hh - .025, hi - .025), .05)
            a += L
        y += hh
        row += 1
    # Mortar bed behind the stones.
    if face == 'z':
        box(g, "Mortar", (a0, y0, min(plane, plane + outward * .06)), (a1, y1, max(plane, plane + outward * .06)), 0)
    else:
        box(g, "Mortar", (min(plane, plane + outward * .06), y0, a0), (max(plane, plane + outward * .06), y1, a1), 0)


def build_foundation():
    g = "Foundation"
    # Stone plinth round the footprint, from below grade to the floor line.
    box(g, "StoneDark", (-HX - .4, -12, -HZ - .4), (HX + .4, -.05, HZ + .4), 0)
    stones_band(g, 'z', -HX - .4, HX + .4, -1.6, 0, HZ + .4, 1, .14)
    stones_band(g, 'z', -HX - .4, HX + .4, -1.6, 0, -HZ - .4, -1, .14)
    stones_band(g, 'x', -HZ - .4, HZ + .4, -1.6, 0, -HX - .4, -1, .14)
    stones_band(g, 'x', -HZ - .4, HZ + .4, -1.6, 0, HX + .4, 1, .14)
    # Capstones.
    for z0, z1 in ((HZ, HZ + .62), (-HZ - .62, -HZ)):
        x = -HX - .62
        while x < HX + .62:
            L = min(R.uniform(.9, 1.4), HX + .62 - x)
            box(g, pick("Stone", "StoneLight"), (x + .02, -.14, z0), (x + L - .02, .05, z1), .05)
            x += L
    for x0, x1 in ((-HX - .62, -HX), (HX, HX + .62)):
        z = -HZ
        while z < HZ:
            L = min(R.uniform(.9, 1.4), HZ - z)
            box(g, pick("Stone", "StoneLight"), (x0, -.14, z + .02), (x1, .05, z + L - .02), .05)
            z += L
    # Floor: planks running front to back.
    x = -I
    col = 0
    while x < I - .01:
        wdt = min(.42, I - x)
        z = -K + (R.uniform(0, 2.0) if col % 2 else 0)
        z = -K if z > -K + 2.0 else z
        start = -K
        lengths = []
        zz = -K - R.uniform(0, 2.2)
        while zz < K:
            L = R.uniform(2.2, 3.8)
            lengths.append((max(zz, -K), min(zz + L, K)))
            zz += L
        for a, b in lengths:
            if b - a > .05:
                box(g, pick("Plank", "PlankLight", "PlankDark", "Plank"), (x + .01, -.05, a + .01), (x + wdt - .01, .02, b - .01), .012)
        x += wdt
        col += 1
    box(g, "TimberDark", (-I, -.08, -K), (I, -.03, K), 0)


def build_walls():
    g = "Walls"
    gf = "FrontWall"
    # Front wall (z = K..HZ) with door and windows.
    wall_with_holes(gf, "Plaster", 'z', K, HZ, -HX, HX, 0, EAVE,
                    holes(FRONT_LOW + FRONT_UP) + [(-DH, DH, 0, DOORH)])
    wall_with_holes(g, "Plaster", 'z', -HZ, -K, -HX, HX, 0, EAVE, holes(BACK_UP + BACK_LOW))
    wall_with_holes(g, "Plaster", 'x', -HX, -I, -K, K, 0, EAVE, holes(SIDE_LOW + SIDE_UP))
    wall_with_holes(g, "Plaster", 'x', I, HX, -K, K, 0, EAVE, holes(SIDE_LOW + SIDE_UP) + [(-.9, .9, LOFT, EAVE)])
    # Gables.
    prism_x(g, "Plaster", -HX, -I, [(-HZ, EAVE), (HZ, EAVE), (0, RIDGE)])
    ys = roof_y(.9)
    prism_x(g, "Plaster", I, HX, [(-HZ, EAVE), (-.9, EAVE), (-.9, ys)])
    prism_x(g, "Plaster", I, HX, [(.9, EAVE), (HZ, EAVE), (.9, ys)])
    prism_x(g, "Plaster", I, HX, [(-.9, 10.4), (.9, 10.4), (.9, ys), (0, RIDGE), (-.9, ys)])

    # Windows.
    for c, y, s in FRONT_LOW:
        window(gf, True, c, y, s, HZ, K, 1, shutters=True, planter=True)
    for c, y, s in FRONT_UP:
        window(gf, True, c, y, s, HZ, K, 1, shutters=True)
    for c, y, s in BACK_UP + BACK_LOW:
        window(g, True, c, y, s, -HZ, -K, -1)
    for c, y, s in SIDE_LOW:
        window(g, False, c, y, s, -HX, -I, -1, shutters=True)
        window(g, False, c, y, s, HX, I, 1, shutters=True)
    for c, y, s in SIDE_UP:
        window(g, False, c, y, s, -HX, -I, -1)
        window(g, False, c, y, s, HX, I, 1)
    # Round gable window (left).
    torus(g, "TimberDark", (-HX - .06, 11, 0), .68, .1, (1, 0, 0), 28, 6)
    torus(g, "TimberDark", (-I + .06, 11, 0), .68, .1, (1, 0, 0), 28, 6)
    cyl(g, "Glass", (-HX - .03, 11, 0), .62, .02, 28, (1, 0, 0))
    cyl(g, "Glass", (-I + .01, 11, 0), .62, .02, 28, (-1, 0, 0))
    box(g, "TimberDark", (-HX - .1, 10.4, -.04), (-HX - .02, 11.6, .04), .01)
    box(g, "TimberDark", (-HX - .1, 10.96, -.6), (-HX - .02, 11.04, .6), .01)

    # Half-timber frame on the outside.
    tf = "TimberFrame"
    P = .1  # proud
    for cx in (-1, 1):
        for cz in (-1, 1):
            box(tf, "TimberDark", (cx * HX - .3, 1.2, cz * HZ - .3), (cx * HX + .3, EAVE + .1, cz * HZ + .3), .05)

    def stud_z(x, z, y0, y1):
        zo = z + (P if z > 0 else -P)
        box(tf if z < 0 else gf, "TimberDark", (x - .14, y0, min(z, zo)), (x + .14, y1, max(z, zo)), .03)

    def stud_x(x, z, y0, y1):
        xo = x + (P if x > 0 else -P)
        box(tf, "TimberDark", (min(x, xo), y0, z - .14), (max(x, xo), y1, z + .14), .03)
    for x in (-7.4, -3.7, 3.7, 7.4):
        stud_z(x, HZ, 1.2, EAVE)
    for x in (-DH - .25, DH + .25):
        stud_z(x, HZ, 0, EAVE)
    for x in (-7.4, -3.7, 0, 3.7, 7.4):
        stud_z(x, -HZ, 1.2, EAVE)
    for z in (-4, 4):
        stud_x(-HX, z, 1.2, EAVE)
        stud_x(HX, z, 1.2, EAVE)
    for y in (1.2, GAL + .2, EAVE - .15):
        for a0, a1 in ((-HX, -DH - .25), (DH + .25, HX)):
            box(gf, "TimberDark", (a0, y - .14, HZ), (a1, y + .14, HZ + P + .02), .03)
        box(tf, "TimberDark", (-HX, y - .14, -HZ - P - .02), (HX, y + .14, -HZ), .03)
        box(tf, "TimberDark", (-HX - P - .02, y - .14, -HZ), (-HX, y + .14, HZ), .03)
        if y < LOFT:
            box(tf, "TimberDark", (HX, y - .14, -HZ), (HX + P + .02, y + .14, HZ), .03)
        else:
            box(tf, "TimberDark", (HX, y - .14, -HZ), (HX + P + .02, y + .14, -1.1), .03)
            box(tf, "TimberDark", (HX, y - .14, 1.1), (HX + P + .02, y + .14, HZ), .03)

    # Decorative braces (X and chevrons) in the window-free panels.
    def brace_z(x0, x1, y0, y1, z, grp):
        zo = z + (P * .8 if z > 0 else -P * .8)
        zc = (z + zo) / 2
        n = (0, 0, 1 if z > 0 else -1)
        beam(grp, "TimberDark", (x0, y0, zc), (x1, y1, zc), .2, P * .8, n)
        beam(grp, "TimberDark", (x0, y1, zc), (x1, y0, zc), .2, P * .8, n)

    def brace_x(z0, z1, y0, y1, x):
        xo = x + (P * .8 if x > 0 else -P * .8)
        xc = (x + xo) / 2
        n = (1 if x > 0 else -1, 0, 0)
        beam(tf, "TimberDark", (xc, y0, z0), (xc, y1, z1), .2, P * .8, n)
        beam(tf, "TimberDark", (xc, y1, z0), (xc, y0, z1), .2, P * .8, n)
    for a, b in ((-3.7, -DH - .25), (DH + .25, 3.7)):
        brace_z(a + .14, b - .14, GAL + .34, EAVE - .29, HZ, gf)
    for a, b in ((-3.7, 0), (0, 3.7)):
        brace_z(a + .14, b - .14, GAL + .34, EAVE - .29, -HZ, tf)
        brace_z(a + .14, b - .14, 1.34, GAL + .06, -HZ, tf)
    for x in (-HX, HX):
        brace_x(-3.86, 3.86, 1.34, GAL + .06, x)
    # Gable timbers: king post, struts, collar.
    box(tf, "TimberDark", (-HX - P - .02, EAVE, -.16), (-HX, 10.35, .16), .03)
    box(tf, "TimberDark", (-HX - P - .02, 11.7, -.16), (-HX, RIDGE - .2, .16), .03)
    for s in (-1, 1):
        beam(tf, "TimberDark", (-HX - .06, EAVE + .1, s * 5.5), (-HX - .06, 11.4, s * .9), .2, .12, (-1, 0, 0))
    box(tf, "TimberDark", (-HX - P - .02, EAVE - .02, -HZ), (-HX, EAVE + .2, HZ), .03)
    box(tf, "TimberDark", (HX, EAVE - .02, -HZ), (HX + P + .02, EAVE + .2, -1.1), .03)
    box(tf, "TimberDark", (HX, EAVE - .02, 1.1), (HX + P + .02, EAVE + .2, HZ), .03)
    for s in (-1, 1):
        beam(tf, "TimberDark", (HX + .06, EAVE + .1, s * 5.5), (HX + .06, 10.6, s * 1.3), .2, .12, (1, 0, 0))
    # Gable door frame, lintel and a little hood roof.
    for z0, z1 in ((-1.12, -.9), (.9, 1.12)):
        box(tf, "TimberDark", (HX - .02, LOFT, z0), (HX + .16, 10.6, z1), .03)
    box(tf, "TimberDark", (HX - .02, 10.4, -1.25), (HX + .18, 10.7, 1.25), .03)
    box(tf, "Timber", (I - .05, LOFT - .05, -.9), (HX + .05, LOFT + .02, .9), .02)
    hood = Matrix.Rotation(math.radians(-18), 3, 'Y')
    box_b(tf, "RoofDark", to_b((HX + .55, 10.95, 0)), (1.1, 2.9, .12), hood, .03)
    for n in range(4):
        box_b(tf, pick("Roof", "RoofLight"), to_b((HX + .2 + n * .26, 11.08 - n * .085, 0)), (.34, 2.95, .06), hood, .02)
    # Stone skirt to 1.2 m.
    stones_band(g, 'z', -HX - .05, -DH - .4, 0, 1.2, HZ, 1, .12)
    stones_band(g, 'z', DH + .4, HX + .05, 0, 1.2, HZ, 1, .12)
    stones_band(g, 'z', -HX - .05, HX + .05, 0, 1.2, -HZ, -1, .12)
    stones_band(g, 'x', -HZ - .05, HZ + .05, 0, 1.2, -HX, -1, .12)
    stones_band(g, 'x', -HZ - .05, HZ + .05, 0, 1.2, HX, 1, .12)

    # Interior: wainscot panelling, chair rail and timber posts.
    gi = "InteriorWalls"
    def wainscot_z(z, inward, x0, x1):
        p0, p1 = z, z + inward * .05
        box(gi, "TimberMid", (x0, 0, min(p0, p1)), (x1, 1.15, max(p0, p1)), 0)
        x = x0
        while x < x1 - .2:
            box(gi, "Timber", (x + .06, .12, min(p0, p1 + inward * .02)), (min(x + .74, x1) - .06, 1.0, max(p0, p1 + inward * .02)), .02)
            x += .8
        box(gi, "TimberDark", (x0, 1.12, min(z, z + inward * .1)), (x1, 1.22, max(z, z + inward * .1)), .02)

    def wainscot_x(x, inward, z0, z1):
        p0, p1 = x, x + inward * .05
        box(gi, "TimberMid", (min(p0, p1), 0, z0), (max(p0, p1), 1.15, z1), 0)
        z = z0
        while z < z1 - .2:
            box(gi, "Timber", (min(p0, p1 + inward * .02), .12, z + .06), (max(p0, p1 + inward * .02), 1.0, min(z + .74, z1) - .06), .02)
            z += .8
        box(gi, "TimberDark", (min(x, x + inward * .1), 1.12, z0), (max(x, x + inward * .1), 1.22, z1), .02)
    wainscot_z(K, -1, -I, -DH)
    wainscot_z(K, -1, DH, 2.6)
    wainscot_z(-K, 1, -I, I)
    wainscot_x(-I, 1, -K, -2.4)
    wainscot_x(-I, 1, 2.4, K)
    wainscot_x(I, 1 * -1, -K, -2.4)
    wainscot_x(I, -1, 2.4, K)
    for cx in (-1, 1):
        for cz in (-1, 1):
            box(gi, "TimberDark", (cx * I - .2, 0, cz * K - .2), (cx * I + .2, EAVE, cz * K + .2), .04)
    # Ledger beams under the galleries' wall edges and at the eaves.
    box(gi, "TimberDark", (-I, EAVE - .35, -K), (I, EAVE, -K + .22), .03)
    box(gi, "TimberDark", (-I, EAVE - .35, K - .22), (I, EAVE, K), .03)
    box(gi, "TimberDark", (-I, EAVE - .35, -K), (-I + .22, EAVE, K), .03)
    box(gi, "TimberDark", (I - .22, EAVE - .35, -K), (I, EAVE, -1.1), .03)
    box(gi, "TimberDark", (I - .22, EAVE - .35, 1.1), (I, EAVE, K), .03)


def build_roof():
    g = "Roof"
    ang = math.atan2(RISE, HZ)
    over = .9
    run = HZ + over
    drop = run * RISE / HZ
    length = math.hypot(run, drop)
    width = 2 * HX + 1.6
    for s in (-1, 1):
        # Blender: front (Unity +z) is +y. Slope down towards s*y.
        rot = Matrix.Rotation(-s * ang, 3, 'X')
        normal = rot @ Vector((0, 0, 1))
        along = rot @ Vector((0, s, 0))
        top = Vector((0, 0, RIDGE))
        mid = top + along * length / 2
        # Boards (seen from inside), deck, shingles.
        box_b(g, "PlankDark", mid + normal * .06, (width, length, .12), rot, .02)
        box_b(g, "RoofDark", mid + normal * .2, (width, length, .16), rot, .02)
        rows = 21
        for row in range(rows):
            d = (row + .5) * length / rows
            tile_w = .72
            n = int(width / tile_w) + 1
            off = (tile_w / 2) if row % 2 else 0
            tilt = Matrix.Rotation(-s * math.radians(5), 3, 'X')
            for t in range(n + 1):
                x = -width / 2 + t * tile_w - off
                if x < -width / 2 - .3 or x > width / 2 + .3:
                    continue
                ww = tile_w * R.uniform(.9, .98)
                c = top + along * (d + .04) + normal * (.32 + .02 * (row % 2)) + Vector((x, 0, 0))
                mat = R.choices(("Roof", "RoofLight", "RoofDark"), (5, 3, 2))[0]
                box_b(g, mat, c, (ww, length / rows * 1.35, .07), rot @ tilt @ Matrix.Rotation(R.uniform(-.03, .03), 3, 'Z'), .025)
        # Fascia along the eave and barge boards up the gables.
        eave = top + along * length
        box_b(g, "TimberDark", eave + normal * .05 + along * .02, (width + .1, .14, .5), rot, .03)
        for sx in (-1, 1):
            c = top + along * length / 2 + Vector((sx * (width / 2 + .07), 0, 0)) + normal * .12
            box_b(g, "TimberDark", c, (.14, length + .1, .55), rot, .03)
        # Rafters seen from inside.
        x = -HX + .6
        while x < HX - .3:
            c = top + along * (length / 2) - normal * .14 + Vector((x, 0, 0))
            box_b(g, "Timber", c, (.2, length - .2, .26), rot, .03)
            x += 1.35
    # Ridge beam, collar ties, ridge cap and finials.
    box(g, "TimberDark", (-HX, RIDGE - .55, -.18), (HX, RIDGE - .05, .18), .04)
    x = -HX + .6
    while x < HX - .3:
        box(g, "Timber", (x - .1, 10.9, -roof_y_inv(10.9) + .25), (x + .1, 11.12, roof_y_inv(10.9) - .25), .03)
        x += 2.7
    for x in [v * .9 for v in range(-13, 14)]:
        cyl(g, pick("RoofDark", "Roof"), (x - .45, RIDGE + .38, 0), .26, .88, 10, (1, 0, 0))
    for sx in (-1, 1):
        cyl(g, "Gold", (sx * (HX + .7), RIDGE + .38, 0), .1, .9, 8, (0, 1, 0), .02)
        blob(g, "Gold", (sx * (HX + .7), RIDGE + 1.35, 0), (.22, .22, .22), 0, 1)
    # Weathervane over the front half.
    cyl(g, "Iron", (0, RIDGE + .6, 2.5), .05, 2.0, 6)
    beam(g, "Iron", (-.9, RIDGE + 2.3, 2.5), (.9, RIDGE + 2.3, 2.5), .06, .06, (0, 0, 1))
    box(g, "Iron", (.6, RIDGE + 2.05, 2.48), (1.1, RIDGE + 2.55, 2.52), .01)
    blob(g, "Gold", (0, RIDGE + 2.6, 2.5), (.2, .2, .2), 0, 1)


def roof_y_inv(y):
    # Half-width (z) of the roof interior at height y.
    return HZ * (1 - (y - EAVE) / RISE)


def build_chimney():
    g = "Chimney"
    x0, x1, z0, z1 = -.9, .9, -6.4, -5.2
    box(g, "StoneDark", (x0 + .05, EAVE - 1, z0 + .05), (x1 - .05, RIDGE + 1.6, z1 - .05), 0)
    y = EAVE - 1
    row = 0
    while y < RIDGE + 1.6:
        hh = .38
        for face in range(4):
            if face < 2:
                z = z0 if face == 0 else z1
                out = -1 if face == 0 else 1
                a = x0 - (.25 if row % 2 else 0)
                while a < x1:
                    L = R.uniform(.45, .8)
                    lo, hi = max(a, x0), min(a + L, x1)
                    if hi - lo > .1:
                        box(g, pick("Stone", "StoneLight", "StoneDark"), (lo + .02, y + .02, min(z, z + out * .1)), (hi - .02, y + hh - .02, max(z, z + out * .1)), .05)
                    a += L
            else:
                x = x0 if face == 2 else x1
                out = -1 if face == 2 else 1
                a = z0 - (.25 if row % 2 == 0 else 0)
                while a < z1:
                    L = R.uniform(.45, .8)
                    lo, hi = max(a, z0), min(a + L, z1)
                    if hi - lo > .1:
                        box(g, pick("Stone", "StoneLight", "StoneDark"), (min(x, x + out * .1), y + .02, lo + .02), (max(x, x + out * .1), y + hh - .02, hi - .02), .05)
                    a += L
        y += hh
        row += 1
    box(g, "Stone", (-1.15, RIDGE + 1.6, -6.65), (1.15, RIDGE + 1.85, -4.95), .05)
    for x in (-.4, .4):
        cyl(g, "Copper", (x, RIDGE + 1.85, -5.8), .2, .55, 12, (0, 1, 0), .24)
        cyl(g, "Soot", (x, RIDGE + 2.38, -5.8), .14, .04, 12)


def build_porch_and_door():
    g = "Porch"
    for x in (-2.5, 2.5):
        box(g, "Stone", (x - .32, -1.6, HZ + 1.44), (x + .32, .5, HZ + 2.08), .05)
        box(g, "TimberDark", (x - .16, .5, HZ + 1.6), (x + .16, 4.9, HZ + 1.92), .04)
        for s in (-1, 1):
            beam(g, "TimberDark", (x, 4.0, HZ + 1.76), (x + s * .7, 4.75, HZ + 1.76), .14, .14, (0, 0, 1))
        beam(g, "TimberDark", (x, 4.1, HZ + 1.76), (x, 4.75, HZ + .3), .14, .14, (1, 0, 0))
    box(g, "TimberDark", (-2.95, 4.76, HZ + 1.6), (2.95, 5.04, HZ + 1.92), .04)
    box(g, "TimberDark", (-2.95, 4.76, HZ + .05), (-2.65, 5.04, HZ + 1.92), .03)
    box(g, "TimberDark", (2.65, 4.76, HZ + .05), (2.95, 5.04, HZ + 1.92), .03)
    rot = Matrix.Rotation(-math.radians(14), 3, 'X')
    c = to_b((0, 5.18, HZ + 1.05))
    box_b(g, "PlankDark", c, (6.0, 2.4, .16), rot, .03)
    for row in range(5):
        for t in range(9):
            x = -3 + (t + (.5 if row % 2 else 0)) * .72
            if x > 3.1:
                continue
            pos = c + rot @ Vector((x, -1.0 + row * .5, .12 + .015 * (row % 2)))
            box_b(g, R.choices(("Roof", "RoofLight", "RoofDark"), (5, 3, 2))[0], pos, (.68, .62, .06), rot @ Matrix.Rotation(math.radians(5), 3, 'X'), .02)
    # Hanging lanterns.
    for x in (-2.02, 2.02):
        lantern(g, (x, 4.37, HZ + 1.76), 1.4, hang=.36)
    # Door frame: posts, lintel with a carved arch panel and the guild crest.
    gd = "FrontWall"
    for s in (-1, 1):
        box(gd, "TimberDark", (s * DH - .28 if s > 0 else -DH - .28, 0, HZ - .05), (s * DH + .28 if s > 0 else -DH + .28, DOORH + .1, HZ + .16), .04)
    box(gd, "TimberDark", (-DH - .4, DOORH, HZ - .05), (DH + .4, DOORH + .36, HZ + .2), .04)
    prism_like_arch(gd, DOORH + .36, HZ + .02, HZ + .14)
    blob(gd, "Gold", (0, DOORH + .95, HZ + .2), (.55, .55, .14), 0, 2)
    blob(gd, "Teal", (0, DOORH + .95, HZ + .26), (.32, .32, .1), 0, 2)
    # Threshold and door leaves swung open into the hall.
    box(gd, "StoneLight", (-DH, -.02, K - .1), (DH, .05, HZ + .4), .03)
    for s in (-1, 1):
        x = s * (DH + .05)
        z0, z1 = K - 1.6, K
        box(gd, "Timber", (x - .07, .02, z0), (x + .07, DOORH - .1, z1), .02)
        for n in range(5):
            z = z0 + (n + .5) * 1.6 / 5
            box(gd, pick("Timber", "TimberMid"), (x - .09, .05, z - .14), (x + .09, DOORH - .15, z + .14), .02)
        for y in (.6, DOORH - .7):
            box(gd, "Iron", (x - .1, y, z0 + .05), (x + .1, y + .12, z1 - .05), .01)
        torus(gd, "Brass", (x - s * .11, 2.0, z0 + .3), .12, .025, (1, 0, 0), 14, 5)
    # Sign board (the painted lettering is a TextMeshPro on top).
    box(gd, "TimberDark", (-3.4, 5.9, HZ + .1), (3.4, 7.3, HZ + .28), .05)
    box(gd, "Teal", (-3.2, 6.05, HZ + .2), (3.2, 7.15, HZ + .3), .03)
    for s in (-1, 1):
        blob(gd, "Gold", (s * 3.0, 6.6, HZ + .3), (.18, .18, .06), 0, 1)
        box(gd, "Iron", (s * 2.6 - .03, 7.3, HZ + .17), (s * 2.6 + .03, 7.7, HZ + .23), .01)


def prism_like_arch(g, y0, z0, z1):
    # Semicircular panel over the door.
    pts = [(-DH - .2, 0)]
    for n in range(13):
        a = math.pi * n / 12
        pts.append((-(DH + .2) * math.cos(a), .95 * math.sin(a)))
    pts.append((DH + .2, 0))
    import bmesh as _bm
    bm = _bm.new()
    front = [bm.verts.new((x, z1, y0 + y)) for x, y in pts]
    back = [bm.verts.new((x, z0, y0 + y)) for x, y in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], back[i], back[j], front[j]))
    _bm.ops.recalc_face_normals(bm, faces=bm.faces)
    gh_lib._store(g, "TimberDark", bm)


def lantern(g, at, scale=1.0, hang=0.0):
    x, y, z = at
    s = scale
    if hang:
        cyl(g, "Iron", (x, y + .3 * s, z), .015, hang, 6)
    cyl(g, "Iron", (x, y + .22 * s, z), .14 * s, .1 * s, 8, (0, 1, 0), .06 * s)
    box(g, "GlassWarm", (x - .09 * s, y - .12 * s, z - .09 * s), (x + .09 * s, y + .17 * s, z + .09 * s), .02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(g, "Iron", (x + sx * .11 * s - .015, y - .14 * s, z + sz * .11 * s - .015), (x + sx * .11 * s + .015, y + .2 * s, z + sz * .11 * s + .015), .005)
    box(g, "Iron", (x - .13 * s, y - .19 * s, z - .13 * s), (x + .13 * s, y - .13 * s, z + .13 * s), .01)
    torus(g, "Iron", (x, y + .36 * s, z), .05 * s, .012 * s, (0, 0, 1), 10, 4)


def build_front_step_module():
    g = "StepModule"
    # One stone tread 4.4 m wide, 0.42 deep, top at 0 (placed per step at runtime).
    x = -2.2
    while x < 2.2:
        L = min(R.uniform(.9, 1.5), 2.2 - x)
        box(g, pick("Stone", "StoneLight", "StoneDark"), (x + .02, -.26, 0), (x + L - .02, 0, .44), .05)
        x += L
    box(g, "StoneDark", (-2.18, -1.2, .02), (2.18, -.24, .42), 0)


if __name__ == "__main__":
    import gh_interior
    importlib.reload(gh_interior)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    build_foundation()
    build_walls()
    build_roof()
    build_chimney()
    build_porch_and_door()
    gh_interior.build_all()
    objs = build_objects("GuildHouse")
    step = [o for o in objs if o.name.startswith("StepModule")]
    build_front_step_module()
    step_objs = build_objects("GuildStep")
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs + step_objs)
    print("objects", len(objs), "tris", tris)
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/SourceAssets/GuildHouse/GuildHouse.blend")
    out = ROOT + "/Assets/_TinyGiantProblems/Resources/GuildHouseArt/"
    for colname, fname in (("GuildHouse", "GuildHouse.fbx"), ("GuildStep", "GuildStep.fbx")):
        bpy.ops.object.select_all(action='DESELECT')
        for o in bpy.data.collections[colname].objects:
            o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=out + fname, use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                                 axis_forward='-Z', axis_up='Y', object_types={'MESH'}, mesh_smooth_type='OFF',
                                 use_mesh_modifiers=True, add_leaf_bones=False, bake_space_transform=False)
    print("exported")
