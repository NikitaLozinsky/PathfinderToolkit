"""Run with Blender in background, no user settings, animation or script execution."""
import bpy
import json
import math
from pathlib import Path
import sys

project = Path(sys.argv[sys.argv.index("--") + 1])
job = json.loads((project / "import.json").read_text(encoding="utf-8"))


def convert(row):
    key = row["id"]
    source = project / "Sources" / row["file"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ext = source.suffix.lower()
    if ext == ".blend":
        with bpy.data.libraries.load(str(source), link=False) as (src, dst):
            dst.objects = src.objects
        for obj in dst.objects:
            if obj:
                bpy.context.collection.objects.link(obj)
    else:
        load = {".obj": bpy.ops.wm.obj_import, ".fbx": bpy.ops.wm.fbx_import, ".glb": bpy.ops.import_scene.gltf,
                ".gltf": bpy.ops.import_scene.gltf, ".ply": bpy.ops.wm.ply_import, ".stl": bpy.ops.wm.stl_import}[ext]
        if "FINISHED" not in load(filepath=str(source)):
            raise ValueError(f"{key}: import failed")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes or not any(o.data.polygons for o in meshes):
        raise ValueError(f"{key}: no mesh faces")
    armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if len(armatures) != int(row["skin"]):
        raise ValueError(f"{key}: expected {int(row['skin'])} armatures, found {len(armatures)}")
    deform = set()
    if armatures:
        armatures[0].data.pose_position = "REST"
        deform = {b.name for b in armatures[0].data.bones if b.use_deform}
    for obj in meshes:
        if not obj.data.polygons or any(not math.isfinite(c) for v in obj.data.vertices for c in v.co):
            raise ValueError(f"{key}/{obj.name}: empty mesh or invalid coordinates")
        if not obj.data.uv_layers and row["needsUV"]:
            raise ValueError(f"{key}/{obj.name}: texture requires UV coordinates")
        if armatures:
            if obj.find_armature() != armatures[0]:
                raise ValueError(f"{key}/{obj.name}: unbound mesh")
            weights = {g.index for g in obj.vertex_groups if g.name in deform}
            for v in obj.data.vertices:
                values = [g.weight for g in v.groups if g.group in weights and g.weight > 0]
                if not 1 <= len(values) <= 4 or not .99 <= sum(values) <= 1.01:
                    raise ValueError(f"{key}/{obj.name}: vertex {v.index} needs 1..4 normalized bone weights")
    out = project / "Assets" / (key + ".fbx")
    if "FINISHED" not in bpy.ops.export_scene.fbx(
            filepath=str(out), object_types={"MESH", "ARMATURE", "EMPTY"}, add_leaf_bones=False,
            bake_anim=False, use_armature_deform_only=True, use_triangles=True,
            apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", path_mode="STRIP",
            use_metadata=False):
        raise ValueError(f"{key}: export failed")
    print("PF_MODELS", key, len(meshes), "meshes", len(deform), "deform bones")


for item in job["models"]:
    convert(item)
print("PF_BLENDER_OK", bpy.app.version_string)
