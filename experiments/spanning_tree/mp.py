import struct
def unpack(b):
    pos = 0
    def rd():
        nonlocal pos
        t = b[pos]; pos += 1
        if t <= 0x7f: return t
        if t >= 0xe0: return t - 0x100
        if 0x80 <= t <= 0x8f: return {rd(): rd() for _ in range(t & 0x0f)}
        if 0x90 <= t <= 0x9f: return [rd() for _ in range(t & 0x0f)]
        if 0xa0 <= t <= 0xbf:
            n = t & 0x1f; s = b[pos:pos + n].decode(); pos += n; return s
        if t == 0xc0: return None
        if t == 0xc2: return False
        if t == 0xc3: return True
        def num(fmt, n):
            nonlocal pos
            v = struct.unpack(">" + fmt, b[pos:pos + n])[0]; pos += n; return v
        if t in (0xc4, 0xc5, 0xc6):
            n = num("BHI"[t - 0xc4], [1, 2, 4][t - 0xc4]); v = b[pos:pos + n]; pos += n; return v
        if t == 0xca: return num("f", 4)
        if t == 0xcb: return num("d", 8)
        if 0xcc <= t <= 0xcf: return num("BHIQ"[t - 0xcc], [1, 2, 4, 8][t - 0xcc])
        if 0xd0 <= t <= 0xd3: return num("bhiq"[t - 0xd0], [1, 2, 4, 8][t - 0xd0])
        if 0xd9 <= t <= 0xdb:
            n = num("BHI"[t - 0xd9], [1, 2, 4][t - 0xd9]); s = b[pos:pos + n].decode(); pos += n; return s
        if t in (0xdc, 0xdd):
            n = num("HI"[t - 0xdc], [2, 4][t - 0xdc]); return [rd() for _ in range(n)]
        if t in (0xde, 0xdf):
            n = num("HI"[t - 0xde], [2, 4][t - 0xde]); return {rd(): rd() for _ in range(n)}
        raise ValueError(f"type {t:#x} at {pos-1}")
    v = rd(); assert pos == len(b), (pos, len(b)); return v
