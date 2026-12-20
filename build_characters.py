import bpy
import math

def clear_scene():
    """Membersihkan scene Blender"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

def create_color_material(name, r, g, b, roughness=0.8):
    """Membuat material warna dengan PBR shader"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    principled = nodes.get("Principled BSDF")
    if principled:
        principled.inputs['Base Color'].default_value = (r, g, b, 1.0)
        principled.inputs['Roughness'].default_value = roughness
    return mat

def create_stylized_human(name, outfits):
    """Membuat karakter 3D low-poly humanoid dengan rigging dasar"""
    # 1. ROOT COLLECTION
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    
    # 2. TULANG / ARMATURE
    arm_data = bpy.data.armatures.new(f"{name}_Armature")
    arm_obj = bpy.data.objects.new(f"{name}_Skeleton", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    
    bpy.ops.object.mode_set(mode='EDIT')
    # Membuat tulang sederhana (Spine, Head, Arms, Legs)
    bones = {
        'Root': ((0, 0, 0), (0, 0, 0.1)),
        'Spine': ((0, 0, 0.8), (0, 0, 1.4)),
        'Neck': ((0, 0, 1.4), (0, 0, 1.55)),
        'Head': ((0, 0, 1.55), (0, 0, 1.85)),
        'L_Shoulder': ((0, 0, 1.35), (0.2, 0, 1.35)),
        'L_Arm': ((0.2, 0, 1.35), (0.5, 0, 1.15)),
        'L_Hand': ((0.5, 0, 1.15), (0.65, 0, 1.0)),
        'R_Shoulder': ((0, 0, 1.35), (-0.2, 0, 1.35)),
        'R_Arm': ((-0.2, 0, 1.35), (-0.5, 0, 1.15)),
        'R_Hand': ((-0.5, 0, 1.15), (-0.65, 0, 1.0)),
        'L_Thigh': ((0.12, 0, 0.8), (0.12, 0, 0.45)),
        'L_Calf': ((0.12, 0, 0.45), (0.12, 0, 0.08)),
        'R_Thigh': ((-0.12, 0, 0.8), (-0.12, 0, 0.45)),
        'R_Calf': ((-0.12, 0, 0.45), (-0.12, 0, 0.08)),
    }
    for bname, (head, tail) in bones.items():
        bone = arm_data.edit_bones.new(bname)
        bone.head = head
        bone.tail = tail
    
    # Hubungkan hierarki tulang
    eb = arm_data.edit_bones
    eb['Spine'].parent = eb['Root']
    eb['Neck'].parent = eb['Spine']
    eb['Head'].parent = eb['Neck']
    eb['L_Shoulder'].parent = eb['Spine']
    eb['L_Arm'].parent = eb['L_Shoulder']
    eb['L_Hand'].parent = eb['L_Arm']
    eb['R_Shoulder'].parent = eb['Spine']
    eb['R_Arm'].parent = eb['R_Shoulder']
    eb['R_Hand'].parent = eb['R_Arm']
    eb['L_Thigh'].parent = eb['Root']
    eb['L_Calf'].parent = eb['L_Thigh']
    eb['R_Thigh'].parent = eb['Root']
    eb['R_Calf'].parent = eb['R_Thigh']
    
    bpy.ops.object.mode_set(mode='OBJECT')

    # 3. MESH BAGIAN TUBUH & PAKAIAN
    parts = []

    # Kepala (Head)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(0, 0, 1.7))
    head_obj = bpy.context.object
    head_obj.name = f"{name}_Head"
    head_obj.data.materials.append(outfits['skin'])
    parts.append(head_obj)

    # Rambut (Hair)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.145, location=(0, -0.01, 1.73))
    hair_obj = bpy.context.object
    hair_obj.name = f"{name}_Hair"
    hair_obj.data.materials.append(outfits['hair'])
    # Sedikit modifikasi bentuk rambut
    hair_obj.scale = (1.05, 1.05, 1.02)
    parts.append(hair_obj)

    # Topi (jika ada, e.g. Akbar)
    if outfits.get('has_cap'):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=0.06, location=(0, 0, 1.82))
        cap_obj = bpy.context.object
        cap_obj.name = f"{name}_Cap"
        cap_obj.data.materials.append(outfits['cap_color'])
        parts.append(cap_obj)

    # Kacamata (jika ada, e.g. Aldo)
    if outfits.get('has_glasses'):
        bpy.ops.mesh.primitive_cube_add(size=0.03, location=(0, -0.13, 1.72))
        glasses_obj = bpy.context.object
        glasses_obj.name = f"{name}_Glasses"
        glasses_obj.scale = (4.5, 0.4, 1.2)
        glasses_obj.data.materials.append(outfits['glasses_color'])
        parts.append(glasses_obj)

    # Badan / Kaus (Torso)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.6, location=(0, 0, 1.1))
    torso_obj = bpy.context.object
    torso_obj.name = f"{name}_Torso"
    torso_obj.data.materials.append(outfits['top'])
    parts.append(torso_obj)

    # Celana (Pants)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.45, location=(0, 0, 0.65))
    pants_obj = bpy.context.object
    pants_obj.name = f"{name}_Pants"
    pants_obj.data.materials.append(outfits['bottom'])
    parts.append(pants_obj)

    # Lengan Kiri & Kanan (Arms)
    for side, sign in [('L', 1), ('R', -1)]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=0.5, location=(sign * 0.35, 0, 1.25))
        arm = bpy.context.object
        arm.name = f"{name}_Arm_{side}"
        arm.rotation_euler = (0, sign * math.radians(35), 0) # A-Pose angle
        arm.data.materials.append(outfits['top'])
        parts.append(arm)

        # Tangan (Hands)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(sign * 0.55, 0, 1.1))
        hand = bpy.context.object
        hand.name = f"{name}_Hand_{side}"
        hand.data.materials.append(outfits['skin'])
        parts.append(hand)

    # Kaki Kiri & Kanan (Legs & Shoes)
    for side, sign in [('L', 1), ('R', -1)]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.6, location=(sign * 0.12, 0, 0.35))
        leg = bpy.context.object
        leg.name = f"{name}_Leg_{side}"
        leg.data.materials.append(outfits['bottom'])
        parts.append(leg)

        # Sepatu (Shoes)
        bpy.ops.mesh.primitive_cube_add(size=0.08, location=(sign * 0.12, -0.04, 0.04))
        shoe = bpy.context.object
        shoe.name = f"{name}_Shoe_{side}"
        shoe.scale = (1.0, 1.6, 0.7)
        shoe.data.materials.append(outfits['shoes'])
        parts.append(shoe)

    # 4. GABUNGKAN MESH DAN EXPORT KE GLB
    for obj in parts:
        col.objects.link(obj)
        if bpy.context.scene.collection.objects.get(obj.name):
            bpy.context.scene.collection.objects.unlink(obj)

    # Gabung semua bagian jadi satu mesh karakter
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    
    char_mesh = parts[0]
    char_mesh.name = f"{name}_Mesh"

    # Kaitkan mesh ke skeleton (Parent with Automatic Weights)
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    # Export ke format GLB
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    arm_obj.select_set(True)
    
    export_path = f"./{name.lower()}.glb"
    bpy.ops.export_scene.gltf(
        filepath=export_path,
        export_format='GLB',
        use_selection=True
    )
    print(f"Sukses mengekspor: {export_path}")

# --- DEFINISI PALET WARNA (REFERENSI REALISTIS) ---
clear_scene()

m_skin_indo = create_color_material("SkinIndo", 0.82, 0.62, 0.48)
m_dark_hair = create_color_material("DarkHair", 0.12, 0.11, 0.11)
m_white = create_color_material("White", 0.95, 0.95, 0.95)
m_dark_gray = create_color_material("DarkGray", 0.22, 0.22, 0.24)
m_black = create_color_material("Black", 0.05, 0.05, 0.05)

# 1. RIJAL (Kaus Khaki, Kargo Gelap, Sepatu Earth-tone)
create_stylized_human("Rijal", {
    'skin': m_skin_indo, 'hair': m_dark_hair,
    'top': create_color_material("KhakiTop", 0.62, 0.58, 0.44),
    'bottom': create_color_material("DarkCargo", 0.24, 0.24, 0.26),
    'shoes': create_color_material("TaupeSneakers", 0.55, 0.52, 0.46)
})

# 2. SATRIO (Jaket Ojol Hijau/Hitam, Jeans Gelap, Sepatu Gelap)
create_stylized_human("Satrio", {
    'skin': m_skin_indo, 'hair': m_dark_hair,
    'top': create_color_material("OjolGreen", 0.08, 0.65, 0.18),
    'bottom': create_color_material("DarkJeans", 0.14, 0.18, 0.28),
    'shoes': m_black
})

# 3. AKBAR (Topi Hitam, Kemeja Flanel Biru-Kotak, Kaus Putih, Jeans Gelap)
create_stylized_human("Akbar", {
    'skin': m_skin_indo, 'hair': m_dark_hair,
    'has_cap': True, 'cap_color': m_black,
    'top': create_color_material("BlueFlannel", 0.18, 0.25, 0.36),
    'bottom': create_color_material("BlueJeans", 0.12, 0.16, 0.24),
    'shoes': m_white
})

# 4. SYIFA (Crewneck Sage Green, Celana Krem, Sneakers Putih)
create_stylized_human("Syifa", {
    'skin': create_color_material("SkinSyifa", 0.85, 0.65, 0.52), 'hair': m_dark_hair,
    'top': create_color_material("SageGreen", 0.48, 0.58, 0.48),
    'bottom': create_color_material("CreamPants", 0.78, 0.72, 0.62),
    'shoes': m_white
})

# 5. ALDO (Kacamata, Hoodie Navy, Kaus Abu-abu, Celana Gelap)
create_stylized_human("Aldo", {
    'skin': m_skin_indo, 'hair': m_dark_hair,
    'has_glasses': True, 'glasses_color': m_black,
    'top': create_color_material("NavyHoodie", 0.12, 0.16, 0.28),
    'bottom': m_dark_gray,
    'shoes': create_color_material("DarkNavyShoes", 0.15, 0.15, 0.18)
})
