# Geometry helpers for the guild house generator.
# Everything is authored in the Unity local frame of GuildHall (x right, y up,
# z out of the front door). Blender = (x, z, y); the FBX import maps it back.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

# name: (hex colour, smoothness, emission)
PALETTE = {
    "Plaster": ("EDDDBA", .15, 0), "PlasterWarm": ("E6D2AA", .15, 0),
    "Timber": ("734726", .2, 0), "TimberDark": ("3D2414", .2, 0), "TimberMid": ("5A3820", .2, 0),
    "Plank": ("A87847", .22, 0), "PlankLight": ("B88A55", .22, 0), "PlankDark": ("8F633A", .22, 0),
    "Stone": ("8F877D", .12, 0), "StoneLight": ("A39B90", .12, 0), "StoneDark": ("66615B", .12, 0), "Mortar": ("5A554F", .05, 0),
    "Roof": ("33706B", .25, 0), "RoofLight": ("3D847D", .25, 0), "RoofDark": ("245453", .25, 0),
    "Trim": ("FFBD4D", .45, .25), "Gold": ("E0A640", .6, 0), "Brass": ("C79E4D", .65, 0),
    "Iron": ("3D3D3A", .45, 0), "Glass": ("9ECCDB", .9, .05), "GlassWarm": ("FFD98C", .6, .9),
    "Rug": ("A1332A", .1, 0), "RugDark": ("6E201B", .1, 0), "Cream": ("F2E6C7", .15, 0),
    "Teal": ("2E8079", .2, 0), "Red": ("B5433A", .2, 0), "Green": ("4F8A3D", .2, 0), "LeafDark": ("3A6B30", .2, 0),
    "Climb": ("5C808F", .2, 0), "Paper": ("F2EBD1", .1, 0), "Soil": ("4A3424", .05, 0),
    "Fire": ("FF6B1A", .2, 2.0), "Ember": ("FFB040", .2, 1.4), "Soot": ("1A1412", .05, 0),
    "Blue": ("3B6C9E", .2, 0), "Purple": ("6E4A80", .2, 0), "Pink": ("DB7AA8", .2, 0), "Yellow": ("F2C640", .2, 0),
    "Leather": ("7A4A2A", .3, 0), "Canvas": ("D9CBA6", .1, 0), "Chalk": ("2E3A36", .1, 0), "ChalkLine": ("E8E8DC", .1, 0),
    "Mirror": ("BFDDE6", .95, .1), "Copper": ("B8693D", .6, 0),
}

R = random.Random(11)
groups = {}   # (group, mat) -> [verts, faces]


def to_b(u):
    return Vector((u[0], u[2], u[1]))


def _store(group, mat, bm, matrix=None):
    if matrix is not None:
        bm.transform(matrix)
    key = (group, mat)
    vs, fs = groups.setdefault(key, ([], []))
    base = len(vs)
    vs.extend([tuple(v.co) for v in bm.verts])
    bm.verts.index_update()
    fs.extend([tuple(base + v.index for v in f.verts) for f in bm.faces])
    bm.free()


def _bevel(bm, amount, segments=1):
    if amount <= 0:
        return
    bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=amount, segments=segments,
                    affect='EDGES', profile=.5, clamp_overlap=True)


def box_b(group, mat, center, size, rot=None, bevel=.03, segments=1):
    """Box in Blender space. rot: 3x3 Matrix."""
    sx, sy, sz = (max(1e-3, s) for s in size)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    _bevel(bm, min(bevel, .45 * min(sx, sy, sz)), segments)
    m = Matrix.Translation(Vector(center)) @ (rot.to_4x4() if rot is not None else Matrix.Identity(4))
    _store(group, mat, bm, m)


def box(group, mat, a, b, bevel=.03, segments=1):
    """Axis-aligned box between two Unity-local corners."""
    lo = Vector((min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2])))
    hi = Vector((max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2])))
    c = (lo + hi) / 2
    s = hi - lo
    box_b(group, mat, to_b(c), (s.x, s.z, s.y), None, bevel, segments)


def basis(ex, ez_hint):
    ex = Vector(ex).normalized()
    ez = Vector(ez_hint)
    ez = (ez - ex * ex.dot(ez)).normalized()
    ey = ez.cross(ex)
    return Matrix((ex, ey, ez)).transposed()


def beam(group, mat, a, b, w, h, normal_u=(0, 1, 0), bevel=.025, extend=0):
    """Box from Unity point a to b; width w across, thickness h along normal."""
    A, Bp = to_b(a), to_b(b)
    d = Bp - A
    L = d.length + 2 * extend
    rot = basis(d, to_b(normal_u))
    box_b(group, mat, (A + Bp) / 2, (L, w, h), rot, bevel)


def cyl(group, mat, base_u, radius, height, segs=12, axis_u=(0, 1, 0), radius2=None, bevel=.0, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=radius,
                          radius2=radius if radius2 is None else radius2, depth=height)
    _bevel(bm, bevel)
    ax = to_b(axis_u).normalized()
    rot = ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    start = to_b(base_u)
    m = Matrix.Translation(start + ax * height / 2) @ rot
    _store(group, mat, bm, m)


def blob(group, mat, center_u, size_u, jitter=.15, subdiv=1, seed=None):
    rr = random.Random(seed) if seed is not None else R
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=.5)
    for v in bm.verts:
        k = 1 + rr.uniform(-jitter, jitter)
        v.co = Vector((v.co.x * size_u[0] * k, v.co.y * size_u[2] * k, v.co.z * size_u[1] * k))
    _store(group, mat, bm, Matrix.Translation(to_b(center_u)))


def prism_x(group, mat, x0, x1, outline_zy, bevel=0):
    """Extrude a polygon given in Unity (z, y) between x0 and x1."""
    bm = bmesh.new()
    vs0 = [bm.verts.new((x0, z, y)) for z, y in outline_zy]
    vs1 = [bm.verts.new((x1, z, y)) for z, y in outline_zy]
    n = len(outline_zy)
    bm.faces.new(list(reversed(vs0)))
    bm.faces.new(vs1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _bevel(bm, bevel)
    _store(group, mat, bm)


def torus(group, mat, center_u, major, minor, axis_u=(1, 0, 0), segs=24, ring=6):
    bm = bmesh.new()
    verts = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            r = major + minor * math.cos(b)
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(b))))
        verts.append(row)
    for i in range(segs):
        for j in range(ring):
            bm.faces.new((verts[i][j], verts[(i + 1) % segs][j], verts[(i + 1) % segs][(j + 1) % ring], verts[i][(j + 1) % ring]))
    ax = to_b(axis_u).normalized()
    rot = ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    _store(group, mat, bm, Matrix.Translation(to_b(center_u)) @ rot)


def wall_with_holes(group, mat, axis, plane0, plane1, a0, a1, y0, y1, holes, bevel=0):
    """Wall slab between plane0..plane1 on `axis` ('x' or 'z'), spanning a0..a1
    along the other horizontal axis and y0..y1, with rectangular holes
    [(a_lo, a_hi, y_lo, y_hi)]."""
    cuts = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]})
    cuts = [c for c in cuts if a0 <= c <= a1]
    for i in range(len(cuts) - 1):
        lo, hi = cuts[i], cuts[i + 1]
        mid = (lo + hi) / 2
        spans = [(h[2], h[3]) for h in holes if h[0] < mid < h[1]]
        ys = [y0]
        for s in sorted(spans):
            ys += [s[0], s[1]]
        ys.append(y1)
        for k in range(0, len(ys), 2):
            ya, yb = ys[k], ys[k + 1]
            if yb - ya < 1e-3:
                continue
            if axis == 'z':
                box(group, mat, (lo, ya, plane0), (hi, yb, plane1), bevel)
            else:
                box(group, mat, (plane0, ya, lo), (plane1, yb, hi), bevel)


def pick(*opts):
    return R.choice(opts)


def build_objects(collection_name="GuildHouse"):
    col = bpy.data.collections.get(collection_name) or bpy.data.collections.new(collection_name)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    objs = []
    for (group, mat), (vs, fs) in groups.items():
        hexc, smooth, emis = PALETTE[mat]
        name = f"{group}__{mat}__{hexc}_{int(smooth * 100)}_{int(emis * 10)}"
        me = bpy.data.meshes.new(name)
        me.from_pydata(vs, [], fs)
        me.validate()
        me.update()
        for p in me.polygons:
            p.use_smooth = True
        try:
            me.set_sharp_from_angle(angle=math.radians(35))
        except Exception:
            pass
        m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
        c = tuple(int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4))
        m.diffuse_color = (*[x ** 2.2 for x in c], 1)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*[x ** 2.2 for x in c], 1)
            bsdf.inputs["Roughness"].default_value = 1 - smooth
            if emis > 0:
                bsdf.inputs["Emission Color"].default_value = (*[x ** 2.2 for x in c], 1)
                bsdf.inputs["Emission Strength"].default_value = emis * 2
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        objs.append(ob)
    groups.clear()
    return objs
