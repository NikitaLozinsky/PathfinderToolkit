"""Run with Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python."""
import bpy
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

checks = Path(__file__).resolve().parent
demo = checks.parent / "recipes/lantern/art/models"

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    src = root / "Sources"
    src.mkdir()
    (root / "Assets").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    bpy.ops.wm.ply_export(filepath=str(src / "Part.ply"))
    bpy.ops.wm.stl_export(filepath=str(src / "Part.stl"))
    bpy.ops.export_scene.gltf(filepath=str(src / "Part.gltf"), export_format="GLTF_SEPARATE")
    bpy.ops.wm.save_as_mainfile(filepath=str(src / "Part.blend"), copy=True)
    for path in demo.iterdir():
        if path.suffix.lower() in (".fbx", ".obj", ".glb", ".mtl"):
            (src / path.name).write_bytes(path.read_bytes())
    models = [dict(id="Model" + str(i), file=file, needsUV=file.endswith(".obj"), skin=file.endswith(".fbx"))
              for i, file in enumerate(("Part.ply", "Part.stl", "Part.gltf", "Part.blend", "WatchBow.obj",
                                        "Waylight.glb", "Mantle.fbx"))]
    (root / "import.json").write_text(json.dumps(dict(models=models)), encoding="utf-8")
    sys.argv = ["blender", "--", str(root)]
    convert = runpy.run_path(str(checks / "companion_blender.py"))["convert"]
    for model in models:
        assert (root / "Assets" / (model["id"] + ".fbx")).stat().st_size > 1000
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=str(src / "Mantle.fbx"))
    mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    for group in mesh.vertex_groups:
        group.remove([0])
    bpy.ops.export_scene.fbx(filepath=str(src / "Unbound.fbx"), add_leaf_bones=False, bake_anim=False)
    for row, expected in [({**models[1], "needsUV": True}, "requires UV"),
                          ({**models[-1], "skin": False}, "armatures"),
                          ({**models[-1], "file": "Unbound.fbx"}, "normalized bone weights")]:
        try:
            convert(row)
        except ValueError as exc:
            assert expected in str(exc), exc
        else:
            raise AssertionError(expected)
print("PASS seven model formats and three negative cases")
