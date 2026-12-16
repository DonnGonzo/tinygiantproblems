"""Stage 5: author the Mossback's animation set on the 21-joint rig.

Actions (24 fps, all loop except Sneeze):
  Idle   192f  breathing, slow looks, chewing, ear flicks, tail sway
  Walk    96f  lateral-sequence walk, 12-unit stride, in place (feet planted by IK)
  Sneeze  84f  wind-up, release, settle
  Shake   72f  wet-dog shake from the shoulders back
  Happy   96f  nods, ear wiggles, tail wag

The legs are driven by IK targets that are not deform bones; the FBX exporter
samples the evaluated pose, so the clips carry plain FK keys on the 21 joints.
"""
import bpy, sys, math
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
from mathutils import Vector, Quaternion, Matrix

bpy.ops.wm.open_mainfile(filepath=ROOT + "/tmp/mb_baked.blend")
sc = bpy.context.scene
sc.render.fps = 24
rig = bpy.data.objects['MossbackRig']
arm = rig.data
LEGS = ['Fore L', 'Fore R', 'Hind L', 'Hind R']
PHASE = {'Fore L': .75, 'Fore R': .25, 'Hind L': 0.0, 'Hind R': .5}   # matches MossbackSkeleton.PoseLeg

# --- IK control bones (non-deform) --------------------------------------------
for x in sc.objects: x.select_set(False)
rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for leg in LEGS:
    foot = arm.edit_bones[leg + ' foot']
    t = arm.edit_bones.new('IK ' + leg)
    t.head = foot.head.copy(); t.tail = foot.tail.copy(); t.roll = foot.roll
    t.use_deform = False; t.parent = None
bpy.ops.object.mode_set(mode='POSE')
for leg in LEGS:
    knee = rig.pose.bones[leg + ' knee']
    c = knee.constraints.new('IK'); c.target = rig; c.subtarget = 'IK ' + leg; c.chain_count = 2
    c.use_tail = True; c.use_stretch = False
    # pin the knee tail (foot head) to the target head: point the IK at the target's head
    c.use_tail = True
    f = rig.pose.bones[leg + ' foot']
    cr = f.constraints.new('COPY_ROTATION'); cr.target = rig; cr.subtarget = 'IK ' + leg
bpy.ops.object.mode_set(mode='OBJECT')
for b in arm.bones:
    if b.name.startswith('IK '): b.use_deform = False

PB = rig.pose.bones
REST = {b.name: b.matrix_local.copy() for b in arm.bones}


def q_arm(name, axis, deg):
    """Quaternion for a bone rotation about an armature-space axis."""
    M = REST[name].to_3x3()
    ax = (M.inverted() @ Vector(axis)).normalized()
    return Quaternion(ax, math.radians(deg))


def rot(name, frame, *parts):
    q = Quaternion()
    for axis, deg in parts: q = q_arm(name, axis, deg) @ q
    b = PB[name]; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = q
    b.keyframe_insert('rotation_quaternion', frame=frame, group=name)


def loc(name, frame, delta):
    b = PB[name]
    b.location = REST[name].to_3x3().inverted() @ Vector(delta)
    b.keyframe_insert('location', frame=frame, group=name)


def start(name, frames):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    rig.animation_data_create(); rig.animation_data.action = act
    for b in PB:
        b.location = (0, 0, 0); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0)
    sc.frame_start, sc.frame_end = 1, frames
    return act


def ss(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)


def finish(act, cyclic=True):
    # Smooth interpolation; loops get cyclic extrapolation so they join cleanly.
    for fc in act.fcurves if hasattr(act, 'fcurves') else []:
        for k in fc.keyframe_points: k.interpolation = 'BEZIER'
    try: act.use_cyclic = cyclic
    except AttributeError: pass


def idle_legs(frame):
    for leg in LEGS:
        loc('IK ' + leg, frame, (0, 0, 0)); rot('IK ' + leg, frame)


TAU = 2 * math.pi

# --- Idle ------------------------------------------------------------------------------
N = 192
act = start('Idle', N)
for f in range(1, N + 1, 2):
    u = (f - 1) / N
    br = math.sin(TAU * u * 2)
    loc('Spine', f, (0, 0, .12 * br))
    rot('Spine', f, ((0, 1, 0), .8 * math.sin(TAU * u)), ((1, 0, 0), .4 * br))
    look = math.sin(TAU * u) * 9 + math.sin(TAU * u * 3 + 1) * 2
    rot('Neck', f, ((0, 0, 1), look * .4), ((1, 0, 0), -2 * math.sin(TAU * u * 2 + .6)))
    rot('Head', f, ((0, 0, 1), look * .6), ((1, 0, 0), -3 * math.sin(TAU * u * 2 + 1.1)), ((0, 1, 0), 2.5 * math.sin(TAU * u + .4)))
    chew = max(0, math.sin(TAU * u * 8)) * (.5 + .5 * math.sin(TAU * u))
    rot('Jaw', f, ((1, 0, 0), -4.5 * chew))
    flickL = math.exp(-((u - .30) * 40) ** 2) * math.sin(TAU * u * 24)
    flickR = math.exp(-((u - .72) * 40) ** 2) * math.sin(TAU * u * 24)
    rot('Ear L', f, ((0, 1, 0), -6 * math.sin(TAU * u * 2) - 22 * flickL))
    rot('Ear R', f, ((0, 1, 0), 6 * math.sin(TAU * u * 2 + .7) + 22 * flickR))
    for i, n in enumerate(['Tail base', 'Tail middle', 'Tail tip']):
        rot(n, f, ((0, 0, 1), (5 + 3 * i) * math.sin(TAU * u * 2 - i * .7)), ((1, 0, 0), 2 * math.sin(TAU * u * 4 - i)))
    idle_legs(f)
finish(act)

# --- Walk -------------------------------------------------------------------------------
N = 96; STRIDE = 12.0; DUTY = .34; LIFT = 1.15
act = start('Walk', N)
for f in range(1, N + 1):
    u = (f - 1) / N
    for leg in LEGS:
        p = (u + PHASE[leg]) % 1.0
        if p < DUTY:   # swing: forward (-Y) through the air
            s = p / DUTY; e = ss(s)
            y = STRIDE * (.5 - e)          # +6 (behind) -> -6 (ahead)
            z = LIFT * math.sin(math.pi * s) ** 2
            pitch = -18 * math.sin(math.pi * s) * (1 - s) + 10 * math.sin(math.pi * s) * s
        else:          # stance: planted, sliding back with the ground
            s = (p - DUTY) / (1 - DUTY)
            y = STRIDE * (-.5 + s); z = 0; pitch = 0
        loc('IK ' + leg, f, (0, y * .5, z))     # half-stride amplitude per leg about its rest point
        rot('IK ' + leg, f, ((1, 0, 0), pitch))
    g = TAU * u
    loc('Spine', f, (0, 0, .16 * math.cos(2 * g)))
    rot('Spine', f, ((0, 1, 0), 1.6 * math.sin(g)), ((0, 0, 1), 1.2 * math.sin(g + .5)), ((1, 0, 0), .6 * math.sin(2 * g)))
    rot('Neck', f, ((1, 0, 0), 2.2 * math.sin(2 * g - .5)), ((0, 0, 1), -1.5 * math.sin(g)))
    rot('Head', f, ((1, 0, 0), 1.8 * math.sin(2 * g - 1.0)), ((0, 1, 0), -1.4 * math.sin(g)))
    rot('Jaw', f, ((1, 0, 0), -1.0 * (1 + math.sin(2 * g - 1.6))))
    rot('Ear L', f, ((0, 1, 0), -7 * math.sin(2 * g - 1.4)))
    rot('Ear R', f, ((0, 1, 0), 7 * math.sin(2 * g - 1.4)))
    for i, n in enumerate(['Tail base', 'Tail middle', 'Tail tip']):
        rot(n, f, ((0, 0, 1), (6 + 4 * i) * math.sin(g - .8 - i * .6)), ((1, 0, 0), 2.5 * math.sin(2 * g - 1 - i * .5)))
finish(act)

# --- Sneeze -----------------------------------------------------------------------------
N = 84
act = start('Sneeze', N)
for f in range(1, N + 1):
    t = (f - 1) / 24.0
    wind = ss(t / 1.6) * (1 - ss((t - 1.75) / .12))
    burst = math.exp(-((t - 1.85) / .12) ** 2)
    settle = ss((t - 1.9) / 1.4)
    shake = math.exp(-max(0, t - 1.85) * 3) * math.sin(max(0, t - 1.85) * 28) * (t > 1.85)
    rot('Spine', f, ((1, 0, 0), 2.5 * wind - 3.5 * burst))
    loc('Spine', f, (0, .5 * burst, .25 * wind - .3 * burst))
    rot('Neck', f, ((1, 0, 0), 10 * wind - 16 * burst), ((0, 0, 1), 1.5 * shake))
    rot('Head', f, ((1, 0, 0), 14 * wind - 22 * burst + 3 * shake), ((0, 1, 0), 3 * shake))
    rot('Jaw', f, ((1, 0, 0), -3 * wind - 9 * burst))
    rot('Ear L', f, ((0, 1, 0), 28 * wind - 30 * burst + 12 * shake))
    rot('Ear R', f, ((0, 1, 0), -28 * wind + 30 * burst - 12 * shake))
    for i, n in enumerate(['Tail base', 'Tail middle', 'Tail tip']):
        rot(n, f, ((1, 0, 0), (8 + 4 * i) * wind - (14 + 6 * i) * burst), ((0, 0, 1), 10 * shake * (i + 1) / 3))
    idle_legs(f)
finish(act, cyclic=False)

# --- Shake ------------------------------------------------------------------------------
N = 72
act = start('Shake', N)
for f in range(1, N + 1):
    t = (f - 1) / 24.0
    env = ss(t / .35) * (1 - ss((t - 2.1) / .8))
    w = TAU * 4.2 * t
    rot('Spine', f, ((0, 1, 0), 9 * env * math.sin(w)), ((0, 0, 1), 2 * env * math.sin(w + .5)))
    loc('Spine', f, (0, 0, .25 * env * abs(math.sin(w))))
    rot('Neck', f, ((0, 1, 0), 9 * env * math.sin(w - .7)), ((0, 0, 1), 5 * env * math.sin(w - .9)))
    rot('Head', f, ((0, 1, 0), 12 * env * math.sin(w - 1.4)), ((0, 0, 1), 8 * env * math.sin(w - 1.6)))
    rot('Jaw', f, ((1, 0, 0), -3 * env * (1 + math.sin(w * 2))))
    rot('Ear L', f, ((0, 1, 0), -35 * env * math.sin(w - 2.0)))
    rot('Ear R', f, ((0, 1, 0), -35 * env * math.sin(w - 2.0)))
    for i, n in enumerate(['Tail base', 'Tail middle', 'Tail tip']):
        rot(n, f, ((0, 0, 1), (10 + 6 * i) * env * math.sin(w - 1 - i * .8)))
    idle_legs(f)
finish(act)

# --- Happy ------------------------------------------------------------------------------
N = 96
act = start('Happy', N)
for f in range(1, N + 1):
    u = (f - 1) / N; g = TAU * u
    rot('Spine', f, ((0, 1, 0), 1.5 * math.sin(g * 2)))
    loc('Spine', f, (0, 0, .2 * abs(math.sin(g * 2))))
    rot('Neck', f, ((1, 0, 0), -5 + 4 * math.sin(g * 4)))
    rot('Head', f, ((1, 0, 0), -6 + 7 * math.sin(g * 4 - .6)), ((0, 1, 0), 6 * math.sin(g * 2)))
    rot('Jaw', f, ((1, 0, 0), -3 * (1 + math.sin(g * 4))))
    rot('Ear L', f, ((0, 1, 0), -14 * math.sin(g * 8)))
    rot('Ear R', f, ((0, 1, 0), 14 * math.sin(g * 8 + .8)))
    for i, n in enumerate(['Tail base', 'Tail middle', 'Tail tip']):
        rot(n, f, ((0, 0, 1), (12 + 8 * i) * math.sin(g * 6 - i * .9)), ((1, 0, 0), -6))
    idle_legs(f)
finish(act)

rig.animation_data.action = bpy.data.actions['Idle']
sc.frame_start, sc.frame_end = 1, 192
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/SourceAssets/Mossback/Mossback.blend")
print('ACTIONS', [a.name for a in bpy.data.actions])
