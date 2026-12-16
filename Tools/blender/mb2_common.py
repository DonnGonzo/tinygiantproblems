"""Shared numbers and helpers for the Mossback v2 Blender stages.

Coordinates: head toward -Y, up +Z, the creature's left is +X, ground at z = -5.5.
These are creature-local units in Unity (MossbackWalker converts the axes).
"""
import bpy, math, numpy as np
from mathutils import Vector

ROOT = r"D:/Unity Games/tiny-giant-problems"
GROUND = -5.5
EYE = (2.85, -15.15, 10.15)
EYE_R = 1.15
FORE = (5.7, -6.6)
HIND = (5.9, 7.2)

# The 21 joints MossbackSkeleton drives, in its index order, then the face joints.
JOINTS = [
    ('Spine', None, (0, 0, 4.0), (0, -4, 4.0)),
    ('Neck', 'Spine', (0, -7.0, 7.4), (0, -10.6, 8.8)),
    ('Head', 'Neck', (0, -10.6, 9.0), (0, -15.0, 9.6)),
    ('Jaw', 'Head', (0, -11.4, 6.55), (0, -16.6, 5.6)),
    ('Ear L', 'Head', (4.75, -10.7, 11.5), (6.9, -10.1, 12.3)),
    ('Ear R', 'Head', (-4.75, -10.7, 11.5), (-6.9, -10.1, 12.3)),
    ('Tail base', 'Spine', (0, 10.2, 3.7), (0, 14.4, 4.9)),
    ('Tail middle', 'Tail base', (0, 14.4, 4.9), (0, 17.2, 6.8)),
    ('Tail tip', 'Tail middle', (0, 17.2, 6.8), (0, 19.3, 8.7)),
]
LEG_NAMES = ['Fore L', 'Fore R', 'Hind L', 'Hind R']
ANKLE = GROUND + 0.9


def leg_xy(k):
    lx, ly = FORE if k < 2 else HIND
    return (lx if k % 2 == 0 else -lx), ly


for k, label in enumerate(LEG_NAMES):
    X, Y = leg_xy(k)
    ky = Y + (0.45 if k < 2 else -0.45)   # rest bend gives the IK a clear knee direction
    JOINTS += [(label + ' hip', 'Spine', (X, Y, 1.2), (X, ky, -1.9)),
               (label + ' knee', label + ' hip', (X, ky, -1.9), (X, Y - 0.2, ANKLE)),
               (label + ' foot', label + ' knee', (X, Y - 0.2, ANKLE), (X, Y - 2.4, ANKLE))]


def eye_center(side):
    return Vector((side * EYE[0], EYE[1], EYE[2]))


def eye_look(side):
    return Vector((side * 0.33, -1.0, 0.12)).normalized()


JOINTS += [
    ('Eye L', 'Head', tuple(eye_center(1)), tuple(eye_center(1) + eye_look(1) * 1.6)),
    ('Eye R', 'Head', tuple(eye_center(-1)), tuple(eye_center(-1) + eye_look(-1) * 1.6)),
    ('Lid L', 'Head', tuple(eye_center(1)), tuple(eye_center(1) + Vector((1.6, 0, 0)))),
    ('Lid R', 'Head', tuple(eye_center(-1)), tuple(eye_center(-1) + Vector((1.6, 0, 0)))),
]
MAIN = [j[0] for j in JOINTS]


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mouth_z(x, y):
    return 6.15 + 0.07 * x * x - 0.02 * (y + 14.5)


def verts(o):
    P = np.zeros(len(o.data.vertices) * 3, np.float64)
    o.data.vertices.foreach_get('co', P)
    return P.reshape(-1, 3)


def normals(o):
    N = np.zeros(len(o.data.vertices) * 3, np.float64)
    o.data.vertices.foreach_get('normal', N)
    return N.reshape(-1, 3)


def activate(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o


def apply_mod(o, m):
    activate(o); bpy.ops.object.modifier_apply(modifier=m.name)


def mesh_from_arrays(name, V, F, link=True):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel())
    F = np.asarray(F, np.int32)
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
    me.polygons.foreach_set('loop_total', np.full(len(F), 3, np.int32))
    me.update(); me.validate()
    o = bpy.data.objects.new(name, me)
    if link: bpy.context.scene.collection.objects.link(o)
    return o


def body_fields(P):
    """Anatomical skin weights for the 21 main joints plus face joints (n x len(MAIN))."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    n = len(P); W = np.zeros((n, len(MAIN)))
    legsum = np.zeros(n)
    for k in range(4):
        lx, ly = leg_xy(k)
        r = np.hypot(x - lx, y - ly)
        leg = (1 - ss(3.4, 5.2, r)) * (1 - ss(-0.6, 2.6, z))
        foot = 1 - ss(ANKLE - 0.3, ANKLE + 1.1, z)
        hip = ss(-2.6, -0.4, z)
        knee = np.clip(1 - foot - hip, 0, 1)
        b = 9 + 3 * k
        W[:, b] = leg * hip; W[:, b + 1] = leg * knee; W[:, b + 2] = leg * foot
        legsum += leg
    legsum = np.clip(legsum, 0, 1); free = 1 - legsum
    front = ss(5.6, 8.4, -y) * free
    neck = front * (1 - ss(8.6, 10.8, -y))
    head = front - neck
    zc = mouth_z(x, y)
    below = 1 - ss(zc - 0.09, zc + 0.09, z)
    jaw = head * below * ss(10.6, 12.2, -y) * (1 - ss(3.7, 4.9, np.abs(x)))
    # under the chin the jaw takes the throat with it, fading toward the neck
    jaw = np.maximum(jaw, head * (1 - ss(4.2, 5.8, z)) * ss(9.8, 12.0, -y) * (1 - ss(3.5, 5.0, np.abs(x))))
    lock = np.zeros(n)
    for s in (1, -1):
        lock = np.maximum(lock, 1 - ss(1.5, 2.3, np.linalg.norm(P - np.array(eye_center(s)), axis=1)))
    jaw *= 1 - lock
    W[:, 3] = jaw
    W[:, 2] = np.clip(head - jaw, 0, 1)
    W[:, 1] = neck
    tail = ss(9.4, 11.6, y) * free
    t0 = tail * (1 - ss(13.0, 15.6, y)); t2 = tail * ss(16.0, 18.4, y); t1 = np.clip(tail - t0 - t2, 0, 1)
    W[:, 6] = t0; W[:, 7] = t1; W[:, 8] = t2
    W[:, 0] = np.clip(1 - W.sum(1), 0, 1)
    return W


def edges_of(o):
    E = np.zeros(len(o.data.edges) * 2, np.int64); o.data.edges.foreach_get('vertices', E)
    return E.reshape(-1, 2)


def smooth_weights(W, E, iters, keep=None):
    n = len(W)
    deg = np.bincount(E.ravel(), minlength=n).astype(np.float64)[:, None] + 1e-9
    for _ in range(iters):
        A = np.zeros_like(W); np.add.at(A, E[:, 0], W[E[:, 1]]); np.add.at(A, E[:, 1], W[E[:, 0]])
        Wn = .5 * W + .5 * A / deg
        if keep is not None: Wn[keep] = W[keep]
        W = Wn
    return W


def limit4(W):
    idx = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, idx, 0, 1)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def write_groups(o, W, names):
    o.vertex_groups.clear()
    for j, nm in enumerate(names):
        nz = np.nonzero(W[:, j] > 1e-4)[0]
        if len(nz) == 0: continue
        g = o.vertex_groups.new(name=nm)
        # group by identical weights is not worth it; add per vertex
        for i in nz: g.add([int(i)], float(W[i, j]), 'REPLACE')
