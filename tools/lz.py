"""The game's LZ compression (decoder: BOOT code 0x54c4c), used by the texture packs in onmem.bin and others.

A flag byte covers the next 8 items, low bit first: 0 = one literal byte, 1 = a token:
    0LLLLLdd dddddddd   copy L+3 bytes (3..34) from distance d (1..1023) back in the output
    10LLdddd            copy L+2 bytes (2..5) from distance d+1 (1..16)
    11nnnnnn            n+8 literal bytes (8..70) follow (n < 63)
    0xff                end of stream
    decompress(data, size) -> bytes          compress(raw) -> bytes (greedy, hash chains)
"""


def decompress(data, size):
    out = bytearray()
    i = 0
    while len(out) < size:
        flags = data[i]
        i += 1
        for _ in range(8):
            if len(out) >= size:
                break
            if not flags & 1:
                out.append(data[i])
                i += 1
            else:
                t = data[i]
                i += 1
                if not t & 0x80:
                    n, d = (t >> 2) + 3, ((t & 3) << 8) | data[i]
                    i += 1
                elif not t & 0x40:
                    n, d = ((t >> 4) & 3) + 2, (t & 15) + 1
                elif t == 0xff:
                    return bytes(out)
                else:
                    n = (t & 0x3f) + 8
                    out += data[i:i + n]
                    i += n
                    d = 0
                if d:
                    for _ in range(n):  # byte by byte: overlapping copies repeat
                        out.append(out[-d])
            flags >>= 1
    return bytes(out)


def compress(raw):
    """Greedy longest match within 1023 bytes (hash chains on 3-byte keys); literals otherwise. Ends with 0xff."""
    out = bytearray()
    items = []  # (is_token, bytes)
    head = {}
    prev = [-1] * len(raw)
    i, n = 0, len(raw)

    def insert(p):
        if p + 3 <= n:
            k = raw[p:p + 3]
            prev[p] = head.get(k, -1)
            head[k] = p

    while i < n:
        best_n, best_d = 0, 0
        if i + 3 <= n:
            p = head.get(raw[i:i + 3], -1)
            tries = 64
            while p >= 0 and i - p <= 1023 and tries:
                m = 3
                while m < 34 and i + m < n and raw[p + m] == raw[i + m]:
                    m += 1
                if m > best_n:
                    best_n, best_d = m, i - p
                    if m == 34:
                        break
                p = prev[p]
                tries -= 1
        if i + 2 <= n:  # short form: 2..5 bytes within 16 (also catches 2-byte matches)
            for d in range(1, min(16, i) + 1):
                m = 0
                while m < 5 and i + m < n and raw[i - d + m] == raw[i + m]:
                    m += 1
                if m >= 2 and (m > best_n or (m == best_n and m <= 5)):
                    best_n, best_d = m, d
        if best_n >= 3 or (best_n == 2 and best_d <= 16):
            if best_d <= 16 and best_n <= 5:
                items.append((True, bytes([0x80 | (best_n - 2) << 4 | (best_d - 1)])))
            else:
                items.append((True, bytes([(best_n - 3) << 2 | best_d >> 8, best_d & 0xff])))
            for p in range(i, i + best_n):
                insert(p)
            i += best_n
        else:
            items.append((False, raw[i:i + 1]))
            insert(i)
            i += 1
    items.append((True, b'\xff'))
    for k in range(0, len(items), 8):
        grp = items[k:k + 8]
        out.append(sum(1 << b for b, (tok, _) in enumerate(grp) if tok))
        for _, b in grp:
            out += b
    return bytes(out)


if __name__ == '__main__':
    import os
    import random
    import struct
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import arc
    random.seed(1)
    for s in (b'', b'a', b'abcabcabcabc' * 50, bytes(random.randrange(4) for _ in range(5000)), bytes(3000)):
        assert decompress(compress(s), len(s)) == s
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    boot = open(os.path.join(root, 'work/jp/BOOT.BIN'), 'rb').read()
    d = open(os.path.join(root, 'work/jp/onmem.bin'), 'rb').read()
    n = 0
    for o, s in arc.toc(boot, 'onmem.bin'):
        sec = d[o:o + s]
        for j in range(0, 0x800, 12):
            a, size, raw = struct.unpack_from('<3I', sec, j)
            if not a:
                break
            if size != raw:
                plain = decompress(sec[a:a + size], raw)
                assert len(plain) == raw and decompress(compress(plain), raw) == plain
                n += 1
    print('ok:', n, 'onmem entries decode to their size and re-encode')
