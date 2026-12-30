"""Original low-poly test pieces. Run in Blender with -- <new output folder>."""
import bpy
import math
from mathutils import Vector
from pathlib import Path
import sys

out = Path(sys.argv[sys.argv.index("--") + 1])
out.mkdir(parents=True, exist_ok=False)
palette = {"Bronze": (.57, .24, .045), "Iron": (.05, .09, .12), "Glow": (.01, .86, .76),
           "Oak": (.22, .06, .025), "Linen": (.82, .7, .45), "Teal": (.02, .21, .27)}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, tint in palette.items():
        bpy.data.materials.new(name).diffuse_color = (*tint, 1)


def rod(p, q, r, material, sides=10, top=None):
    a, b = Vector(p), Vector(q)
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=r, radius2=r if top is None else top,
                                    depth=(a - b).length, location=(a + b) / 2)
    obj = bpy.context.object
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(bpy.data.materials[material])


def merge(name):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = obj.data.name = name
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def lantern():
    reset()
    for a, b, r1, r2, slot in [
            (0, .1, .46, .42, "Iron"), (.10, .18, .42, .30, "Bronze"),
            (.18, .66, .29, .20, "Iron"), (.66, .76, .2, .37, "Bronze"),
            (.76, .81, .38, .38, "Iron"), (.81, 1, .18, .27, "Glow"),
            (1, 1.33, .27, .15, "Glow"), (1.33, 1.41, .36, .36, "Bronze"),
            (1.41, 1.59, .34, .06, "Iron"), (1.59, 1.74, .09, 0, "Bronze")]:
        rod((0, 0, a), (0, 0, b), r1, slot, 8, r2)
    for i in range(4):
        a = math.pi * (.25 + i / 2)
        x, y = .31 * math.cos(a), .31 * math.sin(a)
        rod((x, y, .8), (x, y, 1.33), .029, "Bronze", 6)
    merge("Waylight")
    bpy.ops.export_scene.gltf(filepath=str(out / "Waylight.glb"), export_format="GLB")
    tile = bpy.data.images.new("WeatheredBronze", 128, 128, alpha=True)
    pixels = []
    for y in range(128):
        for x in range(128):
            wave = (x + y) % 32
            border = min(y, 127 - y) < 4 or wave < 3 or abs((x-y) % 32 - 16) < 1
            burnish = .92 + .08 * math.cos(2 * math.pi * y / 64)
            color = (1, .91, .45) if border else (.73, .41, .15)
            pixels.extend([v * burnish for v in color] + [1])
    tile.pixels = pixels
    tile.filepath_raw = str(out / "Bronze.png")
    tile.file_format = "PNG"
    tile.save()


def bow():
    reset()
    rod((0, 0, -.14), (0, 0, .14), .022, "Iron")
    for sign in (-1, 1):
        last = Vector((0, 0, sign * .14))
        for h, y, radius, end, slot in [
                (.22, .014, .037, .03, "Bronze"), (.29, .04, .03, .028, "Glow"),
                (.47, .13, .03, .021, "Oak"), (.68, .29, .021, .015, "Oak"),
                (.72, .31, .022, .02, "Bronze"), (.83, .3, .016, .01, "Oak"),
                (.88, .27, .016, 0, "Glow")]:
            point = Vector((0, y, sign * h))
            rod(last, point, radius, slot, 8, end)
            last = point
    rod((0, .3, -.83), (0, .3, .83), .003, "Linen", 4)
    merge("WatchBow")
    bpy.ops.wm.obj_export(filepath=str(out / "WatchBow.obj"), export_triangulated_mesh=True)


def mantle():
    reset()
    # Shoulder wrap with a longer back panel. Sizes are metres in a neutral humanoid pose.
    axis = [(1.02, "Spine_1_ADJ"), (1.105, "Spine_2_ADJ"), (1.224, "Spine_3_ADJ"), (1.438, "Neck_ADJ")]
    bpy.ops.object.armature_add(enter_editmode=True)
    rig = bpy.context.object
    rig.name = "ClothRig"
    rig.data.edit_bones.remove(rig.data.edit_bones[0])
    parent = None
    for h, name in axis:
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail, bone.parent = (0, 0, h), (0, 0, h + .08), parent
        parent = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    rings = [(1.25, .337, .229, .53), (1.272, .338, .234, .51), (1.34, .318, .226, .24),
             (1.382, .284, .209, .04), (1.405, .238, .185, .015),
             (1.428, .16, .144, .01), (1.45, .119, .11, 0), (1.479, .115, .109, 0)]
    verts, faces = [], []
    n = 32
    for j, (z, rx, ry, tail) in enumerate(rings):
        for i in range(n):
            a = math.tau * i / n
            back = max(0, math.sin(a))
            fold = 1 + .026 * math.cos(8*a)
            # Leave clearance for the stock mail shoulder plates during FreeHands_Walking.
            lift = .033 * math.cos(a)**2 if j < 5 else 0
            verts.append((math.cos(a)*rx*fold, .01 + math.sin(a)*ry*fold + tail*.22*back, z + lift - tail*back**3))
            if j:
                k, q = (j-1)*n+i, (j-1)*n + (i+1) % n
                faces.append((k, q, q+n, k+n))
    mesh = bpy.data.meshes.new("Mantle")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    cape = bpy.data.objects.new("Mantle", mesh)
    bpy.context.collection.objects.link(cape)
    for slot in ("Teal", "Bronze", "Glow"):
        mesh.materials.append(bpy.data.materials[slot])
    for poly in mesh.polygons:
        j = poly.index // n
        poly.material_index = 1 if j in (0, 6) else (2 if j == 3 else 0)
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        x, y = poly.index % n, poly.index // n
        for corner, (a,b) in zip(poly.loop_indices, ((0,0),(1,0),(1,1),(0,1))):
            uv.data[corner].uv = ((x+a)/n, (y+b)/(len(rings)-1))
    groups = [cape.vertex_groups.new(name=name) for _, name in axis]
    for idx, (_, _, z) in enumerate(verts):
        for i in range(len(axis)-1):
            h, end = axis[i][0], axis[i+1][0]
            if z <= end or i == len(axis)-2:
                w = min(1, max(0, (z-h)/(end-h)))
                if w < 1:
                    groups[i].add([idx], 1-w, "REPLACE")
                if w > 0:
                    groups[i+1].add([idx], w, "REPLACE")
                break
    cape.modifiers.new("Deform", "ARMATURE").object = rig
    cape.parent = rig
    bpy.ops.export_scene.fbx(filepath=str(out / "Mantle.fbx"), add_leaf_bones=False, bake_anim=False,
                             apply_scale_options="FBX_SCALE_UNITS", use_metadata=False)


def sentry():
    """Optional full-body skin. An articulated lantern keeper in a neutral A pose."""
    reset()
    bones = {}

    def joint(name, parent, point):
        bones[name] = (parent, Vector(point))
        return name

    def plate(bone, a, b, size, color, tip=None):
        rod(a, b, size, color, 12, tip)
        attach(bone)

    def attach(name):
        obj = bpy.context.object
        group = obj.vertex_groups.new(name=name)
        group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")

    def ball(bone, xyz, radii, color):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=xyz)
        obj = bpy.context.object
        obj.scale = radii
        obj.data.materials.append(bpy.data.materials[color])
        attach(bone)

    base = joint("Pelvis_ADJ", None, (0, 0, .96))
    waist = joint("Spine_1_ADJ", base, (0, 0, 1))
    ribs = joint("Spine_2_ADJ", waist, (0, 0, 1.11))
    chest = joint("Spine_3_ADJ", ribs, (0, 0, 1.23))
    neck = joint("Neck_ADJ", chest, (0, .045, 1.44))
    head = joint("Head_ADJ", neck, (0, .032, 1.52))
    ball(base, (0, 0, .95), (.155, .11, .123), "Iron")
    plate(waist, (0, 0, .96), (0, 0, 1.12), .124, "Teal", .105)
    plate(waist, (0, 0, 1.00), (0, 0, 1.036), .135, "Bronze")
    plate(ribs, (0, 0, 1.08), (0, 0, 1.25), .107, "Iron", .143)
    for z in (1.115, 1.165):
        plate(ribs, (0, 0, z), (0, 0, z + .015), .125 + (z - 1.115) / 4, "Bronze")
    ball(chest, (0, .005, 1.29), (.188, .132, .154), "Teal")
    plate(chest, (0, -.098, 1.29), (0, -.136, 1.29), .087, "Bronze", .063)
    ball(chest, (0, -.134, 1.29), (.048, .022, .048), "Glow")
    plate(neck, (0, .035, 1.385), (0, .035, 1.548), .065, "Iron")
    plate(neck, (0, .032, 1.415), (0, .032, 1.457), .115, "Bronze", .133)
    # Enclosed helmet, lit visor, raised brows and a narrow crest.
    for h, end, r, top, slot in [
            (1.475, 1.514, .055, .1, "Bronze"), (1.511, 1.555, .097, .108, "Teal"),
            (1.55, 1.605, .088, .095, "Glow"), (1.603, 1.622, .132, .137, "Bronze"),
            (1.621, 1.701, .115, .048, "Teal"), (1.70, 1.726, .041, .02, "Bronze")]:
        plate(head, (0, .012, h), (0, .012, end), r, slot, top)
    for i in range(7):
        angle = i * math.tau / 7
        x, y = .096 * math.sin(angle), .012 - .096 * math.cos(angle)
        plate(head, (x, y, 1.547), (x, y, 1.61), .009, "Iron")
    # Blender +X corresponds to the negative X side of the imported actor.
    for s, prefix in ((1, "L_"), (-1, "R_")):
        def limb(name, parent, pos):
            return joint(prefix + name + "_ADJ", parent, (s * pos[0], pos[1], pos[2]))

        def shell(bone, child, r, tip):
            a, b = bones[bone][1], bones[child][1]
            ball(bone, a, (r * .86,) * 3, "Iron")
            plate(bone, a, b, r * .8, "Iron", tip * .73)
            plate(bone, a.lerp(b, .12), a.lerp(b, .82), r, "Teal", tip)
            for p, radius in ((.12, r), (.77, tip)):
                plate(bone, a.lerp(b, p), a.lerp(b, p + .078), radius * 1.07, "Bronze")

        arm = limb("Up_arm", chest, (.148, .052, 1.365))
        elbow = limb("ForeArm", arm, (.348, .083, 1.235))
        hand = limb("Hand", elbow, (.517, -.001, 1.12))
        shell(arm, elbow, .069, .048)
        shell(elbow, hand, .057, .041)
        ball(arm, (s * .178, .051, 1.37), (.105, .105, .087), "Bronze")
        ball(arm, (s * .181, .052, 1.395), (.101, .103, .079), "Teal")
        ball(hand, (s * .554, -.015, 1.07), (.045, .044, .076), "Iron")
        ball(hand, (s * .525, -.049, 1.076), (.022, .025, .04), "Bronze")
        thigh = limb("Up_leg", base, (.106, -.002, .92))
        knee = limb("leg", thigh, (.167, .03, .526))
        foot = limb("foot", knee, (.254, .074, .094))
        shell(thigh, knee, .094, .067)
        shell(knee, foot, .079, .052)
        ball(knee, (s * .167, -.019, .526), (.066, .034, .071), "Bronze")
        ball(foot, (s * .254, .008, .071), (.073, .146, .069), "Iron")
        ball(foot, (s * .254, -.061, .064), (.074, .092, .05), "Bronze")
    skin = merge("Sentry")
    bpy.ops.object.armature_add(enter_editmode=True)
    rig = bpy.context.object
    rig.name = "SentryRig"
    links = rig.data.edit_bones
    links.remove(links[0])
    for name, (parent, origin) in bones.items():
        bone = links.new(name)
        bone.head, bone.tail = origin, origin + Vector((0, 0, .06))
        if parent:
            bone.parent = links[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    skin.modifiers.new("Deform", "ARMATURE").object = rig
    skin.parent = rig
    if len(skin.vertex_groups) != len(bones) or any(len(v.groups) != 1 for v in skin.data.vertices):
        raise RuntimeError("Unbound sentry mesh")
    bpy.ops.export_scene.fbx(filepath=str(out / "Sentry.fbx"), add_leaf_bones=False, bake_anim=False,
                             apply_scale_options="FBX_SCALE_UNITS", use_metadata=False)


lantern()
bow()
mantle()
sentry()
