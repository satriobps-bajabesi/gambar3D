import array
import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector

# ============================================================
# UTILITAS KANVAS TEKSTUR PURE-PYTHON (FLANEL AKBAR)
# ============================================================

def rgba(col):
    if len(col) == 4:
        return (float(col[0]), float(col[1]), float(col[2]), float(col[3]))
    return (float(col[0]), float(col[1]), float(col[2]), 1.0)


class Canvas:
    def __init__(self, w, h, bg=(1.0, 1.0, 1.0, 1.0)):
        self.w = int(w)
        self.h = int(h)
        c = rgba(bg)
        self.buf = [c[0], c[1], c[2], c[3]] * (self.w * self.h)

    def fill_rect(self, x0, y0, x1, y1, color):
        c = rgba(color)
        ix0 = max(0, min(self.w, int(x0)))
        ix1 = max(0, min(self.w, int(x1)))
        iy0 = max(0, min(self.h, int(y0)))
        iy1 = max(0, min(self.h, int(y1)))
        if ix1 <= ix0 or iy1 <= iy0:
            return
        span = ix1 - ix0
        row = [c[0], c[1], c[2], c[3]] * span
        for y in range(iy0, iy1):
            base = (y * self.w + ix0) * 4
            self.buf[base:base + span * 4] = row

    def to_image_mat(self, name, output_dir, roughness=0.78, metallic=0.0):
        img = bpy.data.images.new(name=f"{name}_Img", width=self.w, height=self.h, alpha=True)
        img.colorspace_settings.name = 'sRGB'
        row_len = self.w * 4
        flipped = array.array('f')
        for r in range(self.h - 1, -1, -1):
            flipped.extend(self.buf[r * row_len:(r + 1) * row_len])
        img.pixels.foreach_set(flipped)

        tex_dir = os.path.join(output_dir, "_char_tex")
        os.makedirs(tex_dir, exist_ok=True)
        tex_path = os.path.join(tex_dir, f"{name}.png")
        img.filepath_raw = tex_path
        img.file_format = 'PNG'
        img.save()
        img.pack()

        mat = bpy.data.materials.new(name=name)
        if mat.node_tree is None:
            mat.use_nodes = True
        nt = mat.node_tree
        bsdf = get_bsdf(mat)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        return mat


def tex_flannel_blue(name, output_dir):
    cv = Canvas(256, 256, (0.14, 0.25, 0.44))
    for i in range(0, 256, 64):
        cv.fill_rect(i, 0, i + 26, 256, (0.08, 0.14, 0.26, 1.0))
        cv.fill_rect(0, i, 256, i + 26, (0.08, 0.14, 0.26, 1.0))
        cv.fill_rect(i + 26, 0, i + 32, 256, (0.48, 0.64, 0.80, 1.0))
        cv.fill_rect(0, i + 26, 256, i + 32, (0.48, 0.64, 0.80, 1.0))
        cv.fill_rect(i + 48, 0, i + 54, 256, (0.86, 0.89, 0.94, 1.0))
        cv.fill_rect(0, i + 48, 256, i + 54, (0.86, 0.89, 0.94, 1.0))
    return cv.to_image_mat(name, output_dir, roughness=0.88)


# ============================================================
# UTILITAS SCENE, MATERIAL & GEOMETRI (BLENDER 3.x / 4.x / 5.0)
# ============================================================

def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for blk in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.armatures,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.cameras,
        bpy.data.lights,
    ):
        for item in list(blk):
            blk.remove(item)


def get_bsdf(mat):
    for node in mat.node_tree.nodes:
        if node.type == 'BSDF_PRINCIPLED':
            return node
    return None


def make_mat(name, r, g, b, roughness=0.68, metallic=0.0, alpha=1.0,
             clearcoat=0.0, double_sided=False):
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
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
            if hasattr(mat, 'surface_render_method'):
                mat.surface_render_method = 'BLENDED'
        if clearcoat > 0.0:
            for cn in ("Coat Weight", "Clearcoat"):
                if cn in bsdf.inputs:
                    bsdf.inputs[cn].default_value = clearcoat
                    break
    if double_sided and hasattr(mat, 'use_backface_culling'):
        mat.use_backface_culling = False
    return mat


def set_smooth(obj, smooth=True):
    for p in obj.data.polygons:
        p.use_smooth = smooth


def ensure_box_uv(obj, scale=2.2):
    bpy.context.view_layer.update()
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    mw = obj.matrix_world
    rmw = mw.to_3x3()
    for f in bm.faces:
        wn = (rmw @ f.normal).normalized()
        ax, ay, az = abs(wn.x), abs(wn.y), abs(wn.z)
        for lp in f.loops:
            co = mw @ lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                lp[uv_layer].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def tag_weight(obj, bone_name):
    """Tandai vertex group tunggal 1.0 sebelum digabung ke mesh karakter."""
    vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
    idxs = [v.index for v in obj.data.vertices]
    if idxs:
        vg.add(idxs, 1.0, 'REPLACE')
    return obj


def add_box(name, loc, dims, mat, bone=None, rot=(0, 0, 0), bevel=0.0, uv_scale=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0.0:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type='OFFSET',
                        segments=2, profile=0.55, affect='EDGES', clamp_overlap=True)
        bm.to_mesh(obj.data)
        bm.free()
        set_smooth(obj, True)
    obj.data.materials.append(mat)
    if uv_scale is not None:
        ensure_box_uv(obj, uv_scale)
    if bone:
        tag_weight(obj, bone)
    return obj


def add_cyl(name, loc, r1, depth, mat, bone=None, verts=24, rot=(0, 0, 0), r2=None, uv_scale=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r1, depth=depth,
                                            location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2,
                                        depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    if uv_scale is not None:
        ensure_box_uv(obj, uv_scale)
    if bone:
        tag_weight(obj, bone)
    return obj


def add_pipe(name, p1, p2, r1, r2, mat, bone=None, verts=20):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = max(1e-4, diff.length)
    obj = add_cyl(name, (0, 0, 0), r1, length, mat, bone=bone, verts=verts, r2=r2)
    obj.location = (v1 + v2) * 0.5
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())
    return obj


def add_sphere(name, loc, radius, scale=(1, 1, 1), mat=None, bone=None,
               segs=22, rings=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius,
                                         location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    if bone:
        tag_weight(obj, bone)
    return obj


def add_torus(name, loc, maj_r, min_r, mat, bone=None, rot=(0, 0, 0),
              maj=24, min_s=12, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=maj, minor_segments=min_s,
        major_radius=maj_r, minor_radius=min_r,
        location=loc, rotation=rot,
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    if bone:
        tag_weight(obj, bone)
    return obj


# ============================================================
# RIGGING ARMATURE & EXPORT GLB
# ============================================================

def build_armature(name, s=1.0):
    arm_data = bpy.data.armatures.new(name=f"{name}_ArmData")
    arm_obj = bpy.data.objects.new(name=f"{name}_Armature", object_data=arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones
    defs = [
        ("Root",       (0.0, 0.0, 0.00),         (0.0, 0.0, 0.14 * s),     None),
        ("Hips",       (0.0, 0.0, 0.84 * s),     (0.0, 0.0, 0.96 * s),     "Root"),
        ("Spine",      (0.0, 0.0, 0.96 * s),     (0.0, 0.0, 1.15 * s),     "Hips"),
        ("Chest",      (0.0, 0.0, 1.15 * s),     (0.0, 0.0, 1.35 * s),     "Spine"),
        ("Neck",       (0.0, 0.0, 1.35 * s),     (0.0, 0.0, 1.43 * s),     "Chest"),
        ("Head",       (0.0, 0.0, 1.43 * s),     (0.0, 0.0, 1.72 * s),     "Neck"),
        ("Shoulder_L", (0.08 * s, 0.0, 1.30 * s), (0.21 * s, 0.0, 1.29 * s), "Chest"),
        ("UpperArm_L", (0.21 * s, 0.0, 1.29 * s), (0.25 * s, 0.0, 1.04 * s), "Shoulder_L"),
        ("LowerArm_L", (0.25 * s, 0.0, 1.04 * s), (0.27 * s, 0.0, 0.80 * s), "UpperArm_L"),
        ("Hand_L",     (0.27 * s, 0.0, 0.80 * s), (0.27 * s, 0.0, 0.70 * s), "LowerArm_L"),
        ("Shoulder_R", (-0.08 * s, 0.0, 1.30 * s), (-0.21 * s, 0.0, 1.29 * s), "Chest"),
        ("UpperArm_R", (-0.21 * s, 0.0, 1.29 * s), (-0.25 * s, 0.0, 1.04 * s), "Shoulder_R"),
        ("LowerArm_R", (-0.25 * s, 0.0, 1.04 * s), (-0.27 * s, 0.0, 0.80 * s), "UpperArm_R"),
        ("Hand_R",     (-0.27 * s, 0.0, 0.80 * s), (-0.27 * s, 0.0, 0.70 * s), "LowerArm_R"),
        ("Thigh_L",    (0.10 * s, 0.0, 0.84 * s), (0.10 * s, 0.0, 0.45 * s), "Hips"),
        ("Shin_L",     (0.10 * s, 0.0, 0.45 * s), (0.10 * s, 0.0, 0.10 * s), "Thigh_L"),
        ("Foot_L",     (0.10 * s, 0.0, 0.10 * s), (0.10 * s, -0.14 * s, 0.04 * s), "Shin_L"),
        ("Thigh_R",    (-0.10 * s, 0.0, 0.84 * s), (-0.10 * s, 0.0, 0.45 * s), "Hips"),
        ("Shin_R",     (-0.10 * s, 0.0, 0.45 * s), (-0.10 * s, 0.0, 0.10 * s), "Thigh_R"),
        ("Foot_R",     (-0.10 * s, 0.0, 0.10 * s), (-0.10 * s, -0.14 * s, 0.04 * s), "Shin_R"),
    ]
    created = {}
    for bname, h, t, parent in defs:
        b = eb.new(bname)
        b.head = h
        b.tail = t
        if parent:
            b.parent = created[parent]
            b.use_connect = False
        created[bname] = b

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def finalize_and_export(output_dir, filename, mesh_parts, arm_obj=None):
    valid = [o for o in mesh_parts if o is not None]
    bpy.ops.object.select_all(action='DESELECT')
    for o in valid:
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = filename.replace(".glb", "")

    export_objs = [joined]
    if arm_obj is not None:
        joined.parent = arm_obj
        mod = joined.modifiers.new(name="Armature", type='ARMATURE')
        mod.object = arm_obj
        export_objs.append(arm_obj)

    bpy.ops.object.select_all(action='DESELECT')
    for o in export_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = export_objs[-1]

    path = os.path.join(output_dir, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_skins=(arm_obj is not None),
        export_def_bones=(arm_obj is not None),
    )
    sz = os.path.getsize(path)
    assert sz > 0, f"File kosong: {path}"
    print(f"[OK] {filename} ({sz / 1024.0:.1f} KB)")


# ============================================================
# KOMPONEN WAJAH & TUBUH KARTOON 3D (HADAP -Y -> GLTF +Z)
# ============================================================

def build_face(parts, head_c, s, m_skin, m_hair):
    m_sclera = make_mat("EyeWhite", 0.96, 0.96, 0.95, roughness=0.20)
    m_iris = make_mat("EyeIris", 0.14, 0.09, 0.06, roughness=0.14, clearcoat=0.6)
    m_glint = make_mat("EyeGlint", 1.0, 1.0, 1.0, roughness=0.10)
    m_mouth = make_mat("MouthLine", 0.52, 0.24, 0.22, roughness=0.62)

    hx, hy, hz = head_c
    # Hidung mungil & telinga kiri/kanan
    parts.append(add_sphere("Nose", (hx, hy - 0.158 * s, hz - 0.012 * s), 0.024 * s,
                            scale=(0.85, 1.0, 0.80), mat=m_skin, bone="Head"))
    for sx in (-1, 1):
        parts.append(add_sphere(f"Ear_{sx}", (hx + sx * 0.150 * s, hy - 0.005 * s, hz - 0.008 * s),
                                0.032 * s, scale=(0.45, 0.82, 1.05), mat=m_skin, bone="Head"))
        # Mata ekspresif + kilau
        ex = hx + sx * 0.056 * s
        ez = hz + 0.024 * s
        parts.append(add_sphere(f"EyeW_{sx}", (ex, hy - 0.132 * s, ez), 0.031 * s,
                                scale=(1.0, 0.58, 1.08), mat=m_sclera, bone="Head"))
        parts.append(add_sphere(f"Iris_{sx}", (ex, hy - 0.148 * s, ez), 0.019 * s,
                                scale=(1.0, 0.48, 1.06), mat=m_iris, bone="Head"))
        parts.append(add_sphere(f"Glint_{sx}", (ex + 0.007 * s, hy - 0.157 * s, ez + 0.008 * s),
                                0.006 * s, mat=m_glint, bone="Head", segs=10, rings=8))
        # Alis ramah
        parts.append(add_box(f"Brow_{sx}", (ex, hy - 0.142 * s, ez + 0.052 * s),
                             (0.056 * s, 0.014 * s, 0.013 * s), m_hair, bone="Head",
                             rot=(0, sx * math.radians(-6), 0), bevel=0.004 * s))
    # Senyum tipis
    parts.append(add_torus("Smile", (hx, hy - 0.138 * s, hz - 0.054 * s), 0.032 * s, 0.0065 * s,
                           m_mouth, bone="Head", rot=(math.radians(90), 0, 0),
                           maj=16, min_s=8, scale=(1.2, 0.65, 1.0)))


def build_base_human(name, s, m_skin, m_hair, m_top, m_pants, m_shoe, m_sole,
                     short_pants=False, m_sock=None, slim_female=False,
                     open_jacket_mat=None, hoodie=False, glasses=False, cap_mat=None,
                     ojol_stripes=False, hair_style="short"):
    parts = []
    hip_w = 0.175 * s if not slim_female else 0.170 * s
    sh_w = 0.205 * s if not slim_female else 0.178 * s
    arm_r = 0.048 * s if not slim_female else 0.041 * s
    leg_r = 0.072 * s if not slim_female else 0.064 * s

    # Sepatu (sol dasar TEPAT di Z = 0.0) & kaki
    for sx, side in ((1, "L"), (-1, "R")):
        lx = sx * 0.10 * s
        # Sol & upper sneaker
        parts.append(add_box(f"Sole_{side}", (lx, -0.045 * s, 0.020 * s),
                             (0.115 * s, 0.235 * s, 0.040 * s), m_sole, bone=f"Foot_{side}", bevel=0.012 * s))
        parts.append(add_box(f"Shoe_{side}", (lx, -0.035 * s, 0.068 * s),
                             (0.108 * s, 0.215 * s, 0.072 * s), m_shoe, bone=f"Foot_{side}", bevel=0.022 * s))
        if short_pants:
            # Kaus kaki putih + betis kulit + celana kargo pendek
            sm = m_sock or m_sole
            parts.append(add_cyl(f"Sock_{side}", (lx, 0.0, 0.145 * s), 0.048 * s, 0.11 * s,
                                 sm, bone=f"Shin_{side}", r2=0.052 * s))
            parts.append(add_pipe(f"Calf_{side}", (lx, 0.0, 0.19 * s), (lx, 0.0, 0.45 * s),
                                  0.049 * s, 0.060 * s, m_skin, bone=f"Shin_{side}"))
            parts.append(add_pipe(f"Short_{side}", (lx, 0.0, 0.47 * s), (lx, 0.0, 0.85 * s),
                                  leg_r * 1.06, leg_r * 1.02, m_pants, bone=f"Thigh_{side}"))
            # Saku kargo samping
            parts.append(add_box(f"CargoPkt_{side}", (lx + sx * leg_r * 1.02, 0.0, 0.62 * s),
                                 (0.028 * s, 0.095 * s, 0.115 * s), m_pants, bone=f"Thigh_{side}", bevel=0.008 * s))
        else:
            parts.append(add_pipe(f"Shin_{side}", (lx, 0.0, 0.095 * s), (lx, 0.0, 0.45 * s),
                                  0.056 * s, 0.066 * s, m_pants, bone=f"Shin_{side}"))
            parts.append(add_pipe(f"Thigh_{side}", (lx, 0.0, 0.44 * s), (lx, 0.0, 0.85 * s),
                                  0.065 * s, leg_r, m_pants, bone=f"Thigh_{side}"))

    # Pinggul & pelvis
    parts.append(add_box("Hips", (0.0, 0.0, 0.85 * s), (hip_w * 2.02, 0.21 * s, 0.17 * s),
                         m_pants, bone="Hips", bevel=0.045 * s))

    # Torso dalam (kaus/kemeja)
    parts.append(add_box("SpineTorso", (0.0, 0.0, 1.03 * s), (sh_w * 1.72, 0.22 * s, 0.26 * s),
                         m_top, bone="Spine", bevel=0.045 * s))
    parts.append(add_box("ChestTorso", (0.0, 0.0, 1.22 * s), (sh_w * 1.90, 0.23 * s, 0.27 * s),
                         m_top, bone="Chest", bevel=0.052 * s))

    # Jaket flanel terbuka (Akbar)
    if open_jacket_mat is not None:
        for sx in (-1, 1):
            parts.append(add_box(f"FlanPanel_{sx}", (sx * 0.112 * s, -0.01 * s, 1.12 * s),
                                 (0.145 * s, 0.255 * s, 0.44 * s), open_jacket_mat, bone="Chest",
                                 bevel=0.025 * s, uv_scale=3.4))
        parts.append(add_box("FlanBack", (0.0, 0.088 * s, 1.12 * s),
                             (0.35 * s, 0.085 * s, 0.44 * s), open_jacket_mat, bone="Chest",
                             bevel=0.025 * s, uv_scale=3.4))
        # Kerah flanel
        parts.append(add_torus("FlanCollar", (0.0, 0.0, 1.35 * s), 0.086 * s, 0.022 * s,
                               open_jacket_mat, bone="Neck", maj=20, min_s=8))

    # Strip V reflektif jaket ojol (Satrio)
    if ojol_stripes:
        m_blk = make_mat("OjolTrimBlk", 0.07, 0.08, 0.09, roughness=0.45)
        m_ref = make_mat("OjolRefl", 0.78, 0.82, 0.84, roughness=0.25, metallic=0.45)
        m_tee = make_mat("SatrioInnerTee", 0.08, 0.08, 0.09, roughness=0.82)
        parts.append(add_box("JacketYoke", (0.0, 0.0, 1.29 * s), (sh_w * 1.94, 0.238 * s, 0.14 * s),
                             m_blk, bone="Chest", bevel=0.032 * s))
        parts.append(add_box("JacketHem", (0.0, 0.0, 0.94 * s), (sh_w * 1.76, 0.228 * s, 0.08 * s),
                             m_blk, bone="Spine", bevel=0.022 * s))
        parts.append(add_box("InnerTeeV", (0.0, -0.118 * s, 1.29 * s), (0.09 * s, 0.024 * s, 0.13 * s),
                             m_tee, bone="Chest"))
        parts.append(add_box("ZipperLine", (0.0, -0.123 * s, 1.12 * s), (0.016 * s, 0.018 * s, 0.36 * s),
                             m_blk, bone="Chest"))
        for sx in (-1, 1):
            parts.append(add_pipe(f"VReflF_{sx}", (0.0, -0.128 * s, 1.07 * s),
                                  (sx * 0.175 * s, -0.120 * s, 1.26 * s), 0.016 * s, 0.016 * s, m_ref, bone="Chest"))
            parts.append(add_pipe(f"VReflB_{sx}", (0.0, 0.126 * s, 1.07 * s),
                                  (sx * 0.175 * s, 0.118 * s, 1.26 * s), 0.016 * s, 0.016 * s, m_ref, bone="Chest"))

    # Hoodie (Aldo)
    if hoodie:
        m_str = make_mat("HoodString", 0.92, 0.92, 0.90, roughness=0.82)
        m_in = make_mat("AldoGreyTee", 0.56, 0.58, 0.62, roughness=0.85)
        parts.append(add_torus("HoodRoll", (0.0, 0.035 * s, 1.365 * s), 0.115 * s, 0.042 * s,
                               m_top, bone="Chest", scale=(1.05, 1.15, 0.85)))
        parts.append(add_box("HoodTeePeek", (0.0, -0.120 * s, 1.30 * s), (0.08 * s, 0.018 * s, 0.09 * s),
                             m_in, bone="Chest"))
        parts.append(add_box("HoodPocket", (0.0, -0.120 * s, 1.00 * s), (0.21 * s, 0.032 * s, 0.11 * s),
                             m_top, bone="Spine", bevel=0.015 * s))
        for sx in (-1, 1):
            parts.append(add_pipe(f"HStr_{sx}", (sx * 0.042 * s, -0.124 * s, 1.33 * s),
                                  (sx * 0.048 * s, -0.130 * s, 1.18 * s), 0.006 * s, 0.006 * s, m_str, bone="Chest"))

    # Bahu, lengan, tangan (tutup lengan disesuaikan model baju!)
    sleeve_mat = open_jacket_mat if open_jacket_mat is not None else m_top
    long_sleeve = (open_jacket_mat is not None) or hoodie or ojol_stripes or slim_female
    for sx, side in ((1, "L"), (-1, "R")):
        sh = Vector((sx * (sh_w + 0.015 * s), 0.0, 1.29 * s))
        el = Vector((sx * (sh_w + 0.055 * s), 0.0, 1.04 * s))
        wr = Vector((sx * (sh_w + 0.070 * s), 0.0, 0.80 * s))
        # Bahu & lengan atas
        parts.append(add_sphere(f"ShCap_{side}", sh, arm_r * 1.18, mat=sleeve_mat, bone=f"Shoulder_{side}"))
        if long_sleeve:
            parts.append(add_pipe(f"UArm_{side}", sh, el, arm_r * 1.08, arm_r * 0.96, sleeve_mat, bone=f"UpperArm_{side}"))
            parts.append(add_pipe(f"LArm_{side}", el, wr, arm_r * 0.94, arm_r * 0.82, sleeve_mat, bone=f"LowerArm_{side}"))
        else:
            mid = sh.lerp(el, 0.62)
            parts.append(add_pipe(f"Sleeve_{side}", sh, mid, arm_r * 1.14, arm_r * 1.08, m_top, bone=f"UpperArm_{side}"))
            parts.append(add_pipe(f"UArm_{side}", mid, el, arm_r * 0.88, arm_r * 0.82, m_skin, bone=f"UpperArm_{side}"))
            parts.append(add_pipe(f"LArm_{side}", el, wr, arm_r * 0.82, arm_r * 0.72, m_skin, bone=f"LowerArm_{side}"))
        # Telapak tangan + jempol
        parts.append(add_sphere(f"Hand_{side}", (wr.x, wr.y, wr.z - 0.045 * s),
                                0.045 * s, scale=(0.76, 1.05, 1.18), mat=m_skin, bone=f"Hand_{side}"))
        parts.append(add_sphere(f"Thumb_{side}", (wr.x - sx * 0.028 * s, wr.y - 0.032 * s, wr.z - 0.025 * s),
                                0.018 * s, scale=(0.8, 0.9, 1.25), mat=m_skin, bone=f"Hand_{side}"))

    # Leher & kepala
    parts.append(add_cyl("Neck", (0.0, 0.0, 1.39 * s), 0.056 * s, 0.11 * s, m_skin, bone="Neck", r2=0.052 * s))
    hc = (0.0, 0.0, 1.565 * s)
    parts.append(add_sphere("Head", hc, 0.155 * s, scale=(0.98, 1.02, 1.10), mat=m_skin, bone="Head"))
    build_face(parts, hc, s, m_skin, m_hair)

    # Gaya rambut & aksesori
    if hair_style == "bob":
        # Syifa: rambut sebahu lembut tanpa menutupi mata
        parts.append(add_sphere("HairCrown", (0.0, 0.018 * s, 1.62 * s), 0.165 * s,
                                scale=(1.04, 1.06, 0.90), mat=m_hair, bone="Head"))
        parts.append(add_sphere("HairBack", (0.0, 0.088 * s, 1.48 * s), 0.152 * s,
                                scale=(1.10, 0.65, 1.32), mat=m_hair, bone="Head"))
        for sx in (-1, 1):
            parts.append(add_sphere(f"HairSide_{sx}", (sx * 0.138 * s, 0.020 * s, 1.49 * s),
                                    0.072 * s, scale=(0.76, 1.15, 1.75), mat=m_hair, bone="Head"))
        parts.append(add_sphere("HairBangs", (0.0, -0.095 * s, 1.69 * s), 0.128 * s,
                                scale=(1.08, 0.56, 0.44), mat=m_hair, bone="Head",
                                rot=(math.radians(16), 0, math.radians(-10))))
    else:
        parts.append(add_sphere("HairMain", (0.0, 0.022 * s, 1.635 * s), 0.160 * s,
                                scale=(1.02, 1.04, 0.80), mat=m_hair, bone="Head"))
        parts.append(add_sphere("HairBack", (0.0, 0.088 * s, 1.565 * s), 0.138 * s,
                                scale=(1.04, 0.62, 0.85), mat=m_hair, bone="Head"))
        parts.append(add_sphere("HairTop", (0.0, -0.048 * s, 1.72 * s), 0.105 * s,
                                scale=(1.22, 0.82, 0.46), mat=m_hair, bone="Head",
                                rot=(math.radians(-14), 0, 0)))

    # Topi baseball (Akbar)
    if cap_mat is not None:
        parts.append(add_sphere("CapCrown", (0.0, 0.008 * s, 1.648 * s), 0.168 * s,
                                scale=(1.04, 1.07, 0.72), mat=cap_mat, bone="Head"))
        parts.append(add_box("CapBrim", (0.0, -0.175 * s, 1.642 * s),
                             (0.22 * s, 0.17 * s, 0.020 * s), cap_mat, bone="Head",
                             rot=(math.radians(12), 0, 0), bevel=0.008 * s))
        parts.append(add_sphere("CapButton", (0.0, 0.008 * s, 1.768 * s), 0.018 * s,
                                mat=cap_mat, bone="Head"))

    # Kacamata bening bingkai gelap (Aldo)
    if glasses:
        m_frame = make_mat("GlassFrame", 0.09, 0.10, 0.12, roughness=0.28, metallic=0.55)
        m_lens = make_mat("GlassLens", 0.86, 0.94, 0.98, roughness=0.06, alpha=0.24, double_sided=True)
        gz = hc[2] + 0.024 * s
        gy = -0.162 * s
        for sx in (-1, 1):
            gx = sx * 0.056 * s
            parts.append(add_torus(f"GFrame_{sx}", (gx, gy, gz), 0.044 * s, 0.006 * s,
                                   m_frame, bone="Head", rot=(math.radians(90), 0, 0),
                                   maj=20, min_s=8, scale=(1.08, 0.88, 1.0)))
            parts.append(add_cyl(f"GLens_{sx}", (gx, gy + 0.002 * s, gz), 0.040 * s, 0.004 * s,
                                 m_lens, bone="Head", rot=(math.radians(90), 0, 0), verts=18))
            parts.append(add_pipe(f"GTemple_{sx}", (gx + sx * 0.046 * s, gy, gz),
                                  (sx * 0.152 * s, 0.005 * s, gz - 0.005 * s),
                                  0.005 * s, 0.005 * s, m_frame, bone="Head"))
        parts.append(add_pipe("GBridge", (-0.014 * s, gy, gz + 0.004 * s),
                              (0.014 * s, gy, gz + 0.004 * s), 0.005 * s, 0.005 * s, m_frame, bone="Head"))

    return parts


# ============================================================
# 6 BUILDER KARAKTER
# ============================================================

def build_rijal(output_dir):
    clear_scene()
    parts = build_base_human(
        "Rijal", 1.0,
        m_skin=make_mat("SkinIndo", 0.78, 0.56, 0.42, roughness=0.58),
        m_hair=make_mat("HairBlk", 0.06, 0.05, 0.05, roughness=0.62),
        m_top=make_mat("OliveTee", 0.36, 0.40, 0.25, roughness=0.84),
        m_pants=make_mat("CargoDark", 0.20, 0.21, 0.19, roughness=0.86),
        m_shoe=make_mat("TaupeSneaker", 0.54, 0.48, 0.41, roughness=0.72),
        m_sole=make_mat("SoleWhite", 0.92, 0.91, 0.89, roughness=0.70),
        short_pants=True,
        m_sock=make_mat("SockWhite", 0.94, 0.94, 0.92, roughness=0.86),
    )
    arm = build_armature("Rijal", 1.0)
    finalize_and_export(output_dir, "rijal.glb", parts, arm)


def build_satrio(output_dir):
    clear_scene()
    parts = build_base_human(
        "Satrio", 1.01,
        m_skin=make_mat("SkinIndo", 0.76, 0.54, 0.40, roughness=0.58),
        m_hair=make_mat("HairBlk", 0.06, 0.05, 0.05, roughness=0.62),
        m_top=make_mat("OjolGreen", 0.08, 0.60, 0.24, roughness=0.52),
        m_pants=make_mat("DarkJeans", 0.12, 0.16, 0.24, roughness=0.84),
        m_shoe=make_mat("BlackShoe", 0.10, 0.11, 0.12, roughness=0.56),
        m_sole=make_mat("DarkSole", 0.20, 0.20, 0.22, roughness=0.72),
        ojol_stripes=True,
    )
    arm = build_armature("Satrio", 1.01)
    finalize_and_export(output_dir, "satrio.glb", parts, arm)


def build_satrio_helmet(output_dir):
    clear_scene()
    m_green = make_mat("HelmGreen", 0.08, 0.62, 0.24, roughness=0.34, clearcoat=0.65)
    m_blk = make_mat("HelmBlack", 0.08, 0.09, 0.10, roughness=0.55)
    m_visor = make_mat("HelmVisor", 0.06, 0.08, 0.10, roughness=0.06,
                       metallic=0.20, alpha=0.52, double_sided=True)
    m_stripe = make_mat("HelmWhite", 0.94, 0.95, 0.94, roughness=0.38)

    # Berdiri rapi di Z=0.0 untuk viewer; pas dipakai pada kepala skala ~1.01
    hc = Vector((0.0, 0.0, 0.185))
    parts = [
        add_sphere("Shell", hc, 0.195, scale=(0.98, 1.08, 0.96), mat=m_green, segs=26, rings=18),
        add_box("CenterStripe", (0.0, 0.015, 0.355), (0.055, 0.30, 0.045), m_stripe, bevel=0.012),
        add_torus("TrimRim", (0.0, 0.0, 0.082), 0.184, 0.018, m_blk, maj=26, min_s=10, scale=(1.0, 1.08, 1.0)),
        add_sphere("Visor", (0.0, -0.145, 0.155), 0.172, scale=(1.02, 0.56, 0.62), mat=m_visor, segs=22, rings=12),
        add_pipe("StrapL", (0.145, 0.0, 0.075), (0.06, -0.02, 0.012), 0.012, 0.012, m_blk),
        add_pipe("StrapR", (-0.145, 0.0, 0.075), (-0.06, -0.02, 0.012), 0.012, 0.012, m_blk),
    ]
    finalize_and_export(output_dir, "satrio_helmet.glb", parts, arm_obj=None)


def build_akbar(output_dir):
    clear_scene()
    m_flan = tex_flannel_blue("FlannelBlue", output_dir)
    parts = build_base_human(
        "Akbar", 1.0,
        m_skin=make_mat("SkinIndo", 0.77, 0.55, 0.41, roughness=0.58),
        m_hair=make_mat("HairBlk", 0.06, 0.05, 0.05, roughness=0.62),
        m_top=make_mat("WhiteTee", 0.94, 0.94, 0.92, roughness=0.84),
        m_pants=make_mat("DarkChino", 0.14, 0.15, 0.17, roughness=0.85),
        m_shoe=make_mat("CanvasBlk", 0.13, 0.14, 0.16, roughness=0.72),
        m_sole=make_mat("SoleW", 0.92, 0.92, 0.90, roughness=0.70),
        open_jacket_mat=m_flan,
        cap_mat=make_mat("BlackCap", 0.09, 0.10, 0.11, roughness=0.72),
    )
    arm = build_armature("Akbar", 1.0)
    finalize_and_export(output_dir, "akbar.glb", parts, arm)


def build_syifa(output_dir):
    clear_scene()
    parts = build_base_human(
        "Syifa", 0.94,
        m_skin=make_mat("SkinSyifa", 0.85, 0.67, 0.55, roughness=0.56),
        m_hair=make_mat("HairDarkBr", 0.08, 0.055, 0.045, roughness=0.54),
        m_top=make_mat("SageCrewneck", 0.56, 0.68, 0.57, roughness=0.84),
        m_pants=make_mat("CreamPants", 0.87, 0.82, 0.72, roughness=0.84),
        m_shoe=make_mat("WhiteSneaker", 0.95, 0.95, 0.94, roughness=0.52),
        m_sole=make_mat("SoleCream", 0.90, 0.89, 0.85, roughness=0.66),
        slim_female=True,
        hair_style="bob",
    )
    arm = build_armature("Syifa", 0.94)
    finalize_and_export(output_dir, "syifa.glb", parts, arm)


def build_aldo(output_dir):
    clear_scene()
    parts = build_base_human(
        "Aldo", 1.0,
        m_skin=make_mat("SkinIndo", 0.80, 0.59, 0.45, roughness=0.58),
        m_hair=make_mat("HairBlk", 0.06, 0.05, 0.05, roughness=0.62),
        m_top=make_mat("NavyHoodie", 0.11, 0.17, 0.30, roughness=0.84),
        m_pants=make_mat("CharcoalPants", 0.18, 0.19, 0.21, roughness=0.85),
        m_shoe=make_mat("DarkSneaker", 0.15, 0.16, 0.18, roughness=0.62),
        m_sole=make_mat("SoleW2", 0.92, 0.92, 0.90, roughness=0.70),
        hoodie=True,
        glasses=True,
    )
    arm = build_armature("Aldo", 1.0)
    finalize_and_export(output_dir, "aldo.glb", parts, arm)


def main():
    output_dir = os.path.dirname(os.path.abspath(__file__)) or os.getcwd()
    build_rijal(output_dir)
    build_satrio(output_dir)
    build_satrio_helmet(output_dir)
    build_akbar(output_dir)
    build_syifa(output_dir)
    build_aldo(output_dir)

    tex_dir = os.path.join(output_dir, "_char_tex")
    if os.path.isdir(tex_dir):
        shutil.rmtree(tex_dir, ignore_errors=True)
    print("Selesai mengekspor semua 6 file .glb karakter!")


if __name__ == "__main__":
    main()
