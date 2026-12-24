"""Turn rendered PNGs into the game's assets.  Usage: python pack.py DOGS PROPS ASSETS"""
import sys, os, glob
from PIL import Image
from sprites import PAD, TOP
D, P, A = sys.argv[1:4]
PX = 160
for d in ('dogs', 'yard'):
    os.makedirs(f'{A}/{d}', exist_ok=True)


def load(n):
    f = f'{P}/{n}.png'
    return Image.open(f).convert('RGBA') if os.path.exists(f) else print('missing', n)


def put(im, name, q=84):
    im.save(f'{A}/{name}.webp', quality=q, method=6, alpha_quality=90)


def trim(im, w=None, h=None):
    im = im.crop(im.split()[3].point(lambda v: 255 if v > 10 else 0).getbbox())
    k = w / im.width if w else h / im.height
    return im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


for f in sorted(glob.glob(f'{D}/*.png')):
    put(Image.open(f).convert('RGBA'), 'dogs/' + os.path.basename(f)[:-4])
for f in sorted(glob.glob(f'{D}/*_h_hide.png')):          # plain dog shapes for the "still hiding" tray
    a = Image.open(f).convert('RGBA').split()[3]
    a = a.resize((round(a.width * .45), round(a.height * .45)), Image.LANCZOS).point(lambda v: max(0, min(255, (v - 205) * 6)))
    im = Image.new('RGBA', a.size, (255, 255, 255, 0)); im.putalpha(a)
    put(im, 'dogs/' + os.path.basename(f).split('_')[0] + '_shape')
for f in sorted(glob.glob(f'{P}/pile_*.png') + glob.glob(f'{P}/find_*.png')):
    put(Image.open(f).convert('RGBA'), 'yard/' + os.path.basename(f)[:-4])
for t in ('orange', 'plum'):
    if im := load(f'fluff_{t}'):
        im = im.crop((round(PAD * PX), round(TOP * PX), round((PAD + 6) * PX), round((TOP + 1) * PX)))
        put(im.resize((6 * 72, 72), Image.LANCZOS), f'yard/leaf_{t}')
    if im := load(f'balloon_{t}'):
        put(trim(im, h=300 if im.height > 400 else 260), f'yard/balloon_{t}')
for t in ('sprinkler', 'carrot'):
    if im := load(f'tool_{t}'): put(trim(im, h=180), f'tool_{t}')
for t in ('limo', 'pickle'):
    if im := load(f'nopeek_{t}'): put(trim(im, h=600), f'nopeek_{t}')
if im := load('bath'): put(trim(im, w=900), 'bath')
if im := load('logo'): put(trim(im, w=900), 'logo', 88)
if im := load('title'): put(im.convert('RGB'), 'title', 80)
if im := load('lawn'): put(im.convert('RGB'), 'lawn', 58)
if im := load('icon'):
    for s in (192, 512):
        im.convert('RGB').resize((s, s), Image.LANCZOS).save(f'{A}/icon-{s}.png', optimize=True)
print(sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(A) for f in fs) // 1024, 'KB')
