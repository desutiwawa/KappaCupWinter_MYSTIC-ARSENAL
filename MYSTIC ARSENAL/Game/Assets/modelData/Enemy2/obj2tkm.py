"""OBJ (Y-up, front +Z) -> K2Engine tkm (version 100, 3ds Max Z-up coords, 1 mesh / 1 material, 32bit index).
Layout follows k2EngineLow/tkFile/TkmFile.cpp (Load/Save) and tools/3dsMaxScripts/sub/tkmExporter.ms."""
import struct, sys

def load_obj(path):
    V, VT, VN, tris = [], [], [], []
    for line in open(path, encoding='utf-8'):
        t = line.split()
        if not t: continue
        if t[0] == 'v': V.append(tuple(map(float, t[1:4])))
        elif t[0] == 'vt': VT.append(tuple(map(float, t[1:3])))
        elif t[0] == 'vn': VN.append(tuple(map(float, t[1:4])))
        elif t[0] == 'f':
            c = []
            for s in t[1:]:
                a = s.split('/')
                c.append((int(a[0]) - 1, int(a[1]) - 1 if len(a) > 1 and a[1] else -1,
                          int(a[2]) - 1 if len(a) > 2 and a[2] else -1))
            for k in range(1, len(c) - 1):          # fan triangulation, keeps winding
                tris.append((c[0], c[k], c[k + 1]))
    return V, VT, VN, tris

def to_max(p):            # OBJ Y-up -> Max Z-up (same as OBJ import "Flip ZY-axis"); rotation, keeps winding
    x, y, z = p
    return (x, -z, y)

def convert(obj, out, tex_name, flat=True):
    V, VT, VN, tris = load_obj(obj)
    zmin = min(to_max(p)[2] for p in V)       # put the feet on z = 0
    verts, remap, idx = [], {}, []
    for tri in tris:
        for vi, ti, ni in tri:
            key = (vi, ti, ni)                  # split at UV / normal seams (hard edges)
            if key not in remap:
                x, y, z = to_max(V[vi]); z -= zmin
                n = to_max(VN[ni]) if ni >= 0 else (0, 0, 1)
                u, v = VT[ti] if ti >= 0 else (0, 0)
                remap[key] = len(verts)
                verts.append((x, y, z, *n, u, v))
            idx.append(remap[key])
    with open(out, 'wb') as f:
        f.write(struct.pack('<BBH', 100, 1 if flat else 0, 1))           # SHeader
        f.write(struct.pack('<IIB3x', 1, len(verts), 4))                  # SMeshePartsHeader
        name = tex_name.encode('ascii')
        f.write(struct.pack('<I', len(name)) + name + b'\0')              # albedo
        for _ in range(4): f.write(struct.pack('<I', 0))                  # normal/spec/refl/refr: none
        for v in verts:                                                   # SVertex (56 bytes)
            f.write(struct.pack('<8f4f4h', *v, 0, 0, 0, 0, -1, -1, -1, -1))
        f.write(struct.pack('<I', len(idx) // 3))
        f.write(struct.pack('<%dI' % len(idx), *[i + 1 for i in idx]))   # 1-based (Max convention)
    return len(verts), len(idx) // 3

if __name__ == '__main__':
    nv, nt = convert(sys.argv[1], sys.argv[2], sys.argv[3])
    print('vertices', nv, 'triangles', nt)
