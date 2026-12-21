import bpy
import bmesh
import math
import os
import shutil
from mathutils import Vector

# ============================================================
# KONSTANTA PROPORSI (GAYA KARTUN 3D HALUS SEPERTI REFERENSI)
# ============================================================
HC = Vector((0.0, 0.0, 1.18))   # Pusat kepala
HRX = 0.154                     # Lebar setengah kepala
HRY = 0.144                     # Tebal setengah kepala (depan -Y)
HRZ = 0.148                     # Tinggi setengah kepala


def head_front_y(x, z):
    """Mengembalikan koordinat Y permukaan depan kepala (-Y) pada (x, z)."""
    val = 1.0 - (x / HRX) ** 2 - ((z - HC.z) / HRZ) ** 2
    return HC.y - HRY * math.sqrt(max(0.02, val))


# ============================================================
# UTILITAS SCENE, MATERIAL & UV (AMAN BLENDER 3.x & 4.x)
# ============================================================

def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for block in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.armatures,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.cameras,
        bpy.data.lights,
    ):
        for item in list(block):
            block.remove(item)


def get_bsdf(mat):
    for node in mat.node_tree.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            return node
    return None


def make_mat(name, r, g, b, roughness=0.80, metallic=0.0, alpha=1.0, double_sided=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = get_bsdf(mat)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (r, g, b, 1.0)
        bsdf.inputs['Roughness'].default_value = roughness
        bsdf.inputs['Metallic'].default_value = metallic
        if alpha < 1.0 and 'Alpha' in bsdf.inputs:
            bsdf.inputs['Alpha'].default_value = alpha
            if hasattr(mat, 'blend_method'):
                mat.blend_method = 'BLEND'
    if double_sided and hasattr(mat, 'use_backface_culling'):
        mat.use_backface_culling = False
    return mat


def make_plaid_mat(name, output_dir, roughness=0.88):
    """Membuat tekstur flanel kotak-kotak biru raster dan di-pack ke .glb."""
    size = 256
    img = bpy.data.images.new(name=f"{name}_Tex", width=size, height=size, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    pixels = [0.0] * (size * size * 4)

    c_base = (0.11, 0.16, 0.27)
    c_mid  = (0.25, 0.35, 0.49)
    c_hi   = (0.56, 0.63, 0.72)
    c_dark = (0.06, 0.08, 0.14)

    for y in range(size):
        vy = y % 64
        in_y_mid = 8 <= vy < 24
        in_y_hi  = vy in (38, 39, 46, 47)
        in_y_dk  = 56 <= vy < 62
        for x in range(size):
            vx = x % 64
            in_x_mid = 8 <= vx < 24
            in_x_hi  = vx in (38, 39, 46, 47)
            in_x_dk  = 56 <= vx < 62

            if in_x_hi or in_y_hi:
                col = c_hi if (in_x_hi and in_y_hi) else (
                    c_hi[0] * 0.72 + c_base[0] * 0.28,
                    c_hi[1] * 0.72 + c_base[1] * 0.28,
                    c_hi[2] * 0.72 + c_base[2] * 0.28,
                )
            elif in_x_mid and in_y_mid:
                col = (min(1.0, c_mid[0] * 1.18), min(1.0, c_mid[1] * 1.18), min(1.0, c_mid[2] * 1.18))
            elif in_x_mid or in_y_mid:
                col = c_mid
            elif in_x_dk or in_y_dk:
                col = c_dark
            else:
                col = c_base

            idx = (y * size + x) * 4
            pixels[idx:idx + 4] = (col[0], col[1], col[2], 1.0)

    img.pixels.foreach_set(pixels)
    tex_dir = os.path.join(output_dir, "_tex")
    os.makedirs(tex_dir, exist_ok=True)
    tex_path = os.path.join(tex_dir, f"{name}.png")
    img.filepath_raw = tex_path
    img.file_format = 'PNG'
    img.save()
    img.pack()

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = get_bsdf(mat)
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def set_smooth(obj, smooth=True):
    for p in obj.data.polygons:
        p.use_smooth = smooth


def ensure_box_uv(obj, scale=4.0):
    bpy.context.view_layer.update()
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    mw = obj.matrix_world
    rmw = mw.to_3x3()
    for face in bm.faces:
        wn = (rmw @ face.normal).normalized()
        ax, ay, az = abs(wn.x), abs(wn.y), abs(wn.z)
        for loop in face.loops:
            co = mw @ loop.vert.co
            if az >= ax and az >= ay:
                uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                uv = (co.y * scale, co.z * scale)
            else:
                uv = (co.x * scale, co.z * scale)
            loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def add_part(parts, obj, bone_name):
    parts.append((obj, bone_name))
    return obj


# ============================================================
# HELPER GEOMETRI HALUS
# ============================================================

def align_between(obj, p1, p2):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    obj.location = (v1 + v2) * 0.5
    if diff.length > 1e-6:
        obj.rotation_mode = 'QUATERNION'
        obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())


def add_limb(name, p1, p2, r1, r2, mat, segs=18, uv_scale=None):
    length = (Vector(p2) - Vector(p1)).length
    bpy.ops.mesh.primitive_cone_add(
        vertices=segs, radius1=r1, radius2=r2, depth=length, location=(0, 0, 0)
    )
    obj = bpy.context.object
    obj.name = name
    align_between(obj, p1, p2)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    if uv_scale:
        ensure_box_uv(obj, uv_scale)
    return obj


def add_sphere(name, loc, radius, scale=(1, 1, 1), mat=None, segs=22, rings=14, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def add_box(name, loc, scale, mat, rot=(0, 0, 0), smooth=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def add_torus(name, loc, major_r, minor_r, mat, rot=(0, 0, 0), major_seg=26, minor_seg=10, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=major_seg, minor_segments=minor_seg,
        major_radius=major_r, minor_radius=minor_r,
        location=loc, rotation=rot
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def add_nurbs_tube(name, points_r, bevel_depth, mat, res_u=10, bevel_res=4):
    """Membuat bentuk rambut/alis/tali melengkung halus dari kurva NURBS."""
    curve = bpy.data.curves.new(name=name, type='CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = res_u
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = bevel_res
    curve.use_fill_caps = True

    sp = curve.splines.new('NURBS')
    sp.points.add(len(points_r) - 1)
    for i, (x, y, z, rad) in enumerate(points_r):
        sp.points[i].co = (x, y, z, 1.0)
        sp.points[i].radius = rad
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points_r))

    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    mesh_obj = bpy.context.view_layer.objects.active
    set_smooth(mesh_obj, True)
    return mesh_obj


def add_torso_loft(name, slices, mat, segs=30, uv_scale=None):
    """slices: list of (z, rx, ry, y_offset). Membentuk badan kartun membulat lembut."""
    bm = bmesh.new()
    rings = []
    for z, rx, ry, y_off in slices:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            x = rx * math.cos(ang)
            y = ry * math.sin(ang) + y_off
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for s in range(len(rings) - 1):
        r0, r1 = rings[s], rings[s + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    c_bot = bm.verts.new((0.0, slices[0][3], slices[0][0]))
    c_top = bm.verts.new((0.0, slices[-1][3], slices[-1][0]))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((c_bot, rings[0][j], rings[0][i]))
        bm.faces.new((c_top, rings[-1][i], rings[-1][j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    if uv_scale:
        ensure_box_uv(obj, uv_scale)
    return obj


def add_open_loft_shell(name, slices, thickness, mat, gap_rad=0.33, segs=28,
                        dip_front=0.0, uv_scale=None):
    """Cangkang berketebalan (jaket terbuka, flanel, kerah berdiri, strip V reflektif)."""
    closed = gap_rad <= 0.001
    if closed:
        angles = [2.0 * math.pi * i / segs for i in range(segs)]
    else:
        a0 = -math.pi * 0.5 + gap_rad
        a1 = 1.5 * math.pi - gap_rad
        angles = [a0 + (a1 - a0) * i / segs for i in range(segs + 1)]

    bm = bmesh.new()
    outer_rings, inner_rings = [], []
    for z, rx, ry, y_off in slices:
        orng, irng = [], []
        for ang in angles:
            ca, sa = math.cos(ang), math.sin(ang)
            dz = -dip_front * max(0.0, -sa)
            orng.append(bm.verts.new((rx * ca, ry * sa + y_off, z + dz)))
            irng.append(bm.verts.new(((rx - thickness) * ca, (ry - thickness) * sa + y_off, z + dz)))
        outer_rings.append(orng)
        inner_rings.append(irng)

    n = len(angles)
    span = n if closed else n - 1
    ns = len(slices)

    for s in range(ns - 1):
        for i in range(span):
            j = (i + 1) % n
            bm.faces.new((outer_rings[s][i], outer_rings[s][j], outer_rings[s + 1][j], outer_rings[s + 1][i]))
            bm.faces.new((inner_rings[s][j], inner_rings[s][i], inner_rings[s + 1][i], inner_rings[s + 1][j]))

    # Tutup bibir bawah & atas
    for i in range(span):
        j = (i + 1) % n
        bm.faces.new((outer_rings[0][i], inner_rings[0][i], inner_rings[0][j], outer_rings[0][j]))
        bm.faces.new((outer_rings[-1][i], outer_rings[-1][j], inner_rings[-1][j], inner_rings[-1][i]))

    # Tutup tepi bukaan depan jika terbuka
    if not closed:
        for s in range(ns - 1):
            bm.faces.new((outer_rings[s][0], outer_rings[s + 1][0], inner_rings[s + 1][0], inner_rings[s][0]))
            bm.faces.new((outer_rings[s][-1], inner_rings[s][-1], inner_rings[s + 1][-1], outer_rings[s + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    if uv_scale:
        ensure_box_uv(obj, uv_scale)
    return obj


def build_front_grid_mesh(name, nu, nv, eval_fn, mat):
    """Membuat patch melengkung satu lapis yang menghadap lurus ke depan (-Y)."""
    bm = bmesh.new()
    grid = []
    for j in range(nv + 1):
        v = -1.0 + 2.0 * (j / nv)
        row = []
        for i in range(nu + 1):
            u = -1.0 + 2.0 * (i / nu)
            row.append(bm.verts.new(eval_fn(u, v)))
        grid.append(row)

    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            f.normal_update()
            if f.normal.y > 0.0:
                f.normal_flip()

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def add_elliptical_face_patch(name, cx, cz, rx, rz, offset_y, mat, nu=14, nv=10):
    def fn(u, v):
        r = math.sqrt(u * u + v * v)
        if r > 1.0:
            uu, vv = u / r, v / r
        else:
            uu, vv = u, v
        x = cx + rx * uu
        z = cz + rz * vv
        return (x, head_front_y(x, z) - offset_y, z)
    return build_front_grid_mesh(name, nu, nv, fn, mat)


# ============================================================
# WAJAH, MULUT SHAPE KEYS, MATA BERKEDIP & RAMBUT HALUS
# ============================================================

def build_face_with_expressions(body_parts, morph_parts, mat_skin, mat_hair, mat_white, mat_iris,
                                has_mustache=False, smile_lift=0.008):
    # 1. Kepala oval lembut
    head = add_sphere("Head", HC, 1.0, scale=(HRX, HRY, HRZ), mat=mat_skin, segs=30, rings=20)
    add_part(body_parts, head, "Head")

    # 2. Telinga bulat dengan cekung dalam halus
    mat_ear_in = make_mat("EarInner", 0.72, 0.48, 0.39, roughness=0.78)
    for s, sg in (("L", 1), ("R", -1)):
        ear = add_sphere(f"Ear_{s}", (sg * 0.150, 0.006, 1.170), 0.032,
                         scale=(0.45, 0.76, 1.18), mat=mat_skin, segs=16, rings=10)
        add_part(body_parts, ear, "Head")
        ear_in = add_sphere(f"EarIn_{s}", (sg * 0.158, -0.003, 1.168), 0.017,
                            scale=(0.35, 0.60, 0.96), mat=mat_ear_in, segs=12, rings=8)
        add_part(body_parts, ear_in, "Head")

    # 3. Blush pipi lembut (ciri visual hangat seperti video referensi)
    mat_blush = make_mat("CheekBlush", 0.92, 0.48, 0.45, roughness=0.92, alpha=0.32, double_sided=True)
    for s, sg in (("L", 1), ("R", -1)):
        blush = add_elliptical_face_patch(f"Blush_{s}", sg * 0.088, 1.148, 0.025, 0.015,
                                          0.0018, mat_blush, nu=8, nv=6)
        add_part(body_parts, blush, "Head")

    # 4. Mata melengkung menempel rata + kelopak mata Shape Key 'Blink'
    mat_pupil = make_mat("Pupil", 0.04, 0.03, 0.03, roughness=0.14, double_sided=True)
    for s, sg in (("L", 1), ("R", -1)):
        ex, ez = sg * 0.056, 1.196
        ew = add_elliptical_face_patch(f"EyeWhite_{s}", ex, ez, 0.031, 0.026, 0.0026, mat_white)
        add_part(body_parts, ew, "Head")
        ir = add_elliptical_face_patch(f"Iris_{s}", ex, ez - 0.001, 0.0185, 0.0195, 0.0040, mat_iris)
        add_part(body_parts, ir, "Head")
        pu = add_elliptical_face_patch(f"Pupil_{s}", ex, ez - 0.001, 0.0095, 0.0102, 0.0052, mat_pupil)
        add_part(body_parts, pu, "Head")
        hi = add_elliptical_face_patch(f"EyeHi_{s}", ex - sg * 0.006, ez + 0.007, 0.0048, 0.0048,
                                       0.0064, mat_white, nu=6, nv=6)
        add_part(body_parts, hi, "Head")

        # Kelopak mata atas untuk animasi kedip (Blink)
        def lid_eval(u, v, closed=False, _ex=ex, _ez=ez):
            x = _ex + 0.034 * u
            arch = -0.006 * (u * u)
            top_z = _ez + 0.030 + arch * 0.5
            bot_z = (_ez - 0.028 - arch * 0.3) if closed else (_ez + 0.025 + arch * 0.5)
            z = bot_z + (top_z - bot_z) * ((v + 1.0) * 0.5)
            return (x, head_front_y(x, z) - 0.0072, z)

        lid_obj = build_front_grid_mesh(f"Eyelid_{s}", 10, 4,
                                        lambda u, v, f=lid_eval: f(u, v, closed=False), mat_skin)
        lid_obj.shape_key_add(name='Basis', from_mix=False)
        sk_blink = lid_obj.shape_key_add(name='Blink', from_mix=False)
        idx = 0
        for j in range(5):
            vv = -1.0 + 2.0 * (j / 4)
            for i in range(11):
                uu = -1.0 + 2.0 * (i / 10)
                sk_blink.data[idx].co = lid_eval(uu, vv, closed=True)
                idx += 1
        add_part(morph_parts, lid_obj, "Head")

        # Alis melengkung halus (NURBS)
        brow_pts = []
        for k in range(5):
            t = -1.0 + 2.0 * (k / 4.0)
            bx = ex + sg * 0.026 * t
            bz = ez + 0.044 - 0.008 * (t * t)
            by = head_front_y(bx, bz) - 0.0055
            brow_pts.append((bx, by, bz, 0.72 + 0.38 * (1.0 - abs(t))))
        brow = add_nurbs_tube(f"Brow_{s}", brow_pts, 0.0062, mat_hair, res_u=8, bevel_res=3)
        add_part(body_parts, brow, "Head")

    # 5. Hidung bulat mungil alami
    ny = head_front_y(0.0, 1.158)
    nose = add_sphere("Nose", (0.0, ny - 0.011, 1.156), 0.021,
                      scale=(1.05, 1.05, 0.92), mat=mat_skin, segs=16, rings=12)
    add_part(body_parts, nose, "Head")

    # 6. Mulut RATA melengkung mengikuti pipi + GIGI + LIDAH + Shape Keys
    mat_mouth = make_mat("MouthCavity", 0.24, 0.07, 0.08, roughness=0.72, double_sided=True)
    mat_teeth = make_mat("MouthTeeth", 0.96, 0.95, 0.92, roughness=0.35, double_sided=True)
    mat_tongue = make_mat("MouthTongue", 0.85, 0.36, 0.38, roughness=0.65, double_sided=True)

    NU, NV = 14, 8

    def eval_cavity(u, v, mode):
        if mode == 'Basis':
            x = 0.036 * u
            curve = smile_lift * (u * u)
            hh = 0.0036 * (1.0 - 0.55 * (u * u))
            z = 1.106 + curve + hh * v
            y = head_front_y(x, z) - 0.0030
        elif mode == 'Talk_A':
            x = 0.032 * u
            top_z = 1.122 + 0.003 * (u * u)
            bot_z = 1.080 + 0.028 * (u * u)
            z = bot_z + (top_z - bot_z) * ((v + 1.0) * 0.5)
            y = head_front_y(x, z) - 0.0028
        elif mode == 'Talk_O':
            x = 0.017 * u * math.sqrt(max(0.08, 1.0 - 0.62 * v * v))
            z = 1.104 + 0.022 * v * math.sqrt(max(0.08, 1.0 - 0.52 * u * u))
            y = head_front_y(x, z) - 0.0028
        elif mode == 'Smile_Open':
            x = 0.044 * u
            top_z = 1.124 + 0.007 * (u * u)
            bot_z = 1.082 + 0.034 * (u * u)
            z = bot_z + (top_z - bot_z) * ((v + 1.0) * 0.5)
            y = head_front_y(x, z) - 0.0028
        else:  # Sad
            x = 0.030 * u
            curve = -0.008 * (u * u)
            hh = 0.0034 * (1.0 - 0.5 * (u * u))
            z = 1.110 + curve + hh * v
            y = head_front_y(x, z) - 0.0030
        return (x, y, z)

    def eval_teeth(u, v, mode):
        if mode in ('Talk_A', 'Smile_Open'):
            w = 0.024 if mode == 'Talk_A' else 0.032
            x = w * u
            top_z = 1.121 + 0.003 * (u * u)
            bot_z = 1.109 + 0.003 * (u * u)
            z = bot_z + (top_z - bot_z) * ((v + 1.0) * 0.5)
            return (x, head_front_y(x, z) - 0.0044, z)
        # Disembunyikan aman di dalam kepala saat mulut tertutup / O / sedih
        x = 0.008 * u
        z = 1.116 + 0.002 * v
        return (x, head_front_y(x, z) + 0.020, z)

    def eval_tongue(u, v, mode):
        if mode in ('Talk_A', 'Smile_Open'):
            w = 0.018 if mode == 'Talk_A' else 0.022
            x = w * u
            top_z = 1.097 - 0.004 * (u * u)
            bot_z = 1.084 + 0.008 * (u * u)
            z = bot_z + (top_z - bot_z) * ((v + 1.0) * 0.5)
            return (x, head_front_y(x, z) - 0.0036, z)
        x = 0.008 * u
        z = 1.096 + 0.002 * v
        return (x, head_front_y(x, z) + 0.020, z)

    def make_morph_patch(name, fn, mat):
        obj = build_front_grid_mesh(name, NU, NV, lambda u, v: fn(u, v, 'Basis'), mat)
        obj.shape_key_add(name='Basis', from_mix=False)
        for m in ('Talk_A', 'Talk_O', 'Smile_Open', 'Sad'):
            sk = obj.shape_key_add(name=m, from_mix=False)
            idx = 0
            for j in range(NV + 1):
                vv = -1.0 + 2.0 * (j / NV)
                for i in range(NU + 1):
                    uu = -1.0 + 2.0 * (i / NU)
                    sk.data[idx].co = fn(uu, vv, m)
                    idx += 1
        add_part(morph_parts, obj, "Head")

    make_morph_patch("Mouth_Cavity", eval_cavity, mat_mouth)
    make_morph_patch("Mouth_Teeth", eval_teeth, mat_teeth)
    make_morph_patch("Mouth_Tongue", eval_tongue, mat_tongue)

    # 7. Kumis tipis halus opsional (Satrio)
    if has_mustache:
        m_st = make_mat("Mustache", 0.16, 0.13, 0.12, roughness=0.92)
        for s, sg in (("L", 1), ("R", -1)):
            st_pts = [
                (sg * 0.005, head_front_y(sg * 0.005, 1.132) - 0.003, 1.132, 0.8),
                (sg * 0.020, head_front_y(sg * 0.020, 1.130) - 0.003, 1.130, 0.9),
                (sg * 0.036, head_front_y(sg * 0.036, 1.124) - 0.003, 1.124, 0.45),
            ]
            st = add_nurbs_tube(f"Mustache_{s}", st_pts, 0.0034, m_st, res_u=6, bevel_res=2)
            add_part(body_parts, st, "Head")


def build_short_hair(parts, mat_hair, messy=True):
    # Massa atas & belakang halus
    crown = add_sphere("HairCrown", (0.0, 0.015, 1.225), 1.0,
                       scale=(0.162, 0.156, 0.125), mat=mat_hair, segs=26, rings=16)
    add_part(parts, crown, "Head")
    back = add_sphere("HairBack", (0.0, 0.056, 1.170), 1.0,
                      scale=(0.148, 0.110, 0.112), mat=mat_hair, segs=22, rings=14)
    add_part(parts, back, "Head")

    # Poni & rambut samping dari kurva NURBS halus (tidak lagi bulat terpisah)
    sweeps = [
        [(-0.148, -0.005, 1.225, 0.9), (-0.115, -0.088, 1.268, 1.15), (-0.035, -0.126, 1.264, 1.2), (0.065, -0.115, 1.278, 0.95)],
        [(-0.085, -0.105, 1.292, 1.0), (-0.005, -0.130, 1.280, 1.25), (0.085, -0.108, 1.274, 1.15), (0.142, -0.025, 1.235, 0.85)],
    ]
    if messy:
        sweeps.append([(-0.055, -0.118, 1.272, 0.85), (-0.018, -0.134, 1.254, 0.9), (0.018, -0.132, 1.256, 0.72)])
        sweeps.append([(0.028, -0.128, 1.274, 0.82), (0.072, -0.116, 1.254, 0.86), (0.112, -0.088, 1.242, 0.65)])
    for i, pts in enumerate(sweeps):
        add_part(parts, add_nurbs_tube(f"HairSweep_{i}", pts, 0.036, mat_hair), "Head")

    # Pelipis rapi kiri/kanan
    for s, sg in (("L", 1), ("R", -1)):
        sb = add_nurbs_tube(f"SideHair_{s}", [
            (sg * 0.140, 0.005, 1.255, 0.9),
            (sg * 0.146, -0.018, 1.205, 0.78),
            (sg * 0.142, -0.010, 1.168, 0.55),
        ], 0.024, mat_hair, res_u=6, bevel_res=3)
        add_part(parts, sb, "Head")


def build_long_hair(parts, mat_hair):
    """Rambut sebahu halus seperti karakter wanita di video referensi."""
    crown = add_sphere("HairTop", (0.0, 0.014, 1.228), 1.0,
                       scale=(0.166, 0.158, 0.126), mat=mat_hair, segs=26, rings=16)
    add_part(parts, crown, "Head")

    # Tirai rambut belakang melengkung keluar halus di bahu
    curtain_slices = [
        (0.965, 0.192, 0.142, 0.055),
        (1.030, 0.172, 0.138, 0.048),
        (1.120, 0.162, 0.142, 0.036),
        (1.220, 0.164, 0.152, 0.018),
    ]
    curt = add_open_loft_shell("HairCurtain", curtain_slices, 0.028, mat_hair,
                               gap_rad=0.92, segs=28)
    add_part(parts, curt, "Head")

    # Belah tengah depan & untai sebahu kiri/kanan
    for s, sg in (("L", 1), ("R", -1)):
        front = add_nurbs_tube(f"HairPart_{s}", [
            (sg * 0.012, -0.108, 1.320, 0.8),
            (sg * 0.088, -0.114, 1.278, 1.18),
            (sg * 0.148, -0.052, 1.190, 1.15),
            (sg * 0.158, -0.036, 1.070, 1.02),
            (sg * 0.154, -0.042, 0.975, 0.78),
        ], 0.034, mat_hair, res_u=12, bevel_res=4)
        add_part(parts, front, "Head")

        # Anting emas mungil
        m_gold = make_mat(f"Earring_{s}", 0.92, 0.76, 0.25, roughness=0.25, metallic=0.85)
        ring = add_torus(f"Earring_{s}", (sg * 0.156, -0.002, 1.132), 0.012, 0.0032,
                         m_gold, rot=(0, math.radians(90), 0), major_seg=14, minor_seg=6)
        add_part(parts, ring, "Head")


def build_baseball_cap(parts, mat_cap, mat_hair):
    # Sisi rambut pendek di bawah topi
    back_hair = add_sphere("HairBackCap", (0.0, 0.048, 1.175), 1.0,
                           scale=(0.148, 0.108, 0.104), mat=mat_hair, segs=20, rings=12)
    add_part(parts, back_hair, "Head")
    for s, sg in (("L", 1), ("R", -1)):
        sb = add_nurbs_tube(f"SideHairCap_{s}", [
            (sg * 0.142, 0.002, 1.225, 0.8),
            (sg * 0.145, -0.015, 1.178, 0.55),
        ], 0.020, mat_hair, res_u=5, bevel_res=2)
        add_part(parts, sb, "Head")

    # Kubah topi
    cap = add_sphere("CapCrown", (0.0, 0.008, 1.246), 1.0,
                     scale=(0.165, 0.160, 0.108), mat=mat_cap, segs=26, rings=14)
    add_part(parts, cap, "Head")
    btn = add_sphere("CapBtn", (0.0, 0.008, 1.356), 0.013, scale=(1.0, 1.0, 0.55),
                     mat=mat_cap, segs=10, rings=6)
    add_part(parts, btn, "Head")

    # Visor / moncong depan melengkung nyata (bukan papan datar!)
    bm = bmesh.new()
    nu, nv = 14, 6
    top_g, bot_g = [], []
    for j in range(nv + 1):
        t = j / nv  # 0 pangkal dahi -> 1 ujung visor
        row_t, row_b = [], []
        for i in range(nu + 1):
            u = -1.0 + 2.0 * (i / nu)
            w = 0.128 * (1.0 - 0.16 * t)
            x = w * u
            y = -0.105 - (0.148 * t * (1.0 - 0.25 * u * u))
            z_curve = 1.236 - 0.026 * (u * u) - 0.014 * t
            row_t.append(bm.verts.new((x, y, z_curve + 0.0055)))
            row_b.append(bm.verts.new((x, y, z_curve - 0.0055)))
        top_g.append(row_t)
        bot_g.append(row_b)

    for j in range(nv):
        for i in range(nu):
            bm.faces.new((top_g[j][i], top_g[j][i + 1], top_g[j + 1][i + 1], top_g[j + 1][i]))
            bm.faces.new((bot_g[j][i], bot_g[j + 1][i], bot_g[j + 1][i + 1], bot_g[j][i + 1]))
    for i in range(nu):
        bm.faces.new((top_g[-1][i], bot_g[-1][i], bot_g[-1][i + 1], top_g[-1][i + 1]))
        bm.faces.new((top_g[0][i], top_g[0][i + 1], bot_g[0][i + 1], bot_g[0][i]))
    for j in range(nv):
        bm.faces.new((top_g[j][0], bot_g[j][0], bot_g[j + 1][0], top_g[j + 1][0]))
        bm.faces.new((top_g[j][-1], top_g[j + 1][-1], bot_g[j + 1][-1], bot_g[j][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("CapBrim")
    bm.to_mesh(mesh)
    bm.free()
    brim = bpy.data.objects.new("CapBrim", mesh)
    bpy.context.scene.collection.objects.link(brim)
    brim.data.materials.append(mat_cap)
    set_smooth(brim, True)
    add_part(parts, brim, "Head")


def build_glasses(parts, mat_frame):
    mat_lens = make_mat("GlassLens", 0.80, 0.89, 0.96, roughness=0.06, metallic=0.05,
                        alpha=0.22, double_sided=True)
    ez = 1.196
    for s, sg in (("L", 1), ("R", -1)):
        ex = sg * 0.056
        fy = head_front_y(ex, ez) - 0.022
        rim = add_torus(f"GlassRim_{s}", (ex, fy, ez), 0.036, 0.0046,
                        mat_frame, rot=(math.radians(90), 0, 0),
                        major_seg=24, minor_seg=8, scale=(1.10, 0.92, 1.0))
        add_part(parts, rim, "Head")
        lens = add_sphere(f"GlassLens_{s}", (ex, fy + 0.001, ez), 0.034,
                          scale=(1.06, 0.05, 0.88), mat=mat_lens, segs=18, rings=10)
        add_part(parts, lens, "Head")
        arm = add_nurbs_tube(f"GlassArm_{s}", [
            (ex + sg * 0.038, fy + 0.002, ez + 0.004, 1.0),
            (sg * 0.140, -0.055, ez + 0.004, 1.0),
            (sg * 0.152, 0.012, ez - 0.006, 0.9),
        ], 0.0038, mat_frame, res_u=6, bevel_res=2)
        add_part(parts, arm, "Head")

    by = head_front_y(0.0, ez) - 0.022
    bridge = add_limb("GlassBridge", (-0.018, by, ez + 0.004), (0.018, by, ez + 0.004),
                      0.0038, 0.0038, mat_frame, segs=10)
    add_part(parts, bridge, "Head")


# ============================================================
# TANGAN BERJARI JELAS & SEPATU RAPI
# ============================================================

def build_hand_with_fingers(parts, side, sg, p_elbow, p_wrist, mat_skin):
    bone = f"{side}_Hand"
    u_down = (p_wrist - p_elbow).normalized()
    v_f = Vector((0.0, -1.0, 0.0))
    u_fwd = (v_f - u_down * v_f.dot(u_down)).normalized()
    u_in = (sg * u_down.cross(u_fwd)).normalized()  # selalu mengarah ke sisi paha

    # Pergelangan & telapak bulat pipih
    add_part(parts, add_sphere(f"Wrist_{side}", p_wrist, 0.026, mat=mat_skin, segs=12, rings=8), bone)
    palm_c = p_wrist + u_down * 0.040
    palm = add_sphere(f"Palm_{side}", palm_c, 0.036, scale=(0.86, 1.05, 1.18), mat=mat_skin, segs=16, rings=10)
    add_part(parts, palm, bone)

    # Ibu jari mengarah ke depan (-Y)
    t0 = p_wrist + u_down * 0.026 + u_fwd * 0.024 + u_in * 0.006
    t1 = t0 + u_down * 0.024 + u_fwd * 0.017 + u_in * 0.008
    t2 = t1 + u_down * 0.019 + u_fwd * 0.007 + u_in * 0.007
    add_part(parts, add_limb(f"Thumb1_{side}", t0, t1, 0.0110, 0.0098, mat_skin, segs=10), bone)
    add_part(parts, add_limb(f"Thumb2_{side}", t1, t2, 0.0095, 0.0082, mat_skin, segs=10), bone)
    add_part(parts, add_sphere(f"ThumbTip_{side}", t2, 0.0082, mat=mat_skin, segs=10, rings=6), bone)

    # 4 jari jelas (telunjuk, tengah, manis, kelingking)
    specs = [
        ("Idx", +0.023, 0.046, 0.0088),
        ("Mid", +0.008, 0.052, 0.0092),
        ("Rng", -0.008, 0.047, 0.0086),
        ("Pnk", -0.023, 0.037, 0.0076),
    ]
    for fn, f_fwd, flen, frad in specs:
        f0 = p_wrist + u_down * 0.066 + u_fwd * f_fwd
        f1 = f0 + u_down * (flen * 0.56) + u_in * 0.005
        f2 = f1 + u_down * (flen * 0.44) + u_in * 0.012
        add_part(parts, add_limb(f"{fn}1_{side}", f0, f1, frad, frad * 0.88, mat_skin, segs=10), bone)
        add_part(parts, add_limb(f"{fn}2_{side}", f1, f2, frad * 0.86, frad * 0.72, mat_skin, segs=10), bone)
        add_part(parts, add_sphere(f"{fn}Tip_{side}", f2, frad * 0.72, mat=mat_skin, segs=8, rings=6), bone)


def build_sneaker(parts, side, sg, mat_upper, mat_sole, mat_accent=None):
    bone = f"{side}_Foot"
    x = sg * 0.094
    sol = add_sphere(f"Sole_{side}", (x, -0.046, 0.014), 0.050,
                     scale=(0.90, 1.98, 0.28), mat=mat_sole, segs=18, rings=10)
    add_part(parts, sol, bone)
    up = add_sphere(f"Shoe_{side}", (x, -0.042, 0.046), 0.048,
                    scale=(0.86, 1.86, 0.66), mat=mat_upper, segs=18, rings=10)
    add_part(parts, up, bone)
    col = add_torus(f"ShoeCol_{side}", (x, -0.004, 0.072), 0.036, 0.010,
                    mat_upper, major_seg=16, minor_seg=8, scale=(1.0, 1.18, 0.9))
    add_part(parts, col, bone)
    if mat_accent:
        acc = add_box(f"ShoeAcc_{side}", (x + sign_val(sg) * 0.040, -0.046, 0.040),
                      (0.008, 0.068, 0.015), mat_accent, smooth=True)
        add_part(parts, acc, bone)


def sign_val(sg):
    return sg


# ============================================================
# ARMATURE, PEMBOBOTAN & EXPORT GLB
# ============================================================

def build_armature(name):
    arm_data = bpy.data.armatures.new(f"{name}_Armature")
    arm_obj = bpy.data.objects.new(f"{name}_Skeleton", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    bones = {
        'Root':       ((0, 0, 0.00),         (0, 0, 0.12),          None),
        'Hips':       ((0, 0, 0.56),         (0, 0, 0.66),          'Root'),
        'Spine':      ((0, 0, 0.66),         (0, 0, 0.81),          'Hips'),
        'Chest':      ((0, 0, 0.81),         (0, 0, 0.96),          'Spine'),
        'Neck':       ((0, 0, 0.96),         (0, 0, 1.07),          'Chest'),
        'Head':       ((0, 0, 1.07),         (0, 0, 1.32),          'Neck'),

        'L_Shoulder': ((0.06, 0, 0.93),      (0.168, 0, 0.93),      'Chest'),
        'L_UpperArm': ((0.168, 0, 0.93),     (0.285, 0.01, 0.77),   'L_Shoulder'),
        'L_Forearm':  ((0.285, 0.01, 0.77),  (0.375, -0.02, 0.61),  'L_UpperArm'),
        'L_Hand':     ((0.375, -0.02, 0.61), (0.415, -0.03, 0.52),  'L_Forearm'),

        'R_Shoulder': ((-0.06, 0, 0.93),     (-0.168, 0, 0.93),     'Chest'),
        'R_UpperArm': ((-0.168, 0, 0.93),    (-0.285, 0.01, 0.77),  'R_Shoulder'),
        'R_Forearm':  ((-0.285, 0.01, 0.77), (-0.375, -0.02, 0.61), 'R_UpperArm'),
        'R_Hand':     ((-0.375, -0.02, 0.61), (-0.415, -0.03, 0.52),'R_Forearm'),

        'L_Thigh':    ((0.094, 0, 0.56),     (0.094, 0, 0.30),      'Hips'),
        'L_Calf':     ((0.094, 0, 0.30),     (0.094, 0, 0.078),     'L_Thigh'),
        'L_Foot':     ((0.094, 0, 0.078),    (0.094, -0.125, 0.02), 'L_Calf'),

        'R_Thigh':    ((-0.094, 0, 0.56),    (-0.094, 0, 0.30),     'Hips'),
        'R_Calf':     ((-0.094, 0, 0.30),    (-0.094, 0, 0.078),    'R_Thigh'),
        'R_Foot':     ((-0.094, 0, 0.078),   (-0.094, -0.125, 0.02),'R_Calf'),
    }

    eb = arm_data.edit_bones
    for bname, (head, tail, _) in bones.items():
        b = eb.new(bname)
        b.head = head
        b.tail = tail
    for bname, (_, _, pname) in bones.items():
        if pname:
            eb[bname].parent = eb[pname]

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def assign_vertex_group(obj, bone_name):
    vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')


def finalize_and_export(name, body_parts, morph_parts, arm_obj, output_dir):
    # 1. Pembobotan deterministik pada body parts lalu join jadi satu mesh rapi
    for obj, bone_name in body_parts:
        if bone_name == "TORSO_BLEND":
            bpy.context.view_layer.update()
            vg_sp = obj.vertex_groups.new(name="Spine")
            vg_ch = obj.vertex_groups.new(name="Chest")
            mw = obj.matrix_world
            for v in obj.data.vertices:
                z = (mw @ v.co).z
                t = max(0.0, min(1.0, (z - 0.75) / 0.09))
                if t < 0.999:
                    vg_sp.add([v.index], 1.0 - t, 'REPLACE')
                if t > 0.001:
                    vg_ch.add([v.index], t, 'REPLACE')
        else:
            assign_vertex_group(obj, bone_name)

    bpy.ops.object.select_all(action='DESELECT')
    for obj, _ in body_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = body_parts[0][0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()

    body_mesh = bpy.context.view_layer.objects.active
    body_mesh.name = f"{name}_Body"
    body_mesh.parent = arm_obj
    mod_b = body_mesh.modifiers.new(name="Armature", type='ARMATURE')
    mod_b.object = arm_obj

    # 2. Biarkan mesh bermorph target (mulut, gigi, lidah, kelopak mata) terpisah agar Shape Keys utuh!
    export_objs = [arm_obj, body_mesh]
    for obj, bone_name in morph_parts:
        assign_vertex_group(obj, bone_name)
        obj.parent = arm_obj
        mod_m = obj.modifiers.new(name="Armature", type='ARMATURE')
        mod_m.object = arm_obj
        export_objs.append(obj)

    bpy.ops.object.select_all(action='DESELECT')
    for obj in export_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    export_path = os.path.join(output_dir, f"{name.lower()}.glb")
    bpy.ops.export_scene.gltf(
        filepath=export_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_skins=True,
        export_morph=True,
        export_def_bones=False,
    )
    size_kb = os.path.getsize(export_path) / 1024.0
    print(f"[OK] {export_path} ({size_kb:.1f} KB)")


# ============================================================
# PEMBANGUN SETIAP KARAKTER (SEMUA MATERIAL DIBUAT SETELAH clear_scene!)
# ============================================================

def build_character(cfg, output_dir):
    clear_scene()
    name = cfg['name']
    tw = cfg.get('torso_scale', 1.0)
    body_parts, morph_parts = [], []
    arm_obj = build_armature(name)

    mat_skin   = make_mat(f"{name}_Skin", *cfg['skin'], roughness=0.72)
    mat_hair   = make_mat(f"{name}_Hair", *cfg['hair'], roughness=0.82)
    mat_white  = make_mat(f"{name}_White", 0.96, 0.96, 0.95, roughness=0.42, double_sided=True)
    mat_iris   = make_mat(f"{name}_Iris", 0.16, 0.10, 0.08, roughness=0.18, double_sided=True)
    mat_inner  = make_mat(f"{name}_Inner", *cfg['inner'], roughness=0.86)
    mat_bottom = make_mat(f"{name}_Bottom", *cfg['bottom'], roughness=0.88)
    mat_shoe   = make_mat(f"{name}_Shoe", *cfg['shoe'], roughness=0.65)
    mat_sole   = make_mat(f"{name}_Sole", *cfg['sole'], roughness=0.80)
    mat_belt   = make_mat(f"{name}_Belt", 0.12, 0.09, 0.07, roughness=0.65)
    mat_metal  = make_mat(f"{name}_Metal", 0.78, 0.80, 0.82, roughness=0.28, metallic=0.88)

    # 1. Kepala, Wajah Ekspresif, Rambut / Topi / Kacamata
    build_face_with_expressions(
        body_parts, morph_parts, mat_skin, mat_hair, mat_white, mat_iris,
        has_mustache=cfg.get('has_mustache', False),
        smile_lift=cfg.get('smile_lift', 0.008)
    )
    if cfg.get('has_cap'):
        build_baseball_cap(body_parts, make_mat("BlackCap", *cfg['cap'], roughness=0.84), mat_hair)
    elif cfg.get('hair_style') == 'long':
        build_long_hair(body_parts, mat_hair)
    else:
        build_short_hair(body_parts, mat_hair, messy=cfg.get('messy_bangs', True))

    if cfg.get('has_glasses'):
        build_glasses(body_parts, make_mat("GlassesFrame", *cfg['glasses'], roughness=0.35))

    # 2. Leher mulus tersambung ke kerah
    neck = add_limb("Neck", (0, 0.0, 0.94), (0, 0.0, 1.075), 0.052, 0.045, mat_skin, segs=18)
    add_part(body_parts, neck, "Neck")

    # 3. Torso membulat lembut (gaya halus seperti video referensi)
    base_slices = [
        (0.585, 0.132 * tw, 0.096,  0.000),
        (0.640, 0.146 * tw, 0.110, -0.006),
        (0.735, 0.156 * tw, 0.120, -0.014),
        (0.845, 0.160 * tw, 0.114, -0.005),
        (0.935, 0.164 * tw, 0.098,  0.000),
        (0.972, 0.120 * tw, 0.080,  0.000),
        (0.990, 0.068 * tw, 0.064,  0.000),
    ]
    add_part(body_parts, add_torso_loft("Torso", base_slices, mat_inner, segs=30), "TORSO_BLEND")

    # Kerah kaus bulat terbuka rapi
    rib_col = add_torus("NeckRib", (0, -0.002, 0.986), 0.065 * tw, 0.012, mat_inner,
                        major_seg=24, minor_seg=10, scale=(1.08, 0.98, 1.0))
    add_part(body_parts, rib_col, "Chest")

    style = cfg['top_style']
    sleeve_mat = mat_inner

    if style == 'rijal_tee':
        m_patch = make_mat("ChestPatch", 0.27, 0.23, 0.17, roughness=0.90)
        patch = add_sphere("ChestPatch", (0.068, -0.120, 0.855), 0.025,
                           scale=(1.0, 0.16, 0.82), mat=m_patch, segs=14, rings=8)
        add_part(body_parts, patch, "Chest")

    elif style == 'syifa_crewneck':
        hem_slices = [(0.568, 0.145 * tw, 0.106, -0.002), (0.606, 0.150 * tw, 0.110, -0.003)]
        add_part(body_parts, add_open_loft_shell("CrewHem", hem_slices, 0.016, mat_inner,
                                                 gap_rad=0.0, segs=28), "Spine")

    elif style == 'satrio_ojol':
        m_green = make_mat("OjolGreen", 0.09, 0.59, 0.22, roughness=0.56)
        m_black = make_mat("OjolBlack", 0.07, 0.07, 0.08, roughness=0.66)
        m_grey  = make_mat("ReflGrey", 0.64, 0.67, 0.69, roughness=0.30, metallic=0.35)
        m_lime  = make_mat("ReflLime", 0.56, 0.88, 0.24, roughness=0.38, metallic=0.18)
        sleeve_mat = m_green

        j_slices = [(z, rx + 0.016, ry + 0.016, yo) for (z, rx, ry, yo) in base_slices[:-2]]
        add_part(body_parts, add_open_loft_shell("OjolJacket", j_slices, 0.017, m_green, gap_rad=0.35), "TORSO_BLEND")

        hem_s = [(0.575, 0.150, 0.112, 0.0), (0.606, 0.156, 0.117, -0.003)]
        add_part(body_parts, add_open_loft_shell("OjolHem", hem_s, 0.018, m_black, gap_rad=0.35), "Spine")

        col_s = [(0.960, 0.095, 0.088, 0.0), (1.018, 0.090, 0.084, 0.0)]
        add_part(body_parts, add_open_loft_shell("OjolCollar", col_s, 0.016, m_black, gap_rad=0.62, segs=22), "Chest")

        # Strip reflektif miring V lime + abu-abu
        lime_s = [(0.805, 0.180, 0.135, -0.007), (0.822, 0.180, 0.135, -0.007)]
        grey_s = [(0.823, 0.181, 0.136, -0.007), (0.842, 0.181, 0.136, -0.007)]
        add_part(body_parts, add_open_loft_shell("ReflLime", lime_s, 0.006, m_lime, gap_rad=0.36, dip_front=0.036), "Chest")
        add_part(body_parts, add_open_loft_shell("ReflGrey", grey_s, 0.006, m_grey, gap_rad=0.36, dip_front=0.036), "Chest")

        # Panel bahu hitam + garis abu-abu
        shg_s = [(0.908, 0.182, 0.124, -0.001), (0.924, 0.183, 0.122, 0.0)]
        shb_s = [(0.925, 0.183, 0.121, 0.0), (0.960, 0.172, 0.112, 0.0)]
        add_part(body_parts, add_open_loft_shell("ShGrey", shg_s, 0.006, m_grey, gap_rad=0.38), "Chest")
        add_part(body_parts, add_open_loft_shell("ShBlack", shb_s, 0.016, m_black, gap_rad=0.38), "Chest")

        # Saku vertikal tipis di dada kiri
        add_part(body_parts, add_box("ZipPocket", (0.072, -0.127, 0.875), (0.005, 0.006, 0.058), m_black), "Chest")

    elif style == 'akbar_flannel':
        m_plaid = make_plaid_mat("AkbarPlaid", output_dir)
        sleeve_mat = m_plaid
        f_slices = [(z, rx + 0.015, ry + 0.015, yo) for (z, rx, ry, yo) in base_slices[:-2]]
        add_part(body_parts, add_open_loft_shell("Flannel", f_slices, 0.014, m_plaid,
                                                 gap_rad=0.34, uv_scale=4.5), "TORSO_BLEND")
        col_s = [(0.965, 0.095, 0.088, 0.0), (1.008, 0.106, 0.096, 0.0)]
        add_part(body_parts, add_open_loft_shell("FlanCollar", col_s, 0.012, m_plaid,
                                                 gap_rad=0.64, segs=22, uv_scale=4.5), "Chest")
        # Deretan kancing kecil rapi di tepi bukaan kiri
        m_btn = make_mat("ButtonDark", 0.08, 0.09, 0.12, roughness=0.45)
        for bz in (0.64, 0.72, 0.80, 0.88):
            add_part(body_parts, add_sphere(f"Btn_{bz}", (0.056, -0.130, bz), 0.006,
                                            scale=(1.0, 0.45, 1.0), mat=m_btn, segs=10, rings=6),
                     "Chest" if bz >= 0.80 else "Spine")

    elif style == 'aldo_hoodie':
        m_navy = make_mat("NavyHoodie", 0.10, 0.14, 0.26, roughness=0.88)
        sleeve_mat = m_navy
        h_slices = [(z, rx + 0.017, ry + 0.017, yo) for (z, rx, ry, yo) in base_slices[:-2]]
        add_part(body_parts, add_open_loft_shell("Hoodie", h_slices, 0.017, m_navy, gap_rad=0.34), "TORSO_BLEND")
        hem_s = [(0.576, 0.150, 0.112, 0.0), (0.606, 0.157, 0.118, -0.003)]
        add_part(body_parts, add_open_loft_shell("HoodieHem", hem_s, 0.018, m_navy, gap_rad=0.34), "Spine")
        # Kupluk belakang berlipat santai
        hood = add_sphere("HoodBack", (0.0, 0.095, 0.992), 1.0,
                          scale=(0.118, 0.088, 0.068), mat=m_navy, segs=20, rings=12)
        add_part(body_parts, hood, "Chest")
        # Tali serut hoodie melengkung halus
        m_cord = make_mat("HoodieCord", 0.18, 0.20, 0.28, roughness=0.85)
        for s, sg in (("L", 1), ("R", -1)):
            cord = add_nurbs_tube(f"Cord_{s}", [
                (sg * 0.056, -0.072, 0.968, 1.0),
                (sg * 0.058, -0.112, 0.900, 1.0),
                (sg * 0.055, -0.126, 0.825, 0.95),
            ], 0.0046, m_cord, res_u=8, bevel_res=3)
            add_part(body_parts, cord, "Chest")

    # 4. Lengan mulus + Tangan berjari jelas
    for side, sg in (("L", 1), ("R", -1)):
        p_sh = Vector((sg * 0.168 * tw, 0.0, 0.930))
        p_el = Vector((sg * 0.285, 0.010, 0.770))
        p_wr = Vector((sg * 0.375, -0.020, 0.610))

        sh_mat = make_mat(f"ShCap_{side}", 0.07, 0.07, 0.08, roughness=0.66) if style == 'satrio_ojol' else sleeve_mat
        add_part(body_parts, add_sphere(f"Shoulder_{side}", p_sh, 0.058 * tw, mat=sh_mat, segs=16, rings=10), f"{side}_UpperArm")

        if cfg.get('short_sleeve'):
            p_sl = p_sh.lerp(p_el, 0.72)
            add_part(body_parts, add_limb(f"Sleeve_{side}", p_sh, p_sl, 0.058 * tw, 0.052 * tw, sleeve_mat), f"{side}_UpperArm")
            add_part(body_parts, add_limb(f"SleeveCuff_{side}", p_sh.lerp(p_el, 0.64), p_sl,
                                          0.056 * tw, 0.056 * tw, sleeve_mat), f"{side}_UpperArm")
            add_part(body_parts, add_limb(f"UpArm_{side}", p_sl, p_el, 0.036, 0.033, mat_skin), f"{side}_UpperArm")
            add_part(body_parts, add_sphere(f"Elbow_{side}", p_el, 0.033, mat=mat_skin, segs=12, rings=8), f"{side}_UpperArm")
            add_part(body_parts, add_limb(f"ForeArm_{side}", p_el, p_wr, 0.032, 0.026, mat_skin), f"{side}_Forearm")
        else:
            uv = 4.5 if style == 'akbar_flannel' else None
            add_part(body_parts, add_limb(f"UpArm_{side}", p_sh, p_el, 0.054 * tw, 0.048 * tw,
                                          sleeve_mat, uv_scale=uv), f"{side}_UpperArm")
            add_part(body_parts, add_sphere(f"Elbow_{side}", p_el, 0.046 * tw, mat=sleeve_mat,
                                            segs=14, rings=8), f"{side}_UpperArm")
            add_part(body_parts, add_limb(f"ForeArm_{side}", p_el, p_wr, 0.046 * tw, 0.037 * tw,
                                          sleeve_mat, uv_scale=uv), f"{side}_Forearm")
            if style == 'satrio_ojol':
                m_blk = make_mat(f"CuffBlk_{side}", 0.07, 0.07, 0.08, roughness=0.66)
                m_gry = make_mat(f"ArmRefl_{side}", 0.64, 0.67, 0.69, roughness=0.30, metallic=0.35)
                add_part(body_parts, add_limb(f"ArmRefl_{side}", p_sh.lerp(p_el, 0.42), p_sh.lerp(p_el, 0.56),
                                              0.054, 0.053, m_gry), f"{side}_UpperArm")
                add_part(body_parts, add_limb(f"ArmCuff_{side}", p_el.lerp(p_wr, 0.84), p_wr,
                                              0.040, 0.037, m_blk), f"{side}_Forearm")
            else:
                add_part(body_parts, add_limb(f"ArmCuff_{side}", p_el.lerp(p_wr, 0.84), p_wr,
                                              0.040 * tw, 0.037 * tw, sleeve_mat, uv_scale=uv), f"{side}_Forearm")

        build_hand_with_fingers(body_parts, side, sg, p_el, p_wr, mat_skin)

    # 5. Pinggul, Ikat Pinggang, Kaki & Sneakers
    pelvis = add_sphere("Pelvis", (0, 0.0, 0.565), 1.0,
                        scale=(0.148 * tw, 0.106, 0.088), mat=mat_bottom, segs=24, rings=12)
    add_part(body_parts, pelvis, "Hips")

    if not cfg.get('shorts'):
        # Sabuk + gesper logam seperti di video referensi
        belt_s = [(0.592, 0.148 * tw, 0.108, -0.004), (0.620, 0.148 * tw, 0.108, -0.004)]
        add_part(body_parts, add_open_loft_shell("Belt", belt_s, 0.012, mat_belt, gap_rad=0.0, segs=26), "Hips")
        add_part(body_parts, add_box("Buckle", (0.0, -0.114, 0.606), (0.036, 0.010, 0.030), mat_metal), "Hips")

    for side, sg in (("L", 1), ("R", -1)):
        x = sg * 0.094
        if cfg.get('shorts'):
            add_part(body_parts, add_limb(f"Shorts_{side}", (x, 0, 0.565), (x, 0, 0.340),
                                          0.082, 0.074, mat_bottom), f"{side}_Thigh")
            add_part(body_parts, add_box(f"CargoPkt_{side}", (x + sg * 0.072, -0.004, 0.440),
                                         (0.022, 0.074, 0.088), mat_bottom), f"{side}_Thigh")
            add_part(body_parts, add_limb(f"Knee_{side}", (x, 0, 0.355), (x, 0, 0.285),
                                          0.048, 0.045, mat_skin), f"{side}_Thigh")
            add_part(body_parts, add_limb(f"CalfSkin_{side}", (x, 0, 0.295), (x, 0, 0.165),
                                          0.046, 0.039, mat_skin), f"{side}_Calf")
            add_part(body_parts, add_limb(f"Sock_{side}", (x, 0, 0.175), (x, 0, 0.072),
                                          0.041, 0.036, mat_white), f"{side}_Calf")
        else:
            add_part(body_parts, add_limb(f"Thigh_{side}", (x, 0, 0.565), (x, 0, 0.300),
                                          0.076 * tw, 0.064 * tw, mat_bottom), f"{side}_Thigh")
            add_part(body_parts, add_sphere(f"Knee_{side}", (x, 0, 0.300), 0.062 * tw,
                                            mat=mat_bottom, segs=14, rings=8), f"{side}_Thigh")
            add_part(body_parts, add_limb(f"Calf_{side}", (x, 0, 0.300), (x, 0, 0.075),
                                          0.062 * tw, 0.049 * tw, mat_bottom), f"{side}_Calf")

        m_acc = make_mat(f"ShoeAcc_{side}", *cfg['shoe_accent'], roughness=0.65) if cfg.get('shoe_accent') else None
        build_sneaker(body_parts, side, sg, mat_shoe, mat_sole, m_acc)

    finalize_and_export(name, body_parts, morph_parts, arm_obj, output_dir)


def build_satrio_helmet(output_dir):
    clear_scene()
    m_green = make_mat("HelmetGreen", 0.08, 0.58, 0.21, roughness=0.22, metallic=0.10)
    m_black = make_mat("HelmetTrim", 0.06, 0.06, 0.07, roughness=0.55)
    m_visor = make_mat("HelmetVisor", 0.08, 0.10, 0.12, roughness=0.06, metallic=0.18,
                       alpha=0.52, double_sided=True)

    parts = []
    parts.append(add_sphere("HelmetShell", (0, 0, 0.145), 0.162, scale=(1.02, 1.08, 0.96),
                            mat=m_green, segs=26, rings=16))
    parts.append(add_torus("HelmetTrim", (0, 0.008, 0.068), 0.156, 0.015, m_black,
                           major_seg=28, minor_seg=10, scale=(1.0, 1.06, 0.9)))

    # Visor bening menghadap tepat ke depan (-Y)
    bm = bmesh.new()
    segs = 22
    a0 = -math.pi * 0.5 - 1.12
    a1 = -math.pi * 0.5 + 1.12
    rings_o, rings_i = [], []
    for z, r in ((0.062, 0.172), (0.186, 0.164)):
        ro, ri = [], []
        for i in range(segs + 1):
            ang = a0 + (a1 - a0) * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            ro.append(bm.verts.new((r * ca, r * sa * 1.08, z)))
            ri.append(bm.verts.new(((r - 0.006) * ca, (r - 0.006) * sa * 1.08, z)))
        rings_o.append(ro)
        rings_i.append(ri)
    for i in range(segs):
        bm.faces.new((rings_o[0][i], rings_o[0][i + 1], rings_o[1][i + 1], rings_o[1][i]))
        bm.faces.new((rings_i[0][i + 1], rings_i[0][i], rings_i[1][i], rings_i[1][i + 1]))
        bm.faces.new((rings_o[0][i], rings_i[0][i], rings_i[0][i + 1], rings_o[0][i + 1]))
        bm.faces.new((rings_o[1][i], rings_o[1][i + 1], rings_i[1][i + 1], rings_i[1][i]))
    bm.faces.new((rings_o[0][0], rings_o[1][0], rings_i[1][0], rings_i[0][0]))
    bm.faces.new((rings_o[0][-1], rings_i[0][-1], rings_i[1][-1], rings_o[1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    vm = bpy.data.meshes.new("HelmetVisor")
    bm.to_mesh(vm)
    bm.free()
    visor = bpy.data.objects.new("HelmetVisor", vm)
    bpy.context.scene.collection.objects.link(visor)
    visor.data.materials.append(m_visor)
    set_smooth(visor, True)
    parts.append(visor)

    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = "Satrio_Helmet"

    export_path = os.path.join(output_dir, "satrio_helmet.glb")
    bpy.ops.export_scene.gltf(
        filepath=export_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
    )
    print(f"[OK] {export_path} ({os.path.getsize(export_path) / 1024.0:.1f} KB)")


def main():
    output_dir = os.path.dirname(os.path.abspath(__file__)) or os.getcwd()

    configs = [
        # 1. RIJAL — Kaus khaki/olive + patch dada, celana kargo pendek, kaus kaki putih, sneakers taupe
        {
            'name': 'Rijal',
            'skin': (0.84, 0.65, 0.51),
            'hair': (0.09, 0.09, 0.10),
            'messy_bangs': True,
            'smile_lift': 0.009,
            'torso_scale': 1.03,
            'top_style': 'rijal_tee',
            'short_sleeve': True,
            'shorts': True,
            'inner': (0.58, 0.56, 0.43),
            'bottom': (0.21, 0.21, 0.23),
            'shoe': (0.52, 0.48, 0.42),
            'sole': (0.29, 0.27, 0.25),
        },
        # 2. SATRIO — Tema ojol: jaket hijau-hitam + strip V reflektif, kaus hitam, jeans gelap, kumis tipis
        {
            'name': 'Satrio',
            'skin': (0.80, 0.61, 0.47),
            'hair': (0.07, 0.07, 0.08),
            'messy_bangs': True,
            'has_mustache': True,
            'smile_lift': 0.006,
            'torso_scale': 0.99,
            'top_style': 'satrio_ojol',
            'inner': (0.07, 0.07, 0.08),
            'bottom': (0.11, 0.14, 0.21),
            'shoe': (0.07, 0.07, 0.08),
            'sole': (0.13, 0.13, 0.14),
        },
        # 3. AKBAR — Topi baseball melengkung, flanel kotak-kotak biru terbuka, kaus putih, jeans biru
        {
            'name': 'Akbar',
            'skin': (0.82, 0.62, 0.48),
            'hair': (0.08, 0.08, 0.09),
            'has_cap': True,
            'cap': (0.07, 0.07, 0.08),
            'smile_lift': 0.011,
            'torso_scale': 0.99,
            'top_style': 'akbar_flannel',
            'inner': (0.94, 0.94, 0.94),
            'bottom': (0.12, 0.18, 0.30),
            'shoe': (0.94, 0.94, 0.93),
            'sole': (0.80, 0.79, 0.76),
            'shoe_accent': (0.08, 0.08, 0.09),
        },
        # 4. SYIFA — Rambut sebahu + anting mungil, crewneck sage green, celana krem, sneakers putih
        {
            'name': 'Syifa',
            'skin': (0.88, 0.72, 0.60),
            'hair': (0.06, 0.06, 0.07),
            'hair_style': 'long',
            'smile_lift': 0.009,
            'torso_scale': 0.91,
            'top_style': 'syifa_crewneck',
            'inner': (0.46, 0.58, 0.48),
            'bottom': (0.76, 0.69, 0.58),
            'shoe': (0.95, 0.95, 0.94),
            'sole': (0.86, 0.85, 0.82),
        },
        # 5. ALDO — Kacamata lensa bening, hoodie navy bertali & kupluk, kaus abu-abu, celana gelap
        {
            'name': 'Aldo',
            'skin': (0.83, 0.64, 0.51),
            'hair': (0.07, 0.07, 0.08),
            'has_glasses': True,
            'glasses': (0.07, 0.06, 0.06),
            'smile_lift': 0.005,
            'torso_scale': 1.02,
            'top_style': 'aldo_hoodie',
            'inner': (0.50, 0.52, 0.54),
            'bottom': (0.16, 0.17, 0.19),
            'shoe': (0.12, 0.13, 0.18),
            'sole': (0.42, 0.42, 0.44),
        },
    ]

    for cfg in configs:
        build_character(cfg, output_dir)

    build_satrio_helmet(output_dir)

    tex_dir = os.path.join(output_dir, "_tex")
    if os.path.isdir(tex_dir):
        shutil.rmtree(tex_dir, ignore_errors=True)

    print("Selesai mengekspor seluruh file .glb!")


if __name__ == "__main__":
    main()
