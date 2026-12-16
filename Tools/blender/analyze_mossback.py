import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"D:/Unity Games/tiny-giant-problems/GiantTiny/mossback.glb")
o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
me=o.data
P=np.zeros(len(me.vertices)*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
M=np.array(o.matrix_world);P=P@M[:3,:3].T+M[:3,3]
zmin=P[:,2].min();print('zmin',zmin,'zmax',P[:,2].max())
low=P[P[:,2]<zmin+0.05][:,:2]
rng=np.random.default_rng(1);C=low[rng.choice(len(low),4,replace=False)]
for it in range(50):
    lab=np.argmin(((low[:,None]-C[None])**2).sum(-1),1)
    C=np.array([low[lab==k].mean(0) for k in range(4)])
for k in range(4):
    pts=low[lab==k];print('FOOT',k,C[k],'n',len(pts),'radius',np.sqrt(((pts-C[k])**2).sum(1)).max())
np.save(r"D:/Unity Games/tiny-giant-problems/tmp/mossback_P.npy",P)
# horizontal extents along principal axis
c=P[:,:2].mean(0);U,S,Vt=np.linalg.svd(P[:,:2]-c,full_matrices=False);print('PCA axes',Vt,S/np.sqrt(len(P)),'center',c)
a=(P[:,:2]-c)@Vt[0];print('along range',a.min(),a.max())
i=np.argmax(a);j=np.argmin(a);print('extreme+',P[i],'extreme-',P[j])
