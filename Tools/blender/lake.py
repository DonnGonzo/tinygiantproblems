# Bath Day: Mossback's bathing lake, the ducks that pester him and the cabbage
# balloon that leads him there.
# Run:  blender -b -P lake.py [-- render]
# Authored in Unity-local metres (x right, y up, z forward). The lake is
# centred on the origin with the water surface at y = 0; Unity carves the
# basin into the meadow with the same shoreline (BathLake.Shore) and drapes
# the bed over it. Props stand on y = 0 at their own origin; Unity scatters
# them round the shore. Objects are named <Group>__<Mat>__<RRGGBB>_<smooth%>_<emission x10>.
import bpy, bmesh, math, sys, os, random
sys.path.append(os.path.dirname(__file__))
import importlib, gh_lib
importlib.reload(gh_lib)
from gh_lib import *
from gh_lib import _store
from mathutils import Vector, Matrix

ROOT = "D:/Unity Games/tiny-giant-problems"
PALETTE.update({
    "Water": ("3F8FA8", .95, 0), "Sand": ("D8C08A", .05, 0), "SandWet": ("A8915F", .1, 0), "Mud": ("6B5A3E", .1, 0),
    "Pebble": ("9C978C", .15, 0), "PebbleDark": ("6E6A63", .15, 0), "Rock": ("8A857C", .1, 0), "RockDark": ("625E57", .1, 0),
    "RockMoss": ("5E8A3A", .1, 0), "Reed": ("6F9A3E", .2, 0), "ReedDark": ("4E7A2E", .2, 0), "Cattail": ("6B4128", .15, 0),
    "Pad": ("4F9A3A", .35, 0), "PadDark": ("3C7A2C", .35, 0), "Petal": ("F4A7C4", .3, 0), "PetalWhite": ("FBF1F4", .3, 0),
    "Pollen": ("F7D046", .3, .3), "Board": ("A87847", .2, 0), "BoardDark": ("7A5230", .2, 0), "Post": ("5A3820", .2, 0),
    "Rope": ("CDB27F", .1, 0), "Soap": ("F2A5C2", .55, 0), "Bubble": ("E8F6FF", .95, .2), "Bucket": ("9A6A3C", .2, 0),
    "Hoop": ("4A4A46", .6, 0), "Bristle": ("E8C870", .1, 0), "Handle": ("B8804A", .35, 0), "TowelA": ("E86A5A", .05, 0),
    "TowelB": ("F7EFE0", .05, 0), "Duck": ("FFD23F", .45, 0), "Beak": ("F28A1F", .45, 0), "Eye": ("1C1C1F", .7, 0),
    "Mallard": ("8A6A4A", .25, 0), "MallardDark": ("5A4430", .25, 0), "MallardHead": ("2F7A4A", .55, 0),
    "Collar": ("F4F1EA", .3, 0), "Wing": ("7A5E44", .25, 0), "Speculum": ("3F5FB8", .6, 0), "Feet": ("F08A2A", .3, 0),
    "Cabbage": ("8CCB5A", .35, 0), "CabbageDark": ("5E9E3A", .35, 0), "CabbageVein": ("D6EDB0", .3, 0),
    "Knot": ("E0453A", .3, 0), "SignPaint": ("2E5F7A", .2, 0), "Cream": ("F2E6C7", .15, 0),
})

R0 = 66.0           # mean shoreline radius
DEPTH = 18.0        # deepest point below the water line
SEG = 120


def shore(theta):
    """Shoreline radius at angle theta = atan2(x, z). Must match BathLake.Shore in Unity."""
    return R0 * (1 + .10 * math.sin(2 * theta + .6) + .06 * math.sin(3 * theta + 2.1) + .04 * math.sin(5 * theta + .3))


def disc(group, mat, u0, u1, rings, y=0.0, ripple=0.0, seed=1):
    """A ring-shaped sheet following the shoreline from u0 to u1 (fractions of the shore radius)."""
    rr = random.Random(seed)
    bm = bmesh.new()
    grid = []
    for i in range(rings + 1):
        u = u0 + (u1 - u0) * i / rings
        row = []
        for j in range(SEG):
            th = 2 * math.pi * j / SEG
            r = shore(th) * u
            yy = y + (rr.uniform(-ripple, ripple) if ripple else 0)
            row.append(bm.verts.new(to_b((math.sin(th) * r, yy, math.cos(th) * r))))
        grid.append(row)
    if u0 <= 0:
        # Collapse the first ring to a fan around the centre.
        c = bm.verts.new(to_b((0, y, 0)))
        for j in range(SEG):
            bm.faces.new((c, grid[1][j], grid[1][(j + 1) % SEG]))
        start = 1
    else:
        start = 0
    for i in range(start, rings):
        for j in range(SEG):
            k = (j + 1) % SEG
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][k], grid[i][k]))
    bmesh.ops.delete(bm, geom=[v for v in grid[0]] if u0 <= 0 else [], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    _store(group, mat, bm)


def sph(g, mat, c, r, sub=2, jitter=0, seed=None):
    blob(g, mat, c, (2 * r, 2 * r, 2 * r), jitter, sub, seed)


def ell(g, mat, c, size, sub=2, jitter=0, seed=None):
    blob(g, mat, c, size, jitter, sub, seed)


def cone(g, mat, base, r1, r2, h, axis=(0, 1, 0), segs=12):
    cyl(g, mat, base, r1, h, segs, axis, r2)


def norm(v):
    l = math.sqrt(sum(x * x for x in v))
    return tuple(x / l for x in v)


def leaf(g, mat, base, direction, length, width, droop=.25, thick=.06):
    """A curved, tapering blade from base along direction (Unity coords)."""
    d = Vector(norm(direction))
    side = d.cross(Vector((0, 1, 0)))
    if side.length < .1:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(d).normalized()
    n = 6
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        t = i / n
        w = width * math.sin(math.pi * (.15 + .85 * t)) * (1 - t * .6)
        p = Vector(base) + d * length * t - up * droop * length * t * t
        rows.append([bm.verts.new(to_b(tuple(p + side * w * s + up * thick * (1 - t)))) for s in (-1, 0, 1)])
    for i in range(n):
        a, b = rows[i], rows[i + 1]
        bm.faces.new((a[0], b[0], b[1], a[1]))
        bm.faces.new((a[1], b[1], b[2], a[2]))
    _store(g, mat, bm)


# ------------------------------------------------------------------ the lake
def water_and_bed():
    disc("Water", "Water", 0, 1.04, 30)
    disc("BedMud", "Mud", 0, .8, 20, ripple=.0, seed=3)
    disc("BedSand", "Sand", .76, 1.22, 14, seed=4)


# ------------------------------------------------------------------- props
def reeds(g, seed, count=14, spread=2.4, tall=5.0):
    rr = random.Random(seed)
    for i in range(count):
        a = rr.uniform(0, 2 * math.pi); r = spread * math.sqrt(rr.random())
        x, z = math.cos(a) * r, math.sin(a) * r
        h = tall * rr.uniform(.6, 1.1)
        lean = (rr.uniform(-.25, .25), 1, rr.uniform(-.25, .25))
        cyl(g, rr.choice(("Reed", "ReedDark")), (x, 0, z), .07, h, 6, norm(lean), .03)
        if rr.random() < .55:
            ax = Vector(norm(lean))
            top = Vector((x, 0, z)) + ax * h * .78
            cyl(g, "Cattail", tuple(top), .2, h * .16, 8, tuple(ax), .18)
        for k in range(2):
            leaf(g, rr.choice(("Reed", "ReedDark")), (x, 0, z), (rr.uniform(-1, 1), 2.6, rr.uniform(-1, 1)), h * rr.uniform(.6, .9), .18, .3)


def rock(g, seed, size):
    rr = random.Random(seed)
    w, h, d = size
    ell(g, rr.choice(("Rock", "RockDark")), (0, h * .32, 0), (w, h, d), 2, .22, seed)
    ell(g, "Rock", (w * .28, h * .2, -d * .22), (w * .55, h * .5, d * .5), 1, .25, seed + 1)
    ell(g, "RockMoss", (-w * .05, h * .68, d * .05), (w * .6, h * .22, d * .55), 2, .3, seed + 2)


def lily_pad(g, seed, flower=True):
    rr = random.Random(seed)
    r = 1.3
    bm = bmesh.new()
    notch = rr.uniform(0, 2 * math.pi)
    centre = bm.verts.new(to_b((0, .06, 0)))
    ring = []
    n = 24
    for i in range(n + 1):
        a = notch + .35 + (2 * math.pi - .7) * i / n
        rad = r * (1 + .04 * math.sin(a * 5))
        ring.append(bm.verts.new(to_b((math.sin(a) * rad, .02 + .03 * math.sin(a * 3), math.cos(a) * rad))))
    for i in range(n):
        bm.faces.new((centre, ring[i], ring[i + 1]))
    _store(g, rr.choice(("Pad", "PadDark")), bm)
    if flower:
        for k in range(8):
            a = 2 * math.pi * k / 8
            leaf(g, "Petal", (0, .1, 0), (math.sin(a), 1.1, math.cos(a)), .55, .2, -.15, .03)
        for k in range(6):
            a = 2 * math.pi * (k + .5) / 6
            leaf(g, "PetalWhite", (0, .12, 0), (math.sin(a) * .6, 1.4, math.cos(a) * .6), .42, .16, -.2, .03)
        sph(g, "Pollen", (0, .3, 0), .12, 1)


def jetty(g):
    # A plank dock reaching 28 m out over the water (+z is out into the lake),
    # its land end resting on the bank at z = -6.
    L, W = 34, 4.4
    for i in range(int(L / .55)):
        z = -6 + i * .55
        box(g, "Board" if i % 3 else "BoardDark", (-W / 2, .9, z), (W / 2, 1.08, z + .5), .03)
    for side in (-1, 1):
        beam(g, "BoardDark", (side * (W / 2 - .2), .7, -6), (side * (W / 2 - .2), .7, L - 6), .24, .3)
        for z in range(-6, int(L - 6) + 1, 5):
            cyl(g, "Post", (side * (W / 2 + .05), -9, z), .28, 11.4, 10)
            ell(g, "Post", (side * (W / 2 + .05), 2.45, z), (.62, .2, .62), 1)
        # Rope rail between the posts.
        for z in range(-6, int(L - 6) - 4, 5):
            beam(g, "Rope", (side * (W / 2 + .05), 2.0, z), (side * (W / 2 + .05), 1.75, z + 2.5), .07, .07)
            beam(g, "Rope", (side * (W / 2 + .05), 1.75, z + 2.5), (side * (W / 2 + .05), 2.0, z + 5), .07, .07)
    # Bath Day sign on the land end (Unity writes the words on the board).
    for x in (-2.6, 2.6):
        cyl(g, "Post", (x, 0, -7.5), .2, 6.4, 8)
    box(g, "Cream", (-3.2, 3.6, -7.62), (3.2, 5.9, -7.38), .08)
    box(g, "SignPaint", (-3.35, 3.45, -7.66), (3.35, 3.62, -7.34), .03)
    box(g, "SignPaint", (-3.35, 5.88, -7.66), (3.35, 6.05, -7.34), .03)
    # A little bell post at the far end for calling the giant in.
    cyl(g, "Post", (0, 1.08, L - 7.2), .16, 3.6, 8)
    beam(g, "Post", (0, 4.5, L - 7.2), (1.2, 4.5, L - 7.2), .16, .16)
    cone(g, "Brass" if "Brass" in PALETTE else "Gold", (1.1, 3.5, L - 7.2), .42, .16, .8, (0, 1, 0), 14)
    sph(g, "Gold", (1.1, 3.4, L - 7.2), .12, 1)


def soap(g):
    box(g, "Soap", (-3, 0, -1.8), (3, 2.4, 1.8), .9, 3)
    rr = random.Random(5)
    for i in range(16):
        r = rr.uniform(.25, .8)
        sph(g, "Bubble", (rr.uniform(-2.4, 2.4), 2.4 + r * .6, rr.uniform(-1.3, 1.3)), r, 2)


def bucket(g):
    cyl(g, "Bucket", (0, 0, 0), 2.0, 3.2, 20, (0, 1, 0), 2.4)
    for y in (.4, 2.6):
        torus(g, "Hoop", (0, y, 0), 2.05 + y * .12, .1, (0, 1, 0), 24, 6)
    cyl(g, "Water", (0, 2.9, 0), 2.3, .05, 20)
    torus(g, "Hoop", (0, 4.6, 0), 2.2, .07, (1, 0, 0), 20, 6)
    for i in range(6):
        sph(g, "Bubble", (math.sin(i) * 1.4, 3.1, math.cos(i * 1.7) * 1.2), .3 + .1 * (i % 3), 1)


def scrub_brush(g):
    # A long-handled back scrubber leaning on a rock (handle along +z, rising).
    a, b = Vector((0, .6, -7)), Vector((0, 5.4, 5.5))
    beam(g, "Handle", tuple(a), tuple(b), .5, .5)
    head = b + (b - a).normalized() * 1.6
    box_b(g, "Handle", tuple(to_b(tuple(head))), (2.6, 3.2, 1.0),
          Matrix.Rotation(math.atan2(b.y - a.y, b.z - a.z), 3, 'X'), .35, 2)
    rr = random.Random(9)
    d = (b - a).normalized(); n = Vector((0, d.z, -d.y))
    for i in range(44):
        p = head + Vector((rr.uniform(-1.1, 1.1), 0, 0)) + d * rr.uniform(-1.3, 1.3) - n * .5
        cyl(g, "Bristle", tuple(p), .16, 1.5, 6, tuple(-n), .08)


def towel(g):
    for i in range(5):
        y = i * .42
        box(g, "TowelA" if i % 2 == 0 else "TowelB", (-3.2 + i * .04, y, -2.1), (3.2 - i * .04, y + .42, 2.1), .2, 2)
    box(g, "TowelB", (-3.25, .0, 1.9), (3.25, 2.1, 2.3), .2, 2)


def duck_float(g):
    # A rubber duck big enough for a giant's bath. Floats at y = 0.
    ell(g, "Duck", (0, .3, 0), (5.2, 3.2, 6.4), 3)
    ell(g, "Duck", (0, 1.4, -2.6), (2.4, 2.4, 1.8), 2)      # tail
    sph(g, "Duck", (0, 3.4, 1.9), 1.75, 3)
    ell(g, "Beak", (0, 3.1, 3.55), (1.5, .55, 1.3), 2)
    for x in (-.85, .85):
        sph(g, "Eye", (x, 3.85, 3.2), .26, 2)
        ell(g, "Duck", (x * 2.6, 1.4, .2), (.8, 1.6, 3.0), 2)  # wings


def mallard(prefix):
    """A real (technician-sized) mallard, 0.7 m long, standing on y = 0, beak toward +z.
    Wings are separate groups so Unity can flap them about their shoulder pivots."""
    body = prefix + "Body"
    ell(body, "Mallard", (0, .32, -.02), (.34, .28, .58), 3)
    ell(body, "MallardDark", (0, .36, -.32), (.24, .22, .22), 2)   # tail
    ell(body, "Collar", (0, .5, .2), (.2, .08, .16), 2)
    sph(body, "MallardHead", (0, .62, .28), .12, 2)
    ell(body, "Beak", (0, .6, .43), (.08, .05, .14), 2)
    for x in (-.065, .065):
        sph(body, "Eye", (x, .65, .35), .018, 1)
    for x in (-.08, .08):
        cyl(body, "Feet", (x, 0, 0), .018, .2, 5)
        ell(body, "Feet", (x, .01, .05), (.11, .02, .12), 1)
    for side, name in ((-1, "WingL"), (1, "WingR")):
        g = prefix + name
        # Authored folded along the body; the shoulder sits at (side * .14, .42, .1).
        ell(g, "Wing", (side * .2, .42, -.08), (.12, .16, .44), 2)
        ell(g, "Speculum", (side * .25, .42, -.12), (.04, .08, .16), 1)


def cabbage(g):
    # A cabbage-shaped balloon, 2 m across, its knot at the bottom (y = 0).
    rr = random.Random(21)
    sph(g, "Cabbage", (0, 1.05, 0), .82, 3)
    for i in range(14):
        a = 2 * math.pi * i / 14 + rr.uniform(-.1, .1)
        tilt = rr.uniform(.35, .9)
        c = (math.sin(a) * .55, 1.0 + rr.uniform(-.2, .25), math.cos(a) * .55)
        ell(g, "CabbageDark" if i % 3 == 0 else "Cabbage", c, (.75, .95 * tilt + .3, .5), 2, .12, 30 + i)
    # Pale ribs curling over the top, hugging the leaves.
    for i in range(6):
        a = 2 * math.pi * i / 6 + .3
        for k in range(5):
            t = k / 4
            ph = .25 + t * 1.1
            p = (math.sin(a) * .9 * math.sin(ph), 1.05 + .9 * math.cos(ph), math.cos(a) * .9 * math.sin(ph))
            sph(g, "CabbageVein", p, .07 - t * .025, 1)
    cone(g, "Knot", (0, 0, 0), .08, .16, .25, (0, 1, 0), 8)


def build():
    water_and_bed()
    lake = build_objects("Lake")
    for i, (sz) in enumerate(((7, 4.5, 6), (5, 3.2, 4.4), (11, 6, 9))):
        rock("Rock_%d" % i, 40 + i * 7, sz)
    reeds("Reeds_0", 1, 16, 2.6, 5.5)
    reeds("Reeds_1", 2, 9, 1.6, 4.0)
    lily_pad("Lily_0", 3, True)
    lily_pad("Lily_1", 4, False)
    jetty("Jetty")
    soap("Soap")
    bucket("Bucket")
    scrub_brush("ScrubBrush")
    towel("Towel")
    duck_float("DuckFloat")
    props = build_objects("Props")
    mallard("Duck_")
    duck = build_objects("Duck")
    cabbage("Cabbage")
    balloon = build_objects("Balloon")
    return lake, props, duck, balloon


def render(path):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'GPU'
    scn.cycles.samples = 48
    scn.render.resolution_x, scn.render.resolution_y = 1600, 1000
    scn.view_settings.view_transform = 'AgX'
    world = bpy.data.worlds.new("w"); scn.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .85, .95, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .9
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN'))
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scn.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scn.collection.objects.link(cam); scn.camera = cam
    cam.data.lens = 40
    cam.location = (0, -48, 30)
    cam.rotation_euler = (math.radians(58), 0, 0)
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)


def lay_out_preview(props, duck, balloon):
    for o in bpy.data.collections["Lake"].objects:
        o.hide_render = True
    spots = {"Rock_0": (-26, 10), "Rock_1": (-18, 14), "Rock_2": (24, 14), "Reeds_0": (-30, -4), "Reeds_1": (-24, -6),
             "Lily_0": (-12, -10), "Lily_1": (-8, -12), "Jetty": (8, -6), "Soap": (-14, 2), "Bucket": (-6, 4),
             "ScrubBrush": (20, -2), "Towel": (30, -8), "DuckFloat": (-2, -10)}
    for o in props:
        key = o.name.split("__")[0]
        x, y = spots.get(key, (0, 0))
        o.location = Vector((x, y, 0))
    for o in duck:
        o.location = Vector((-20, -14, 0)); o.scale = (4, 4, 4)
    for o in balloon:
        o.location = Vector((14, 10, 6)); o.scale = (3, 3, 3)


if __name__ == "__main__":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    lake, props, duck, balloon = build()
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in lake + props + duck + balloon)
    print("lake", len(lake), "props", len(props), "duck", len(duck), "balloon", len(balloon), "tris", tris)
    os.makedirs(ROOT + "/SourceAssets/Bath", exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/SourceAssets/Bath/Bath.blend")
    out = ROOT + "/Assets/_TinyGiantProblems/Resources/BathArt/"
    os.makedirs(out, exist_ok=True)
    for colname, fname in (("Lake", "Lake.fbx"), ("Props", "LakeProps.fbx"), ("Duck", "Duck.fbx"), ("Balloon", "CabbageBalloon.fbx")):
        bpy.ops.object.select_all(action='DESELECT')
        for o in bpy.data.collections[colname].objects:
            o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=out + fname, use_selection=True, apply_scale_options='FBX_SCALE_ALL',
                                 axis_forward='-Z', axis_up='Y', object_types={'MESH'}, mesh_smooth_type='OFF',
                                 use_mesh_modifiers=True, add_leaf_bones=False, bake_space_transform=False)
    print("exported")
    if "render" in sys.argv:
        lay_out_preview(props, duck, balloon)
        render(ROOT + "/tmp/lake_props.png")
