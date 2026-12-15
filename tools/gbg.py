import struct, sys, io, os
from PIL import Image

def xg_tiled_offset(x, y, width, log2bpp):
    # XGAddress2DTiledOffset (block units); width aligned to 32
    aw = (width + 31) & ~31
    macro = ((x >> 5) + (y >> 5) * (aw >> 5)) << (log2bpp + 7)
    micro = ((x & 7) + ((y & 6) << 2)) << log2bpp
    off = macro + ((micro & ~15) << 1) + (micro & 15) + ((y & 8) << (3 + log2bpp)) + ((y & 1) << 4)
    return (((off & ~511) << 3) + ((off & 448) << 2) + (off & 63) + ((y & 16) << 7) + (((((y & 8) >> 2) + (x >> 3)) & 3) << 6)) >> log2bpp

def load(path, tiled=False):
    return load_bytes(open(path, 'rb').read(), tiled)

def load_bytes(d, tiled=False):
    assert d[:4] == b'DDS '
    hdr = list(struct.unpack('>31I', d[4:128]))
    h, w = hdr[2], hdr[3]
    four = d[84:88][::-1]
    bs = 8 if four == b'DXT1' else 16
    bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
    raw = d[128:]
    # 16-bit endian swap
    sw = bytearray(len(raw) & ~1)
    sw[0::2] = raw[1:len(sw):2]; sw[1::2] = raw[0:len(sw):2]
    n = bw * bh * bs
    if tiled:
        out = bytearray(n); log2 = 3 if bs == 8 else 4
        for y in range(bh):
            for x in range(bw):
                o = xg_tiled_offset(x, y, bw, log2) * bs
                if o + bs <= len(sw):
                    t = (y * bw + x) * bs
                    out[t:t+bs] = sw[o:o+bs]
        lin = bytes(out)
    else:
        lin = bytes(sw[:n])
    le = bytearray(d[:128])
    struct.pack_into('<31I', le, 4, *hdr)
    le[84:88] = four
    struct.pack_into('<I', le, 28, 0)   # mip count 0
    flags = hdr[1] & ~0x20000
    struct.pack_into('<I', le, 8, flags)
    img = Image.open(io.BytesIO(bytes(le) + lin)); img.load()
    return img.convert('RGBA'), (w, h, four.decode(), len(raw), n)

if __name__ == '__main__':
    for p in sys.argv[2:]:
        img, info = load(p, tiled=sys.argv[1] == 't')
        print(p, info)
        img.save(os.path.join(os.environ.get('OUT', '.'), os.path.basename(p)[:-4] + ('_t' if sys.argv[1]=='t' else '_l') + '.png'))
