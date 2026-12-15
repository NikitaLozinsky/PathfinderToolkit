import bpy
from pathlib import Path

folder = Path(__file__).resolve().parent.parent / "artifacts"
bpy.ops.wm.read_factory_settings(use_empty=True)
assert "FINISHED" in bpy.ops.import_scene.gltf(filepath=str(folder / "token.glb"))
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
faces = sum(len(obj.data.polygons) for obj in meshes)
if faces == 0:
    raise RuntimeError("Empty mesh")
print(f"Imported meshes={len(meshes)} faces={faces}")
assert "FINISHED" in bpy.ops.wm.obj_export(filepath=str(folder / "token.obj"), export_materials=False)
