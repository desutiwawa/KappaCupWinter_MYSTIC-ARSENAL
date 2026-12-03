"""Rig the Wraith Knight: OBJ (named parts) -> skinned WraithKnight.tkm + WraithKnight.tks.

Same vertex layout/order as obj2tkm.py (so the mesh is identical), but every vertex is bound
rigidly (weight 1) to the bone its OBJ object belongs to. Bones are axis-aligned (bind = pure
translation at the joint), in 3ds Max coords (Z up, front -Y), feet on z = 0.

usage: python rig_knight.py WraithKnight.obj out_dir
"""
import struct, sys, os
import numpy as np

# joints in OBJ coordinates (Y up, front +Z) taken from build_knight.py
BONES = [  # name, parent, joint(obj)
    ('Hips',             None,          (0, 45, 0)),
    ('Spine',            'Hips',        (0, 64, 0)),
    ('Head',             'Spine',       (0, 104, 2)),
    ('Armor_L',          'Spine',       (33, 88, -1)),
    ('Armor_R',          'Spine',       (-33, 88, -1)),
    ('Upper_Arm_L',      'Spine',       (34, 84, 0)),
    ('Lower_Arm_L',      'Upper_Arm_L', (43, 70, 8)),
    ('Hand_L',           'Lower_Arm_L', (40, 61, 30)),
    ('Index_Proximal_L', 'Hand_L',      (40, 59, 34)),
    ('Upper_Arm_R',      'Spine',       (-34, 84, 0)),
    ('Lower_Arm_R',      'Upper_Arm_R', (-42, 66, 4)),
    ('Hand_R',           'Lower_Arm_R', (-42, 47, 16)),
    ('Index_Proximal_R', 'Hand_R',      (-42, 47, 22)),
    ('Upper_Leg_L',      'Hips',        (15, 44, 0)),
    ('Lower_Leg_L',      'Upper_Leg_L', (15, 28, 0)),
    ('Foot_L',           'Lower_Leg_L', (15, 10, 2)),
    ('Upper_Leg_R',      'Hips',        (-15, 44, 0)),
    ('Lower_Leg_R',      'Upper_Leg_R', (-15, 28, 0)),
    ('Foot_R',           'Lower_Leg_R', (-15, 10, 2)),
    ('Weapon',           'Hips',        (-42, 47, 16)),
]
BIDX = {n: i for i, (n, _, _) in enumerate(BONES)}


def bone_of(obj):
    """OBJ object name -> bone name."""
    if obj.startswith('Weapon'):
        return 'Weapon'
    if obj.startswith('Toes_'):
        return 'Foot_' + obj[-1]
    if obj.startswith('Armor_Leg_'):
        return 'Lower_Leg_' + obj[-1]
    for pre in ('Lower_Arm_L', 'Lower_Arm_R', 'Armor_L', 'Armor_R'):
        if obj.startswith(pre):
            return pre
    if obj.startswith(('Hips', 'Belt')):
        return 'Hips'
    if obj.startswith(('Chest', 'Cape', 'Spine')):
        return 'Spine'
    if obj.startswith('Head'):
        return 'Head'
    if obj in BIDX:
        return obj
    raise KeyError(obj)


def to_max(p):
    x, y, z = p
    return (x, -z, y)


def load_obj(path):
    V, VT, VN, tris, tri_obj = [], [], [], [], []
    cur = None
    for line in open(path, encoding='utf-8'):
        t = line.split()
        if not t: continue
        if t[0] == 'o': cur = t[1]
        elif t[0] == 'v': V.append(tuple(map(float, t[1:4])))
        elif t[0] == 'vt': VT.append(tuple(map(float, t[1:3])))
        elif t[0] == 'vn': VN.append(tuple(map(float, t[1:4])))
        elif t[0] == 'f':
            c = []
            for s in t[1:]:
                a = s.split('/')
                c.append((int(a[0]) - 1, int(a[1]) - 1 if len(a) > 1 and a[1] else -1,
                          int(a[2]) - 1 if len(a) > 2 and a[2] else -1))
            for k in range(1, len(c) - 1):
                tris.append((c[0], c[k], c[k + 1])); tri_obj.append(cur)
    return V, VT, VN, tris, tri_obj


def convert(obj, out_tkm, out_tks, tex_name='WraithKnight_Color.dds'):
    V, VT, VN, tris, tri_obj = load_obj(obj)
    zmin = min(to_max(p)[2] for p in V)
    verts, remap, idx = [], {}, []
    for tri, on in zip(tris, tri_obj):
        b = BIDX[bone_of(on)]
        for vi, ti, ni in tri:
            key = (vi, ti, ni)
            if key not in remap:
                x, y, z = to_max(V[vi]); z -= zmin
                n = to_max(VN[ni]) if ni >= 0 else (0, 0, 1)
                u, v = VT[ti] if ti >= 0 else (0, 0)
                remap[key] = len(verts)
                verts.append((x, y, z, *n, u, v, b))
            idx.append(remap[key])
    with open(out_tkm, 'wb') as f:
        f.write(struct.pack('<BBH', 100, 1, 1))
        f.write(struct.pack('<IIB3x', 1, len(verts), 4))
        name = tex_name.encode('ascii')
        f.write(struct.pack('<I', len(name)) + name + b'\0')
        for _ in range(4): f.write(struct.pack('<I', 0))
        for v in verts:
            f.write(struct.pack('<8f4f4h', *v[:8], 1.0, 0, 0, 0, v[8], -1, -1, -1))
        f.write(struct.pack('<I', len(idx) // 3))
        f.write(struct.pack('<%dI' % len(idx), *[i + 1 for i in idx]))
    # skeleton
    with open(out_tks, 'wb') as f:
        f.write(struct.pack('<i', len(BONES)))
        for name, parent, j in BONES:
            x, y, z = to_max(j); z -= zmin
            nb = name.encode('ascii')
            f.write(struct.pack('<B', len(nb)) + nb + b'\0')
            f.write(struct.pack('<i', -1 if parent is None else BIDX[parent]))
            bind = [1, 0, 0, 0, 1, 0, 0, 0, 1, x, y, z]
            inv = [1, 0, 0, 0, 1, 0, 0, 0, 1, -x, -y, -z]
            f.write(struct.pack('<12f', *bind)); f.write(struct.pack('<12f', *inv))
    counts = np.bincount([v[8] for v in verts], minlength=len(BONES))
    return len(verts), len(idx) // 3, dict(zip([b[0] for b in BONES], counts.tolist())), zmin


if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True)
    nv, nt, counts, zmin = convert(sys.argv[1], os.path.join(sys.argv[2], 'WraithKnight.tkm'),
                                   os.path.join(sys.argv[2], 'WraithKnight.tks'))
    print('vertices', nv, 'triangles', nt, 'zmin', round(zmin, 3))
    print('vertices per bone', counts)
