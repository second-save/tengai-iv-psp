"""Event message sections inside area_XX.bin: what the dialogue box shows (voiced and unvoiced lines).

Layout: records of 16 bytes (text_off, a_off, b_off, msg_id) ending with an all-zero record; the first text_off is
the table size. Per record: NUL-terminated Shift-JIS text, zero pad to 4, blob A [a_off, b_off), blob B
[b_off, next text_off or section end). Offsets are from the section start. Blobs are u16 lists ending in 0xFFFE
(timings). A lone 0xFF byte in the text is a timing mark tied to those lists; "\n" is a line break.
    parse(sec) -> [(text, blobA, blobB, msg_id)] or None when sec is not this format
    pack(recs) -> bytes
"""
import struct


def parse(sec):
    if len(sec) < 32:
        return None
    first = struct.unpack_from('<I', sec, 0)[0]
    if first % 16 or not 32 <= first < len(sec):
        return None
    n = first // 16 - 1
    if sec[16 * n:16 * n + 16] != b'\0' * 16:
        return None
    recs = [struct.unpack_from('<4I', sec, 16 * i) for i in range(n)]
    out = []
    for i, (t, a, b, mid) in enumerate(recs):
        end = recs[i + 1][0] if i + 1 < n else len(sec)
        if not (t < a <= b <= end <= len(sec)):
            return None
        z = sec.find(b'\0', t)
        if z < 0 or z >= a or any(sec[z:a]):
            return None
        out.append((sec[t:z], sec[a:b], sec[b:end], mid))
    return out


def pack(recs):
    n = len(recs)
    out = bytearray(16 * (n + 1))
    for i, (text, a, b, mid) in enumerate(recs):
        t = len(out)
        out += text + b'\0'
        out += b'\0' * (-len(out) % 4)
        ao = len(out)
        out += a
        bo = len(out)
        out += b
        struct.pack_into('<4I', out, 16 * i, t, ao, bo, mid)
    return bytes(out)
