import bpy
import bmesh
import json
import math
import os
import sys
from mathutils import Vector, Matrix

# Output directory passed via -- <out_dir>
argv = sys.argv
out_dir = argv[argv.index("--") + 1] if "--" in argv else os.path.join(os.getcwd(), "artifacts", "token-assets")
os.makedirs(out_dir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------------------------------------------------------------------------
# 1. Procedural PBR textures (512x512 RGBA) with clear front/back asymmetry
#    UV layout:
#      Front face -> u in [0.02, 0.48], v in [0.04, 0.96]
#      Back face  -> u in [0.52, 0.98], v in [0.04, 0.96]
#      Rim / hole -> thin strip at bottom-center (bronze metal)
# ---------------------------------------------------------------------------
TEX_W = 512
TEX_H = 512

albedo_img = bpy.data.images.new("ExplorerToken_Albedo", width=TEX_W, height=TEX_H, alpha=True)
mask_img = bpy.data.images.new("ExplorerToken_Mask", width=TEX_W, height=TEX_H, alpha=True)

albedo_px = [0.0] * (TEX_W * TEX_H * 4)
mask_px = [0.0] * (TEX_W * TEX_H * 4)

def set_px(buf, x, y, r, g, b, a=1.0):
    idx = (y * TEX_W + x) * 4
    buf[idx] = r
    buf[idx + 1] = g
    buf[idx + 2] = b
    buf[idx + 3] = a

def dist_to_seg(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    ab2 = abx * abx + aby * aby
    if ab2 < 1e-9:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / ab2))
    return math.hypot(px - (ax + t * abx), py - (ay + t * aby))

for y in range(TEX_H):
    v = (y + 0.5) / TEX_H
    for x in range(TEX_W):
        u = (x + 0.5) / TEX_W

        # Base brushed antique gold-bronze
        grain = 0.03 * math.sin(u * 140.0 + v * 25.0) + 0.02 * math.cos(v * 90.0)
        r, g, b = 0.72 + grain, 0.54 + grain * 0.8, 0.22 + grain * 0.5
        metallic, roughness, ao = 0.85, 0.32, 0.95

        if u < 0.5:
            # --- FRONT FACE (normalized local fx, fy in [-1, 1]) ---
            fx = (u - 0.25) / 0.23
            fy = (v - 0.50) / 0.46
            rad = math.hypot(fx, fy)

            # Deep sapphire-teal enamel field inside border
            if rad < 0.78:
                r, g, b = 0.09 + grain * 0.4, 0.28 + grain * 0.5, 0.42 + grain * 0.6
                metallic, roughness = 0.15, 0.22

            # Outer engraved gold ring
            if 0.68 <= rad <= 0.78:
                r, g, b = 0.88, 0.70, 0.30
                metallic, roughness = 0.92, 0.24

            # Asymmetric compass star + north chevron pointing +Y and skewed slightly +X
            # Long north needle (gold)
            d_north = dist_to_seg(fx, fy, 0.0, -0.05, 0.0, 0.62)
            # East needle (shorter, bright gold)
            d_east = dist_to_seg(fx, fy, 0.0, 0.0, 0.48, 0.0)
            # West needle (shorter still)
            d_west = dist_to_seg(fx, fy, 0.0, 0.0, -0.34, 0.0)
            # South needle
            d_south = dist_to_seg(fx, fy, 0.0, 0.0, 0.0, -0.45)
            # Diagonal asymmetric flag/banner from north tip toward top-right (+X, +Y)
            d_flag1 = dist_to_seg(fx, fy, 0.0, 0.58, 0.34, 0.36)
            d_flag2 = dist_to_seg(fx, fy, 0.34, 0.36, 0.0, 0.22)

            if min(d_north, d_east, d_west, d_south) < 0.075:
                r, g, b = 0.95, 0.80, 0.36
                metallic, roughness = 0.95, 0.20

            # Crimson enamel pennant on the right side (+X, +Y) for instant mirror detection
            if fx > 0.02 and fy > 0.20 and fy < 0.58 and (d_flag1 < 0.09 or d_flag2 < 0.09 or (fx < 0.24 and fy > 0.26 and fy < 0.48)):
                r, g, b = 0.78, 0.14, 0.16
                metallic, roughness = 0.12, 0.25

            # Bright ivory dot in upper-left (-X, +Y) to reinforce orientation check
            if math.hypot(fx + 0.38, fy - 0.36) < 0.11:
                r, g, b = 0.94, 0.90, 0.78
                metallic, roughness = 0.10, 0.28

            # Dark crimson ring around upper-right eyelet (+0.52, +0.52)
            d_hole = math.hypot(fx - 0.50, fy - 0.52)
            if 0.15 < d_hole < 0.25:
                r, g, b = 0.85, 0.65, 0.25
                metallic, roughness = 0.90, 0.25
        else:
            # --- BACK FACE (darker patinated bronze with engraved expedition cross + 'II') ---
            bx = (u - 0.75) / 0.23
            by = (v - 0.50) / 0.46
            rad = math.hypot(bx, by)

            r, g, b = 0.42 + grain * 0.5, 0.31 + grain * 0.4, 0.18 + grain * 0.3
            metallic, roughness = 0.78, 0.48

            # Verdigris patina ring
            if 0.58 <= rad <= 0.74:
                r, g, b = 0.20, 0.45, 0.38
                metallic, roughness = 0.25, 0.62

            # Asymmetric back stamp: two vertical bars on left (-X) + diagonal slash
            d_bar1 = dist_to_seg(bx, by, -0.28, -0.35, -0.28, 0.35)
            d_bar2 = dist_to_seg(bx, by, -0.06, -0.35, -0.06, 0.35)
            d_slash = dist_to_seg(bx, by, 0.12, -0.30, 0.40, 0.25)
            if min(d_bar1, d_bar2, d_slash) < 0.065:
                r, g, b = 0.82, 0.66, 0.30
                metallic, roughness = 0.90, 0.28

        set_px(albedo_px, x, y, max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)), 1.0)
        # Owlcat _MasksMap packing: R=Roughness, G=AO, B=Metallic (standard Owlcat/Lit mask layout)
        set_px(mask_px, x, y, roughness, ao, metallic, 1.0)

albedo_img.pixels[:] = albedo_px
albedo_img.filepath_raw = os.path.join(out_dir, "ExplorerToken_Albedo.png")
albedo_img.file_format = "PNG"
albedo_img.save()

mask_img.pixels[:] = mask_px
mask_img.filepath_raw = os.path.join(out_dir, "ExplorerToken_Mask.png")
mask_img.file_format = "PNG"
mask_img.save()

# ---------------------------------------------------------------------------
# 2. Build asymmetric Explorer's Token mesh in metric Unity-friendly scale
#    Target bounding box: ~0.240 m (X) x 0.180 m (Y) x 0.024 m (Z)
#    Asymmetric features:
#      - Chamfered octagonal medallion slightly wider on X
#      - Distinct corner notch cut out at bottom-left (-X, -Y)
#      - Raised compass boss/ridge on front (+Z) only
#      - Through-hole eyelet offset to top-right (+X, +Y)
# ---------------------------------------------------------------------------
W = 0.240
H = 0.180
T = 0.024
hx, hy, hz = W * 0.5, H * 0.5, T * 0.5

# 2D outer contour (CCW in XY plane, asymmetric bottom-left step-notch & top-right lug)
contour = [
    (-hx * 0.60, -hy),          # bottom-left after notch
    ( hx * 0.68, -hy),          # bottom-right chamfer start
    ( hx,        -hy * 0.55),   # right lower
    ( hx,         hy * 0.62),   # right upper (extended lug side)
    ( hx * 0.72,  hy),          # top-right lug corner
    (-hx * 0.65,  hy),          # top-left chamfer
    (-hx,         hy * 0.52),   # left upper
    (-hx,        -hy * 0.30),   # left lower before deep asymmetric notch
    (-hx * 0.65, -hy * 0.38),   # inner notch corner (clearly asymmetric!)
]

bm = bmesh.new()

# Create front (+hz) and back (-hz) rings, plus slight beveled outer skirt
front_verts = [bm.verts.new((px, py,  hz)) for (px, py) in contour]
back_verts  = [bm.verts.new((px, py, -hz)) for (px, py) in contour]
n = len(contour)

# Front face (facing +Z, CCW)
f_front = bm.faces.new(front_verts)
# Back face (facing -Z, CW)
f_back = bm.faces.new(list(reversed(back_verts)))
# Side rim quads
for i in range(n):
    j = (i + 1) % n
    bm.faces.new((front_verts[j], front_verts[i], back_verts[i], back_verts[j]))

bm.normal_update()

# Create object for boolean hole cut + front relief boss
mesh_data = bpy.data.meshes.new("ExplorerTokenMesh")
bm.to_mesh(mesh_data)
bm.free()

token_obj = bpy.data.objects.new("ExplorerToken", mesh_data)
bpy.context.collection.objects.link(token_obj)

# Asymmetric front-only raised compass chevron boss (+Z)
boss_bm = bmesh.new()
boss_pts = [
    (0.000,  0.056, hz + 0.006),
    (0.036,  0.018, hz + 0.006),
    (0.014,  0.012, hz + 0.006),
    (0.010, -0.044, hz + 0.006),
    (-0.010,-0.044, hz + 0.006),
    (-0.010, 0.012, hz + 0.006),
    (-0.022, 0.018, hz + 0.006),
]
b_top = [boss_bm.verts.new(p) for p in boss_pts]
b_bot = [boss_bm.verts.new((p[0], p[1], hz - 0.002)) for p in boss_pts]
boss_bm.faces.new(b_top)
boss_bm.faces.new(list(reversed(b_bot)))
for i in range(len(boss_pts)):
    j = (i + 1) % len(boss_pts)
    boss_bm.faces.new((b_top[j], b_top[i], b_bot[i], b_bot[j]))
boss_bm.normal_update()
boss_mesh = bpy.data.meshes.new("BossMesh")
boss_bm.to_mesh(boss_mesh)
boss_bm.free()
boss_obj = bpy.data.objects.new("Boss", boss_mesh)
bpy.context.collection.objects.link(boss_obj)

# Union boss onto token
bpy.context.view_layer.objects.active = token_obj
mod_u = token_obj.modifiers.new("UnionBoss", "BOOLEAN")
mod_u.operation = "UNION"
mod_u.object = boss_obj
bpy.ops.object.modifier_apply(modifier=mod_u.name)
bpy.data.objects.remove(boss_obj, do_unlink=True)

# Offset through-hole eyelet at upper-right (+0.062, +0.046)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.016, depth=T * 3.0, location=(0.062, 0.046, 0.0))
hole_obj = bpy.context.active_object

bpy.context.view_layer.objects.active = token_obj
mod_d = token_obj.modifiers.new("CutHole", "BOOLEAN")
mod_d.operation = "DIFFERENCE"
mod_d.object = hole_obj
bpy.ops.object.modifier_apply(modifier=mod_d.name)
bpy.data.objects.remove(hole_obj, do_unlink=True)

# Triangulate cleanly & assign deterministic planar UVs (front -> left half, back -> right half)
bm = bmesh.new()
bm.from_mesh(token_obj.data)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

uv_layer = bm.loops.layers.uv.verify()
for face in bm.faces:
    nz = face.normal.z
    for loop in face.loops:
        co = loop.vert.co
        # Normalized [-1, 1] coordinates
        nx = max(-1.0, min(1.0, co.x / hx))
        ny = max(-1.0, min(1.0, co.y / hy))
        if nz >= 0.25:
            # Front face (+Z) -> u in [0.02, 0.48], v in [0.04, 0.96]
            u = 0.25 + nx * 0.23
            v = 0.50 + ny * 0.46
        elif nz <= -0.25:
            # Back face (-Z) -> u in [0.52, 0.98], mirrored X so back reads left-to-right when flipped
            u = 0.75 - nx * 0.23
            v = 0.50 + ny * 0.46
        else:
            # Side rim / hole interior -> metallic bronze border band
            u = 0.04 + 0.04 * (0.5 + 0.5 * nx)
            v = 0.04 + 0.04 * (0.5 + 0.5 * ny)
        loop[uv_layer].uv = (u, v)

bm.to_mesh(token_obj.data)
bm.free()
token_obj.data.update()

# Export OBJ WITHOUT materials (material must be authored separately in Unity per 06.1.2)
obj_path = os.path.join(out_dir, "ExplorerToken.obj")
bpy.ops.object.select_all(action="DESELECT")
token_obj.select_set(True)
bpy.context.view_layer.objects.active = token_obj
# Export with +Y up, -Z forward? Keep +Y up, +Z forward so front (+Z) stays facing forward cleanly in Unity
res = bpy.ops.wm.obj_export(
    filepath=obj_path,
    export_selected_objects=True,
    export_materials=False,
    export_uv=True,
    export_normals=True,
    forward_axis="Z",
    up_axis="Y",
)
assert "FINISHED" in res

# Measure mesh stats
verts_co = [v.co for v in token_obj.data.vertices]
min_v = Vector((min(p.x for p in verts_co), min(p.y for p in verts_co), min(p.z for p in verts_co)))
max_v = Vector((max(p.x for p in verts_co), max(p.y for p in verts_co), max(p.z for p in verts_co)))
size_v = max_v - min_v
uvs = [loop.uv for loop in token_obj.data.uv_layers.active.data]
uv_min = (min(p.x for p in uvs), min(p.y for p in uvs))
uv_max = (max(p.x for p in uvs), max(p.y for p in uvs))

# ---------------------------------------------------------------------------
# 3. Assign Blender material ONLY for preview & icon rendering (OBJ already exported cleanly)
# ---------------------------------------------------------------------------
mat = bpy.data.materials.new("ExplorerTokenPreviewMat")
if not mat.use_nodes:
    mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")

albedo_disk = bpy.data.images.load(os.path.join(out_dir, "ExplorerToken_Albedo.png"), check_existing=False)
mask_disk = bpy.data.images.load(os.path.join(out_dir, "ExplorerToken_Mask.png"), check_existing=False)
mask_disk.colorspace_settings.name = "Non-Color"

uv_node = nodes.new("ShaderNodeUVMap")
uv_node.uv_map = token_obj.data.uv_layers.active.name

tex_node = nodes.new("ShaderNodeTexImage")
tex_node.image = albedo_disk
links.new(uv_node.outputs["UV"], tex_node.inputs["Vector"])
links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

mask_node = nodes.new("ShaderNodeTexImage")
mask_node.image = mask_disk
links.new(uv_node.outputs["UV"], mask_node.inputs["Vector"])
sep_node = nodes.new("ShaderNodeSeparateColor")
links.new(mask_node.outputs["Color"], sep_node.inputs["Color"])
links.new(sep_node.outputs["Red"], bsdf.inputs["Roughness"])
links.new(sep_node.outputs["Blue"], bsdf.inputs["Metallic"])

token_obj.data.materials.clear()
token_obj.data.materials.append(mat)

# Configure Cycles CPU (deterministic, works reliably in headless --background without GPU quirks)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"

# Soft studio world light
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
if not world.use_nodes:
    world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.28, 0.31, 0.36, 1.0)
bg.inputs["Strength"].default_value = 0.85

def add_light(name, loc, rot_deg, energy, color=(1.0, 0.98, 0.92)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = 0.6
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.collection.objects.link(lo)
    return lo

add_light("KeyFront", (0.28, 0.25, 0.45), (25, 25, 0), 5.0, (1.0, 0.96, 0.88))
add_light("FillFront", (-0.30, -0.15, 0.35), (-15, -35, 0), 2.5, (0.78, 0.88, 1.0))
add_light("KeyBack", (-0.25, 0.22, -0.45), (155, -25, 0), 5.0, (1.0, 0.95, 0.88))
add_light("FillBack", (0.28, -0.18, -0.35), (195, 30, 0), 2.5, (0.78, 0.88, 1.0))

cam_data = bpy.data.cameras.new("PreviewCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.30
cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
bpy.context.collection.objects.link(cam_obj)
scene.camera = cam_obj

def render_view(filepath, res_px, cam_loc, cam_rot_deg, transparent=False, ortho_scale=0.30):
    scene.render.resolution_x = res_px
    scene.render.resolution_y = res_px
    scene.render.film_transparent = transparent
    cam_data.ortho_scale = ortho_scale
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = tuple(math.radians(a) for a in cam_rot_deg)
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)

# Front preview (looking from +Z toward origin, +Y up)
preview_front = os.path.join(out_dir, "preview-front.png")
render_view(preview_front, 512, (0.0, 0.0, 0.5), (0.0, 0.0, 0.0), transparent=False, ortho_scale=0.30)

# Back preview (looking from -Z toward origin, +Y up -> rotate Y 180 deg)
preview_back = os.path.join(out_dir, "preview-back.png")
render_view(preview_back, 512, (0.0, 0.0, -0.5), (0.0, 180.0, 0.0), transparent=False, ortho_scale=0.30)

# Game inventory icon: 128x128 RGBA with transparent background, slightly tilted for iconic silhouette
icon_path = os.path.join(out_dir, "ExplorerToken_Icon.png")
token_obj.rotation_euler = (math.radians(-10.0), math.radians(14.0), math.radians(-8.0))
render_view(icon_path, 128, (0.0, 0.0, 0.5), (0.0, 0.0, 0.0), transparent=True, ortho_scale=0.265)
token_obj.rotation_euler = (0.0, 0.0, 0.0)

# ---------------------------------------------------------------------------
# 4. Build light & dark background verification sheet (icon-check-sheet.png)
#    and verify transparent alpha + non-empty icon pixels
# ---------------------------------------------------------------------------
icon_loaded = bpy.data.images.load(icon_path)
iw, ih = icon_loaded.size
ipx = list(icon_loaded.pixels)
transparent_pixels = 0
opaque_pixels = 0
for i in range(0, len(ipx), 4):
    a = ipx[i + 3]
    if a < 0.05:
        transparent_pixels += 1
    elif a > 0.5:
        opaque_pixels += 1

SW, SH = 384, 224
sheet_img = bpy.data.images.new("IconCheckSheet", width=SW, height=SH, alpha=True)
spx = [0.0] * (SW * SH * 4)

# Left half: light background (#EAE6DC), Right half: dark background (#1A1D24)
for y in range(SH):
    for x in range(SW):
        idx = (y * SW + x) * 4
        if x < SW // 2:
            spx[idx:idx + 4] = [0.918, 0.902, 0.863, 1.0]
        else:
            spx[idx:idx + 4] = [0.102, 0.114, 0.141, 1.0]

def blit_icon(ox, oy, scale_div=1):
    dw = iw // scale_div
    dh = ih // scale_div
    for dy in range(dh):
        sy = min(ih - 1, dy * scale_div)
        for dx in range(dw):
            sx = min(iw - 1, dx * scale_div)
            si = (sy * iw + sx) * 4
            sr, sg, sb, sa = ipx[si], ipx[si + 1], ipx[si + 2], ipx[si + 3]
            tx, ty = ox + dx, oy + dy
            if 0 <= tx < SW and 0 <= ty < SH:
                di = (ty * SW + tx) * 4
                br, bg_, bb = spx[di], spx[di + 1], spx[di + 2]
                spx[di] = sr * sa + br * (1.0 - sa)
                spx[di + 1] = sg * sa + bg_ * (1.0 - sa)
                spx[di + 2] = sb * sa + bb * (1.0 - sa)
                spx[di + 3] = 1.0

# 128x128 icons at top, 64x64 game-slot scale icons below on both light and dark halves
blit_icon(32, 80, scale_div=1)
blit_icon(64, 10, scale_div=2)
blit_icon(192 + 32, 80, scale_div=1)
blit_icon(192 + 64, 10, scale_div=2)

sheet_img.pixels[:] = spx
sheet_path = os.path.join(out_dir, "icon-check-sheet.png")
sheet_img.filepath_raw = sheet_path
sheet_img.file_format = "PNG"
sheet_img.save()

report = {
    "meshName": token_obj.name,
    "vertices": len(token_obj.data.vertices),
    "triangles": len(token_obj.data.polygons),
    "sizeMeters": {
        "x": round(size_v.x, 4),
        "y": round(size_v.y, 4),
        "z": round(size_v.z, 4),
    },
    "boundsMin": [round(min_v.x, 4), round(min_v.y, 4), round(min_v.z, 4)],
    "boundsMax": [round(max_v.x, 4), round(max_v.y, 4), round(max_v.z, 4)],
    "uvRange": {
        "min": [round(uv_min[0], 4), round(uv_min[1], 4)],
        "max": [round(uv_max[0], 4), round(uv_max[1], 4)],
    },
    "objExportedWithoutMaterials": not os.path.exists(os.path.join(out_dir, "ExplorerToken.mtl")),
    "icon": {
        "width": iw,
        "height": ih,
        "transparentPixels": transparent_pixels,
        "opaquePixels": opaque_pixels,
    },
    "files": {
        "obj": obj_path,
        "albedo": os.path.join(out_dir, "ExplorerToken_Albedo.png"),
        "mask": os.path.join(out_dir, "ExplorerToken_Mask.png"),
        "icon": icon_path,
        "previewFront": preview_front,
        "previewBack": preview_back,
        "iconCheckSheet": sheet_path,
    },
}

report_path = os.path.join(out_dir, "blender-report.json")
with open(report_path, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("TOKEN_ASSET_GEN_OK " + json.dumps({
    "tris": report["triangles"],
    "size": report["sizeMeters"],
    "iconTransparent": transparent_pixels,
    "iconOpaque": opaque_pixels,
}))
