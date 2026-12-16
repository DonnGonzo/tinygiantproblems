import bpy, sys, json, numpy as np, math
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
import mb_straighten as S
bpy.ops.wm.open_mainfile(filepath=ROOT+"/tmp/mb_aligned.blend")
o=bpy.data.objects['MossbackSource'];P=verts(o)
Q=S.straighten(P)
low=Q[Q[:,2]<Q[:,2].min()+1.8][:,:2]
C=np.array([[5,-9],[-5,-7],[-5,7],[5,7]],float)
for it in range(30):
    lab=np.argmin(((low[:,None]-C[None])**2).sum(-1),1);C=np.array([low[lab==k].mean(0) for k in range(4)])
rep={};Q=S.straighten(P,feet=C,report=rep)
print('FEET',rep)
set_verts(o,Q)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+"/tmp/mb_straight.blend")
