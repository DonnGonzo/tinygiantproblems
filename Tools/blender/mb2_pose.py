"""Pose check: open the jaw, blink one eye, turn the eyes, bend a leg, then render."""
import bpy, sys, math
from mathutils import Quaternion, Vector
args = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=r"D:/Unity Games/tiny-giant-problems/SourceAssets/Mossback/MossbackV2.blend")
rig = bpy.data.objects['MossbackRig']
def rot(bone, axis, deg):
    pb = rig.pose.bones[bone]; pb.rotation_mode = 'QUATERNION'
    M = pb.bone.matrix_local.to_3x3()
    pb.rotation_quaternion = Quaternion((M.inverted() @ Vector(axis)).normalized(), math.radians(deg)) @ pb.rotation_quaternion
rot('Jaw', (1, 0, 0), 24)
rot('Lid R', (1, 0, 0), 58)
rot('Eye L', (0, 0, 1), -18); rot('Eye R', (0, 0, 1), -18)
rot('Head', (0, 0, 1), 12)
rot('Ear L', (0, 1, 0), 20)
bpy.ops.wm.save_as_mainfile(filepath=r"D:/Unity Games/tiny-giant-problems/tmp/mb2_posed.blend")
