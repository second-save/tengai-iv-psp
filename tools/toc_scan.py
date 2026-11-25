"""Find (offset, size) section tables in BOOT.BIN: chains of u32 pairs where each offset = previous offset + size
rounded up to 2048. Prints each chain (file offset, entry count, end of last section). Recon only."""
import struct
import sys

B = open(sys.argv[1], 'rb').read()
n = len(B) // 4
w = struct.unpack_from('<%dI' % n, B)
i = 0
while i < n - 4:
    if w[i] == 0 and 0 < w[i + 1] < 0x4000000:
        j = i
        cnt = 0
        while j + 3 < n and w[j + 2] == -(-(w[j] + w[j + 1]) // 0x800) * 0x800 and w[j + 3] > 0:
            j += 2
            cnt += 1
        if cnt >= 2:
            print(hex(i * 4), cnt + 1, hex(w[j] + w[j + 1]))
            i = j + 2
            continue
    i += 1
