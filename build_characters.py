import bpy
import bmesh
import math
import os
import shutil
from mathutils import Vector

# ============================================================
# FONT BITMAP 5x7 PURE-PYTHON (TANPA PILLOW / FONT EKSTERNAL)
# ============================================================
FONT_5X7 = {
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    'J': ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '0': [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    '3': ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    '4': ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ' ': [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ',': [".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."],
    ':': [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    '-': [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    '/': ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    '|': ["..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    '<': ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."],
    '>': [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."],
    '(': ["..##.", ".#...", ".#...", ".#...", ".#...", ".#...", "..##."],
    ')': [".##..", "...#.", "...#.", "...#.", "...#.", "...#.", ".##.."],
    '&': [".##..", "#..#.", ".##..", "###.#", "#..#.", "#..#.", ".##.#"],
    'o': [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
    'j': ["...#.", ".....", "..##.", "...#.", "...#.", "#..#.", ".##.."],
    'l': [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
}


def rgba(col):
    if len(col) == 4:
        return (float(col[0]), float(col[1]), float(col[2]), float(col[3]))
    return (float(col[0]), float(col[1]), float(col[2]), 1.0)


class Canvas:
    """Kanvas RGBA cepat (origin y=0 di ATAS, otomatis dibalik saat ke Blender)."""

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

    def stroke_rect(self, x0, y0, x1, y1, t, color):
        self.fill_rect(x0, y0, x1, y0 + t, color)
        self.fill_rect(x0, y1 - t, x1, y1, color)
        self.fill_rect(x0, y0, x0 + t, y1, color)
        self.fill_rect(x1 - t, y0, x1, y1, color)

    def fill_circle(self, cx, cy, r, color):
        c = rgba(color)
        rr = r * r
        ix0 = max(0, int(cx - r))
        ix1 = min(self.w - 1, int(cx + r))
        iy0 = max(0, int(cy - r))
        iy1 = min(self.h - 1, int(cy + r))
        for y in range(iy0, iy1 + 1):
            dy = y - cy
            rem = rr - dy * dy
            if rem < 0:
                continue
            dx = int(math.sqrt(rem))
            x0 = max(ix0, int(cx - dx))
            x1 = min(ix1, int(cx + dx)) + 1
            if x1 > x0:
                span = x1 - x0
                base = (y * self.w + x0) * 4
                self.buf[base:base + span * 4] = [c[0], c[1], c[2], c[3]] * span

    def draw_line(self, x0, y0, x1, y1, t, color):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(1, int(max(abs(dx), abs(dy)) * 1.5))
        r = max(1, t * 0.5)
        for i in range(steps + 1):
            f = i / steps
            self.fill_circle(x0 + dx * f, y0 + dy * f, r, color)

    def draw_text(self, x, y, text, scale, color, align='left', spacing=1):
        sc = max(1, int(scale))
        chars = [ch if ch in FONT_5X7 else ch.upper() for ch in text]
        total_w = len(chars) * (5 + spacing) * sc - spacing * sc
        if align == 'center':
            cx = int(x - total_w * 0.5)
        elif align == 'right':
            cx = int(x - total_w)
        else:
            cx = int(x)
        for ch in chars:
            glyph = FONT_5X7.get(ch, FONT_5X7[' '])
            for ry, row in enumerate(glyph):
                for rx, px in enumerate(row[:5]):
                    if px == '#':
                        px0 = cx + rx * sc
                        py0 = int(y) + ry * sc
                        self.fill_rect(px0, py0, px0 + sc, py0 + sc, color)
            cx += (5 + spacing) * sc

    def to_image_mat(self, name, output_dir, roughness=0.65, metallic=0.0,
                     emission_strength=0.0, double_sided=True):
        """Simpan PNG sementara, pack ke dalam .glb, kembalikan material PBR."""
        img = bpy.data.images.new(name=f"{name}_Img", width=self.w, height=self.h, alpha=True)
        img.colorspace_settings.name = 'sRGB'
        row_len = self.w * 4
        flipped = []
        for r in range(self.h - 1, -1, -1):
            flipped.extend(self.buf[r * row_len:(r + 1) * row_len])
        assert len(flipped) == self.w * self.h * 4
        img.pixels.foreach_set(flipped)

        tex_dir = os.path.join(output_dir, "_env_tex")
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
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission_strength > 0.0:
            for ename in ("Emission Color", "Emission"):
                if ename in bsdf.inputs:
                    nt.links.new(tex.outputs["Color"], bsdf.inputs[ename])
                    break
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
        if double_sided and hasattr(mat, 'use_backface_culling'):
            mat.use_backface_culling = False
        return mat


# ============================================================
# UTILITAS SCENE, MATERIAL & GEOMETRI (BLENDER 3.x & 4.x SAFE)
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


def make_mat(name, r, g, b, roughness=0.72, metallic=0.0, alpha=1.0,
             emission=None, emission_strength=0.0, double_sided=False, clearcoat=0.0):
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
        if clearcoat > 0.0:
            for cn in ("Coat Weight", "Clearcoat"):
                if cn in bsdf.inputs:
                    bsdf.inputs[cn].default_value = clearcoat
                    break
        if emission is not None and emission_strength > 0.0:
            for ename in ("Emission Color", "Emission"):
                if ename in bsdf.inputs:
                    bsdf.inputs[ename].default_value = (emission[0], emission[1], emission[2], 1.0)
                    break
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    if double_sided and hasattr(mat, 'use_backface_culling'):
        mat.use_backface_culling = False
    return mat


def set_smooth(obj, smooth=True):
    for p in obj.data.polygons:
        p.use_smooth = smooth


def ensure_box_uv(obj, scale=1.0):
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


def add_box(name, loc, dims, mat, rot=(0, 0, 0), bevel=0.0, uv_scale=None):
    """dims = (size_x, size_y, size_z) penuh."""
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
    return obj


def add_cyl(name, loc, radius, depth, mat, verts=24, rot=(0, 0, 0), smooth=True, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                            location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=r2,
                                        depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def align_between(obj, p1, p2):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    obj.location = (v1 + v2) * 0.5
    if diff.length > 1e-6:
        obj.rotation_mode = 'QUATERNION'
        obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())


def add_pipe(name, p1, p2, r1, r2, mat, verts=14, smooth=True):
    length = (Vector(p2) - Vector(p1)).length
    obj = add_cyl(name, (0, 0, 0), r1, length, mat, verts=verts, smooth=smooth, r2=r2)
    align_between(obj, p1, p2)
    return obj


def add_sphere(name, loc, radius, scale=(1, 1, 1), mat=None, segs=20, rings=14, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius,
                                         location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def add_torus(name, loc, major_r, minor_r, mat, rot=(0, 0, 0),
              maj=28, min_s=12, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=maj, minor_segments=min_s,
        major_radius=major_r, minor_radius=minor_r,
        location=loc, rotation=rot,
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def add_curve_tube(name, pts, bevel_depth, mat, res=10, bev_res=3):
    curve = bpy.data.curves.new(name=name, type='CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = res
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = bev_res
    curve.use_fill_caps = True
    sp = curve.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(pts))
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


def add_textured_plane(name, center, w, h, mat, facing='-Y'):
    """Bidang datar ber-UV presisi agar teks TIDAK PERNAH terbalik atau ter-mirror."""
    cx, cy, cz = center
    hw, hh = w * 0.5, h * 0.5
    if facing == '-Y':
        verts = [(cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh),
                 (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh)]
    elif facing == '+Y':
        verts = [(cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh),
                 (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh)]
    elif facing == '+X':
        verts = [(cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh),
                 (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh)]
    elif facing == '-X':
        verts = [(cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh),
                 (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh)]
    else:  # '+Z'
        verts = [(cx - hw, cy - hh, cz), (cx + hw, cy - hh, cz),
                 (cx + hw, cy + hh, cz), (cx - hw, cy + hh, cz)]

    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    face = bm.faces.new(vs)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for lp, uv in zip(face.loops, uvs):
        lp[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def add_extruded_profile_x(name, pts_yz, half_w, mat, bevel=0.03, taper_fn=None):
    """Mengekstrusi poligon samping (Y, Z) sepanjang sumbu X (untuk bodi mobil/motor)."""
    bm = bmesh.new()
    n = len(pts_yz)
    v_left, v_right = [], []
    for y, z in pts_yz:
        f = taper_fn(z) if taper_fn else 1.0
        v_left.append(bm.verts.new((-half_w * f, y, z)))
        v_right.append(bm.verts.new((half_w * f, y, z)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_left[i], v_left[j], v_right[j], v_right[i]))
    bm.faces.new(v_left)
    bm.faces.new(list(reversed(v_right)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type='OFFSET',
                        segments=2, profile=0.55, affect='EDGES', clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def add_wheel(name, center, outer_r, width, mat_tire, mat_rim, mat_disc, spokes=6):
    """Roda tepat di as sumbu X (berputar maju/mundur di sumbu Y)."""
    cx, cy, cz = center
    objs = []
    tube_r = outer_r * 0.27
    maj_r = outer_r - tube_r
    tire = add_torus(f"{name}_Tire", (cx, cy, cz), maj_r, tube_r, mat_tire,
                     rot=(0, math.radians(90), 0), maj=28, min_s=12,
                     scale=(1.0, 1.0, width / max(0.05, tube_r * 2.0)))
    objs.append(tire)
    rim_r = maj_r - tube_r * 0.12
    rim_ring = add_torus(f"{name}_RimRing", (cx, cy, cz), rim_r * 0.90, outer_r * 0.055,
                         mat_rim, rot=(0, math.radians(90), 0), maj=24, min_s=8)
    objs.append(rim_ring)
    hub = add_cyl(f"{name}_Hub", (cx, cy, cz), rim_r * 0.28, width * 0.85, mat_rim,
                  verts=16, rot=(0, math.radians(90), 0))
    objs.append(hub)
    disc = add_cyl(f"{name}_Disc", (cx, cy, cz), rim_r * 0.62, width * 0.24, mat_disc,
                   verts=20, rot=(0, math.radians(90), 0))
    objs.append(disc)
    side_out = 1 if cx >= 0 else -1
    ox = cx + side_out * (width * 0.25)
    for k in range(spokes):
        a = 2.0 * math.pi * k / spokes
        p1 = (ox, cy + math.cos(a) * rim_r * 0.18, cz + math.sin(a) * rim_r * 0.18)
        p2 = (ox, cy + math.cos(a) * rim_r * 0.88, cz + math.sin(a) * rim_r * 0.88)
        objs.append(add_pipe(f"{name}_Spoke{k}", p1, p2, outer_r * 0.042, outer_r * 0.036, mat_rim, verts=8))
    return objs


def add_palm_tree(name, x, y, z, height, m_trunk, m_leaf):
    objs = []
    segs = 5
    pts = [(x + 0.06 * math.sin(i * 0.7), y, z + height * (i / segs)) for i in range(segs + 1)]
    for i in range(segs):
        r1 = 0.15 * (1.0 - 0.35 * (i / segs))
        r2 = 0.15 * (1.0 - 0.35 * ((i + 1) / segs))
        objs.append(add_pipe(f"{name}_Tr{i}", pts[i], pts[i + 1], r1, r2, m_trunk, verts=10))
    top = Vector(pts[-1])
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        tilt = 0.55 if k % 2 == 0 else 0.25
        end = top + Vector((math.cos(a) * 1.45, math.sin(a) * 1.45, tilt - 0.55))
        mid = top.lerp(end, 0.55) + Vector((0, 0, 0.35))
        objs.append(add_curve_tube(f"{name}_Fr{k}", [top, mid, end], 0.095, m_leaf, res=6, bev_res=2))
    return objs


def add_round_tree(name, x, y, z, trunk_h, canopy_r, m_trunk, m_leaf):
    objs = [
        add_cyl(f"{name}_Tr", (x, y, z + trunk_h * 0.5), 0.14, trunk_h, m_trunk, verts=10, r2=0.09),
        add_sphere(f"{name}_C0", (x, y, z + trunk_h + canopy_r * 0.65), canopy_r, mat=m_leaf, segs=14, rings=10),
        add_sphere(f"{name}_C1", (x + canopy_r * 0.55, y + 0.15, z + trunk_h + canopy_r * 0.35),
                   canopy_r * 0.72, mat=m_leaf, segs=12, rings=8),
        add_sphere(f"{name}_C2", (x - canopy_r * 0.50, y - 0.15, z + trunk_h + canopy_r * 0.42),
                   canopy_r * 0.70, mat=m_leaf, segs=12, rings=8),
    ]
    return objs


def add_simple_car(name, x, y, z, facing_y, m_body, m_glass, m_tire, m_rim, m_light):
    """Kendaraan latar sederhana (nama diawali Traffic_ agar mudah disembunyikan)."""
    objs = []
    d = 1 if facing_y >= 0 else -1
    objs.append(add_box(f"{name}_Low", (x, y, z + 0.52), (1.72, 3.85, 0.62), m_body, bevel=0.08))
    objs.append(add_box(f"{name}_Cab", (x, y - d * 0.12, z + 1.05), (1.48, 2.05, 0.56), m_glass, bevel=0.07))
    for wx in (-0.82, 0.82):
        for wy in (-1.18, 1.18):
            objs.append(add_cyl(f"{name}_W{wx}_{wy}", (x + wx, y + wy, z + 0.30), 0.30, 0.22,
                                m_tire, verts=14, rot=(0, math.radians(90), 0)))
    objs.append(add_box(f"{name}_HL", (x, y + d * 1.94, z + 0.55), (1.28, 0.05, 0.14), m_light))
    return objs


def join_objects(name, objs):
    valid = [o for o in objs if o is not None]
    bpy.ops.object.select_all(action='DESELECT')
    for o in valid:
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    return joined


def export_glb(output_dir, filename, objs=None):
    if objs is None:
        objs = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(output_dir, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
    )
    sz = os.path.getsize(path)
    assert sz > 0, f"File kosong: {path}"
    print(f"[OK] {filename} ({sz / 1024.0:.1f} KB)")


# ============================================================
# GENERATOR TEKSTUR KANVAS CRISP
# ============================================================

def tex_striped_awning(name, output_dir, c1, c2, stripes=14):
    cv = Canvas(256, 128, c1)
    sw = 256 / stripes
    for i in range(stripes):
        col = c1 if i % 2 == 0 else c2
        cv.fill_rect(i * sw, 0, (i + 1) * sw + 1, 128, col)
    return cv.to_image_mat(name, output_dir, roughness=0.82)


def tex_wood_planks(name, output_dir, base=(0.56, 0.38, 0.22), dark=(0.36, 0.22, 0.12)):
    cv = Canvas(256, 256, base)
    for row in range(8):
        y0 = row * 32
        shade = 0.90 + 0.18 * ((row * 37 % 10) / 10.0)
        cv.fill_rect(0, y0, 256, y0 + 30, (min(1, base[0] * shade), min(1, base[1] * shade), min(1, base[2] * shade)))
        cv.fill_rect(0, y0 + 30, 256, y0 + 32, dark)
        jx = (row * 91 + 40) % 256
        cv.fill_rect(jx, y0, jx + 2, y0 + 32, dark)
    return cv.to_image_mat(name, output_dir, roughness=0.68)


def tex_cafe_tiles(name, output_dir):
    cv = Canvas(256, 256, (0.91, 0.88, 0.81))
    tile = 64
    for gy in range(4):
        for gx in range(4):
            ox, oy = gx * tile, gy * tile
            cv.stroke_rect(ox, oy, ox + tile, oy + tile, 2, (0.72, 0.62, 0.48))
            cv.fill_circle(ox + 32, oy + 32, 18, (0.78, 0.69, 0.56))
            cv.fill_circle(ox + 32, oy + 32, 10, (0.92, 0.89, 0.82))
            cv.fill_circle(ox + 32, oy + 32, 4, (0.64, 0.50, 0.34))
            for dx, dy in ((0, 0), (64, 0), (0, 64), (64, 64)):
                cv.fill_circle(ox + dx, oy + dy, 7, (0.66, 0.54, 0.38))
    return cv.to_image_mat(name, output_dir, roughness=0.45)


def tex_skyscraper_windows(name, output_dir, wall=(0.56, 0.67, 0.78),
                           win=(0.24, 0.36, 0.48), lit=(0.95, 0.90, 0.74)):
    cv = Canvas(256, 256, wall)
    for r in range(12):
        y0 = 6 + r * 21
        for c in range(8):
            x0 = 6 + c * 31
            col = lit if ((r * 7 + c * 13) % 9 == 0) else win
            cv.fill_rect(x0, y0, x0 + 23, y0 + 13, col)
    return cv.to_image_mat(name, output_dir, roughness=0.35, metallic=0.25)


def tex_latte_art(name, output_dir):
    cv = Canvas(256, 256, (0.62, 0.41, 0.24))
    cv.fill_circle(128, 128, 118, (0.68, 0.46, 0.27))
    cream = (0.95, 0.90, 0.82)
    # Bentuk hati / rosetta klasik
    cv.fill_circle(100, 108, 34, cream)
    cv.fill_circle(156, 108, 34, cream)
    cv.draw_line(72, 122, 128, 188, 22, cream)
    cv.draw_line(184, 122, 128, 188, 22, cream)
    cv.fill_circle(128, 134, 24, cream)
    cv.fill_circle(108, 86, 18, (0.66, 0.44, 0.26))
    cv.fill_circle(148, 86, 18, (0.66, 0.44, 0.26))
    cv.fill_circle(128, 66, 18, cream)
    return cv.to_image_mat(name, output_dir, roughness=0.38)


def tex_sign(name, output_dir, bg, border, lines, w=512, h=160, text_col=(0.98, 0.95, 0.88),
             emission=0.0):
    cv = Canvas(w, h, bg)
    if border:
        cv.stroke_rect(8, 8, w - 8, h - 8, 6, border)
    for (text, y_pos, sc, col) in lines:
        cv.draw_text(w // 2, y_pos, text, sc, col or text_col, align='center')
    return cv.to_image_mat(name, output_dir, roughness=0.55, emission_strength=emission)


def tex_phone_ui(output_dir):
    """Layar aplikasi ojol bersih berbahasa Indonesia (tanpa typo)."""
    W, H = 384, 768
    cv = Canvas(W, H, (0.93, 0.95, 0.93))

    # Peta blok kota
    cv.fill_rect(0, 120, W, 520, (0.91, 0.92, 0.90))
    for rx in range(24, W, 62):
        cv.fill_rect(rx, 120, rx + 10, 520, (0.99, 0.99, 0.99))
    for ry in range(150, 520, 68):
        cv.fill_rect(0, ry, W, ry + 10, (0.99, 0.99, 0.99))
    # Taman kota & jalur hijau
    cv.fill_rect(250, 165, 340, 260, (0.76, 0.89, 0.74))
    cv.fill_rect(35, 340, 118, 430, (0.76, 0.89, 0.74))
    # Rute hijau tebal
    green = (0.10, 0.65, 0.30)
    cv.draw_line(110, 445, 225, 250, 10, green)
    cv.draw_line(225, 250, 290, 232, 10, green)
    cv.draw_line(290, 232, 305, 198, 10, green)
    # Ikon motor (asal) & pin merah (tujuan)
    cv.fill_circle(110, 445, 18, (0.09, 0.48, 0.22))
    cv.fill_circle(110, 445, 9, (1.0, 1.0, 1.0))
    cv.fill_circle(305, 186, 20, (0.86, 0.18, 0.18))
    cv.fill_circle(305, 186, 8, (1.0, 1.0, 1.0))
    cv.draw_line(305, 196, 305, 218, 8, (0.86, 0.18, 0.18))
    # Pin restoran kecil
    cv.fill_circle(85, 205, 11, (0.20, 0.52, 0.85))
    cv.fill_circle(210, 410, 11, (0.94, 0.56, 0.14))

    # Status bar + header hijau
    cv.fill_rect(0, 0, W, 38, (0.07, 0.56, 0.25))
    cv.draw_text(20, 14, "09:41", 2, (1.0, 1.0, 1.0))
    cv.draw_text(W - 76, 14, "100%", 2, (1.0, 1.0, 1.0))
    cv.fill_rect(0, 38, W, 120, (0.10, 0.65, 0.30))
    cv.draw_text(20, 62, "<  ANTAR PESANAN", 3, (1.0, 1.0, 1.0))
    cv.draw_text(52, 92, "TARIF: RP 25.000", 2, (0.88, 0.98, 0.90))

    # Kartu bawah putih
    cv.fill_rect(0, 500, W, H, (1.0, 1.0, 1.0))
    cv.fill_rect(152, 512, 232, 518, (0.82, 0.84, 0.82))
    # Avatar pelanggan
    cv.fill_circle(48, 558, 24, (0.18, 0.62, 0.34))
    cv.fill_circle(48, 550, 9, (0.96, 0.84, 0.72))
    cv.fill_circle(48, 574, 13, (0.96, 0.84, 0.72))
    cv.draw_text(86, 538, "PESANAN DIANTAR", 3, (0.12, 0.14, 0.13))
    cv.draw_text(86, 566, "JL. PEMUDA NO. 12", 2, (0.42, 0.45, 0.44))
    cv.draw_text(86, 586, "JAKARTA SELATAN", 2, (0.42, 0.45, 0.44))

    # Tombol aksi
    cv.fill_rect(22, 620, 230, 672, green)
    cv.draw_text(126, 638, "SELESAI", 3, (1.0, 1.0, 1.0), align='center')
    cv.stroke_rect(244, 620, W - 22, 672, 4, green)
    cv.draw_text(303, 638, "CHAT", 3, green, align='center')

    # Footer saldo
    cv.fill_rect(0, 692, W, 694, (0.86, 0.88, 0.86))
    cv.draw_text(24, 712, "PENGANTARAN", 2, (0.40, 0.42, 0.41))
    cv.draw_text(24, 734, "SALDO: RP 25.000", 2, (0.10, 0.12, 0.11))
    cv.draw_text(W - 22, 718, "RP 25.000", 3, (0.08, 0.56, 0.25), align='right')

    return cv.to_image_mat("PhoneScreenUI", output_dir, roughness=0.18, emission_strength=0.65)


# ============================================================
# 1. TOKO KOPI (EKSTERIOR) -> toko_kopi.glb
# ============================================================

def build_toko_kopi(output_dir):
    clear_scene()
    m_wall = make_mat("CreamWall", 0.87, 0.83, 0.74, roughness=0.88)
    m_trim = make_mat("TrimCream", 0.78, 0.73, 0.64, roughness=0.82)
    m_wood = make_mat("WarmWood", 0.42, 0.25, 0.13, roughness=0.62)
    m_wood_lt = make_mat("LightWood", 0.62, 0.42, 0.23, roughness=0.64)
    m_dark_m = make_mat("DarkMetal", 0.11, 0.12, 0.13, roughness=0.38, metallic=0.80)
    m_brass = make_mat("Brass", 0.82, 0.64, 0.24, roughness=0.28, metallic=0.90)
    m_glass = make_mat("StoreGlass", 0.70, 0.82, 0.86, roughness=0.06, metallic=0.12, alpha=0.28, double_sided=True)
    m_bulb = make_mat("WarmBulb", 1.0, 0.86, 0.52, roughness=0.2, emission=(1.0, 0.82, 0.42), emission_strength=2.2)
    m_asphalt = make_mat("Asphalt", 0.20, 0.21, 0.22, roughness=0.92)
    m_sidewalk = make_mat("Sidewalk", 0.72, 0.71, 0.68, roughness=0.85)
    m_tactile = make_mat("TactileYellow", 0.88, 0.74, 0.22, roughness=0.72)
    m_line = make_mat("WhiteLine", 0.92, 0.92, 0.90, roughness=0.85)
    m_pot = make_mat("Terracotta", 0.68, 0.34, 0.20, roughness=0.78)
    m_leaf = make_mat("PlantGreen", 0.16, 0.44, 0.19, roughness=0.68)
    m_cup = make_mat("CupWhite", 0.95, 0.95, 0.93, roughness=0.32)
    m_warm_in = make_mat("InteriorWarm", 0.72, 0.58, 0.40, roughness=0.88)
    m_awning = tex_striped_awning("AwningBW", output_dir, (0.14, 0.14, 0.15), (0.95, 0.94, 0.91), 16)
    m_sign = tex_sign("KopiSenjaSign", output_dir, (0.34, 0.20, 0.10), (0.62, 0.42, 0.22),
                      [("KOPI SENJA", 48, 8, (0.98, 0.95, 0.88))], w=512, h=144, emission=0.25)
    m_menu = tex_sign("ChalkMenu", output_dir, (0.12, 0.13, 0.14), (0.48, 0.30, 0.15), [
        ("MENU:", 24, 5, (0.98, 0.92, 0.76)),
        ("- ES KOPI SUSU", 78, 3, (0.92, 0.92, 0.90)),
        ("- AMERICANO", 112, 3, (0.92, 0.92, 0.90)),
        ("- CAMILAN", 146, 3, (0.92, 0.92, 0.90)),
    ], w=256, h=220)
    m_buka = tex_sign("OpenSign", output_dir, (0.96, 0.93, 0.86), (0.30, 0.18, 0.10),
                      [("BUKA", 34, 6, (0.15, 0.14, 0.12))], w=192, h=104)

    # Jalan + trotoar + taktil kuning
    add_box("Road", (0, -3.5, -0.05), (12.0, 2.2, 0.10), m_asphalt)
    add_box("RoadLine", (0, -2.55, 0.006), (11.6, 0.10, 0.01), m_line)
    add_box("Curb", (0, -2.35, 0.07), (12.0, 0.18, 0.14), m_trim)
    add_box("Sidewalk", (0, -1.15, 0.07), (12.0, 2.25, 0.14), m_sidewalk)
    add_box("Tactile", (0, -1.78, 0.145), (11.4, 0.28, 0.015), m_tactile)

    # Bangunan utama + interior bayangan + gedung samping
    add_box("BackInterior", (0, 2.35, 1.85), (6.6, 4.3, 3.45), m_warm_in)
    add_box("MainFrontL", (-3.15, 0.15, 1.95), (0.55, 0.35, 3.62), m_wall)
    add_box("MainFrontR", (3.15, 0.15, 1.95), (0.55, 0.35, 3.62), m_wall)
    add_box("MainHeader", (0, 0.15, 3.30), (6.85, 0.38, 1.05), m_wall)
    add_box("MainCornice", (0, 0.04, 3.92), (7.15, 0.62, 0.24), m_trim)
    add_box("RoofSlab", (0, 2.30, 3.82), (6.9, 4.5, 0.26), m_wall)
    # Gedung kiri & kanan samping (konteks jalanan)
    add_box("SideBldgL", (-4.75, 2.2, 2.5), (2.7, 4.3, 4.72), make_mat("SideL", 0.80, 0.75, 0.66))
    add_box("SideBldgR", (4.75, 2.2, 2.9), (2.7, 4.3, 5.52), make_mat("SideR", 0.84, 0.80, 0.73))
    add_box("SideWinR", (4.75, 0.02, 3.9), (1.0, 0.10, 1.1), m_dark_m)
    add_box("SideWinRL", (-4.75, 0.02, 3.6), (1.0, 0.10, 1.1), m_dark_m)

    # Kaca jendela besar & rangka kayu
    add_box("ShopSill", (0, 0.06, 0.42), (6.05, 0.30, 0.56), m_wood)
    for px in (-2.88, -1.85, -0.82, 0.82, 1.85, 2.88):
        add_box(f"Mullion_{px}", (px, 0.04, 1.65), (0.11, 0.18, 2.95), m_wood)
    add_box("MullionTop", (0, 0.04, 2.66), (5.88, 0.18, 0.12), m_wood)
    add_box("MullionMid", (0, 0.04, 2.22), (5.88, 0.16, 0.08), m_wood)
    for gx in (-2.36, -1.33, 1.33, 2.36):
        add_box(f"WinGlass_{gx}", (gx, 0.08, 1.48), (0.94, 0.03, 1.50), m_glass)
    # Pintu kaca ganda + handle kuningan + tanda BUKA
    for sx in (-0.41, 0.41):
        add_box(f"DoorFrame_{sx}", (sx, 0.04, 1.28), (0.78, 0.10, 2.28), m_glass)
        add_box(f"DoorBarB_{sx}", (sx, 0.03, 0.30), (0.78, 0.10, 0.32), m_wood)
        add_box(f"DoorBarT_{sx}", (sx, 0.03, 2.36), (0.78, 0.10, 0.16), m_wood)
    add_pipe("HandleL", (-0.09, -0.05, 1.05), (-0.09, -0.05, 1.52), 0.018, 0.018, m_brass, verts=10)
    add_pipe("HandleR", (0.09, -0.05, 1.05), (0.09, -0.05, 1.52), 0.018, 0.018, m_brass, verts=10)
    add_textured_plane("BukaSign", (0.41, 0.01, 1.56), 0.40, 0.22, m_buka, '-Y')
    # Meja bar dalam terlihat lewat kaca + 3 lampu gantung
    add_box("InCounter", (0, 2.25, 0.58), (4.6, 0.72, 0.90), m_wood_lt)
    for lx in (-1.65, 0.0, 1.65):
        add_pipe(f"InCord_{lx}", (lx, 1.15, 3.05), (lx, 1.15, 2.25), 0.012, 0.012, m_dark_m)
        add_cyl(f"InShade_{lx}", (lx, 1.15, 2.15), 0.18, 0.18, m_dark_m, r2=0.06)
        add_sphere(f"InBulb_{lx}", (lx, 1.15, 2.08), 0.06, mat=m_bulb)

    # Kanopi garis hitam-putih miring + rumbai depan
    bm = bmesh.new()
    v0 = bm.verts.new((-3.25, 0.0, 3.12))
    v1 = bm.verts.new((3.25, 0.0, 3.12))
    v2 = bm.verts.new((3.25, -1.25, 2.52))
    v3 = bm.verts.new((-3.25, -1.25, 2.52))
    f = bm.faces.new((v3, v2, v1, v0))
    uv_l = bm.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uv
    awn_m = bpy.data.meshes.new("AwningSlope")
    bm.to_mesh(awn_m)
    bm.free()
    awn_o = bpy.data.objects.new("AwningSlope", awn_m)
    bpy.context.scene.collection.objects.link(awn_o)
    awn_o.data.materials.append(m_awning)
    add_textured_plane("AwningValance", (0, -1.25, 2.40), 6.50, 0.24, m_awning, '-Y')

    # Papan nama KOPI SENJA berlampu bohlam + 2 lampu gooseneck atas
    add_box("SignFrame", (0, -0.10, 3.74), (4.30, 0.20, 1.04), m_wood, bevel=0.03)
    add_textured_plane("SignFace", (0, -0.21, 3.74), 4.02, 0.88, m_sign, '-Y')
    for bx in [(-1.98 + i * 0.36) for i in range(12)]:
        add_sphere(f"BulbT_{bx:.2f}", (bx, -0.23, 4.18), 0.042, mat=m_bulb, segs=10, rings=8)
        add_sphere(f"BulbB_{bx:.2f}", (bx, -0.23, 3.30), 0.042, mat=m_bulb, segs=10, rings=8)
    for bz in (3.52, 3.74, 3.96):
        add_sphere(f"BulbL_{bz}", (-2.04, -0.23, bz), 0.042, mat=m_bulb, segs=10, rings=8)
        add_sphere(f"BulbR_{bz}", (2.04, -0.23, bz), 0.042, mat=m_bulb, segs=10, rings=8)
    for gx in (-1.05, 1.05):
        add_curve_tube(f"Goose_{gx}", [
            (gx, 0.0, 4.24), (gx, -0.25, 4.65), (gx, -0.78, 4.58), (gx, -0.82, 4.30)
        ], 0.025, m_dark_m, res=8, bev_res=3)
        add_cyl(f"LampHood_{gx}", (gx, -0.82, 4.22), 0.22, 0.16, m_dark_m, r2=0.06)
        add_sphere(f"LampBulb_{gx}", (gx, -0.82, 4.14), 0.075, mat=m_bulb)

    # Papan menu A-frame di trotoar kiri
    add_box("MenuFront", (-2.15, -1.62, 0.56), (0.64, 0.04, 0.86), m_wood, rot=(math.radians(-12), 0, math.radians(15)))
    add_box("MenuBack", (-2.10, -1.36, 0.56), (0.64, 0.04, 0.86), m_wood, rot=(math.radians(12), 0, math.radians(15)))
    mp = add_textured_plane("MenuFace", (-2.16, -1.65, 0.58), 0.54, 0.68, m_menu, '-Y')
    mp.rotation_euler = (math.radians(-12), 0, math.radians(15))

    # 2 bangku kayu + 2 meja bundar teras + cangkir
    for side in (-1.65, 1.65):
        add_box(f"BenchSeat_{side}", (side, -0.58, 0.56), (1.18, 0.42, 0.06), m_wood_lt)
        add_box(f"BenchBack_{side}", (side, -0.39, 0.84), (1.18, 0.06, 0.42), m_wood_lt, rot=(math.radians(-10), 0, 0))
        for lx in (-0.52, 0.52):
            add_box(f"BenchLeg_{side}_{lx}", (side + lx, -0.58, 0.35), (0.06, 0.40, 0.42), m_dark_m)
            add_box(f"BenchArm_{side}_{lx}", (side + lx, -0.58, 0.72), (0.05, 0.42, 0.04), m_dark_m)
        # Meja teras + cangkir
        tx = side + (0.0 if side < 0 else -0.15)
        add_cyl(f"PatioBase_{side}", (tx, -1.16, 0.16), 0.24, 0.04, m_dark_m)
        add_cyl(f"PatioStem_{side}", (tx, -1.16, 0.48), 0.04, 0.62, m_dark_m)
        add_cyl(f"PatioTop_{side}", (tx, -1.16, 0.80), 0.34, 0.04, m_wood_lt)
        add_cyl(f"PatioCup_{side}", (tx + 0.06, -1.16, 0.86), 0.048, 0.075, m_cup, r2=0.058)

    # Pot tanaman samping + pakis gantung
    for px, py in ((-2.95, -0.95), (2.95, -0.88), (-3.25, -1.95)):
        add_cyl(f"Pot_{px}", (px, py, 0.34), 0.18, 0.40, m_pot, r2=0.24)
        for k in range(5):
            a = 2.0 * math.pi * k / 5.0
            add_sphere(f"Leaf_{px}_{k}", (px + math.cos(a) * 0.20, py + math.sin(a) * 0.20, 0.72 + (k % 2) * 0.12),
                       0.16, scale=(1.2, 0.7, 0.5), mat=m_leaf, rot=(0.4, 0.2, a), segs=10, rings=8)
    for hx in (-2.55, 2.55):
        add_pipe(f"HangWire_{hx}", (hx, -1.12, 2.52), (hx, -1.12, 2.08), 0.008, 0.008, m_dark_m)
        add_cyl(f"HangPot_{hx}", (hx, -1.12, 2.00), 0.14, 0.18, m_pot, r2=0.19)
        for k in range(6):
            a = 2.0 * math.pi * k / 6.0
            add_sphere(f"Fern_{hx}_{k}", (hx + math.cos(a) * 0.24, -1.12 + math.sin(a) * 0.24, 1.98),
                       0.15, scale=(1.3, 0.65, 0.45), mat=m_leaf, rot=(0.5, 0.0, a), segs=10, rings=6)

    export_glb(output_dir, "toko_kopi.glb")


# ============================================================
# 2. RUANGAN TOKO KOPI (INTERIOR) -> ruangan_toko_kopi.glb
# ============================================================

def build_ruangan_toko_kopi(output_dir):
    clear_scene()
    m_floor = tex_wood_planks("CafeWoodFloor", output_dir)
    m_tile = tex_cafe_tiles("CafeRunnerTile", output_dir)
    m_wall = make_mat("CreamInterior", 0.90, 0.85, 0.76, roughness=0.90)
    m_subway = tex_wood_planks("SubwayTile", output_dir, base=(0.94, 0.93, 0.90), dark=(0.76, 0.75, 0.72))
    m_wood = make_mat("BarWood", 0.48, 0.30, 0.16, roughness=0.58)
    m_wood_dk = make_mat("BeamWood", 0.34, 0.20, 0.10, roughness=0.68)
    m_metal = make_mat("EspressoSteel", 0.76, 0.78, 0.80, roughness=0.26, metallic=0.88)
    m_black = make_mat("IronBlack", 0.10, 0.11, 0.12, roughness=0.45, metallic=0.65)
    m_leather = make_mat("BoothLeather", 0.56, 0.30, 0.15, roughness=0.58)
    m_glass = make_mat("CaseGlass", 0.76, 0.88, 0.90, roughness=0.06, metallic=0.10, alpha=0.26, double_sided=True)
    m_sky = make_mat("WindowSky", 0.84, 0.92, 0.98, roughness=0.9, emission=(0.82, 0.90, 0.96), emission_strength=0.65)
    m_bulb = make_mat("PendantGlow", 1.0, 0.88, 0.58, roughness=0.2, emission=(1.0, 0.86, 0.50), emission_strength=2.2)
    m_leaf = make_mat("RoomPlant", 0.16, 0.44, 0.19, roughness=0.65)
    m_pot = make_mat("RoomPot", 0.62, 0.34, 0.22, roughness=0.78)
    m_donut_p = make_mat("DonutPink", 0.94, 0.55, 0.66, roughness=0.36)
    m_donut_c = make_mat("DonutChoc", 0.28, 0.15, 0.08, roughness=0.34)
    m_cake = make_mat("CakeCream", 0.94, 0.88, 0.76, roughness=0.65)
    m_cup = make_mat("BarCup", 0.95, 0.95, 0.93, roughness=0.35)
    m_bag = make_mat("CoffeeBag", 0.68, 0.56, 0.40, roughness=0.88)
    m_menu = tex_sign("WallMenu", output_dir, (0.12, 0.12, 0.13), (0.48, 0.30, 0.14), [
        ("KOPI SENJA", 18, 4, (0.98, 0.92, 0.74)),
        ("ES KOPI      18K", 70, 2, (0.92, 0.92, 0.90)),
        ("LATTE        24K", 98, 2, (0.92, 0.92, 0.90)),
        ("AMERICANO    16K", 126, 2, (0.92, 0.92, 0.90)),
        ("CAMILAN      12K", 154, 2, (0.92, 0.92, 0.90)),
    ], w=320, h=200)

    # Lantai kayu + karpet keramik motif di depan bar
    add_box("Floor", (0, 0, -0.05), (8.2, 6.8, 0.10), m_floor, uv_scale=0.55)
    add_textured_plane("TileRunner", (-1.95, 0.95, 0.004), 3.7, 1.35, m_tile, '+Z')

    # Dinding belakang & kiri + backsplash keramik + balok plafon terbuka
    add_box("BackWall", (0, 3.30, 1.90), (8.2, 0.22, 3.80), m_wall)
    add_box("LeftWall", (-4.0, 0.0, 1.90), (0.22, 6.8, 3.80), m_wall)
    add_box("Backsplash", (-1.95, 3.16, 1.35), (3.85, 0.06, 1.25), m_subway, uv_scale=0.8)
    # Dinding kanan dengan jendela besar bercahaya siang
    add_box("RightWallB", (4.0, 0.0, 0.42), (0.22, 6.8, 0.85), m_wall)
    add_box("RightWallT", (4.0, 0.0, 3.45), (0.22, 6.8, 0.72), m_wall)
    add_box("RightWallF", (4.0, -2.55, 1.90), (0.22, 1.7, 3.80), m_wall)
    add_box("RightWallBk", (4.0, 2.65, 1.90), (0.22, 1.5, 3.80), m_wall)
    add_box("RightSky", (4.22, 0.10, 1.98), (0.04, 3.75, 2.28), m_sky)
    for wy in (-1.65, -0.45, 0.75, 1.85):
        add_box(f"WinBarV_{wy}", (4.0, wy, 1.98), (0.14, 0.09, 2.28), m_wood)
    add_box("WinBarH", (4.0, 0.10, 2.15), (0.14, 3.65, 0.09), m_wood)
    # Balok kayu langit-langit
    for by in (-2.4, -0.6, 1.2, 3.0):
        add_box(f"Beam_{by}", (0, by, 3.68), (8.2, 0.22, 0.24), m_wood_dk)

    # Meja bar barista + panel kayu
    add_box("CounterBody", (-1.95, 1.85, 0.46), (3.50, 0.82, 0.92), m_wood)
    add_box("CounterTop", (-1.95, 1.85, 0.95), (3.62, 0.94, 0.07), m_wood_dk)
    for px in (-3.25, -2.40, -1.55):
        add_box(f"CPanel_{px}", (px, 1.43, 0.46), (0.68, 0.05, 0.66), m_wood_dk)

    # Mesin espresso + grinder + tumpukan cangkir + POS
    add_box("EspBody", (-2.65, 2.02, 1.22), (0.92, 0.56, 0.48), m_metal, bevel=0.02)
    add_box("EspTop", (-2.65, 2.02, 1.48), (0.86, 0.50, 0.04), m_black)
    for cx in (-2.88, -2.66, -2.44):
        add_cyl(f"TopCup_{cx}", (cx, 2.02, 1.54), 0.042, 0.08, m_cup, r2=0.048)
    add_box("Grinder", (-1.92, 2.04, 1.20), (0.22, 0.26, 0.42), m_black)
    add_cyl("Hopper", (-1.92, 2.04, 1.52), 0.09, 0.24, m_glass, r2=0.12)
    add_box("POSTablet", (-1.52, 1.72, 1.12), (0.26, 0.04, 0.20), m_black, rot=(math.radians(-22), 0, 0))

    # Etalase kue kaca lengkung + donat & cake
    add_box("CaseBase", (-0.65, 1.82, 0.99), (0.98, 0.72, 0.08), m_black)
    add_box("CaseGlassFront", (-0.65, 1.47, 1.32), (0.96, 0.03, 0.62), m_glass)
    add_box("CaseGlassTop", (-0.65, 1.82, 1.62), (0.96, 0.70, 0.03), m_glass)
    for sz in (1.16, 1.36):
        add_box(f"CaseShelf_{sz}", (-0.65, 1.82, sz), (0.90, 0.56, 0.025), m_glass)
        for dx, mc in ((-0.92, m_donut_p), (-0.70, m_donut_c), (-0.48, m_donut_p)):
            add_torus(f"Donut_{sz}_{dx}", (dx, 1.76, sz + 0.04), 0.068, 0.028, mc, maj=16, min_s=8)
        add_box(f"Cake_{sz}", (-0.30, 1.84, sz + 0.06), (0.14, 0.14, 0.09), m_cake)

    # Papan menu dinding + rak kopi + kantong biji
    add_box("MenuBoardBack", (-1.95, 3.16, 2.65), (2.25, 0.06, 1.18), m_wood_dk)
    add_textured_plane("MenuBoardFace", (-1.95, 3.12, 2.65), 2.10, 1.05, m_menu, '-Y')
    for sz in (1.55, 2.05, 2.55):
        add_box(f"Shelf_{sz}", (1.15, 3.04, sz), (1.45, 0.30, 0.045), m_wood)
        for bx in (0.65, 0.92, 1.20, 1.48):
            add_box(f"Bag_{sz}_{bx}", (bx, 3.04, sz + 0.15), (0.16, 0.11, 0.25), m_bag, bevel=0.015)

    # 5 lampu gantung hitam
    for lx, ly in ((-2.8, 1.7), (-1.4, 1.7), (0.2, 1.9), (1.9, 1.4), (1.9, -0.6)):
        add_pipe(f"Cord_{lx}_{ly}", (lx, ly, 3.66), (lx, ly, 2.55), 0.012, 0.012, m_black)
        add_cyl(f"Shade_{lx}_{ly}", (lx, ly, 2.46), 0.22, 0.20, m_black, r2=0.06)
        add_sphere(f"Bulb_{lx}_{ly}", (lx, ly, 2.38), 0.065, mat=m_bulb)

    # Sofa booth kanan + meja
    for by in (1.55, -0.55):
        add_box(f"BoothBase_{by}", (3.25, by, 0.24), (1.08, 0.72, 0.48), m_leather, bevel=0.03)
        add_box(f"BoothBack_{by}", (3.25, by + (0.34 if by > 0 else -0.34), 0.68), (1.08, 0.16, 0.88), m_leather, bevel=0.03)
    add_cyl("BoothStem", (3.20, 0.50, 0.36), 0.05, 0.72, m_black)
    add_box("BoothTop", (3.20, 0.50, 0.74), (0.98, 0.72, 0.05), m_wood)

    # Meja & kursi foreground kanan-tengah
    tx, ty = 1.25, -1.15
    add_cyl("FgStem", (tx, ty, 0.36), 0.048, 0.72, m_black)
    add_cyl("FgBase", (tx, ty, 0.02), 0.28, 0.04, m_black)
    add_box("FgTop", (tx, ty, 0.74), (0.92, 0.92, 0.05), m_wood, bevel=0.01)
    for ox, oy, rz in ((-0.78, 0.0, math.radians(-90)), (0.78, 0.0, math.radians(90)), (0.0, 0.78, math.radians(180))):
        cx, cy = tx + ox, ty + oy
        add_box(f"ChairS_{ox}_{oy}", (cx, cy, 0.44), (0.42, 0.42, 0.045), m_wood, rot=(0, 0, rz), bevel=0.01)
        back_x = cx - math.sin(rz) * 0.18
        back_y = cy - math.cos(rz) * 0.18
        add_box(f"ChairB_{ox}_{oy}", (back_x, back_y, 0.69), (0.42, 0.045, 0.32), m_wood, rot=(0, 0, rz), bevel=0.01)
        for lx in (-0.17, 0.17):
            for ly in (-0.17, 0.17):
                add_pipe(f"CLeg_{ox}_{oy}_{lx}_{ly}", (cx + lx, cy + ly, 0.0), (cx + lx, cy + ly, 0.44), 0.018, 0.018, m_wood_dk)

    # Tanaman pot sudut
    for px, py in ((0.15, 2.75), (-3.45, -1.85)):
        add_cyl(f"PlPot_{px}", (px, py, 0.22), 0.18, 0.44, m_pot, r2=0.24)
        for k in range(5):
            a = 2.0 * math.pi * k / 5.0
            add_sphere(f"PlLf_{px}_{k}", (px + math.cos(a) * 0.22, py + math.sin(a) * 0.22, 0.66 + (k % 2) * 0.18),
                       0.18, scale=(1.2, 0.75, 0.48), mat=m_leaf, rot=(0.45, 0.0, a), segs=10, rings=6)

    export_glb(output_dir, "ruangan_toko_kopi.glb")


# ============================================================
# 3. MEJA KOPI (CLOSE-UP HERO PROP) -> meja_kopi.glb
# ============================================================

def build_meja_kopi(output_dir):
    clear_scene()
    m_wood = tex_wood_planks("TableOakTop", output_dir, base=(0.60, 0.39, 0.21), dark=(0.44, 0.27, 0.13))
    m_chair = make_mat("ChairOak", 0.50, 0.31, 0.16, roughness=0.58)
    m_black = make_mat("TableBlackBase", 0.10, 0.11, 0.12, roughness=0.45, metallic=0.72)
    m_glass = make_mat("ClearCupGlass", 0.88, 0.94, 0.96, roughness=0.05, alpha=0.28, double_sided=True)
    m_iced = make_mat("IcedCoffee", 0.56, 0.37, 0.22, roughness=0.32)
    m_ice = make_mat("IceCube", 0.90, 0.96, 1.0, roughness=0.08, alpha=0.55)
    m_straw = tex_striped_awning("StrawStripe", output_dir, (0.94, 0.52, 0.52), (0.96, 0.96, 0.95), 8)
    m_ceramic = make_mat("SpeckledCeramic", 0.94, 0.91, 0.86, roughness=0.34)
    m_plate = make_mat("WhitePlate", 0.97, 0.97, 0.95, roughness=0.24)
    m_latte = tex_latte_art("LatteArtTop", output_dir)
    m_dough = make_mat("DoughTan", 0.82, 0.62, 0.38, roughness=0.78)
    m_pink = make_mat("PinkIcing", 0.96, 0.56, 0.68, roughness=0.30)
    m_pastel = make_mat("GreenPastel", 0.66, 0.80, 0.62, roughness=0.76)
    m_risol = make_mat("RisolGold", 0.82, 0.54, 0.22, roughness=0.82)
    m_napkin = make_mat("PaperNapkin", 0.96, 0.95, 0.93, roughness=0.92)
    m_soil = make_mat("SoilDark", 0.24, 0.16, 0.11, roughness=0.95)
    m_succ = make_mat("Succulent", 0.30, 0.56, 0.30, roughness=0.62)
    m_num = tex_sign("TableNum07", output_dir, (0.76, 0.58, 0.36), (0.48, 0.32, 0.16),
                     [("07", 30, 12, (0.14, 0.10, 0.07))], w=160, h=160)

    # Meja bundar (tinggi atas = Z 0.76)
    add_cyl("BaseDisk", (0, 0, 0.015), 0.30, 0.03, m_black, verts=28)
    add_cyl("Stem", (0, 0, 0.375), 0.045, 0.70, m_black, verts=20)
    add_cyl("TableTop", (0, 0, 0.74), 0.56, 0.04, m_wood, verts=42)
    tz = 0.76

    # 2 kursi kafe lengkung di belakang kiri & kanan agar fokus close-up tetap terbuka
    for sx, sy, ang in ((-0.62, 0.42, math.radians(-35)), (0.62, 0.42, math.radians(35))):
        add_cyl(f"ChSeat_{sx}", (sx, sy, 0.44), 0.21, 0.04, m_chair, verts=24)
        add_box(f"ChBack_{sx}", (sx - math.sin(ang) * 0.19, sy + math.cos(ang) * 0.19, 0.74),
                (0.36, 0.045, 0.28), m_chair, rot=(0, 0, ang), bevel=0.01)
        for lx in (-0.14, 0.14):
            for ly in (-0.14, 0.14):
                add_pipe(f"ChL_{sx}_{lx}_{ly}", (sx + lx, sy + ly, 0.0), (sx + lx * 0.85, sy + ly * 0.85, 0.44),
                         0.017, 0.019, m_chair)

    # Gelas es kopi susu tinggi + es batu + sedotan belang
    ix, iy = -0.22, -0.06
    add_cyl("IcedLiquid", (ix, iy, tz + 0.105), 0.056, 0.19, m_iced, r2=0.070, verts=22)
    for k, (ox, oy, oz) in enumerate(((0.01, -0.01, 0.195), (-0.02, 0.01, 0.198), (0.02, 0.02, 0.190))):
        add_box(f"Ice_{k}", (ix + ox, iy + oy, tz + oz), (0.036, 0.036, 0.034), m_ice,
                rot=(0.3 * k, 0.4, 0.5 * k), bevel=0.005)
    add_cyl("IcedGlass", (ix, iy, tz + 0.115), 0.062, 0.23, m_glass, r2=0.078, verts=16)
    add_pipe("Straw", (ix - 0.01, iy, tz + 0.06), (ix - 0.05, iy - 0.01, tz + 0.31), 0.008, 0.008, m_straw, verts=12)

    # Cangkir latte keramik + gagang + latte art
    lx, ly = 0.01, 0.09
    add_sphere("LatteCup", (lx, ly, tz + 0.062), 0.088, scale=(1.0, 1.0, 0.72), mat=m_ceramic, segs=24, rings=14)
    add_cyl("LatteRim", (lx, ly, tz + 0.095), 0.086, 0.020, m_ceramic, verts=24)
    add_torus("LatteHandle", (lx + 0.092, ly, tz + 0.065), 0.038, 0.011, m_ceramic,
              rot=(math.radians(90), 0, 0), maj=18, min_s=8)
    add_cyl("LatteTopDisc", (lx, ly, tz + 0.106), 0.078, 0.006, m_latte, verts=24)
    ensure_box_uv(bpy.data.objects["LatteTopDisc"], scale=6.2)

    # Piring putih + 2 donat merah muda + pastel hijau + risoles
    px, py = 0.14, -0.18
    add_cyl("Plate", (px, py, tz + 0.012), 0.155, 0.020, m_plate, verts=30, r2=0.175)
    for ox, oy in ((-0.045, -0.052), (0.048, 0.038)):
        add_torus(f"DonutBase_{ox}", (px + ox, py + oy, tz + 0.040), 0.042, 0.018, m_dough, maj=20, min_s=10)
        add_torus(f"DonutIce_{ox}", (px + ox, py + oy, tz + 0.047), 0.041, 0.015, m_pink, maj=20, min_s=10)
    add_sphere("Pastel", (px - 0.072, py + 0.045, tz + 0.038), 0.048, scale=(1.15, 0.72, 0.56), mat=m_pastel, segs=16, rings=10)
    add_cyl("Risol", (px + 0.058, py - 0.055, tz + 0.042), 0.024, 0.105, m_risol,
            rot=(0, math.radians(90), math.radians(-22)), verts=16)

    # Tempat tisu kayu + tisu putih
    nx, ny = 0.25, 0.14
    add_box("NapBase", (nx, ny, tz + 0.010), (0.14, 0.068, 0.020), m_chair)
    add_box("NapF", (nx, ny - 0.028, tz + 0.055), (0.14, 0.014, 0.090), m_chair, bevel=0.004)
    add_box("NapB", (nx, ny + 0.028, tz + 0.055), (0.14, 0.014, 0.090), m_chair, bevel=0.004)
    add_box("NapPaper", (nx, ny, tz + 0.088), (0.125, 0.032, 0.135), m_napkin)

    # Nomor meja kayu 07 menghadap -Y
    add_box("NumStand", (0.21, -0.01, tz + 0.052), (0.092, 0.045, 0.104), m_chair, rot=(math.radians(-12), 0, 0))
    nt = add_textured_plane("NumFace", (0.21, -0.034, tz + 0.054), 0.082, 0.088, m_num, '-Y')
    nt.rotation_euler = (math.radians(-12), 0, 0)

    # Toples sukulen kecil
    jx, jy = 0.39, 0.04
    add_cyl("JarSoil", (jx, jy, tz + 0.035), 0.046, 0.068, m_soil, verts=18)
    add_cyl("JarGlass", (jx, jy, tz + 0.048), 0.052, 0.094, m_glass, verts=20)
    for k in range(7):
        a = 2.0 * math.pi * k / 7.0
        add_sphere(f"Succ_{k}", (jx + math.cos(a) * 0.028, jy + math.sin(a) * 0.028, tz + 0.105),
                   0.026, scale=(1.2, 0.55, 0.42), mat=m_succ, rot=(0.45, 0.0, a), segs=10, rings=6)
    add_sphere("SuccTop", (jx, jy, tz + 0.122), 0.020, scale=(1.0, 1.0, 0.7), mat=m_succ)

    export_glb(output_dir, "meja_kopi.glb")


# ============================================================
# 4. HANDPHONE OJOL (HERO PROP) -> handphone_ojol.glb
# ============================================================

def build_handphone_ojol(output_dir):
    clear_scene()
    m_frame = make_mat("PhoneTitanium", 0.15, 0.16, 0.18, roughness=0.28, metallic=0.88)
    m_back = make_mat("PhoneBackGlass", 0.10, 0.11, 0.13, roughness=0.35, metallic=0.40)
    m_bezel = make_mat("PhoneBezel", 0.04, 0.04, 0.05, roughness=0.14)
    m_lens = make_mat("CamLens", 0.03, 0.05, 0.09, roughness=0.05, metallic=0.65)
    m_flash = make_mat("CamFlash", 0.98, 0.95, 0.85, roughness=0.18, emission=(1.0, 0.95, 0.82), emission_strength=0.6)
    m_screen = tex_phone_ui(output_dir)

    # Skala tampilan hero (0.45 x 0.96 m). Saat dipasang ke tangan karakter skala 0.16!
    add_box("Body", (0, 0, 0.48), (0.46, 0.044, 0.96), m_frame, bevel=0.018)
    add_box("FrontGlass", (0, -0.023, 0.48), (0.435, 0.006, 0.935), m_bezel, bevel=0.008)
    add_textured_plane("ScreenUI", (0, -0.027, 0.48), 0.405, 0.880, m_screen, '-Y')
    # Notch / Dynamic Island + speaker
    add_box("Notch", (0, -0.028, 0.886), (0.125, 0.004, 0.026), m_bezel, bevel=0.004)
    # Tombol daya & volume samping
    add_box("PowerBtn", (0.234, 0, 0.56), (0.012, 0.014, 0.11), m_frame, bevel=0.003)
    add_box("VolUp", (-0.234, 0, 0.64), (0.012, 0.014, 0.08), m_frame, bevel=0.003)
    add_box("VolDn", (-0.234, 0, 0.53), (0.012, 0.014, 0.08), m_frame, bevel=0.003)
    # Bagian belakang & modul kamera 3 lensa
    add_box("BackPanel", (0, 0.023, 0.48), (0.425, 0.006, 0.92), m_back, bevel=0.008)
    add_box("CamIsland", (-0.11, 0.032, 0.80), (0.165, 0.018, 0.175), m_frame, bevel=0.010)
    for lx, lz in ((-0.145, 0.842), (-0.145, 0.758), (-0.072, 0.800)):
        add_cyl(f"Lens_{lx}_{lz}", (lx, 0.043, lz), 0.032, 0.014, m_lens, verts=18, rot=(math.radians(90), 0, 0))
    add_cyl("Flash", (-0.072, 0.043, 0.848), 0.014, 0.008, m_flash, verts=14, rot=(math.radians(90), 0, 0))

    export_glb(output_dir, "handphone_ojol.glb")


# ============================================================
# 5A. JALAN KOTA 1: BOULEVARD & JPO -> jalan_kota_1_boulevard.glb
# ============================================================

def build_jalan_kota_1_boulevard(output_dir):
    clear_scene()
    m_asphalt = make_mat("RoadAsp", 0.22, 0.23, 0.25, roughness=0.92)
    m_line = make_mat("RoadLine", 0.94, 0.94, 0.92, roughness=0.82)
    m_sw = make_mat("Sidewalk", 0.78, 0.66, 0.56, roughness=0.86)
    m_curb_b = make_mat("CurbBlk", 0.10, 0.11, 0.12, roughness=0.82)
    m_grass = make_mat("MedianGrass", 0.22, 0.52, 0.22, roughness=0.90)
    m_concrete = make_mat("Concrete", 0.68, 0.68, 0.66, roughness=0.85)
    m_steel = make_mat("JPOSteel", 0.52, 0.56, 0.60, roughness=0.38, metallic=0.72)
    m_glass = make_mat("JPOGlass", 0.64, 0.82, 0.88, roughness=0.10, alpha=0.35, double_sided=True)
    m_trunk = make_mat("PalmTrunk", 0.42, 0.30, 0.20, roughness=0.90)
    m_leaf = make_mat("PalmLeaf", 0.18, 0.48, 0.20, roughness=0.72)
    m_lamp = make_mat("StreetLamp", 0.98, 0.95, 0.80, roughness=0.25, emission=(1.0, 0.94, 0.76), emission_strength=1.2)
    m_sign = tex_sign("BlvdSign", output_dir, (0.08, 0.46, 0.24), (0.94, 0.96, 0.94),
                      [("JL. SUDIRMAN", 28, 3, (1.0, 1.0, 1.0)), ("THAMRIN  >", 74, 3, (1.0, 1.0, 1.0))],
                      w=320, h=128)
    m_win1 = tex_skyscraper_windows("TowerWin1", output_dir, (0.52, 0.64, 0.76))
    m_win2 = tex_skyscraper_windows("TowerWin2", output_dir, (0.72, 0.74, 0.76), (0.28, 0.38, 0.46))
    m_win3 = tex_skyscraper_windows("TowerWin3", output_dir, (0.38, 0.58, 0.70), (0.20, 0.36, 0.48))

    # Jalan 6 lajur + garis putus-putus + median hijau
    add_box("Asphalt", (0, 1.0, -0.08), (19.0, 34.0, 0.16), m_asphalt)
    for lx in (-6.5, -3.9, 3.9, 6.5):
        for ly in range(-14, 17, 4):
            add_box(f"Dash_{lx}_{ly}", (lx, ly, 0.008), (0.16, 1.85, 0.01), m_line)
    # Zebra cross dekat JPO
    for zx in [(-8.6 + i * 0.95) for i in range(19)]:
        if abs(zx) > 1.5:
            add_box(f"Zebra_{zx:.1f}", (zx, -2.5, 0.008), (0.48, 2.2, 0.01), m_line)

    add_box("Median", (0, 1.0, 0.10), (2.4, 34.0, 0.20), m_grass)
    for i, cy in enumerate(range(-14, 18, 2)):
        mc = m_line if i % 2 == 0 else m_curb_b
        add_box(f"MCurbL_{i}", (-1.22, cy, 0.11), (0.14, 2.0, 0.22), mc)
        add_box(f"MCurbR_{i}", (1.22, cy, 0.11), (0.14, 2.0, 0.22), mc)
        add_box(f"SCurbL_{i}", (-9.5, cy, 0.11), (0.16, 2.0, 0.22), mc)
        add_box(f"SCurbR_{i}", (9.5, cy, 0.11), (0.16, 2.0, 0.22), mc)
    for py in (-9.5, -2.5, 11.0):
        add_palm_tree(f"MedPalm_{py}", 0, py, 0.20, 4.6, m_trunk, m_leaf)
        add_pipe(f"LampP_{py}", (0, py + 3.0, 0.20), (0, py + 3.0, 6.2), 0.09, 0.06, m_steel)
        add_pipe(f"LampAL_{py}", (0, py + 3.0, 6.1), (-1.4, py + 3.0, 6.35), 0.05, 0.04, m_steel)
        add_pipe(f"LampAR_{py}", (0, py + 3.0, 6.1), (1.4, py + 3.0, 6.35), 0.05, 0.04, m_steel)

    # Trotoar + halte bus + rambu jalan
    add_box("SWLeft", (-11.4, 1.0, 0.09), (3.6, 34.0, 0.18), m_sw)
    add_box("SWRight", (11.4, 1.0, 0.09), (3.6, 34.0, 0.18), m_sw)
    add_box("BusRoof", (11.4, -5.0, 2.65), (2.0, 4.4, 0.14), m_steel)
    add_box("BusBack", (12.2, -5.0, 1.40), (0.12, 4.2, 2.40), m_glass)
    for sy in (-7.0, -3.0):
        add_pipe(f"BusPost_{sy}", (10.6, sy, 0.18), (10.6, sy, 2.60), 0.06, 0.06, m_steel)
    add_pipe("SignPole", (-10.4, -5.5, 0.18), (-10.4, -5.5, 4.5), 0.08, 0.08, m_steel)
    add_textured_plane("SignFace", (-9.1, -5.5, 4.15), 2.5, 1.0, m_sign, '-Y')

    # Jembatan layang LRT / viaduct di atas median & trotoar
    add_box("ViaductDeck", (0, 6.5, 8.6), (38.0, 4.6, 1.35), m_concrete)
    add_box("ViaParF", (0, 4.3, 9.55), (38.0, 0.25, 0.85), m_concrete)
    add_box("ViaParB", (0, 8.7, 9.55), (38.0, 0.25, 0.85), m_concrete)
    for px in (-10.8, 0.0, 10.8):
        add_cyl(f"ViaPier_{px}", (px, 6.5, 4.1), 0.72, 8.2, m_concrete, verts=16)
        add_box(f"ViaCap_{px}", (px, 6.5, 7.65), (1.8, 3.8, 0.75), m_concrete)

    # JPO baja + kaca + tangga di kedua trotoar
    add_box("JPOFloor", (0, 1.5, 5.2), (21.6, 2.4, 0.28), m_steel)
    add_box("JPORoof", (0, 1.5, 7.5), (21.6, 2.7, 0.20), m_steel)
    add_box("JPOWallF", (0, 0.35, 6.2), (21.4, 0.06, 1.65), m_glass)
    add_box("JPOWallB", (0, 2.65, 6.2), (21.4, 0.06, 1.65), m_glass)
    for sx in (-10.6, 10.6):
        add_pipe(f"JPOLeg1_{sx}", (sx, 0.4, 0.18), (sx, 0.4, 5.2), 0.14, 0.14, m_steel)
        add_pipe(f"JPOLeg2_{sx}", (sx, 2.6, 0.18), (sx, 2.6, 5.2), 0.14, 0.14, m_steel)
        add_box(f"JPOStair_{sx}", (sx + (1.2 if sx > 0 else -1.2), -2.4, 2.68),
                (1.4, 8.8, 0.35), m_steel, rot=(math.radians(-30), 0, 0))

    # Gedung pencakar langit samping + siluet menara berpuncak lengkung Jakarta
    towers = [
        (-16.8, -6.0, 6.8, 8.5, 22.0, m_win2),
        (-16.5, 6.0, 6.8, 9.0, 26.0, m_win1),
        (16.8, -5.0, 7.0, 8.5, 24.0, m_win1),
        (16.5, 7.0, 7.0, 9.0, 28.0, m_win2),
        (-7.5, 22.5, 6.5, 5.5, 22.0, m_win3),
        (6.8, 22.0, 7.2, 5.8, 27.0, m_win1),
        (0.5, 24.0, 6.0, 5.0, 19.0, m_win2),
    ]
    for i, (tx, ty, w, d, h, tm) in enumerate(towers):
        add_box(f"Tower_{i}", (tx, ty, h * 0.5), (w, d, h), tm, uv_scale=0.14)
    # Puncak lengkung khas di menara (-7.5, 22.5)
    add_cyl("SpireFin", (-7.5, 22.5, 24.8), 2.8, 5.6, m_win3, r2=0.15, verts=16)

    # Kendaraan latar sederhana (prefix Traffic_)
    m_tire = make_mat("TrTire", 0.08, 0.08, 0.09)
    m_rim = make_mat("TrRim", 0.72, 0.74, 0.76, metallic=0.8)
    add_simple_car("Traffic_WhiteCar", -5.1, -6.0, 0.0, 1, make_mat("CarW", 0.94, 0.94, 0.92), m_glass, m_tire, m_rim, m_lamp)
    add_simple_car("Traffic_BlueCar", 5.1, -1.5, 0.0, -1, make_mat("CarB", 0.16, 0.45, 0.78), m_glass, m_tire, m_rim, m_lamp)
    add_box("Traffic_Bus", (7.8, 4.0, 1.55), (2.5, 8.2, 2.9), make_mat("BusBlue", 0.14, 0.48, 0.76), bevel=0.08)

    export_glb(output_dir, "jalan_kota_1_boulevard.glb")


# ============================================================
# 5B. JALAN KOTA 2: KAWASAN RUKO -> jalan_kota_2_ruko.glb
# ============================================================

def build_jalan_kota_2_ruko(output_dir):
    clear_scene()
    m_asp = make_mat("RukoAsphalt", 0.22, 0.23, 0.25, roughness=0.92)
    m_sw = make_mat("RukoSW", 0.76, 0.74, 0.70, roughness=0.85)
    m_line = make_mat("RukoLine", 0.94, 0.94, 0.92, roughness=0.82)
    m_curb_b = make_mat("RukoCurbB", 0.10, 0.11, 0.12, roughness=0.82)
    m_tac = make_mat("RukoTac", 0.88, 0.72, 0.18, roughness=0.72)
    m_roof = make_mat("ClayRoof", 0.68, 0.34, 0.20, roughness=0.82)
    m_glass = make_mat("RukoGlass", 0.64, 0.78, 0.84, roughness=0.10, alpha=0.35, double_sided=True)
    m_pole = make_mat("ConcretePole", 0.60, 0.60, 0.58, roughness=0.85)
    m_wire = make_mat("WireBlk", 0.08, 0.08, 0.09, roughness=0.65)
    m_trunk = make_mat("TreeTrunk", 0.38, 0.26, 0.16, roughness=0.90)
    m_leaf = make_mat("TreeLeaf", 0.18, 0.48, 0.20, roughness=0.70)
    m_ac = make_mat("ACUnit", 0.86, 0.86, 0.84, roughness=0.65)
    m_sign_st = tex_sign("JlPemuda", output_dir, (0.08, 0.48, 0.24), (0.94, 0.96, 0.94),
                         [("JL. PEMUDA", 24, 3, (1.0, 1.0, 1.0))], w=256, h=76)

    # Jalan + zebra cross + trotoar + curb
    add_box("Asphalt", (0, 0, -0.08), (8.4, 28.0, 0.16), m_asp)
    add_box("SWLeft", (-5.7, 0, 0.08), (3.0, 28.0, 0.16), m_sw)
    add_box("SWRight", (5.7, 0, 0.08), (3.0, 28.0, 0.16), m_sw)
    add_box("TacL", (-4.75, 0, 0.165), (0.28, 27.6, 0.015), m_tac)
    add_box("TacR", (4.75, 0, 0.165), (0.28, 27.6, 0.015), m_tac)
    for zx in [(-3.4 + i * 0.85) for i in range(9)]:
        add_box(f"Zebra_{zx:.1f}", (zx, -4.5, 0.008), (0.44, 2.2, 0.01), m_line)
    for ly in range(-1, 14, 4):
        add_box(f"Dash_{ly}", (0, ly, 0.008), (0.14, 1.9, 0.01), m_line)
    for i, cy in enumerate(range(-12, 14, 2)):
        mc = m_line if i % 2 == 0 else m_curb_b
        add_box(f"CL_{i}", (-4.2, cy, 0.09), (0.15, 2.0, 0.18), mc)
        add_box(f"CR_{i}", (4.2, cy, 0.09), (0.15, 2.0, 0.18), mc)

    # Barisan 4 ruko kiri menghadap +X (ke jalan raya)
    rukos = [
        ("APOTEK", -6.5, 4.4, 6.8, (0.38, 0.70, 0.72), (0.16, 0.54, 0.36)),
        ("WARUNG MAKAN", -2.0, 4.4, 6.6, (0.94, 0.80, 0.44), (0.86, 0.44, 0.16)),
        ("MINIMARET", 2.6, 4.6, 9.2, (0.84, 0.48, 0.44), (0.18, 0.40, 0.74)),
        ("KELONTONG", 7.3, 4.6, 6.5, (0.64, 0.80, 0.62), (0.76, 0.24, 0.22)),
    ]
    for label, cy, width, height, col_w, col_a in rukos:
        mw = make_mat(f"Wall_{label}", *col_w, roughness=0.86)
        ma = tex_striped_awning(f"Awn_{label}", output_dir, col_a, (0.96, 0.96, 0.94), 10)
        ms = tex_sign(f"Sign_{label}", output_dir, (0.96, 0.94, 0.88), col_a,
                      [(label, 30, 3 if len(label) > 8 else 4, col_a)], w=320, h=96)
        add_box(f"Ruko_{label}", (-9.5, cy, height * 0.5 + 0.16), (4.6, width, height), mw)
        add_box(f"RukoRoof_{label}", (-9.5, cy, height + 0.45), (5.0, width + 0.2, 0.62), m_roof)
        add_box(f"RukoGlass_{label}", (-7.18, cy, 1.38), (0.06, width * 0.74, 2.2), m_glass)
        add_box(f"RukoWin2_{label}", (-7.18, cy, 4.65), (0.06, width * 0.62, 1.55), m_glass)
        add_box(f"RukoAC_{label}", (-7.02, cy + width * 0.36, 4.25), (0.34, 0.68, 0.46), m_ac)
        add_textured_plane(f"RukoSign_{label}", (-7.13, cy, 3.38), width * 0.78, 0.82, ms, '+X')
        awn = add_box(f"RukoAwn_{label}", (-6.55, cy, 2.68), (1.35, width * 0.94, 0.08), ma,
                      rot=(0, math.radians(-20), 0))
        ensure_box_uv(awn, 0.8)

    # Bangunan rendah kanan sebagai pengimbang sudut
    for i, cy in enumerate((-5.0, 2.0, 8.2)):
        mr = make_mat(f"RightR_{i}", 0.84 - i * 0.06, 0.78, 0.68, roughness=0.88)
        add_box(f"RBldg_{i}", (9.4, cy, 3.2), (4.4, 5.2, 6.2), mr)
        add_box(f"RRoof_{i}", (9.4, cy, 6.55), (4.8, 5.5, 0.55), m_roof)
        add_box(f"RWin_{i}", (7.18, cy, 1.6), (0.06, 2.6, 2.2), m_glass)

    # Pohon trotoar, rambu JL. PEMUDA, tiang listrik + kabel
    add_round_tree("TreeL", -5.2, -10.2, 0.16, 2.6, 1.45, m_trunk, m_leaf)
    add_round_tree("TreeR", 5.2, 4.5, 0.16, 2.6, 1.40, m_trunk, m_leaf)
    add_pipe("JlPole", (-4.8, -6.2, 0.16), (-4.8, -6.2, 2.9), 0.055, 0.055, m_pole)
    add_textured_plane("JlSign", (-4.3, -6.2, 2.75), 1.35, 0.40, m_sign_st, '-Y')

    pole_ys = (-8.8, 0.5, 9.8)
    for py in pole_ys:
        add_cyl(f"UPole_{py}", (-4.6, py, 3.65), 0.12, 7.0, m_pole, r2=0.08, verts=12)
        add_box(f"Cross_{py}", (-4.6, py, 6.55), (1.35, 0.12, 0.12), m_pole)
    for ox in (-5.1, -4.6, -4.1):
        for i in range(len(pole_ys) - 1):
            y0, y1 = pole_ys[i], pole_ys[i + 1]
            ym = (y0 + y1) * 0.5
            add_curve_tube(f"Wire_{ox}_{i}", [(ox, y0, 6.60), (ox, ym, 6.08), (ox, y1, 6.60)],
                           0.022, m_wire, res=8, bev_res=2)

    # Mobil latar sederhana
    m_tire = make_mat("TrT2", 0.08, 0.08, 0.09)
    m_rim = make_mat("TrR2", 0.72, 0.74, 0.76, metallic=0.8)
    m_lamp = make_mat("TrL2", 1.0, 0.96, 0.84, emission=(1.0, 0.95, 0.8), emission_strength=1.0)
    add_simple_car("Traffic_WhiteMPV", 1.9, -1.5, 0.0, -1, make_mat("CarW2", 0.95, 0.95, 0.93), m_glass, m_tire, m_rim, m_lamp)
    add_simple_car("Traffic_Angkot", -1.9, 5.5, 0.0, 1, make_mat("AngkotB", 0.22, 0.56, 0.82), m_glass, m_tire, m_rim, m_lamp)

    export_glb(output_dir, "jalan_kota_2_ruko.glb")


# ============================================================
# 5C. JALAN KOTA 3: FLYOVER & SIMPANG -> jalan_kota_3_flyover.glb
# ============================================================

def build_jalan_kota_3_flyover(output_dir):
    clear_scene()
    m_asp = make_mat("FlyAsphalt", 0.21, 0.22, 0.24, roughness=0.92)
    m_line = make_mat("FlyLine", 0.94, 0.94, 0.92, roughness=0.82)
    m_sw = make_mat("FlySW", 0.74, 0.73, 0.70, roughness=0.85)
    m_conc = make_mat("FlyConcrete", 0.68, 0.67, 0.64, roughness=0.86)
    m_grass = make_mat("FlyGrass", 0.24, 0.52, 0.22, roughness=0.90)
    m_roof = make_mat("HouseRoof", 0.68, 0.34, 0.20, roughness=0.84)
    m_house = make_mat("HouseWall", 0.88, 0.82, 0.74, roughness=0.88)
    m_trunk = make_mat("FlyPalmT", 0.42, 0.30, 0.20, roughness=0.90)
    m_leaf = make_mat("FlyPalmL", 0.18, 0.48, 0.20, roughness=0.72)
    m_steel = make_mat("FlySteel", 0.40, 0.44, 0.48, roughness=0.45, metallic=0.68)
    m_red = make_mat("TLRed", 0.95, 0.18, 0.18, emission=(1.0, 0.2, 0.2), emission_strength=2.0)
    m_grn = make_mat("TLGrn", 0.18, 0.92, 0.36, emission=(0.2, 1.0, 0.36), emission_strength=2.0)
    m_win = tex_skyscraper_windows("FlyTowerWin", output_dir, (0.52, 0.66, 0.78))
    m_win2 = tex_skyscraper_windows("FlyTowerWin2", output_dir, (0.76, 0.74, 0.70))
    m_sign = tex_sign("FlySign", output_dir, (0.08, 0.46, 0.24), (0.94, 0.96, 0.94),
                      [("< BANDARA", 26, 3, (1.0, 1.0, 1.0)), ("SUDIRMAN >", 74, 3, (1.0, 1.0, 1.0))],
                      w=340, h=128)

    # Simpang 4 aspal + 4 sudut trotoar
    add_box("BaseRoad", (0, 0, -0.08), (36.0, 36.0, 0.16), m_asp)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(f"QuadSW_{sx}_{sy}", (sx * 12.2, sy * 12.2, 0.09), (11.6, 11.6, 0.18), m_sw)
            add_box(f"QuadGr_{sx}_{sy}", (sx * 12.2, sy * 12.2, 0.185), (9.6, 9.6, 0.02), m_grass)
    for k in [(-4.8 + i * 1.2) for i in range(9)]:
        add_box(f"ZBS_{k:.1f}", (k, -7.8, 0.008), (0.55, 2.2, 0.01), m_line)
        add_box(f"ZBN_{k:.1f}", (k, 7.8, 0.008), (0.55, 2.2, 0.01), m_line)
        add_box(f"ZBW_{k:.1f}", (-7.8, k, 0.008), (2.2, 0.55, 0.01), m_line)
        add_box(f"ZBE_{k:.1f}", (7.8, k, 0.008), (2.2, 0.55, 0.01), m_line)

    # Rambu arah hijau + lampu lalu lintas
    add_pipe("SignP", (-7.6, -7.2, 0.18), (-7.6, -7.2, 4.6), 0.10, 0.10, m_steel)
    add_textured_plane("SignF", (-6.2, -7.2, 4.25), 2.8, 1.05, m_sign, '-Y')
    for tx, ty in ((-6.9, -6.9), (6.9, 6.9)):
        add_pipe(f"TLP_{tx}", (tx, ty, 0.18), (tx, ty, 4.0), 0.08, 0.08, m_steel)
        add_box(f"TLBox_{tx}", (tx, ty, 3.65), (0.38, 0.32, 0.92), m_steel)
        add_sphere(f"TLR_{tx}", (tx, ty - 0.18, 3.92), 0.10, mat=m_red)
        add_sphere(f"TLG_{tx}", (tx, ty - 0.18, 3.42), 0.10, mat=m_grn)

    # Flyover 1 (bawah, melengkung halus sepanjang sumbu X)
    add_box("FlyLowDeck", (0, 2.0, 5.4), (36.0, 5.0, 1.05), m_conc, rot=(0, 0, math.radians(-8)))
    add_box("FlyLowParF", (0, -0.4, 6.2), (36.0, 0.25, 0.72), m_conc, rot=(0, 0, math.radians(-8)))
    add_box("FlyLowParB", (0, 4.4, 6.2), (36.0, 0.25, 0.72), m_conc, rot=(0, 0, math.radians(-8)))
    for px in (-10.8, 10.8):
        add_cyl(f"LowPier_{px}", (px, 2.0 - math.tan(math.radians(8)) * px, 2.65), 0.70, 5.3, m_conc, verts=16)

    # Flyover 2 (atas, menyilang diagonal)
    add_box("FlyHiDeck", (0, 5.2, 9.8), (38.0, 4.6, 1.10), m_conc, rot=(0, 0, math.radians(16)))
    add_box("FlyHiParF", (0, 3.0, 10.65), (38.0, 0.24, 0.75), m_conc, rot=(0, 0, math.radians(16)))
    add_box("FlyHiParB", (0, 7.4, 10.65), (38.0, 0.24, 0.75), m_conc, rot=(0, 0, math.radians(16)))
    for px in (-9.2, 9.2):
        add_cyl(f"HiPier_{px}", (px, 5.2 + math.tan(math.radians(16)) * px, 4.85), 0.72, 9.7, m_conc, verts=16)

    # Palem sudut + rumah genteng + skyline belakang
    for px, py in ((-8.6, -9.2), (8.6, -9.2), (-9.2, 8.6), (9.2, 8.6)):
        add_palm_tree(f"Palm_{px}_{py}", px, py, 0.18, 4.4, m_trunk, m_leaf)
    for hx, hy in ((11.5, 11.5), (14.5, 11.5), (11.5, 14.5), (-13.5, 12.0)):
        add_box(f"House_{hx}_{hy}", (hx, hy, 1.7), (2.6, 2.6, 3.0), m_house)
        add_box(f"HRoof_{hx}_{hy}", (hx, hy, 3.45), (3.0, 3.0, 0.7), m_roof)
    for i, (tx, ty, w, h, tm) in enumerate((
        (-12.5, 22.0, 6.2, 22.0, m_win), (0.0, 23.5, 6.8, 25.0, m_win2), (12.5, 22.0, 6.2, 19.0, m_win)
    )):
        add_box(f"SkylT_{i}", (tx, ty, h * 0.5), (w, 5.6, h), tm, uv_scale=0.14)
    add_cyl("SpireFin", (-12.5, 22.0, 24.4), 2.5, 5.0, m_win, r2=0.15, verts=16)

    export_glb(output_dir, "jalan_kota_3_flyover.glb")


# ============================================================
# 6A. MOBIL HITAM SUV -> mobil_suv_hitam.glb (hadap -Y)
# ============================================================

def build_mobil_suv_hitam(output_dir):
    clear_scene()
    m_paint = make_mat("SUVBlack", 0.03, 0.035, 0.04, roughness=0.18, metallic=0.62, clearcoat=0.85)
    m_trim = make_mat("SUVTrimBlk", 0.08, 0.08, 0.09, roughness=0.68)
    m_chrome = make_mat("SUVChrome", 0.86, 0.88, 0.90, roughness=0.15, metallic=0.96)
    m_glass = make_mat("SUVGlass", 0.05, 0.07, 0.09, roughness=0.06, metallic=0.35, alpha=0.82)
    m_tire = make_mat("SUVTire", 0.06, 0.06, 0.07, roughness=0.88)
    m_rim = make_mat("SUVRim", 0.56, 0.58, 0.62, roughness=0.25, metallic=0.88)
    m_disc = make_mat("SUVDisc", 0.45, 0.46, 0.48, roughness=0.45, metallic=0.80)
    m_hl = make_mat("SUVHeadlight", 0.96, 0.98, 1.0, roughness=0.12, emission=(0.92, 0.96, 1.0), emission_strength=1.8)
    m_tl = make_mat("SUVTaillight", 0.86, 0.08, 0.08, roughness=0.18, emission=(0.95, 0.10, 0.10), emission_strength=1.5)
    m_plate = tex_sign("SUVPlate", output_dir, (0.95, 0.95, 0.93), (0.08, 0.08, 0.09),
                       [("B 1234 CEO", 22, 4, (0.06, 0.06, 0.08))], w=280, h=80)

    # Bodi bawah sculpted SUV (ban radius 0.38 -> as di Z=0.38)
    lower_pts = [
        (-2.34, 0.42), (-2.38, 0.84), (-2.18, 1.08), (-1.18, 1.18),
        (2.16, 1.18), (2.34, 1.04), (2.34, 0.46),
    ]
    add_extruded_profile_x("SUV_BodyLower", lower_pts, 0.92, m_paint, bevel=0.055)
    # Kabin kaca tinggi + atap
    cabin_pts = [
        (-1.12, 1.14), (-0.52, 1.72), (1.92, 1.70), (2.18, 1.16),
    ]
    add_extruded_profile_x("SUV_Cabin", cabin_pts, 0.82, m_glass, bevel=0.045,
                           taper_fn=lambda z: 1.0 - 0.08 * max(0.0, (z - 1.14) / 0.58))
    add_box("SUV_Roof", (0, 0.72, 1.73), (1.42, 2.48, 0.08), m_paint, bevel=0.03)
    # Pilar A/B/C/D hitam + roof rails + shark fin
    for sx in (-0.77, 0.77):
        add_box(f"RoofRail_{sx}", (sx * 0.78, 0.72, 1.80), (0.06, 2.15, 0.05), m_chrome, bevel=0.01)
        add_box(f"Step_{sx}", (sx * 1.24, 0.0, 0.32), (0.14, 1.82, 0.06), m_trim, bevel=0.01)
        add_box(f"TrimSill_{sx}", (sx * 1.06, 0.42, 1.17), (0.03, 2.68, 0.04), m_chrome)
        add_box(f"Mirror_{sx}", (sx * 1.25, -0.78, 1.24), (0.20, 0.14, 0.13), m_paint, bevel=0.02)
        for dy in (-0.25, 0.78):
            add_box(f"Handle_{sx}_{dy}", (sx * 1.21, dy, 1.06), (0.03, 0.18, 0.04), m_chrome)
    add_box("SharkFin", (0, 1.72, 1.82), (0.06, 0.22, 0.12), m_paint, bevel=0.015)

    # Gril krom SUV depan (-Y) + lampu depan + fog lamp + pelat
    add_box("GrilleBlk", (0, -2.37, 0.86), (0.98, 0.06, 0.34), m_trim, bevel=0.02)
    for gz in (0.76, 0.86, 0.96):
        add_box(f"GrilleSlat_{gz}", (0, -2.40, gz), (0.92, 0.03, 0.04), m_chrome)
    for sx in (-0.68, 0.68):
        add_box(f"HL_{sx}", (sx, -2.35, 0.95), (0.38, 0.08, 0.12), m_hl, bevel=0.02)
        add_box(f"Fog_{sx}", (sx * 1.02, -2.36, 0.56), (0.20, 0.06, 0.16), m_chrome, bevel=0.02)
    add_textured_plane("PlateFront", (0, -2.41, 0.58), 0.44, 0.13, m_plate, '-Y')

    # Lampu belakang merah + bar krom + knalpot
    for sx in (-0.68, 0.68):
        add_box(f"TL_{sx}", (sx, 2.34, 1.00), (0.36, 0.06, 0.14), m_tl, bevel=0.02)
    add_box("RearBar", (0, 2.36, 1.00), (0.98, 0.03, 0.045), m_chrome)
    add_cyl("Exhaust", (0.58, 2.35, 0.40), 0.045, 0.16, m_chrome, rot=(math.radians(90), 0, 0))
    add_textured_plane("PlateRear", (0, 2.37, 0.82), 0.44, 0.13, m_plate, '+Y')

    # 4 roda SUV kokoh (radius 0.38 tepat di Z=0.38)
    for wn, wx, wy in (("FL", 0.90, -1.42), ("FR", -0.90, -1.42), ("RL", 0.90, 1.42), ("RR", -0.90, 1.42)):
        add_wheel(f"SUV_Wheel_{wn}", (wx, wy, 0.38), 0.38, 0.28, m_tire, m_rim, m_disc, spokes=6)

    export_glb(output_dir, "mobil_suv_hitam.glb")


# ============================================================
# 6B. MOBIL HITAM SEDAN -> mobil_sedan_hitam.glb (hadap -Y)
# ============================================================

def build_mobil_sedan_hitam(output_dir):
    clear_scene()
    m_paint = make_mat("SedanBlack", 0.025, 0.03, 0.038, roughness=0.14, metallic=0.68, clearcoat=0.92)
    m_trim = make_mat("SedanTrim", 0.07, 0.07, 0.08, roughness=0.62)
    m_chrome = make_mat("SedanChrome", 0.88, 0.90, 0.92, roughness=0.14, metallic=0.96)
    m_glass = make_mat("SedanGlass", 0.05, 0.07, 0.09, roughness=0.05, metallic=0.35, alpha=0.82)
    m_tire = make_mat("SedanTire", 0.06, 0.06, 0.07, roughness=0.86)
    m_rim = make_mat("SedanRim", 0.68, 0.70, 0.74, roughness=0.22, metallic=0.90)
    m_disc = make_mat("SedanDisc", 0.45, 0.46, 0.48, roughness=0.45, metallic=0.82)
    m_hl = make_mat("SedanHL", 0.95, 0.98, 1.0, roughness=0.10, emission=(0.94, 0.97, 1.0), emission_strength=1.8)
    m_tl = make_mat("SedanTL", 0.86, 0.07, 0.07, roughness=0.16, emission=(0.95, 0.08, 0.08), emission_strength=1.5)
    m_plate = tex_sign("SedanPlate", output_dir, (0.95, 0.95, 0.93), (0.08, 0.08, 0.09),
                       [("B 1 CEO", 22, 4, (0.06, 0.06, 0.08))], w=256, h=80)

    # Bodi bawah rendah & ramping (ban radius 0.34 -> as di Z=0.34)
    lower_pts = [
        (-2.38, 0.30), (-2.42, 0.66), (-2.18, 0.86), (-0.98, 0.96),
        (1.62, 0.96), (2.34, 0.88), (2.38, 0.34),
    ]
    add_extruded_profile_x("Sedan_Body", lower_pts, 0.90, m_paint, bevel=0.05)
    cabin_pts = [
        (-0.92, 0.92), (-0.30, 1.40), (0.92, 1.40), (1.72, 0.94),
    ]
    add_extruded_profile_x("Sedan_Cabin", cabin_pts, 0.78, m_glass, bevel=0.04,
                           taper_fn=lambda z: 1.0 - 0.10 * max(0.0, (z - 0.92) / 0.50))
    add_box("Sedan_Roof", (0, 0.30, 1.41), (1.30, 1.32, 0.07), m_paint, bevel=0.025)
    add_box("LipSpoiler", (0, 2.30, 0.93), (1.42, 0.12, 0.04), m_paint, bevel=0.01)
    add_box("SharkFin", (0, 0.82, 1.48), (0.05, 0.20, 0.10), m_paint, bevel=0.01)

    for sx in (-0.82, 0.82):
        add_box(f"WinTrim_{sx}", (sx * 0.96, 0.34, 0.95), (0.03, 2.48, 0.035), m_chrome)
        add_box(f"Mirror_{sx}", (sx * 1.18, -0.68, 1.02), (0.18, 0.14, 0.11), m_paint, bevel=0.02)
        for dy in (-0.18, 0.74):
            add_box(f"Handle_{sx}_{dy}", (sx * 1.12, dy, 0.84), (0.03, 0.18, 0.035), m_paint)

    # Gril kembar krom eksekutif depan (-Y)
    for gx in (-0.22, 0.22):
        add_box(f"KidneyRim_{gx}", (gx, -2.41, 0.64), (0.36, 0.05, 0.24), m_chrome, bevel=0.02)
        add_box(f"KidneyIn_{gx}", (gx, -2.42, 0.64), (0.30, 0.04, 0.19), m_trim)
        for s in (-0.09, -0.03, 0.03, 0.09):
            add_box(f"KSlat_{gx}_{s}", (gx + s, -2.435, 0.64), (0.015, 0.02, 0.18), m_chrome)
    for sx in (-0.64, 0.64):
        add_box(f"HL_{sx}", (sx, -2.38, 0.72), (0.36, 0.07, 0.10), m_hl, bevel=0.015)
        add_box(f"Intake_{sx}", (sx, -2.39, 0.44), (0.32, 0.05, 0.12), m_trim)
    add_textured_plane("PlateF", (0, -2.44, 0.44), 0.42, 0.13, m_plate, '-Y')

    # Lampu belakang LED + dual exhaust
    for sx in (-0.62, 0.62):
        add_box(f"TL_{sx}", (sx, 2.38, 0.76), (0.42, 0.06, 0.11), m_tl, bevel=0.015)
        add_cyl(f"Exh_{sx}", (sx * 0.85, 2.39, 0.34), 0.042, 0.14, m_chrome, rot=(math.radians(90), 0, 0))
    add_textured_plane("PlateR", (0, 2.40, 0.66), 0.42, 0.13, m_plate, '+Y')

    for wn, wx, wy in (("FL", 0.88, -1.44), ("FR", -0.88, -1.44), ("RL", 0.88, 1.44), ("RR", -0.88, 1.44)):
        add_wheel(f"Sedan_Wheel_{wn}", (wx, wy, 0.34), 0.34, 0.25, m_tire, m_rim, m_disc, spokes=10)

    export_glb(output_dir, "mobil_sedan_hitam.glb")


# ============================================================
# 7. MOTOR OJOL (+ BOX & HELM TERPISAH!) -> motor_ojol.glb
# ============================================================

def build_motor_ojol(output_dir):
    clear_scene()
    m_body = make_mat("ScootBlk", 0.09, 0.10, 0.11, roughness=0.42, metallic=0.25, clearcoat=0.35)
    m_seat = make_mat("ScootSeat", 0.07, 0.07, 0.08, roughness=0.80)
    m_green = make_mat("OjolGreen", 0.08, 0.62, 0.22, roughness=0.42, clearcoat=0.30)
    m_box_g = make_mat("OjolBoxGreen", 0.09, 0.64, 0.24, roughness=0.72)
    m_grey = make_mat("OjolReflect", 0.68, 0.71, 0.73, roughness=0.30, metallic=0.38)
    m_tire = make_mat("ScootTire", 0.06, 0.06, 0.07, roughness=0.88)
    m_rim = make_mat("ScootRim", 0.16, 0.17, 0.19, roughness=0.35, metallic=0.75)
    m_metal = make_mat("ScootMetal", 0.72, 0.74, 0.76, roughness=0.28, metallic=0.88)
    m_hl = make_mat("ScootHL", 0.96, 0.98, 1.0, roughness=0.10, emission=(0.94, 0.96, 1.0), emission_strength=1.5)
    m_tl = make_mat("ScootTL", 0.88, 0.10, 0.10, roughness=0.20, emission=(0.95, 0.10, 0.10), emission_strength=1.2)
    m_visor = make_mat("HelmVisor", 0.08, 0.10, 0.12, roughness=0.06, metallic=0.18, alpha=0.52, double_sided=True)
    m_box_logo = tex_sign("OjolBoxLogo", output_dir, (0.09, 0.64, 0.24), None,
                          [("ojol", 42, 10, (0.98, 0.98, 0.96))], w=256, h=144)
    m_plate = tex_sign("ScootPlate", output_dir, (0.08, 0.08, 0.09), (0.92, 0.92, 0.90),
                       [("B 4567 OJL", 22, 4, (0.96, 0.96, 0.94))], w=256, h=76)

    scooter_parts = []
    # Roda depan (-Y) & belakang (+Y), radius 0.26 -> as di Z=0.26
    scooter_parts += add_wheel("FrontW", (0, -0.64, 0.26), 0.26, 0.095, m_tire, m_rim, m_metal, spokes=5)
    scooter_parts += add_wheel("RearW", (0, 0.62, 0.26), 0.26, 0.105, m_tire, m_rim, m_metal, spokes=5)

    # Fork depan + spakbor depan
    for fx in (-0.085, 0.085):
        scooter_parts.append(add_pipe(f"Fork_{fx}", (fx, -0.64, 0.26), (fx, -0.44, 0.88), 0.022, 0.024, m_metal))
    scooter_parts.append(add_sphere("FrontFender", (0, -0.66, 0.50), 0.18, scale=(0.48, 1.35, 0.42), mat=m_body, segs=16, rings=10))

    # Bodi tengah, dek kaki rata, tameng depan & jok
    scooter_parts.append(add_box("Footboard", (0, -0.05, 0.29), (0.34, 0.56, 0.07), m_body, bevel=0.015))
    scooter_parts.append(add_box("FrontShield", (0, -0.40, 0.62), (0.36, 0.22, 0.64), m_body,
                                 rot=(math.radians(-18), 0, 0), bevel=0.03))
    scooter_parts.append(add_box("FrontBeak", (0, -0.54, 0.72), (0.32, 0.22, 0.26), m_body,
                                 rot=(math.radians(-26), 0, 0), bevel=0.025))
    scooter_parts.append(add_box("Headlight", (0, -0.64, 0.72), (0.24, 0.05, 0.12), m_hl,
                                 rot=(math.radians(-22), 0, 0), bevel=0.015))
    scooter_parts.append(add_textured_plane("FrontPlate", (0, -0.61, 0.84), 0.22, 0.075, m_plate, '-Y'))
    # Bodi belakang & aksen garis hijau ojol
    scooter_parts.append(add_box("RearBody", (0, 0.48, 0.58), (0.34, 0.68, 0.30), m_body, bevel=0.04))
    for sx in (-0.175, 0.175):
        scooter_parts.append(add_box(f"StripeSide_{sx}", (sx, 0.46, 0.61), (0.018, 0.52, 0.045), m_green,
                                     rot=(math.radians(10), 0, 0)))
        scooter_parts.append(add_box(f"StripeFront_{sx}", (sx * 0.94, -0.44, 0.74), (0.018, 0.18, 0.04), m_green,
                                     rot=(math.radians(-22), 0, 0)))
    # Jok rider & behel belakang & taillight
    scooter_parts.append(add_box("Seat", (0, 0.42, 0.75), (0.28, 0.68, 0.11), m_seat, bevel=0.035))
    scooter_parts.append(add_box("Rack", (0, 0.84, 0.76), (0.28, 0.28, 0.035), m_rim, bevel=0.008))
    scooter_parts.append(add_box("Taillight", (0, 0.83, 0.64), (0.18, 0.04, 0.08), m_tl, bevel=0.01))
    scooter_parts.append(add_box("RearFender", (0, 0.86, 0.48), (0.18, 0.12, 0.28), m_body, rot=(math.radians(24), 0, 0)))
    scooter_parts.append(add_textured_plane("RearPlate", (0, 0.94, 0.48), 0.22, 0.075, m_plate, '+Y'))

    # Knalpot kanan (-X), CVT kiri (+X), sokbreker & standar tengah tepat di Z=0
    scooter_parts.append(add_pipe("Exhaust", (-0.15, 0.28, 0.24), (-0.17, 0.82, 0.36), 0.032, 0.048, m_seat, verts=14))
    scooter_parts.append(add_box("HeatShield", (-0.21, 0.56, 0.31), (0.02, 0.38, 0.08), m_metal, rot=(math.radians(12), 0, 0)))
    scooter_parts.append(add_box("CVT", (0.14, 0.42, 0.26), (0.09, 0.48, 0.16), m_rim, bevel=0.025))
    scooter_parts.append(add_pipe("RearShock", (0.12, 0.62, 0.28), (0.11, 0.52, 0.54), 0.022, 0.022, m_tl))
    for kx in (-0.13, 0.13):
        scooter_parts.append(add_pipe(f"Stand_{kx}", (kx * 0.7, 0.16, 0.22), (kx, 0.10, 0.0), 0.014, 0.014, m_rim))

    # Stang kemudi, grip, handel rem & spion
    scooter_parts.append(add_box("HandlePod", (0, -0.40, 0.98), (0.28, 0.18, 0.12), m_body, bevel=0.025))
    for sx in (-1, 1):
        scooter_parts.append(add_pipe(f"Bar_{sx}", (sx * 0.12, -0.40, 0.98), (sx * 0.36, -0.34, 0.98), 0.020, 0.020, m_seat))
        scooter_parts.append(add_pipe(f"MirrorSt_{sx}", (sx * 0.18, -0.40, 1.03), (sx * 0.31, -0.44, 1.19), 0.008, 0.008, m_rim))
        scooter_parts.append(add_sphere(f"MirrorHead_{sx}", (sx * 0.34, -0.44, 1.21), 0.058,
                                        scale=(1.2, 0.32, 0.75), mat=m_body, segs=12, rings=8))

    scooter_obj = join_objects("Motor_Ojol_Body", scooter_parts)

    # OBJEK TERPISAH 1: Ojol_Box (kotak hijau di rak belakang)
    box_parts = [
        add_box("BoxMain", (0, 0.84, 1.00), (0.44, 0.40, 0.44), m_box_g, bevel=0.025),
        add_box("BoxLid", (0, 0.84, 1.22), (0.455, 0.415, 0.045), m_box_g, bevel=0.015),
        add_box("BoxReflRear", (0, 1.045, 1.14), (0.40, 0.012, 0.04), m_grey),
        add_box("BoxReflL", (0.225, 0.84, 1.14), (0.012, 0.36, 0.04), m_grey),
        add_box("BoxReflR", (-0.225, 0.84, 1.14), (0.012, 0.36, 0.04), m_grey),
        add_textured_plane("BoxLogoBack", (0, 1.046, 0.96), 0.34, 0.19, m_box_logo, '+Y'),
        add_textured_plane("BoxLogoL", (0.226, 0.84, 0.96), 0.30, 0.17, m_box_logo, '+X'),
        add_textured_plane("BoxLogoR", (-0.226, 0.84, 0.96), 0.30, 0.17, m_box_logo, '-X'),
    ]
    for sx in (-0.11, 0.11):
        box_parts.append(add_box(f"Strap_{sx}", (sx, 0.63, 1.00), (0.045, 0.018, 0.36), m_seat))
    box_obj = join_objects("Ojol_Box", box_parts)

    # OBJEK TERPISAH 2: Ojol_Helmet (helm di atas jok depan kotak)
    hc = Vector((0, 0.36, 0.95))
    helm_parts = [
        add_sphere("HelmShell", hc, 0.145, scale=(0.98, 1.08, 0.94), mat=m_green, segs=22, rings=14),
        add_torus("HelmTrim", (hc.x, hc.y, hc.z - 0.072), 0.140, 0.013, m_seat, maj=22, min_s=8),
        add_sphere("HelmVisor", (hc.x, hc.y - 0.10, hc.z - 0.015), 0.132,
                   scale=(1.02, 0.56, 0.66), mat=m_visor, segs=18, rings=10),
    ]
    helm_obj = join_objects("Ojol_Helmet", helm_parts)

    export_glb(output_dir, "motor_ojol.glb", [scooter_obj, box_obj, helm_obj])


def main():
    output_dir = os.path.dirname(os.path.abspath(__file__)) or os.getcwd()

    build_toko_kopi(output_dir)
    build_ruangan_toko_kopi(output_dir)
    build_meja_kopi(output_dir)
    build_handphone_ojol(output_dir)
    build_jalan_kota_1_boulevard(output_dir)
    build_jalan_kota_2_ruko(output_dir)
    build_jalan_kota_3_flyover(output_dir)
    build_mobil_suv_hitam(output_dir)
    build_mobil_sedan_hitam(output_dir)
    build_motor_ojol(output_dir)

    tex_dir = os.path.join(output_dir, "_env_tex")
    if os.path.isdir(tex_dir):
        shutil.rmtree(tex_dir, ignore_errors=True)

    print("Selesai mengekspor semua 10 file .glb lingkungan & properti!")


if __name__ == "__main__":
    main()
