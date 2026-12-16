"""Venom (Xbox 360 Prey) .ppm precompiled static meshes, and an ASE writer.

Layout (little-endian), as far as the menu's models use it:
  u8[4]  ?, u16 pad   (39 01 01 00 00 00)
  u32    name length, then the material name and a NUL
  u32    index count, u32 indices[count]
  u32    vertex count, idDrawVert verts[count]  (xyz, st, normal, tangents[2], color: 60 bytes)
"""
import struct


def parse(data):
    n = struct.unpack_from('<I', data, 6)[0]
    material = data[10:10 + n].decode('latin1')
    p = 10 + n + 1
    ni = struct.unpack_from('<I', data, p)[0]
    p += 4
    indices = struct.unpack_from('<%dI' % ni, data, p)
    p += 4 * ni
    nv = struct.unpack_from('<I', data, p)[0]
    p += 4
    verts = []
    for _ in range(nv):
        x, y, z, s, t, nx, ny, nz = struct.unpack_from('<8f', data, p)
        color = data[p + 56:p + 60]
        verts.append(((x, y, z), (s, t), (nx, ny, nz), color))
        p += 60
    if p != len(data):
        raise ValueError('ppm: %d trailing bytes (more than one surface?)' % (len(data) - p))
    return material, indices, verts


def to_ase(material, indices, verts):
    nv, nf = len(verts), len(indices) // 3
    out = ['*3DSMAX_ASCIIEXPORT\t200',
           '*MATERIAL_LIST {', '\t*MATERIAL_COUNT 1', '\t*MATERIAL 0 {',
           '\t\t*MATERIAL_NAME "%s"' % material,
           '\t\t*MAP_DIFFUSE {', '\t\t\t*BITMAP "//base/%s.tga"' % material,
           '\t\t\t*UVW_U_OFFSET 0.0', '\t\t\t*UVW_V_OFFSET 0.0',
           '\t\t\t*UVW_U_TILING 1.0', '\t\t\t*UVW_V_TILING 1.0', '\t\t}', '\t}', '}',
           '*GEOMOBJECT {', '\t*NODE_NAME "mesh"',
           # id's loader turns every vertex normal by the node's rows: with no
           # *NODE_TM they are all zero, and no light reaches the mesh
           '\t*NODE_TM {', '\t\t*NODE_NAME "mesh"',
           '\t\t*TM_ROW0 1.0\t0.0\t0.0', '\t\t*TM_ROW1 0.0\t1.0\t0.0',
           '\t\t*TM_ROW2 0.0\t0.0\t1.0', '\t\t*TM_ROW3 0.0\t0.0\t0.0', '\t}',
           '\t*MESH {',
           '\t\t*MESH_NUMVERTEX %d' % nv, '\t\t*MESH_NUMFACES %d' % nf, '\t\t*MESH_VERTEX_LIST {']
    for i, v in enumerate(verts):
        out.append('\t\t\t*MESH_VERTEX %d\t%f\t%f\t%f' % ((i,) + v[0]))
    out.append('\t\t}')
    out.append('\t\t*MESH_FACE_LIST {')
    for f in range(nf):
        # id's ASE loader reverses the winding it reads
        a, b, c = indices[3 * f], indices[3 * f + 1], indices[3 * f + 2]
        out.append('\t\t\t*MESH_FACE %d: A: %d B: %d C: %d AB: 1 BC: 1 CA: 1 *MESH_SMOOTHING 1 *MESH_MTLID 0' % (f, a, c, b))
    out.append('\t\t}')
    out.append('\t\t*MESH_NUMTVERTEX %d' % nv)
    out.append('\t\t*MESH_TVERTLIST {')
    for i, v in enumerate(verts):
        out.append('\t\t\t*MESH_TVERT %d\t%f\t%f\t0.0' % (i, v[1][0], 1.0 - v[1][1]))
    out.append('\t\t}')
    out.append('\t\t*MESH_NUMTVFACES %d' % nf)
    out.append('\t\t*MESH_TFACELIST {')
    for f in range(nf):
        a, b, c = indices[3 * f], indices[3 * f + 1], indices[3 * f + 2]
        out.append('\t\t\t*MESH_TFACE %d\t%d\t%d\t%d' % (f, a, c, b))
    out.append('\t\t}')
    out.append('\t\t*MESH_NORMALS {')
    for f in range(nf):
        a, b, c = indices[3 * f], indices[3 * f + 1], indices[3 * f + 2]
        out.append('\t\t\t*MESH_FACENORMAL %d\t0.0\t0.0\t1.0' % f)
        for k in (a, c, b):
            out.append('\t\t\t\t*MESH_VERTEXNORMAL %d\t%f\t%f\t%f' % ((k,) + verts[k][2]))
    out.append('\t\t}')
    out.append('\t}')
    out.append('\t*MATERIAL_REF 0')
    out.append('}')
    return '\n'.join(out) + '\n'
