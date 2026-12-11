"""Crop renders and bottle photos to their alpha box and save hero WebPs into source/props/."""
import sys, os
from PIL import Image

SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)
JOBS = [  # (source file, out name, max long side px)
    (f'{SRC}/glass.png', 'glass.webp', 640),
    (f'{SRC}/cap.png', 'cap.webp', 420),
    (f'{SRC}/hop.png', 'hop.webp', 460),
    (f'{SRC}/opener.png', 'opener.webp', 360),
    (os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lager_source.webp'), 'lager.webp', 560),
]
for src, out, mx in JOBS:
    if not os.path.exists(src):
        print('skip', src); continue
    im = Image.open(src).convert('RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox()
    im = im.crop(bb)
    k = min(1, mx / max(im.size))
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    im.save(f'{DST}/{out}', 'WEBP', quality=84, method=6, alpha_quality=90)
    print(out, im.size, os.path.getsize(f'{DST}/{out}') // 1024, 'KB')
