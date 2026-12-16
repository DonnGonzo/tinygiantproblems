# Guild house interior, stations and traversal routes (GuildHall.cs numbers).
import math
from gh_lib import *
from mathutils import Vector, Matrix
import gh_lib

HX, HZ, W, EAVE, RIDGE, GAL, LOFT = 11.0, 8.0, .5, 9.0, 13.0, 4.0, 8.0
I, K = HX - W, HZ - W
T = .35
BOOKS = ("Red", "Blue", "Green", "Yellow", "Purple", "Teal", "Leather", "Cream")


def landing(a, b, g="Routes"):
    y = max(a[1], b[1])
    w = .07
    box(g, "Trim", (a[0], y, a[2]), (b[0], y + .03, a[2] + w), .01)
    box(g, "Trim", (a[0], y, b[2] - w), (b[0], y + .03, b[2]), .01)
    box(g, "Trim", (a[0], y, a[2]), (a[0] + w, y + .03, b[2]), .01)
    box(g, "Trim", (b[0] - w, y, a[2]), (b[0], y + .03, b[2]), .01)


def deck(g, x0, x1, z0, z1, top, along='x', thick=T):
    """Plank deck with joists below, top at `top`."""
    box(g, "PlankDark", (x0, top - thick, z0), (x1, top - .08, z1), .02)
    if along == 'x':
        z = z0
        while z < z1 - .01:
            w = min(.4, z1 - z)
            box(g, pick("Plank", "PlankLight", "Plank"), (x0, top - .08, z + .01), (x1, top, z + w - .01), .012)
            z += w
    else:
        x = x0
        while x < x1 - .01:
            w = min(.4, x1 - x)
            box(g, pick("Plank", "PlankLight", "Plank"), (x + .01, top - .08, z0), (x + w - .01, top, z1), .012)
            x += w


def railing(a, b, g="Railings", h=.95):
    A, B_ = Vector(a), Vector(b)
    d = B_ - A
    L = d.length
    if L < .1:
        return
    n = max(1, round(L / 1.6))
    for i in range(n + 1):
        p = A + d * (i / n)
        box(g, "TimberDark", (p.x - .08, p.y, p.z - .08), (p.x + .08, p.y + h + .08, p.z + .08), .02)
        blob(g, "TimberDark", (p.x, p.y + h + .14, p.z), (.14, .1, .14), 0, 1)
    beam(g, "TimberDark", tuple(A + Vector((0, h, 0))), tuple(B_ + Vector((0, h, 0))), .14, .09, (0, 1, 0), .02)
    beam(g, "Timber", tuple(A + Vector((0, .12, 0))), tuple(B_ + Vector((0, .12, 0))), .1, .06, (0, 1, 0), .01)
    m = max(1, round(L / .28))
    for i in range(1, m):
        p = A + d * (i / m)
        cyl(g, "Timber", (p.x, p.y + .15, p.z), .028, h - .2, 6)


def build_galleries():
    g = "Galleries"
    deck(g, -I, I, -K, -4.5, GAL, 'x')
    deck(g, -I, -7.5, -4.5, K, GAL, 'z')
    deck(g, 7.5, I, -4.5, K, GAL, 'z')
    for x, z in ((-7.5, -4.5), (7.5, -4.5), (-7.5, 1.5), (7.5, 1.5), (-7.5, K - .2), (-2, -4.5), (2, -4.5)):
        box(g, "TimberDark", (x - .18, 0, z - .18), (x + .18, GAL - T, z + .18), .04)
        box(g, "Stone", (x - .26, 0, z - .26), (x + .26, .22, z + .26), .04)
        # Knee braces under the beams.
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if abs(x + dx * .8) > I or abs(z + dz * .8) > K:
                continue
            beam(g, "TimberDark", (x + dx * .15, GAL - T - .9, z + dz * .15), (x + dx * .85, GAL - T - .2, z + dz * .85), .12, .12,
                 (dz, 0, -dx) if dz else (0, 0, 1))
    box(g, "TimberDark", (-I, GAL - T - .3, -4.65), (I, GAL - T, -4.35), .03)
    box(g, "TimberDark", (-7.65, GAL - T - .3, -4.5), (-7.35, GAL - T, K), .03)
    box(g, "TimberDark", (7.35, GAL - T - .3, -4.5), (7.65, GAL - T, K), .03)
    railing((-7.5, GAL, -4.5), (5.6, GAL, -4.5))
    railing((-7.5, GAL, -4.5), (-7.5, GAL, 4.4))
    railing((-7.5, GAL, 6), (-7.5, GAL, K))
    railing((7.5, GAL, -3), (7.5, GAL, 5.5))
    landing((-8.1, GAL, 4.4), (-7.5, GAL, 6))
    # Guild banners hanging from the side gallery beams, facing the hall.
    for x, nx, col in ((-7.33, 1, "Teal"), (7.33, -1, "Red")):
        box(g, col, (x - .025, 1.95, 2.45), (x + .025, GAL - T - .3, 3.55), .01)
        prism_banner_tip_x(g, x, 1.95, 3.0, col)
        blob(g, "Gold", (x + nx * .04, 2.75, 3.0), (.06, .42, .42), 0, 2)
        cyl(g, "Brass", (x, GAL - T - .32, 2.3), .03, 1.4, 6, (0, 0, 1))


def prism_banner_tip_x(g, x, y, z, col):
    import bmesh
    bm = bmesh.new()
    pts = [(z - .55, y), (z + .55, y), (z, y - .45)]
    f = [bm.verts.new((x + .025, pz, py)) for pz, py in pts]
    b = [bm.verts.new((x - .025, pz, py)) for pz, py in pts]
    bm.faces.new(f)
    bm.faces.new(list(reversed(b)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((f[i], b[i], b[j], f[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    gh_lib._store(g, col, bm)


def prism_banner_tip(g, x, y, z, col):
    import bmesh
    bm = bmesh.new()
    pts = [(x - .55, y), (x + .55, y), (x, y - .45)]
    f = [bm.verts.new((px, z + .025, py)) for px, py in pts]
    b = [bm.verts.new((px, z - .025, py)) for px, py in pts]
    bm.faces.new(f)
    bm.faces.new(list(reversed(b)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((f[i], b[i], b[j], f[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    gh_lib._store(g, col, bm)


def build_stairs():
    g = "Stairs"
    steps, x0, x1 = 16, 2.6, 7.5
    run, riser = (x1 - x0) / steps, GAL / steps
    for s in range(steps):
        top = (s + 1) * riser
        a, b = x0 + s * run, x0 + (s + 1) * run
        bottom = 0 if s < 9 else top - .3
        box(g, "PlankDark", (a, bottom, 5.5), (b + .02, top - .06, K), .01)
        box(g, pick("PlankLight", "Plank"), (a - .02, top - .06, 5.46), (b + .06, top, K), .015)
        box(g, "Timber", (a - .01, max(bottom, top - riser - .06), 5.48), (a + .02, top - .06, K - .01), .005)
    # Stringer on the open side, following the steps.
    beam(g, "TimberDark", (x0 - .1, .05, 5.43), (x1 + .05, GAL - .05, 5.43), .34, .08, (0, 0, 1), .02)
    # Panelling under the first nine steps (the cubby is open under the rest).
    for s in range(9):
        a = x0 + s * run
        box(g, "TimberMid", (a + .02, .05, 5.44), (a + run - .02, (s + 1) * riser - .1, 5.47), .01)
    # Banister with turned balusters and newel posts.
    for x in (x0 - .05, x1 + .1):
        y = (x - x0) / (x1 - x0) * GAL
        box(g, "TimberDark", (x - .1, max(0, y - .1), 5.42), (x + .1, y + 1.15, 5.62), .03)
        blob(g, "Gold", (x, y + 1.25, 5.52), (.18, .16, .18), 0, 1)
    beam(g, "TimberDark", (x0 - .05, 1.0, 5.52), (x1 + .1, GAL + 1.0, 5.52), .14, .1, (0, 1, 0), .02)
    x = x0 + .2
    while x < x1:
        y = (x - x0) / (x1 - x0) * GAL
        cyl(g, "Timber", (x, y, 5.52), .03, .98, 6)
        x += run
    # Crates half hiding the cubby (match the runtime colliders).
    crate(g, (5.1, 0, 5.0), (6.1, 1.0, 6.0))
    crate(g, (5.3, 1.0, 5.2), (6.0, 1.7, 5.9), "PlankDark")


def crate(g, a, b, mat="Plank"):
    x0, y0, z0 = a
    x1, y1, z1 = b
    box(g, mat, (x0 + .04, y0, z0 + .04), (x1 - .04, y1 - .02, z1 - .04), .01)
    # Slats on the four sides.
    n = max(2, round((y1 - y0) / .25))
    for i in range(n):
        ya = y0 + (y1 - y0) * i / n + .015
        yb = y0 + (y1 - y0) * (i + 1) / n - .015
        m = pick("Plank", "PlankLight", "PlankDark")
        box(g, m, (x0 + .02, ya, z0), (x1 - .02, yb, z0 + .05), .012)
        box(g, m, (x0 + .02, ya, z1 - .05), (x1 - .02, yb, z1), .012)
        box(g, m, (x0, ya, z0 + .02), (x0 + .05, yb, z1 - .02), .012)
        box(g, m, (x1 - .05, ya, z0 + .02), (x1, yb, z1 - .02), .012)
    for x in (x0, x1):
        for z in (z0, z1):
            box(g, "TimberDark", (x - .06, y0, z - .06), (x + .06, y1 + .01, z + .06), .015)
    # Lid boards.
    z = z0
    while z < z1 - .02:
        w = min(.28, z1 - z)
        box(g, pick("Plank", "PlankLight"), (x0 + .02, y1 - .05, z + .01), (x1 - .02, y1, z + w - .01), .01)
        z += w
    # Diagonal braces on the two widest faces.
    beam(g, "TimberDark", (x0 + .06, y0 + .08, z1 + .01), (x1 - .06, y1 - .08, z1 + .01), .1, .04, (0, 0, 1), .01)
    beam(g, "TimberDark", (x0 + .06, y0 + .08, z0 - .01), (x1 - .06, y1 - .08, z0 - .01), .1, .04, (0, 0, -1), .01)


def barrel(g, base, r=.6, h=1.0):
    x, y, z = base
    staves = 16
    for i in range(staves):
        a = 2 * math.pi * (i + .5) / staves
        # Each stave bulges slightly at mid-height.
        for k, (y0, y1, rr) in enumerate(((0, .33, r * .93), (.33, .67, r), (.67, 1.0, r * .93))):
            cx, cz = math.cos(a) * rr, math.sin(a) * rr
            beam(g, pick("Plank", "PlankDark", "PlankLight") if k == 1 else "PlankDark",
                 (x + cx, y + y0 * h, z + cz), (x + cx, y + y1 * h, z + cz), 2 * math.pi * rr / staves * .96, .07,
                 (math.cos(a), 0, math.sin(a)), .01, .005)
    for yy, rr in ((.12, r * .96), (.5, r * 1.035), (.88, r * .96)):
        torus(g, "Iron", (x, y + yy * h, z), rr, .03, (0, 1, 0), 24, 4)
    cyl(g, "PlankLight", (x, y + h - .06, z), r * .9, .05, 20)


def bookcase(g, a, b, face_x):
    x0, y0, z0 = a
    x1, y1, z1 = b
    box(g, "Timber", (x0, y0, z0), (x1, y0 + .12, z1), .02)
    box(g, "Timber", (x0, y1 - .1, z0), (x1, y1, z1), .02)
    box(g, "TimberDark", (x0 - .04, y1, z0 - .04), (x1 + .04, y1 + .08, z1 + .04), .02)
    box(g, "Timber", (x0, y0, z0), (x1, y1, z0 + .08), .02)
    box(g, "Timber", (x0, y0, z1 - .08), (x1, y1, z1), .02)
    back = x0 if face_x > 0 else x1
    box(g, "TimberMid", (min(back, back + face_x * .05), y0, z0), (max(back, back + face_x * .05), y1, z1), 0)
    shelves = 4
    for s in range(shelves):
        sy = y0 + .12 + s * (y1 - y0 - .2) / shelves
        if s:
            box(g, "Timber", (x0, sy - .04, z0), (x1, sy, z1), .01)
        z = z0 + .1
        while z < z1 - .14:
            bw = R.uniform(.07, .14)
            bh = R.uniform(.38, .6)
            tilt = R.random() < .1
            front = x1 - .04 if face_x > 0 else x0 + .04
            depth = R.uniform(.45, .6)
            bx0, bx1 = (front - depth, front) if face_x > 0 else (front, front + depth)
            box(g, pick(*BOOKS), (bx0, sy + .005, z), (bx1, sy + bh, z + bw), .012)
            z += bw + .006
            if R.random() < .08:
                z += .2


def build_ground_floor():
    g = "Hall"
    # Rug.
    cyl(g, "Trim", (0, .02, 3.4), 3.05, .02, 40)
    cyl(g, "Rug", (0, .03, 3.4), 2.85, .02, 40)
    cyl(g, "Cream", (0, .04, 3.4), 1.9, .012, 40)
    cyl(g, "RugDark", (0, .045, 3.4), 1.7, .012, 40)
    cyl(g, "Teal", (0, .05, 3.4), .8, .012, 24)
    for n in range(12):
        a = n * math.pi / 6
        blob(g, "Gold", (math.cos(a) * 2.35, .05, 3.4 + math.sin(a) * 2.35), (.26, .03, .26), 0, 1)
    # Fireplace.
    gf = "Fireplace"
    k = K
    for x0, x1 in ((-1.8, -1.1), (1.1, 1.8)):
        y = 0
        while y < 1.7:
            hh = R.uniform(.32, .45)
            box(gf, pick("Stone", "StoneDark", "Stone"), (x0 + .02, y + .02, -k), (x1 - .02, min(y + hh, 1.7) - .02, -k + .85), .04)
            y += hh
    x = -1.8
    while x < 1.8:
        L = R.uniform(.5, .8)
        box(gf, pick("Stone", "StoneDark"), (x + .02, 1.72, -k), (min(x + L, 1.8) - .02, 2.68, -k + .85), .04)
        x += L
    box(gf, "StoneLight", (-.32, 1.6, -k + .8), (.32, 2.3, -k + .92), .05)
    box(gf, "Timber", (-2.05, 2.7, -k), (2.05, 2.92, -k + 1.02), .05, 2)
    box(gf, "TimberDark", (-1.9, 2.55, -k + .85), (1.9, 2.7, -k + .98), .03)
    box(gf, "Soot", (-1.1, .08, -k + .1), (1.1, 1.7, -k + .2), 0)
    box(gf, "Soot", (-1.12, .08, -k + .1), (-1.08, 1.7, -k + .82), 0)
    box(gf, "Soot", (1.08, .08, -k + .1), (1.12, 1.7, -k + .82), 0)
    box(gf, "Soot", (-1.1, 1.66, -k + .1), (1.1, 1.72, -k + .82), 0)
    for i, (dx, dz, ang) in enumerate(((-.3, .45, 12), (.3, .5, -10), (0, .38, 0))):
        A = (dx - .5, .22 + i * .12, -k + dz)
        Bp = (dx + .5, .22 + i * .12, -k + dz + math.sin(math.radians(ang)) * .2)
        beam(gf, "TimberDark", A, Bp, .2, .2, (0, 1, 0), .06)
    for n in range(10):
        blob(gf, pick("Ember", "Fire"), (R.uniform(-.6, .6), R.uniform(.12, .18), -k + R.uniform(.3, .7)), (.14, .07, .12), .2, 1)
    for n, (px, h) in enumerate(((-.25, .7), (.1, .9), (.4, .6), (-.05, .5))):
        blob(gf, "Fire", (px, .4 + h / 2, -k + .45), (.28, h, .22), .1, 1)
        blob(gf, "Ember", (px, .35 + h * .3, -k + .5), (.16, h * .55, .14), .1, 1)
    x = -2.0
    while x < 2.0:
        L = R.uniform(.45, .7)
        box(gf, pick("Stone", "StoneDark"), (x + .02, 0, -k + .85), (min(x + L, 2.0) - .02, .09, -k + 1.6), .03)
        x += L
    # Mantel dressing: candles, jars and a little Mossback figurine.
    for x in (-1.6, 1.6):
        cyl(gf, "Brass", (x, 2.92, -k + .5), .12, .05, 10)
        cyl(gf, "Cream", (x, 2.97, -k + .5), .05, .35, 8)
        blob(gf, "Ember", (x, 3.36, -k + .5), (.06, .1, .06), 0, 1)
    blob(gf, "Green", (0, 3.1, -k + .5), (.6, .3, .35), .15, 1)
    blob(gf, "Green", (-.3, 3.12, -k + .55), (.22, .2, .22), .1, 1)
    for x in (.7, .95):
        cyl(gf, pick("Glass", "Copper"), (x, 2.92, -k + .45), .09, .26, 10)
    # Fire irons and a log basket.
    cyl(gf, "Iron", (2.3, 0, -k + .5), .03, 1.1, 6)
    for dz in (-.08, 0, .08):
        cyl(gf, "Iron", (2.3, .1, -k + .5 + dz), .015, 1.0, 5)
    for n in range(5):
        beam(gf, "TimberDark", (-2.75, .12 + n % 2 * .2, -k + .25 + n * .1), (-2.2, .12 + n % 2 * .2, -k + .3 + n * .1), .16, .16, (0, 1, 0), .05)

    # Notice board inside the door.
    gn = "Hall"
    box(gn, "TimberDark", (-4.7, 1.2, K - .14), (-2.5, 2.9, K), .03)
    box(gn, "Leather", (-4.6, 1.3, K - .16), (-2.6, 2.8, K - .12), .01)
    for n in range(7):
        cx = -4.35 + (n % 4) * .5 + R.uniform(-.05, .05)
        cy = 1.55 + (n // 4) * .7 + R.uniform(-.06, .06)
        box(gn, pick("Paper", "Cream", "Paper"), (cx - .2, cy - .25, K - .19), (cx + .2, cy + .25, K - .16), .005)
        blob(gn, pick("Red", "Teal", "Gold"), (cx, cy + .2, K - .2), (.05, .05, .04), 0, 0)
    # Map table and stools under the loft.
    box(gn, "Timber", (-1.6, .85, -2.6), (1.6, 1.0, -.6), .04, 2)
    for x in (-1.4, 1.4):
        for z in (-2.4, -.8):
            cyl(gn, "TimberDark", (x, 0, z), .08, .85, 8)
    beam(gn, "TimberDark", (-1.4, .25, -1.6), (1.4, .25, -1.6), .08, .08, (0, 1, 0))
    box(gn, "Paper", (-1.2, 1.0, -2.3), (1.1, 1.02, -.9), 0)
    for n in range(6):
        blob(gn, pick("Green", "Blue", "LeafDark"), (R.uniform(-1, .9), 1.025, R.uniform(-2.2, -1.0)), (.35, .01, .25), .3, 1)
    beam(gn, "Red", (-.8, 1.03, -1.9), (.6, 1.03, -1.2), .03, .01, (0, 1, 0), 0)
    cyl(gn, "Brass", (.85, 1.0, -.95), .14, .04, 12)
    for x, z in ((-2.3, -1.6), (2.3, -1.6), (0, .1), (0, -3.3)):
        cyl(gn, "PlankDark", (x, .55, z), .3, .1, 12, (0, 1, 0), None, .02)
        for n in range(3):
            a = n * 2 * math.pi / 3
            beam(gn, "TimberDark", (x + math.cos(a) * .25, 0, z + math.sin(a) * .25), (x + math.cos(a) * .12, .56, z + math.sin(a) * .12), .05, .05, (0, 0, 1))
    # Crate climb: barrel 1.0 > crate 2.0 > bookcase 3.0 > gallery 4.0.
    gr = "Routes"
    barrel(gr, (-4, 0, 4.9))
    landing((-4.45, 1.0, 4.45), (-3.55, 1.0, 5.35))
    crate(gr, (-6.0, 0, 5.2), (-4.8, 2.0, 6.4))
    landing((-6.0, 2.0, 5.2), (-4.8, 2.0, 6.4))
    bookcase(gr, (-7.45, 0, 4.4), (-6.2, 3.0, 5.8), 1)
    landing((-7.45, 3.0, 4.4), (-6.2, 3.0, 5.8))
    # Potted plants beside the door.
    for x in (-2.35, 2.25):
        cyl(gn, "Copper", (x, 0, 6.9), .32, .55, 14, (0, 1, 0), .38, .02)
        cyl(gn, "Soil", (x, .5, 6.9), .34, .04, 14)
        for n in range(7):
            blob(gn, pick("Green", "LeafDark"), (x + R.uniform(-.2, .2), .75 + R.uniform(0, .5), 6.9 + R.uniform(-.2, .2)), (.35, .3, .35), .3, 1)


def build_upper_levels():
    g = "Loft"
    deck(g, -4, 4, -3.5, 1.5, LOFT, 'x')
    for x in (-3.8, 3.8):
        for z in (-3.3, 1.3):
            box(g, "TimberDark", (x - .2, 0, z - .2), (x + .2, LOFT - T, z + .2), .05)
            box(g, "Stone", (x - .3, 0, z - .3), (x + .3, .25, z + .3), .05)
            for dx in (-1, 1):
                if abs(x + dx * 1) < 4:
                    beam(g, "TimberDark", (x + dx * .18, LOFT - T - 1.1, z), (x + dx * 1.1, LOFT - T - .1, z), .14, .14, (0, 0, 1))
    box(g, "TimberDark", (-4.05, LOFT - T - .3, -3.6), (4.05, LOFT - T, -3.3), .03)
    box(g, "TimberDark", (-4.05, LOFT - T - .3, 1.2), (4.05, LOFT - T, 1.5), .03)
    railing((-4, LOFT, -3.5), (4, LOFT, -3.5))
    railing((-4, LOFT, -3.5), (-4, LOFT, 1.5))
    railing((4, LOFT, -3.5), (4, LOFT, -.4))
    railing((4, LOFT, .4), (4, LOFT, 1.5))
    landing((-3.2, LOFT, 1.2), (3.2, LOFT, 1.5))
    # Telescope on a tripod and a chest.
    for n in range(3):
        a = n * 2 * math.pi / 3
        beam(g, "TimberDark", (-2.6 + math.cos(a) * .4, LOFT, -2.6 + math.sin(a) * .4), (-2.6, LOFT + 1.0, -2.6), .06, .06, (0, 0, 1))
    tel = Matrix.Rotation(math.radians(-55), 3, 'X') @ Matrix.Rotation(math.radians(30), 3, 'Z')
    for L, r, m, off in ((1.5, .11, "Brass", 0), (.5, .14, "Brass", -.55), (.3, .08, "Iron", .8)):
        c = to_b((-2.6, LOFT + 1.15, -2.45)) + tel @ Vector((0, off, 0))
        bm_cyl_rot(g, m, c, r, L, tel)
    chest(g, (1.6, LOFT, -3.3), (3.0, LOFT + .8, -2.4))
    # Climbing wall: framed panel, bolt grid and holds.
    gc = "ClimbWall"
    box(gc, "Climb", (-3.2, 0, 1.5), (3.2, LOFT, 1.8), .02)
    for x in (-3.25, 3.25):
        box(gc, "TimberDark", (x - .12, 0, 1.45), (x + .12, LOFT + .02, 1.9), .03)
    for y in (0, 2.65, 5.3, LOFT - .1):
        box(gc, "TimberDark", (-3.2, y, 1.8), (3.2, y + .1, 1.86), .02)
    for x in [v * .6 - 2.7 for v in range(10)]:
        for y in [v * .55 + .4 for v in range(14)]:
            cyl(gc, "Iron", (x, y, 1.8), .025, .02, 6, (0, 0, 1))
    rr = __import__("random").Random(7)
    cols = ("Trim", "Rug", "Green", "Blue", "Pink", "Yellow")
    n = 0
    while n < 48:
        x, y = rr.uniform(-2.9, 2.9), rr.uniform(.3, LOFT - .5)
        if -1.6 < x < 1.6 and 2.85 < y < 3.6:
            continue
        s = rr.uniform(.18, .32)
        blob(gc, cols[n % len(cols)], (x, y, 1.84), (s, s * .8, s * .55), .25, 1)
        n += 1
    for x, y in ((-2.0, 1.6), (1.8, 4.6), (-1.2, 6.4)):
        blob(gc, "Teal", (x, y, 1.9), (.7, .5, .35), .2, 1)
    # Shelf tower: s1..s4 rise 0.9 m each.
    gs = "Routes"
    for a, b in (((5.8, 4.9, -4.4), (7.2, 4.9, -3.2)), ((4.2, 5.8, -4.4), (5.6, 5.8, -3.2)),
                 ((4.2, 6.7, -3.0), (5.6, 6.7, -1.8)), ((5.8, 7.6, -1.6), (7.2, 7.6, -.5))):
        box(gs, "PlankLight", (a[0], a[1] - .2, a[2]), (b[0], b[1], b[2]), .03)
        box(gs, "TimberDark", (a[0], a[1] - .28, a[2] + .05), (b[0], a[1] - .2, a[2] + .15), .01)
        landing(a, b)
        for x in (a[0] + .08, b[0] - .08):
            for z in (a[2] + .08, b[2] - .08):
                box(gs, "TimberDark", (x - .06, 0, z - .06), (x + .06, a[1] - .2, z + .06), .015)
        box(gs, "Glass", (b[0] - .35, a[1], a[2] + .1), (b[0] - .15, a[1] + .3, a[2] + .3), .04)
        cyl(gs, "Cork" if False else "Leather", (b[0] - .25, a[1] + .3, a[2] + .2), .07, .05, 8)
    # High beam to the gable door and the balcony outside.
    box(gs, "Timber", (4, LOFT - .3, -.4), (I, LOFT, .4), .04, 2)
    for x in (5.5, 7.0, 8.5, 10.0):
        box(gs, "Iron", (x - .05, LOFT - .32, -.42), (x + .05, LOFT + .005, .42), .01)
    landing((4, LOFT, -.4), (4.6, LOFT, .4))
    gb = "Balcony"
    deck(gb, HX, HX + 2.2, -1.6, 1.6, LOFT, 'z', .3)
    landing((HX + 1.9, LOFT, -1.6), (HX + 2.2, LOFT, 1.6))
    railing((HX, LOFT, -1.6), (HX + 2.2, LOFT, -1.6), gb)
    railing((HX, LOFT, 1.6), (HX + 2.2, LOFT, 1.6), gb)
    for z in (-1.3, 1.3):
        beam(gb, "TimberDark", (HX + .1, LOFT - 2.0, z), (HX + 1.9, LOFT - .3, z), .2, .2, (0, 0, 1))
        box(gb, "TimberDark", (HX, LOFT - 2.2, z - .12), (HX + .12, LOFT - .3, z + .12), .02)
    # A wind sock to say "glide here".
    cyl(gb, "Iron", (HX + 2.1, LOFT, 1.5), .03, 2.2, 6)
    for n, col in enumerate(("Red", "Cream", "Red", "Cream")):
        cyl(gb, col, (HX + 2.1 + .02, LOFT + 1.95, 1.5 - .1 - n * .3), .18 - n * .025, .3, 10, (0, 0, -1), .16 - n * .025)


def bm_cyl_rot(g, mat, center_b, r, L, rot):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r, radius2=r, depth=L)
    m = Matrix.Translation(center_b) @ rot.to_4x4() @ Matrix.Rotation(math.radians(90), 4, 'X')
    gh_lib._store(g, mat, bm, m)


def chest(g, a, b):
    x0, y0, z0 = a
    x1, y1, z1 = b
    box(g, "Timber", (x0, y0, z0), (x1, y1 - .25, z1), .03)
    box(g, "TimberMid", (x0 - .02, y1 - .27, z0 - .02), (x1 + .02, y1, z1 + .02), .06, 2)
    for x in (x0 + .2, x1 - .2):
        box(g, "Brass", (x - .05, y0, z0 - .03), (x + .05, y1 + .01, z1 + .03), .01)
    box(g, "Brass", ((x0 + x1) / 2 - .09, y1 - .45, z1 + .01), ((x0 + x1) / 2 + .09, y1 - .25, z1 + .05), .01)


def build_wardrobe_nook():
    g = "Wardrobe"
    x0, x1, z0, z1, top = -6.1, -3.9, -6.1, -5.3, 3.0
    # Body.
    box(g, "Timber", (x0, .18, z0), (x0 + .1, top, z1), .02)
    box(g, "Timber", (x1 - .1, .18, z0), (x1, top, z1), .02)
    box(g, "TimberMid", (x0, .18, z0), (x1, top, z0 + .08), .01)
    box(g, "Timber", (x0, .18, z0), (x1, .3, z1), .02)
    box(g, "Timber", (x0, top - .12, z0), (x1, top, z1), .02)
    box(g, "TimberDark", (x0 - .1, top, z0 - .1), (x1 + .1, top + .14, z1 + .1), .03)
    box(g, "TimberDark", (x0 - .16, top + .14, z0 - .14), (x1 + .16, top + .24, z1 + .14), .04, 2)
    prism_crest(g, (x0 + x1) / 2, top + .24, z1 + .02)
    for x in (x0 + .1, x1 - .1):
        for z in (z0 + .1, z1 - .1):
            blob(g, "TimberDark", (x, .1, z), (.18, .2, .18), 0, 1)
    # Drawers at the bottom.
    box(g, "Timber", (x0 + .1, .3, z1 - .06), (x1 - .1, .9, z1), .01)
    for xx in ((x0 + .15, (x0 + x1) / 2 - .03), ((x0 + x1) / 2 + .03, x1 - .15)):
        box(g, "TimberMid", (xx[0], .36, z1 - .02), (xx[1], .84, z1 + .02), .02)
        blob(g, "Brass", ((xx[0] + xx[1]) / 2, .6, z1 + .05), (.08, .08, .06), 0, 1)
    box(g, "Timber", (x0 + .1, .9, z0), (x1 - .1, .96, z1), .01)
    # Hanging rod with outfits in the technician colourways.
    cyl(g, "Brass", (x0 + .1, 2.45, (z0 + z1) / 2), .025, x1 - x0 - .2, 8, (1, 0, 0))
    outfits = (("Teal", "Red"), ("Green", "Yellow"), ("Blue", "Cream"), ("Purple", "Gold"), ("Red", "Teal"))
    for n, (c1, c2) in enumerate(outfits):
        x = x0 + .35 + n * (x1 - x0 - .7) / (len(outfits) - 1)
        zc = (z0 + z1) / 2
        torus(g, "Iron", (x, 2.48, zc), .05, .01, (1, 0, 0), 8, 4)
        beam(g, "PlankLight", (x - .2, 2.38, zc), (x + .2, 2.38, zc), .05, .04, (0, 1, 0), .01)
        blob(g, c1, (x, 1.85, zc), (.42, 1.0, .3), .08, 2)
        blob(g, c2, (x, 1.32, zc), (.36, .2, .3), .05, 1)
    # Hats on the top shelf.
    box(g, "Timber", (x0 + .1, 2.6, z0), (x1 - .1, 2.65, z1), .01)
    for n, c in enumerate(("Teal", "Red", "Green")):
        x = x0 + .5 + n * .6
        cyl(g, c, (x, 2.65, (z0 + z1) / 2), .2, .32, 12, (0, 1, 0), .02)
        blob(g, "Gold", (x, 2.98, (z0 + z1) / 2), (.07, .07, .07), 0, 0)
    # Doors swung open with mirror panels.
    for side, hinge in ((-1, x0), (1, x1)):
        ang = math.radians(110)
        dw = (x1 - x0) / 2 - .05
        dx, dz = side * math.cos(ang) * -1, math.sin(ang)
        A = (hinge, 1.6, z1)
        Bp = (hinge - side * math.cos(ang) * -dw * -1, 1.6, z1 + math.sin(ang) * dw)
        Bp = (hinge + side * dw * math.cos(math.pi - ang), 1.6, z1 + dw * math.sin(math.pi - ang))
        nrm = Vector((Bp[2] - A[2], 0, -(Bp[0] - A[0]))).normalized() * side
        Ab, Bb = to_b(A), to_b(Bp)
        d = Bb - Ab
        rot = basis(d, to_b(tuple(nrm)))
        c = (Ab + Bb) / 2
        box_b(g, "Timber", c + Vector((0, 0, -.25)), (d.length, 2.6, .07), rot, .02)
        box_b(g, "Mirror", c + Vector((0, 0, -.1)) + rot @ Vector((0, 0, .04)), (d.length - .25, 1.6, .02), rot, .01)
        box_b(g, "TimberDark", c + Vector((0, 0, -.1)) + rot @ Vector((0, 0, .03)), (d.length - .15, 1.7, .02), rot, .01)
    # Dresser with a vanity mirror.
    gd = "Wardrobe"
    box(gd, "Timber", (-3.9, .1, -K), (-2.3, 1.2, -6.0), .03)
    box(gd, "TimberDark", (-3.95, 1.2, -K), (-2.25, 1.28, -5.95), .02)
    for n in range(3):
        y = .2 + n * .33
        box(gd, "TimberMid", (-3.8, y, -6.03), (-2.4, y + .28, -5.98), .02)
        blob(gd, "Brass", (-3.1, y + .14, -5.95), (.07, .07, .05), 0, 0)
    torus(gd, "Brass", (-3.1, 1.95, -7.1), .45, .04, (0, 0, 1), 28, 5)
    cyl(gd, "Mirror", (-3.1, 1.95, -7.12), .42, .02, 28, (0, 0, 1))
    box(gd, "Brass", (-3.15, 1.28, -7.15), (-3.05, 1.55, -7.05), .01)
    for n, c in enumerate(("Pink", "Blue", "Glass")):
        cyl(gd, c, (-3.7 + n * .2, 1.28, -6.4), .06, .16 + n * .04, 8)
    # Crate stack (matches the colliders) and coat hooks with scarves.
    crate(g, (-8.5, 0, -K), (-7.0, 1.6, -5.8))
    crate(g, (-8.3, 1.6, -K), (-7.2, 2.6, -6.2), "PlankDark")
    box(g, "TimberDark", (-9.9, 2.25, -K + .02), (-7.9, 2.4, -K + .1), .02)
    for n in range(4):
        x = -9.6 + n * .45
        cyl(g, "Brass", (x, 2.3, -K + .1), .025, .16, 6, (0, 0, 1))
        col = ("Teal", "Red", "Green", "Yellow")[n]
        blob(g, col, (x, 1.85, -K + .2), (.32, .75, .16), .1, 1)
        blob(g, col, (x, 1.35, -K + .2), (.14, .3, .12), .1, 1)
    # Little rug in front of the wardrobe.
    cyl(g, "Teal", (-5.0, .02, -4.4), 1.0, .02, 24)
    cyl(g, "Cream", (-5.0, .03, -4.4), .8, .015, 24)


def prism_crest(g, x, y, z):
    import bmesh
    bm = bmesh.new()
    pts = [(x - .7, y), (x + .7, y), (x + .35, y + .25), (x, y + .42), (x - .35, y + .25)]
    f = [bm.verts.new((px, z, py)) for px, py in pts]
    b = [bm.verts.new((px, z - .1, py)) for px, py in pts]
    bm.faces.new(f)
    bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((f[i], b[i], b[j], f[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    gh_lib._store(g, "TimberDark", bm)
    blob(g, "Gold", (x, y + .2, z + .02), (.18, .18, .06), 0, 1)


def awning(g, x_wall, x_out, z0, z1, y_top, y_low, c1, c2):
    """Striped canvas awning sloping out from the wall (x)."""
    n = int(round((z1 - z0) / .5))
    sgn = 1 if x_out > x_wall else -1
    for i in range(n):
        a, b = z0 + i * (z1 - z0) / n, z0 + (i + 1) * (z1 - z0) / n
        beam(g, c1 if i % 2 == 0 else c2, (x_wall, y_top, (a + b) / 2), (x_out, y_low, (a + b) / 2), b - a, .04, (0, 1, 0), .01)
        # Scalloped valance.
        blob(g, c1 if i % 2 == 0 else c2, (x_out, y_low - .12, (a + b) / 2), (.05, .3, (b - a) * .95), 0, 1)
    cyl(g, "Brass", (x_out, y_low - .02, z0 - .05), .035, z1 - z0 + .1, 8, (0, 0, 1))
    for z in (z0 + .1, z1 - .1):
        beam(g, "Iron", (x_wall, y_low - .3, z), (x_out, y_low - .02, z), .03, .03, (0, 0, 1))


def build_tool_locker():
    g = "ToolLocker"
    i = I
    # Counter with panelled front, top and drawers (collider: x -i..-9, y 0..1.1).
    box(g, "Timber", (-i, 0, -2), (-9.05, 1.1, 2), .02)
    for z0 in (-1.95, -.95, .05, 1.05):
        box(g, "TimberMid", (-9.07, .15, z0 + .06), (-9.02, .95, z0 + .88), .02)
        box(g, "Timber", (-9.04, .25, z0 + .14), (-8.99, .85, z0 + .8), .02)
        blob(g, "Brass", (-8.97, .55, z0 + .47), (.05, .07, .07), 0, 0)
    box(g, "TimberDark", (-i, 1.1, -2.1), (-8.85, 1.2, 2.1), .03, 2)
    box(g, "Teal", (-i, 1.2, -2.0), (-9.2, 1.21, 2.0), 0)
    # Tool wall: framed pegboard with painted outlines and hanging gear.
    box(g, "TimberDark", (-i, 1.42, -2.5), (-i + .12, 1.52, 2.5), .02)
    box(g, "TimberDark", (-i, 3.38, -2.5), (-i + .12, 3.48, 2.5), .02)
    box(g, "TimberDark", (-i, 1.42, -2.5), (-i + .12, 3.48, -2.4), .02)
    box(g, "TimberDark", (-i, 1.42, 2.4), (-i + .12, 3.48, 2.5), .02)
    box(g, "Canvas", (-i, 1.5, -2.4), (-i + .07, 3.4, 2.4), 0)
    for z in [v * .3 - 2.25 for v in range(16)]:
        for y in [v * .3 + 1.65 for v in range(6)]:
            cyl(g, "TimberMid", (-i + .07, y, z), .022, .01, 5, (1, 0, 0))
    # Real tools on hooks, each over its painted outline.
    def outline(z, y, w, h):
        box(g, "TimberDark", (-i + .07, y - h / 2 - .05, z - w / 2 - .05), (-i + .075, y + h / 2 + .05, z + w / 2 + .05), 0)
    def hook(z, y):
        cyl(g, "Brass", (-i + .07, y, z), .018, .16, 5, (1, 0, 0))
    fx = -i + .16
    # Hammers.
    for z, c in ((-2.0, "Red"), (-1.55, "Teal")):
        outline(z, 2.55, .36, .8); hook(z, 2.95)
        box(g, "PlankLight", (fx - .03, 2.2, z - .035), (fx + .03, 2.85, z + .035), .01)
        box(g, c, (fx - .06, 2.82, z - .17), (fx + .06, 2.98, z + .17), .03)
    # Wrenches.
    for z, L in ((-1.0, .7), (-.6, .55)):
        outline(z, 2.5, .22, L); hook(z, 2.5 + L / 2)
        box(g, "Iron", (fx - .02, 2.5 - L / 2 + .1, z - .04), (fx + .02, 2.5 + L / 2 - .1, z + .04), .01)
        for yy in (2.5 - L / 2 + .08, 2.5 + L / 2 - .08):
            torus(g, "Iron", (fx, yy, z), .07, .025, (1, 0, 0), 10, 4)
    # Hand saw.
    outline(.2, 2.5, .9, .4); hook(.2, 2.72)
    box(g, "Iron", (fx - .01, 2.32, -.15), (fx + .01, 2.62, .55), .005)
    box(g, "Red", (fx - .04, 2.4, -.35), (fx + .04, 2.7, -.12), .03)
    # Grooming brushes.
    for z, c in ((1.0, "Yellow"), (1.4, "Green")):
        outline(z, 2.55, .28, .75); hook(z, 2.95)
        box(g, "PlankLight", (fx - .03, 2.25, z - .03), (fx + .03, 2.7, z + .03), .01)
        box(g, c, (fx - .05, 2.7, z - .12), (fx + .05, 2.92, z + .12), .03)
        for n in range(4):
            box(g, "Cream", (fx + .05, 2.73 + n * .05, z - .1), (fx + .1, 2.75 + n * .05, z + .1), 0)
    # Pump sprayer and a net.
    outline(2.0, 2.45, .4, .8); hook(2.0, 2.9)
    cyl(g, "Teal", (fx + .05, 2.1, 2.0), .14, .45, 10)
    cyl(g, "Brass", (fx + .05, 2.55, 2.0), .03, .3, 6)
    torus(g, "Iron", (fx + .02, 1.85, -1.8), .2, .02, (1, 0, 0), 16, 4)
    for n in range(5):
        box(g, "Canvas", (fx, 1.68 + n * .07, -1.98), (fx + .01, 1.69 + n * .07, -1.62), 0)
    # Labelled tool boxes on the lower row.
    for n, c in enumerate(("Red", "Blue", "Teal", "Yellow", "Green")):
        z = -1.9 + n * .95
        box(g, c, (fx - .08, 1.62, z - .25), (fx + .2, 1.92, z + .25), .03)
        box(g, "Paper", (fx + .2, 1.7, z - .1), (fx + .21, 1.84, z + .1), 0)
    # Rope coil and a spare canister hanging on the wall end.
    torus(g, "Canvas", (-i + .2, 2.6, 2.65), .22, .06, (1, 0, 0), 18, 6)
    torus(g, "Canvas", (-i + .26, 2.55, 2.65), .2, .06, (1, 0, 0), 18, 6)
    awning(g, -i + .05, -9.35, -2.5, 2.5, 3.95, 3.45, "Teal", "Cream")
    # Bell, ledger and price tags on the counter.
    cyl(g, "TimberDark", (-9.4, 1.2, 1.55), .12, .04, 10)
    cyl(g, "Brass", (-9.4, 1.24, 1.55), .1, .12, 10, (0, 1, 0), .04)
    blob(g, "Brass", (-9.4, 1.38, 1.55), (.05, .05, .05), 0, 0)
    box(g, "Leather", (-9.9, 1.2, -1.75), (-9.35, 1.26, -1.2), .01)
    box(g, "Paper", (-9.88, 1.26, -1.72), (-9.37, 1.27, -1.23), 0)
    # Sconce.
    box(g, "Iron", (-i + .02, 2.95, -2.75), (-i + .3, 3.0, -2.65), .01)
    lantern(g, (-i + .35, 2.8, -2.7), .9)


def build_sell_station():
    g = "SellStation"
    i = I
    box(g, "Timber", (9.05, 0, -2), (i, 1.1, 2), .02)
    for z0 in (-1.95, -.95, .05, 1.05):
        box(g, "TimberMid", (9.02, .15, z0 + .06), (9.07, .95, z0 + .88), .02)
        box(g, "Red", (8.99, .3, z0 + .25), (9.04, .8, z0 + .69), .02)
        blob(g, "Gold", (8.98, .55, z0 + .47), (.06, .12, .12), 0, 1)
    box(g, "TimberDark", (8.85, 1.1, -2.1), (i, 1.2, 2.1), .03, 2)
    box(g, "Red", (9.2, 1.2, -2.0), (i, 1.21, 2.0), 0)
    # Brass balance scale.
    cyl(g, "TimberDark", (9.8, 1.2, -1.2), .2, .06, 12)
    cyl(g, "Brass", (9.8, 1.26, -1.2), .05, .85, 8)
    beam(g, "Brass", (9.8, 2.08, -1.78), (9.8, 2.08, -.62), .07, .05, (0, 1, 0), .01)
    blob(g, "Gold", (9.8, 2.15, -1.2), (.12, .12, .12), 0, 1)
    for z in (-1.7, -.7):
        for dz in (-.15, .15):
            cyl(g, "Iron", (9.8, 1.75, z + dz), .008, .33, 4)
        cyl(g, "Brass", (9.8, 1.7, z), .26, .05, 16, (0, 1, 0), .2)
    for n in range(5):
        cyl(g, "Gold", (9.8 + R.uniform(-.06, .06), 1.75 + n * .025, -.7 + R.uniform(-.05, .05)), .07, .022, 10)
    # Coin trays, ledger, quill.
    for z, n in ((.2, 6), (.6, 4)):
        box(g, "TimberDark", (9.3, 1.2, z - .17), (9.75, 1.26, z + .17), .01)
        for c in range(n):
            cyl(g, "Gold", (9.4 + (c % 3) * .14, 1.26, z - .08 + (c // 3) * .16), .06, .03 + .03 * (c % 2), 10)
    box(g, "Leather", (9.4, 1.2, 1.0), (10.1, 1.27, 1.7), .01)
    box(g, "Paper", (9.43, 1.27, 1.03), (10.07, 1.28, 1.67), 0)
    beam(g, "Cream", (9.9, 1.3, 1.5), (10.2, 1.6, 1.8), .03, .01, (1, 0, 0), 0)
    # Chalkboard price list and the awning.
    box(g, "TimberDark", (i - .1, 1.5, -2.2), (i, 3.4, 2.2), .02)
    box(g, "Chalk", (i - .12, 1.6, -2.1), (i - .09, 3.3, 2.1), 0)
    for n in range(6):
        y = 3.05 - n * .26
        box(g, "ChalkLine", (i - .13, y, -1.8), (i - .125, y + .05, -1.8 + R.uniform(1.6, 2.6)), 0)
        blob(g, "Trim", (i - .13, y + .025, 1.6), (.02, .12, .12), 0, 0)
    awning(g, i - .05, 9.35, -2.5, 2.5, 3.95, 3.45, "Red", "Cream")
    # Salvage crates and a sack beside the counter.
    crate(g, (9.4, 0, 2.3), (10.4, .8, 3.3), "PlankDark")
    for n in range(5):
        blob(g, pick("Green", "StoneLight", "Copper", "Teal"), (9.9 + R.uniform(-.3, .3), .86, 2.8 + R.uniform(-.3, .3)), (.25, .18, .22), .3, 1)
    blob(g, "Canvas", (10.0, .45, -2.7), (.8, .9, .7), .12, 2)
    torus(g, "Leather", (10.0, .85, -2.7), .22, .05, (0, 1, 0), 14, 5)
    box(g, "Iron", (i - .02, 2.95, -2.75), (i - .3, 3.0, -2.65), .01)
    lantern(g, (i - .35, 2.8, -2.7), .9)


def build_lights():
    g = "Lights"
    torus(g, "Iron", (0, 6.3, 4.2), 1.1, .05, (0, 1, 0), 32, 6)
    torus(g, "Iron", (0, 6.3, 4.2), .55, .035, (0, 1, 0), 24, 5)
    for n in range(6):
        a = n * math.pi / 3
        beam(g, "Iron", (0, 6.3, 4.2), (math.cos(a) * 1.1, 6.3, 4.2 + math.sin(a) * 1.1), .04, .04, (0, 1, 0), 0)
        lantern(g, (math.cos(a) * 1.05, 6.06, 4.2 + math.sin(a) * 1.05), 1.0)
        beam(g, "Iron", (0, 7.6, 4.2), (math.cos(a) * 1.1, 6.33, 4.2 + math.sin(a) * 1.1), .02, .02, (0, 0, 1), 0)
    cyl(g, "Iron", (0, 7.6, 4.2), .02, EAVE + 1.4 - 7.6, 6)
    blob(g, "Gold", (0, 6.15, 4.2), (.25, .3, .25), 0, 1)
    # Wall sconces on the galleries and by the wardrobe.
    for x, z, nx in ((-I, 3, 1), (I, 3, -1), (-I, -3, 1)):
        box(g, "Iron", (x + nx * .02 - .03 * (nx < 0), 6.85, z - .05), (x + nx * .3, 6.9, z + .05), .01)
        lantern(g, (x + nx * .35, 6.7, z), .9)
    box(g, "Iron", (-6.5, 3.1, -K + .02), (-6.4, 3.15, -K + .3), .01)
    lantern(g, (-6.45, 2.95, -K + .35), .9)


def build_all():
    build_galleries()
    build_stairs()
    build_ground_floor()
    build_upper_levels()
    build_wardrobe_nook()
    build_tool_locker()
    build_sell_station()
    build_lights()


from gh_house import lantern  # noqa: E402  (shared with the porch)
