"""Mossback v2, stage 1 (system Python: numpy + scikit-image).

Sculpts the creature as a signed distance field built from smooth-blended
primitives, then meshes it with marching cubes. Coordinates match the Blender
scene used by every Mossback script: head toward -Y, up +Z, ground at z = -5.5,
1 unit = 1 creature-local unit in Unity.

The mouth is a thin carved slit with a cavity behind it, so the closed mesh has
lips and an inner mouth that open when the jaw bone rotates. Eye sockets are
carved for separate eyeball meshes.

Outputs tmp/mb2_body.npz (render surface) and tmp/mb2_contact.npz (the walkable
surface, pushed out to the middle of the fur).
"""
import numpy as np, sys, time
from skimage.measure import marching_cubes

ROOT = r"D:/Unity Games/tiny-giant-problems"
GROUND = -5.5

# Landmarks shared with the Blender stages (kept in sync by hand).
EYE = np.array([2.85, -15.15, 10.15]); EYE_R = 1.15
FORE = (5.7, -6.6); HIND = (5.9, 7.2)


def length(x, y, z):
    return np.sqrt(x * x + y * y + z * z)


def ellipsoid(P, c, r):
    x, y, z = P[0] - c[0], P[1] - c[1], P[2] - c[2]
    k0 = length(x / r[0], y / r[1], z / r[2])
    k1 = length(x / (r[0] * r[0]), y / (r[1] * r[1]), z / (r[2] * r[2]))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def capsule(P, a, b, ra, rb):
    a = np.array(a, np.float32); b = np.array(b, np.float32)
    ba = b - a
    pa = [P[i] - a[i] for i in range(3)]
    h = np.clip((pa[0] * ba[0] + pa[1] * ba[1] + pa[2] * ba[2]) / float(ba @ ba), 0, 1)
    d = length(pa[0] - ba[0] * h, pa[1] - ba[1] * h, pa[2] - ba[2] * h)
    return d - (ra + (rb - ra) * h)


def sphere(P, c, r):
    return length(P[0] - c[0], P[1] - c[1], P[2] - c[2]) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def field(P, cut=True):
    x, y, z = P
    # --- torso -----------------------------------------------------------------
    d = ellipsoid(P, (0, 1.5, 5.0), (9.2, 10.6, 8.3))
    d = smin(d, ellipsoid(P, (0, -6.2, 6.0), (8.3, 5.6, 7.1)), 2.0)      # shoulders
    d = smin(d, ellipsoid(P, (0, 8.2, 4.8), (8.4, 6.2, 7.0)), 2.0)       # rump
    d = smin(d, ellipsoid(P, (0, 0.5, 0.6), (7.6, 9.4, 4.2)), 2.0)       # belly
    # a soft spine ridge so the back is not a perfect dome
    d = smin(d, capsule(P, (0, -7, 11.6), (0, 8, 11.8), 2.6, 2.4), 2.5)
    # --- neck and head ---------------------------------------------------------
    d = smin(d, capsule(P, (0, -6.5, 7.2), (0, -10.8, 8.6), 4.9, 4.3), 2.2)
    head = ellipsoid(P, (0, -12.0, 9.2), (5.5, 4.9, 4.5))
    for s in (1, -1):
        head = smin(head, ellipsoid(P, (s * 3.7, -12.6, 7.4), (2.6, 3.0, 2.5)), 1.2)   # cheeks
        head = smin(head, ellipsoid(P, (s * 2.85, -14.85, 11.25), (1.55, 1.05, 0.62)), 0.7)  # brows
    muzzle = ellipsoid(P, (0, -15.4, 7.7), (3.95, 3.0, 2.45))
    muzzle = smin(muzzle, ellipsoid(P, (0, -17.0, 8.25), (3.0, 1.6, 1.75)), 0.8)  # nose pad
    head = smin(head, muzzle, 1.3)
    jaw = ellipsoid(P, (0, -14.4, 5.25), (3.45, 3.75, 1.75))
    jaw = smin(jaw, ellipsoid(P, (0, -12.6, 5.4), (3.9, 2.6, 1.9)), 1.0)
    head = smin(head, jaw, 0.9)
    d = smin(d, head, 1.6)
    # nostrils
    for s in (1, -1):
        if not cut: break
        d = smax(d, -ellipsoid(P, (s * 1.3, -18.35, 8.55), (0.48, 0.55, 0.36)), 0.2)
    if cut:
        # mouth: a thin smiling lip line opening onto a cavity behind it
        zc = 6.15 + 0.07 * x * x - 0.02 * (y + 14.5)
        slab = np.abs(z - zc) - 0.07
        outline = ellipsoid(P, (0, -15.2, 6.15), (3.2, 4.2, 4.0))
        mouth = np.maximum(slab, outline)
        cavity = ellipsoid(P, (0, -13.7, 6.05), (2.55, 3.1, 0.75))
        mouth = smin(mouth, cavity, 0.25)
        d = smax(d, -mouth, 0.1)
    # eye sockets
    for s in (1, -1):
        if not cut: break
        d = smax(d, -sphere(P, (s * EYE[0], EYE[1], EYE[2]), EYE_R + 0.06), 0.15)
    # --- legs ------------------------------------------------------------------
    for (lx, ly), r_lo in ((FORE, 2.25), (HIND, 2.4)):
        for s in (1, -1):
            X = s * lx
            leg = ellipsoid(P, (X, ly, 0.9), (3.1, 3.5, 4.2))
            leg = smin(leg, capsule(P, (X, ly, 0.0), (X, ly - 0.2, -4.2), r_lo + 0.25, r_lo), 1.0)
            foot = ellipsoid(P, (X, ly - 0.7, -4.65), (2.75, 3.15, 1.35))
            leg = smin(leg, foot, 0.9)
            for k, ang in enumerate((-48, -16, 16, 48)):
                a = np.radians(ang)
                tc = (X + 2.15 * np.sin(a), ly - 0.7 - 2.55 * np.cos(a), -4.95)
                leg = smin(leg, ellipsoid(P, tc, (0.78, 0.9, 0.62)), 0.35)
            d = smin(d, leg, 1.4)
    # --- tail ------------------------------------------------------------------
    t = capsule(P, (0, 10.0, 3.6), (0, 14.4, 4.9), 2.8, 2.1)
    t = smin(t, capsule(P, (0, 14.4, 4.9), (0, 17.2, 6.8), 2.1, 1.35), 0.8)
    t = smin(t, capsule(P, (0, 17.2, 6.8), (0, 18.9, 8.3), 1.35, 0.8), 0.6)
    d = smin(d, t, 1.6)
    # flat soles
    d = np.maximum(d, GROUND - z)
    return d


def mesh(step, iso, name):
    lo = np.array([-11.5, -19.5, GROUND - 0.3], np.float32)
    hi = np.array([11.5, 21.5, 16.0], np.float32)
    n = np.ceil((hi - lo) / step).astype(int) + 1
    xs, ys = [lo[i] + step * np.arange(n[i], dtype=np.float32) for i in range(2)]
    zs = lo[2] + step * np.arange(n[2], dtype=np.float32)
    vol = np.empty(n, np.float32)
    t0 = time.time()
    for i in range(0, n[0], 16):   # slabs keep the temporaries small
        X, Y, Z = np.meshgrid(xs[i:i + 16], ys, zs, indexing='ij')
        vol[i:i + 16] = field((X, Y, Z))
    print(name, 'grid', n, 'sdf', round(time.time() - t0, 1), 's')
    v, f, nrm, _ = marching_cubes(vol, level=iso, spacing=(step, step, step))
    v += lo
    print(name, 'verts', len(v), 'tris', len(f))
    extra = {}
    if iso == 0:
        # vertices that lie inside the uncut head belong to the mouth cavity / nostrils
        P = v.T.astype(np.float32)
        extra['inner'] = (field(P, cut=False) - iso).astype(np.float32)
    np.savez_compressed(f"{ROOT}/tmp/{name}.npz", v=v.astype(np.float32), f=f.astype(np.int32), **extra)


if __name__ == '__main__':
    mesh(0.07, 0.0, 'mb2_body')
    mesh(0.3, 0.75, 'mb2_contact')     # pushed out 0.75: the middle of the coat
