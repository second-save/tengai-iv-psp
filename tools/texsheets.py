"""sheets.py TEXDIR LIST OUTDIR: numbered contact sheets (7x7 cells of 256 px, textures shrunk to fit, never enlarged).
Writes OUTDIR/sNNN.png and OUTDIR/index.tsv (sheet, cell, file, size)."""
import os, sys
from PIL import Image, ImageDraw

src, lst, out = sys.argv[1:4]
names = [l.split('\t')[0].strip() for l in open(lst) if l.strip()]
os.makedirs(out, exist_ok=True)
C, N, PAD = 256, 7, 18
idx = open(os.path.join(out, 'index.tsv'), 'w')
for s in range(0, len(names), N * N):
    sheet = Image.new('RGB', (N * (C + 4), N * (C + PAD + 4)), (90, 0, 70))
    d = ImageDraw.Draw(sheet)
    for i, fn in enumerate(names[s:s + N * N]):
        im = Image.open(os.path.join(src, fn)).convert('RGB')
        im.thumbnail((C, C))
        x, y = (i % N) * (C + 4), (i // N) * (C + PAD + 4)
        d.text((x + 2, y + 2), '%d %s' % (i + 1, fn[:-4]), fill=(255, 255, 0))
        sheet.paste(im, (x, y + PAD))
        idx.write('s%03d\t%d\t%s\t%dx%d\n' % (s // (N * N) + 1, i + 1, fn, *Image.open(os.path.join(src, fn)).size))
    sheet.save(os.path.join(out, 's%03d.png' % (s // (N * N) + 1)))
print(len(names), 'textures,', (len(names) + N * N - 1) // (N * N), 'sheets')
