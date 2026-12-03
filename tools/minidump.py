"""minidump.py DATADIR OUT: textures of the minigame packs (whole file = one pack)."""
import os, sys
sys.path.insert(0, 'tools')
import tex
from PIL import Image

d, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for name in ['bj', 'poker', 'roulette', 'sumou', 'takara', 'puzzle', 'robo', 'money', 'face']:
    raws = tex.unpack(open(os.path.join(d, name + '.bin'), 'rb').read())
    n = 0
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
            bg.convert('RGB').save(os.path.join(out, '%s_%02d_%x.png' % (name, e, off)))
            n += 1
    print(name, len(raws), 'entries', n, 'textures')
