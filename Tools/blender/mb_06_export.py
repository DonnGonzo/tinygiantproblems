"""Stage 6: export the rigged, animated Mossback to Unity (FBX + texture set)."""
import bpy, sys, os, shutil
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
bpy.ops.wm.open_mainfile(filepath=ROOT+"/SourceAssets/Mossback/Mossback.blend")
DEST=ROOT+"/Assets/_TinyGiantProblems/Resources/MossbackArt";os.makedirs(DEST,exist_ok=True)
rig=bpy.data.objects['MossbackRig']
for o in bpy.context.scene.objects:o.select_set(o.name in('Mossback','MossbackContact','MossbackRig'))
bpy.context.view_layer.objects.active=rig
rig.animation_data.action=None
for b in rig.pose.bones:b.location=(0,0,0);b.rotation_quaternion=(1,0,0,0)
bpy.ops.export_scene.fbx(filepath=DEST+"/Mossback.fbx",use_selection=True,object_types={'ARMATURE','MESH'},
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=False,
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',
    use_armature_deform_only=True,armature_nodetype='NULL',bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=True,bake_anim_force_startend_keying=True,bake_anim_step=1.0,bake_anim_simplify_factor=0.0,
    path_mode='STRIP',embed_textures=False)
print('EXPORTED',os.path.getsize(DEST+"/Mossback.fbx"))
