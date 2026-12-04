"""PSMF movie (.pmf) -> its ATRAC3plus audio as an .oma file that ffmpeg decodes (for transcribing movie voices).

    pmfaudio.py MOVIE.pmf OUT.oma        then: ffmpeg -i OUT.oma OUT.wav

A .pmf is a 2048-byte PSMF header followed by an MPEG-2 program stream. The audio sits in private_stream_1 (0xBD)
packets: payload = 4 bytes (substream id 0x00 + 3) then ATRAC3plus frames, each with an 8-byte header
0F D0 <params16> 00 00 00 00. An OMA file is a 96-byte EA3 header (codec 1 = ATRAC3plus, the same 16 params
bits) and the bare frames, so the per-frame headers are dropped.
"""
import struct
import sys


def audio(pmf):
    """The private_stream_1 payloads of the movie, in order, joined (frames with their 8-byte headers)."""
    d = pmf[struct.unpack_from('>I', pmf, 8)[0]:]  # offset 8: start of the program stream
    out = bytearray()
    i = 0
    while i + 6 <= len(d):
        assert d[i:i + 3] == b'\0\0\1', 'lost sync at %x' % i
        sid = d[i + 3]
        if sid == 0xba:  # pack header (MPEG-2): 14 bytes + stuffing
            i += 14 + (d[i + 13] & 7)
            continue
        if sid == 0xb9:  # end code
            break
        n = struct.unpack_from('>H', d, i + 4)[0]
        if sid == 0xbd:
            hl = d[i + 8]
            out += d[i + 9 + hl + 4:i + 6 + n]
        i += 6 + n
    return bytes(out)


def oma(stream):
    """OMA file: EA3 header + the ATRAC3plus frames without their 8-byte headers."""
    assert stream[:2] == b'\x0f\xd0', 'not an ATRAC3plus frame header: %s' % stream[:8].hex()
    params = struct.unpack_from('>H', stream, 2)[0]
    size = (params & 0x3ff) * 8 + 8
    frames = bytearray()
    i = 0
    while i + 8 + size <= len(stream):
        assert stream[i:i + 4] == stream[:4], 'frame header changed at %x' % i
        frames += stream[i + 8:i + 8 + size]
        i += 8 + size
    hdr = bytearray(96)
    hdr[:8] = b'EA3\x03\x00\x60\xff\xff'
    hdr[32] = 1
    struct.pack_into('>H', hdr, 34, params)
    return bytes(hdr) + bytes(frames)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], 'rb') as f:
        data = oma(audio(f.read()))
    with open(sys.argv[2], 'wb') as f:
        f.write(data)
