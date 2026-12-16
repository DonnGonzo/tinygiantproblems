"""Mossback v2, stage 3 (Blender): eyes, lids, ears, tongue, fur, rig, weights, export.

Opens tmp/mb2_body.blend (game mesh with baked skin), adds the face parts and a
coat of hair clumps, builds the armature (21 MossbackSkeleton joints + eye and
lid joints + fur spring joints), skins everything, builds the walkable contact
mesh and exports Resources/MossbackArt/Mossback.fbx.

Fur clumps are skinned to "Fur NN" spring joints toward their tips; Unity's
MossbackFur component simulates those joints so the coat sways and bounces.
"""
import bpy, sys, math, random, numpy as np
from mathutils import Vector, Matrix, kdtree
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb2_common import *

SEED = 7
rng = np.random.default_rng(SEED); random.seed(SEED)
ART = ROOT + "/Assets/_TinyGiantProblems/Art/MossbackBlender"
FUR_BONES = 44

bpy.ops.wm.open_mainfile(filepath=ROOT + "/tmp/mb2_body.blend")
sc = bpy.context.scene
body = bpy.data.objects['Mossback']

# ============================== textures ===========================================
# Fur gradient: 32 columns of 16 px; v runs root (0) to tip (1). Inside a column the
# brightness varies per pixel column, which reads as strands along each clump.
COLS, CW, H = 32, 16, 256
fur = np.zeros((H, COLS * CW, 3))
v = np.linspace(0, 1, H)[:, None]
def grad(stops):
    out = np.zeros((H, 3))
    for c in range(3):
        out[:, c] = np.interp(v[:, 0], [s[0] for s in stops], [s[1][c] for s in stops])
    return out
GREEN = []
for i in range(20):
    h = rng.uniform(-1, 1); b = rng.uniform(.85, 1.15); yel = rng.uniform(0, 1) ** 2
    root = np.array([.07, .13, .04]) * b
    mid = np.array([.20 + .03 * h, .36 + .04 * h, .09 - .02 * h]) * b
    tip = np.array([.50 + .18 * yel, .72 + .06 * yel - .05 * h, .17 + .05 * h]) * b
    if i % 7 == 3: tip = np.array([.36, .62, .30]) * b; mid = np.array([.15, .33, .14]) * b   # a few blue-green
    GREEN.append(grad([(0, root), (.35, mid), (.85, tip), (1, tip * 1.08)]))
CREAM = [grad([(0, np.array([.42, .36, .25])), (.4, np.array([.74, .67, .50])), (1, np.array([.95, .90, .76]) * rng.uniform(.95, 1.03))]) for _ in range(6)]
SOLID = [
    grad([(0, np.array([.44, .48, .29])), (.82, np.array([.34, .38, .21])), (.93, np.array([.20, .22, .12])), (1, np.array([.06, .06, .04]))]),  # 26 lid
    grad([(0, np.array([.30, .34, .18])), (1, np.array([.30, .34, .18]))]),                                                                      # 27 spare
    grad([(0, np.array([.55, .20, .24])), (1, np.array([.80, .42, .44]))]),                                                                      # 28 tongue
    grad([(0, np.array([.17, .30, .08])), (.55, np.array([.36, .56, .15])), (1, np.array([.62, .80, .26]))]),                                     # 29 leaf ear
    grad([(0, np.array([.86, .80, .66])), (1, np.array([.86, .80, .66]))]),                                                                      # 30 nail
    grad([(0, np.array([.05, .05, .04])), (1, np.array([.05, .05, .04]))]),                                                                      # 31 dark
]
columns = GREEN + CREAM + SOLID
for c, g in enumerate(columns):
    strands = 1 + .16 * (rng.random(CW) - .5) * (c < 26)
    fur[:, c * CW:(c + 1) * CW] = g[:, None, :] * strands[None, :, None]
fur = np.clip(fur, 0, 1)


def save_image(name, rgb):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.pixels.foreach_set(np.c_[rgb.reshape(-1, 3), np.ones(h * w)].astype(np.float32).ravel())
    img.filepath_raw = f"{ART}/{name}.png"; img.file_format = 'PNG'; img.save(); img.filepath = img.filepath_raw
    return img


fur_img = save_image('MossbackV2_Fur', fur)


def col_u(c, t):
    """u inside column c for across-clump coordinate t in [0, 1]."""
    return (c * CW + 1.5 + t * (CW - 3)) / (COLS * CW)


# Eye: azimuthal projection around the front pole, theta = 2*pi*rho.
E = 512
yy, xx = np.mgrid[0:E, 0:E]
U = (xx + .5) / E - .5; V = (yy + .5) / E - .5
rho = np.hypot(U, V); th = np.degrees(rho * 2 * np.pi); ph = np.arctan2(V, U)
eye = np.zeros((E, E, 3))
sclera = np.array([.93, .90, .84]); eye[:] = sclera * (1 - .12 * ss(70, 140, th))[..., None]
IR, PU = 37.0, 15.5
fib = .5 + .5 * np.sin(ph * 38 + np.sin(ph * 7) * 2)
iris = (np.array([.80, .48, .12]) * (1 - ss(PU, IR, th))[..., None] + np.array([.55, .30, .07]) * ss(PU, IR, th)[..., None])
iris *= (.85 + .25 * fib)[..., None]
iris = iris * (1 - .55 * ss(IR - 5, IR, th))[..., None]
m = (th < IR)[..., None]
eye = np.where(m, iris, eye)
eye = np.where((th < PU)[..., None], np.array([.02, .015, .01]), eye)
# painted catch-lights (upper left of the pupil)
for cx, cy, r, k in ((-.028, .030, .016, 1.0), (.022, -.020, .007, .8)):
    d = np.hypot(U - cx, V - cy); eye = eye * (1 - k * (1 - ss(r * .6, r, d)))[..., None] + k * (1 - ss(r * .6, r, d))[..., None]
eye_img = save_image('MossbackV2_Eye', np.clip(eye, 0, 1))


def material(name, img, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    return m


fur_mat = material('MossbackFur', fur_img, .62)
eye_mat = material('MossbackEyes', eye_img, .08)

# ============================== geometry builders ==================================
class Builder:
    def __init__(self):
        self.V, self.F, self.UV, self.W, self.N = [], [], [], [], []
        self.count = 0

    def add(self, V, F, UV, W, N=None):
        V = np.asarray(V, np.float64)
        self.V.append(V); self.F.append(np.asarray(F, np.int64) + self.count); self.UV.append(np.asarray(UV, np.float64))
        self.W.append(W); self.N.append(N)
        self.count += len(V)

    def object(self, name, mat, bones):
        V = np.concatenate(self.V); F = np.concatenate(self.F); UV = np.concatenate(self.UV)
        o = mesh_from_arrays(name, V, F)
        uvl = o.data.uv_layers.new(name='UVMap')
        loops = F.ravel()
        uvl.data.foreach_set('uv', UV[loops].astype(np.float32).ravel())
        o.data.materials.append(mat)
        o.data.shade_smooth()
        if all(n is not None for n in self.N):
            Nn = np.concatenate(self.N); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
            o.data.normals_split_custom_set_from_vertices(Nn.tolist())
        Wm = np.zeros((len(V), len(bones)))
        row = 0
        for part, Vp in zip(self.W, self.V):
            n = len(Vp)
            if isinstance(part, dict):
                for b, w in part.items(): Wm[row:row + n, bones.index(b)] = w
            else:
                Wm[row:row + n, :part.shape[1]] = part
            row += n
        return o, Wm


def grid_faces(rows, cols, closed=False):
    F = []
    cc = cols if closed else cols - 1
    for r in range(rows - 1):
        for c in range(cc):
            a = r * cols + c; b = r * cols + (c + 1) % cols
            F += [(a, b, b + cols), (a, b + cols, a + cols)]
    return F


def frame(fwd, up_hint=Vector((0, 0, 1))):
    f = fwd.normalized(); r = f.cross(up_hint).normalized(); u = r.cross(f).normalized()
    return f, r, u


parts = Builder()     # lids, ears, tongue (fur material)
eyes = Builder()      # eyeballs (eye material)

# ---- eyeballs --------------------------------------------------------------------
for side, bone in ((1, 'Eye L'), (-1, 'Eye R')):
    c = eye_center(side); f, r, u = frame(eye_look(side))
    RINGS, SEGS = 24, 36
    V, UV = [], []
    for i in range(RINGS + 1):
        t = math.pi * i / RINGS
        for j in range(SEGS):
            p = 2 * math.pi * j / SEGS
            d = f * math.cos(t) + (r * math.cos(p) + u * math.sin(p)) * math.sin(t)
            V.append(tuple(c + d * EYE_R))
            rho = t / (2 * math.pi)
            UV.append((.5 + rho * math.cos(p), .5 + rho * math.sin(p)))
    eyes.add(V, grid_faces(RINGS + 1, SEGS, True), UV, {bone: 1.0})

# ---- eyelids: closed spherical-cap shells around the eye's up axis ---------------
def cap(c, axis, f, r_in, r_out, phimax, col, weights):
    a = axis.normalized(); b1 = f.cross(a).normalized(); b2 = a.cross(b1)
    RINGS, SEGS = 10, 40
    V, UV = [], []
    for surf, rad in ((0, r_out), (1, r_in)):
        for i in range(RINGS + 1):
            t = math.radians(phimax) * i / RINGS
            for j in range(SEGS):
                p = 2 * math.pi * j / SEGS
                d = a * math.cos(t) + (b1 * math.cos(p) + b2 * math.sin(p)) * math.sin(t)
                V.append(tuple(c + d * rad))
                UV.append((col_u(col, j / SEGS), (i / RINGS) * .98 if surf == 0 else .5))
    F = grid_faces(RINGS + 1, SEGS, True)
    n = (RINGS + 1) * SEGS
    F += [(q[0] + n, q[2] + n, q[1] + n) for q in grid_faces(RINGS + 1, SEGS, True)]
    # rim joins the two surfaces
    o0 = RINGS * SEGS; o1 = n + RINGS * SEGS
    for j in range(SEGS):
        a0, b0 = o0 + j, o0 + (j + 1) % SEGS; a1, b1_ = o1 + j, o1 + (j + 1) % SEGS
        F += [(a0, a1, b1_), (a0, b1_, b0)]
    parts.add(V, F, UV, weights)


for side, lid in ((1, 'Lid L'), (-1, 'Lid R')):
    c = eye_center(side); f, r, u = frame(eye_look(side))
    cap(c, u, f, EYE_R + 0.02, EYE_R + 0.10, 62, 26, {lid: 1.0})
    cap(c, -u, f, EYE_R + 0.02, EYE_R + 0.09, 56, 26, {'Head': 1.0})

# ---- leaf ears ----------------------------------------------------------------------
for side, bone in ((1, 'Ear L'), (-1, 'Ear R')):
    root = Vector(JOINTS[MAIN.index(bone)][2]) + Vector((side * .3, .25, .45))
    L = Vector((side * .80, .36, .48)).normalized()
    Wd = L.cross(Vector((0, 0, 1))).normalized()
    Nn = Wd.cross(L).normalized()
    rot = Matrix.Rotation(math.radians(-side * 30), 3, L)
    Wd = rot @ Wd; Nn = rot @ Nn
    LEN, US, VS = 5.8, 14, 9
    V, UV, NRM = [], [], []
    for surf in (1, -1):
        for i in range(US + 1):
            uu = i / US
            w = 2.0 * math.sin(math.pi * min(uu * 1.12, 1.0)) ** .85 * (1 - .1 * uu) + .25 * (1 - uu) ** 6
            for j in range(VS + 1):
                vv = -1 + 2 * j / VS
                cup = .34 * vv * vv * w / 1.5
                droop = -.55 * uu * uu
                thick = .11 * (1 - vv * vv) * math.sin(math.pi * min(uu, .98)) + .02
                p = root + L * (LEN * uu) + Wd * (vv * w) + Nn * (cup + surf * thick) + Vector((0, 0, droop))
                V.append(tuple(p)); NRM.append(tuple(Nn * surf))
                UV.append((col_u(29, (vv + 1) / 2), .05 + .9 * (uu * .7 + .3 * abs(vv))))
    F = grid_faces(US + 1, VS + 1)
    n = (US + 1) * (VS + 1)
    F += [(q[0] + n, q[2] + n, q[1] + n) for q in grid_faces(US + 1, VS + 1)]
    # stitch the borders of both surfaces
    border = [(i, 0) for i in range(US + 1)] + [(US, j) for j in range(VS + 1)] + [(i, VS) for i in range(US, -1, -1)] + [(0, j) for j in range(VS, -1, -1)]
    idx = [i * (VS + 1) + j for i, j in border]
    for k in range(len(idx) - 1):
        a, b = idx[k], idx[k + 1]
        if a == b: continue
        F += [(a, b + n, b), (a, a + n, b + n)]
    parts.add(V, F, UV, {bone: 1.0}, np.array(NRM))

# ---- tongue -------------------------------------------------------------------------
V, UV = [], []
RINGS, SEGS = 10, 20
for i in range(RINGS + 1):
    t = math.pi * i / RINGS
    for j in range(SEGS):
        p = 2 * math.pi * j / SEGS
        V.append((1.55 * math.sin(t) * math.cos(p), -13.85 + 2.2 * math.cos(t), 5.5 + .38 * math.sin(t) * math.sin(p)))
        UV.append((col_u(28, j / SEGS), i / RINGS))
parts.add(V, grid_faces(RINGS + 1, SEGS, True), UV, {'Jaw': 1.0})

# ============================== body weights ========================================
Pb = verts(body)
Wb = body_fields(Pb)
lock = np.zeros(len(Pb), bool)
Wb = smooth_weights(Wb, edges_of(body), 8)
key = np.round(Pb / 1e-4).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
S = np.zeros((inv.max() + 1, Wb.shape[1])); np.add.at(S, inv, Wb); Wb = (S / np.bincount(inv)[:, None])[inv]
Wb = limit4(np.clip(Wb, 0, None))
print('body weights')

# ============================== fur ===================================================
Nb = normals(body)
tri = np.zeros(len(body.data.polygons) * 3, np.int64); body.data.polygons.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
A = np.linalg.norm(np.cross(Pb[tri[:, 1]] - Pb[tri[:, 0]], Pb[tri[:, 2]] - Pb[tri[:, 0]]), axis=1) / 2
K = int(A.sum() * 9)
pick = rng.choice(len(tri), K, p=A / A.sum())
r1 = np.sqrt(rng.random(K)); r2 = rng.random(K)
bary = np.c_[1 - r1, r1 * (1 - r2), r1 * r2]
T = tri[pick]
CP = (Pb[T] * bary[:, :, None]).sum(1)
CN = (Nb[T] * bary[:, :, None]).sum(1); CN /= np.linalg.norm(CN, axis=1, keepdims=True)
x, y, z = CP[:, 0], CP[:, 1], CP[:, 2]
nz = CN[:, 2]

# regions -> length, colour family, mobility, flow, angles, spacing
Lf = np.full(K, 2.0); fam = np.zeros(K, int); mob = np.ones(K); spacing = np.full(K, .62)
th0 = np.full(K, 34.0); th1 = np.full(K, 98.0)
flow = np.tile(np.array([0, 1.0, -.55]), (K, 1))
keep = np.ones(K, bool)
muzzle = (y < -13.0) & (((x / 4.5) ** 2 + ((z - 7.5) / 3.5) ** 2) < 1) & (z < 10.7)
keep &= ~muzzle
for s in (1, -1):
    keep &= np.linalg.norm(CP - np.array(eye_center(s)), axis=1) > 1.85
keep &= z > -4.35
for s in (1, -1):
    keep &= np.linalg.norm(CP - np.array(JOINTS[MAIN.index('Ear L')][2]) * np.array([s, 1, 1]), axis=1) > 1.4
keep &= ~((np.abs(z - mouth_z(x, y)) < .7) & (y < -11.0))
legmask = np.zeros(K, bool)
for k in range(4):
    lx, ly = leg_xy(k)
    legmask |= (np.hypot(x - lx, y - ly) < 3.9) & (z < .8)
# back and sides: longer on top
Lf = 2.0 + 1.4 * ss(2.0, 11.5, z)
# legs: short at the hip, a longer fringe ("boots") over the feet
Lf[legmask] = 1.4 + .9 * ss(-1.0, -3.6, z[legmask])
flow[legmask] = (0, .15, -1); th0[legmask] = 48; th1[legmask] = 78; spacing[legmask] = .5; mob[legmask] = .55
# belly and chest: cream, shorter
belly = (nz < -.35) & (z < 2.5) & ~legmask
chest = (y < -3.0) & (y > -10.5) & (z < 5.0) & (np.abs(x) < 5.2) & (CN[:, 1] < .1) & ~legmask
cream = belly | chest
fam[cream] = 1; Lf[belly] = 1.0; Lf[chest] = 1.5; mob[belly] = .3; mob[chest] = .55
flow[belly] = (0, 1, 0); flow[chest] = (0, .3, -1); th0[cream] = 50; th1[cream] = 84; spacing[cream] = .55
# head crown tuft
crown = (y < -8.5) & (z > 10.6) & ~muzzle
Lf[crown] = 2.0 + 1.2 * ss(-15.5, -10.0, y[crown]); flow[crown] = (0, 1, .35); th0[crown] = 28; th1[crown] = 70
spacing[crown] = .48; mob[crown] = 1.0
# cheeks / face fluff
cheek = (y > -14.8) & (y < -9.0) & (np.abs(x) > 3.0) & (z > 4.4) & (z < 10.6) & ~crown & ~muzzle
Lf[cheek] = 1.6; flow[cheek] = np.c_[np.sign(x[cheek]) * .55, np.ones(cheek.sum()), -np.full(cheek.sum(), .45)]
th0[cheek] = 42; th1[cheek] = 80; spacing[cheek] = .45; mob[cheek] = .8
# under the jaw: cream fluff
chin = (y < -11.5) & (z < 5.6) & (z > 2.5) & ~legmask
fam[chin] = 1; Lf[chin] = 1.0; flow[chin] = (0, .4, -1); spacing[chin] = .45; mob[chin] = .6
# tail and tail tuft
tail = (y > 10.6) & (z > .6) & (np.abs(x) < 3.4)
tax = np.array([0, .62, .78])
Lf[tail] = 1.7; flow[tail] = tax; th0[tail] = 30; th1[tail] = 72; spacing[tail] = .5
tuft = tail & (y > 16.6)
Lf[tuft] = 3.4 + 0.6 * ss(16.6, 18.8, y[tuft]); th0[tuft] = 10; th1[tuft] = 40; spacing[tuft] = .38; mob[tuft] = 1.0
Lf *= rng.uniform(.82, 1.12, K)

# Poisson-disk thinning with a spatial hash
order = rng.permutation(np.nonzero(keep)[0])
cell = .45; grid = {}; accepted = []
for i in order:
    p = CP[i]; r = spacing[i]
    ci = tuple(np.floor(p / cell).astype(int)); rc = int(math.ceil(r / cell))
    ok = True
    for dx in range(-rc, rc + 1):
        for dy in range(-rc, rc + 1):
            for dz in range(-rc, rc + 1):
                for j in grid.get((ci[0] + dx, ci[1] + dy, ci[2] + dz), ()):
                    if np.sum((CP[j] - p) ** 2) < (.5 * (r + spacing[j])) ** 2: ok = False; break
                if not ok: break
            if not ok: break
        if not ok: break
    if ok:
        grid.setdefault(ci, []).append(i); accepted.append(i)
acc = np.array(accepted)
print('fur clumps', len(acc))

# root skin weights from the nearest body vertex
kd = kdtree.KDTree(len(Pb))
for i, p in enumerate(Pb): kd.insert(p, i)
kd.balance()
root_w = np.array([Wb[kd.find(CP[i])[1]] for i in acc])

# spring joints: k-means over the mobile roots
mobile = acc[mob[acc] > .45]
cent = CP[mobile][rng.choice(len(mobile), FUR_BONES, replace=False)]
for _ in range(25):
    lab = np.argmin(((CP[mobile][:, None, :] - cent[None]) ** 2).sum(2), 1)
    for k in range(FUR_BONES):
        sel = CP[mobile][lab == k]
        if len(sel): cent[k] = sel.mean(0)
lab_all = np.argmin(((CP[acc][:, None, :] - cent[None]) ** 2).sum(2), 1)

SEG, SIDES = 5, 4
bones = MAIN + [f'Fur {k:02d}' for k in range(FUR_BONES)]
fur_parts = Builder()
fur_tips = np.zeros((FUR_BONES, 3)); fur_cnt = np.zeros(FUR_BONES); fur_root = np.zeros((FUR_BONES, 3)); fur_par = np.zeros((FUR_BONES, len(MAIN)))
for n_, i in enumerate(acc):
    p = Vector(CP[i]); nrm = Vector(CN[i])
    fl = Vector(flow[i]); fl = (fl - nrm * fl.dot(nrm))
    if fl.length < 1e-3: fl = Vector((0, 1, 0)) - nrm * nrm.y
    fl.normalize()
    # a little curl noise so the coat is not combed flat
    px, py, pz = CP[i]
    ang = .55 * math.sin(.31 * px + .5) * math.cos(.27 * py + .3 * pz) + .3 * math.sin(.53 * pz + .2 * py) + rng.normal(0, .12)
    fl = (Matrix.Rotation(ang, 3, nrm) @ fl).normalized()
    side = nrm.cross(fl).normalized()
    L = Lf[i]; w0 = float(np.clip(.24 * L + .22, .4, 1.05))
    t0, t1 = math.radians(th0[i] + rng.normal(0, 6)), math.radians(th1[i] + rng.normal(0, 6))
    sway = rng.normal(0, .18) * L
    col = (rng.integers(0, 20) if fam[i] == 0 else 20 + rng.integers(0, 6))
    c = p - nrm * .18
    pts = [c]
    for k in range(SEG):
        s = (k + .5) / SEG
        th = t0 + (t1 - t0) * s ** .8
        d = nrm * math.cos(th) + fl * math.sin(th)
        pts.append(pts[-1] + d * (L / SEG))
    for k in range(1, SEG + 1):
        pts[k] = pts[k] + side * (sway * math.sin(math.pi * k / SEG))
    V, UV, NRM, S_ = [], [], [], []
    for k in range(SEG + 1):
        s = k / SEG
        tng = (pts[min(k + 1, SEG)] - pts[max(k - 1, 0)]).normalized()
        b = tng.cross(nrm).normalized()
        if b.length < .5: b = side
        upv = b.cross(tng).normalized()
        if upv.dot(nrm) < 0: upv = -upv
        w = w0 * (1 - s) ** .75 * (1 + .3 * math.sin(math.pi * s)) * .5
        th_ = w * .42
        for j in range(SIDES):
            a = 2 * math.pi * j / SIDES
            q = pts[k] + b * (w * math.cos(a)) + upv * (th_ * math.sin(a))
            V.append(tuple(q)); S_.append(s)
            UV.append((col_u(col, .5 + .5 * math.cos(a)), .02 + .96 * s))
            gn = (b * math.cos(a) + upv * math.sin(a)).normalized()
            NRM.append(tuple((nrm * .6 + gn * .4).normalized()))
    tip = pts[-1] + (pts[-1] - pts[-2]).normalized() * .15
    V.append(tuple(tip)); S_.append(1.0); UV.append((col_u(col, .5), .99)); NRM.append(tuple(nrm))
    F = [(a, c, b) for a, b, c in grid_faces(SEG + 1, SIDES, True)]
    last = SEG * SIDES
    F += [(last + j, len(V) - 1, last + (j + 1) % SIDES) for j in range(SIDES)]
    S_ = np.array(S_)
    k = lab_all[n_]
    ws = mob[i] * .92 * S_ ** 1.35
    Wl = np.zeros((len(V), len(bones)))
    Wl[:, :len(MAIN)] = root_w[n_][None, :] * (1 - ws)[:, None]
    Wl[:, len(MAIN) + k] = ws
    fur_parts.add(V, F, UV, Wl, np.array(NRM))
    fur_root[k] += CP[i]; fur_tips[k] += np.array(pts[-1]); fur_cnt[k] += 1; fur_par[k] += root_w[n_]
print('fur built')

# ============================== armature ================================================
arm = bpy.data.armatures.new('MossbackRig'); rig = bpy.data.objects.new('MossbackRig', arm)
sc.collection.objects.link(rig); arm.display_type = 'STICK'
activate(rig); bpy.ops.object.mode_set(mode='EDIT')
for nm, par, h, t in JOINTS:
    b = arm.edit_bones.new(nm); b.head = h; b.tail = t; b.roll = 0
    if par: b.parent = arm.edit_bones[par]
for k in range(FUR_BONES):
    c = max(fur_cnt[k], 1)
    h = Vector(fur_root[k] / c); t = Vector(fur_tips[k] / c)
    if (t - h).length < .3: t = h + Vector((0, 0, .5))
    b = arm.edit_bones.new(f'Fur {k:02d}'); b.head = h; b.tail = t
    b.parent = arm.edit_bones[MAIN[int(np.argmax(fur_par[k]))]]
bpy.ops.object.mode_set(mode='OBJECT')


def skin(o, W, names):
    W = limit4(np.clip(W, 0, None))
    write_groups(o, W, names)
    o.parent = rig
    md = o.modifiers.new('Armature', 'ARMATURE'); md.object = rig


skin(body, np.c_[Wb, np.zeros((len(Wb), FUR_BONES))], bones)
fo, Wf = fur_parts.object('MossbackFur_locks', fur_mat, bones)
po, Wp = parts.object('MossbackFur_parts', fur_mat, bones)
eo, We = eyes.object('MossbackEyes', eye_mat, bones)
for o, W in ((fo, Wf), (po, Wp)):
    o['W'] = 0
# fur and parts share the fur material: join into one renderer
activate(fo); po.select_set(True)
Wjoin = np.r_[Wf, Wp]
bpy.ops.object.join(); fo = bpy.context.object; fo.name = fo.data.name = 'MossbackFur'
skin(fo, Wjoin, bones)
skin(eo, We, bones)
print('fur tris', len(fo.data.polygons))

# ============================== contact mesh ============================================
d = np.load(ROOT + "/tmp/mb2_contact.npz")
co = mesh_from_arrays('MossbackContact', d['v'], d['f'])
m = co.modifiers.new('dec', 'DECIMATE'); m.ratio = 7000 / len(co.data.polygons); apply_mod(co, m)
Wc = smooth_weights(body_fields(verts(co)), edges_of(co), 3)
skin(co, np.c_[Wc, np.zeros((len(Wc), FUR_BONES))], bones)
print('contact tris', len(co.data.polygons))

bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/SourceAssets/Mossback/MossbackV2.blend")

# ============================== export ==================================================
DEST = ROOT + "/Assets/_TinyGiantProblems/Resources/MossbackArt"
for o in sc.objects: o.select_set(o.name in ('Mossback', 'MossbackFur', 'MossbackEyes', 'MossbackContact', 'MossbackRig'))
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=DEST + "/Mossback.fbx", use_selection=True, object_types={'ARMATURE', 'MESH'},
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_space_transform=False,
    use_mesh_modifiers=False, mesh_smooth_type='OFF', use_tspace=False, add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
    use_armature_deform_only=True, armature_nodetype='NULL', bake_anim=False, path_mode='STRIP', embed_textures=False)
print('EXPORTED')
