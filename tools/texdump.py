"""texdump.py ISOROOT OUT: every texture of every pack in arc.TOCS archives; prints counts and an md5 per texture."""
import os, sys, hashlib
sys.path.insert(0, 'tools')
import arc, tex
from PIL import Image

root, out = sys.argv[1], sys.argv[2]
boot = open(os.path.join(root, 'PSP_GAME/SYSDIR/EBOOT.BIN'), 'rb').read()
if boot[:4] != b'\x7fELF':
    boot = open('work/jp/BOOT.BIN', 'rb').read()
os.makedirs(out, exist_ok=True)
idx = open(os.path.join(out, 'index.tsv'), 'w')
for name in arc.TOCS:
    d = open(os.path.join(root, 'PSP_GAME/USRDIR/data', name), 'rb').read()
    n = 0
    for k, (o, s) in enumerate(arc.toc(boot, name)):
        try:
            raws = tex.unpack(d[o:o + s])
        except Exception:
            continue
        for e, raw in enumerate(raws):
            try:
                ts = tex.textures(raw)
            except Exception:
                continue
            for off, h in ts:
                try:
                    im = tex.to_image(raw, off)
                except Exception:
                    continue
                bg = Image.new('RGBA', im.size, (40, 40, 60, 255))
                bg.alpha_composite(im)
                fn = '%s_%03d_%02d_%x.png' % (name.split('.')[0], k, e, off)
                bg.convert('RGB').save(os.path.join(out, fn))
                idx.write('%s\t%dx%d\t%s\n' % (fn, im.size[0], im.size[1], hashlib.md5(im.tobytes()).hexdigest()))
                n += 1
    print(name, n, flush=True)
