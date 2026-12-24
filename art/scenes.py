"""Title picture, lawn, logo and app icon.  Usage: LOGO_FONT=TitanOne.ttf python scenes.py OUT title|lawn|logo|icon"""
import sys, os, time
import bpy
from PIL import Image, ImageFilter, ImageChops
from lib import *
from dogs import *
from props import *
from sprites import K

N = lambda d: int(os.environ.get('SAMPLES', d))
SCALE = float(os.environ.get('SCALE', 1))


def grass(x0, x1, y0, y1, per, length, rad, seed=1, lean=(.2, -.5, 0)):
    nx, ny = int((x1 - x0) * 4) + 2, int((y1 - y0) * 4) + 2
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij')
    v, f = grid(np.stack([X, Y, 0 * X], -1))
    n = np.sin(v[:, 0] * 1.3 + 1.7 * np.sin(v[:, 1] * .6)) * np.sin(v[:, 1] * .9 + 1.1 * np.sin(v[:, 0] * .8))
    k = (.5 + .5 * n)[:, None]
    c = lin('#5fb03a') * (1 - k) + lin('#8ccf4a') * k
    o = make('lawn', (v, f), mat('soil', attr='col', rough=1), np.hstack([c * .75, np.ones((len(v), 1))]))
    o.data.color_attributes['col'].data.foreach_set('color', np.hstack([c, np.ones((len(v), 1))]).astype(np.float32).ravel())
    fur(o, int((x1 - x0) * (y1 - y0) * per), length, rad, mat('blade', attr='col', rough=.6, sheen=.2, glow=.12), lean, .5, .42, None, colvar=.16, lift=.80, curl=.1)


def daisies(spots, s=1.0):
    w, y = mat('petal', '#ffffff', rough=.6, emit=.12), mat('mid', '#ffc52e', rough=.6)
    for x, yy in spots:
        for i in range(8):
            a = i * math.pi / 4
            v, f = sphere((0, 0, 0), (.075, .040, .016), 12, 16)
            v = (v + [.085, 0, 0]) @ rot('y', -14).T @ rot('z', math.degrees(a)).T
            make('p', (v * s + [x, yy, .13], f), w)
        v, f = sphere((0, 0, .015), (.045, .045, .03), 12, 16); make('m', (v * s + [x, yy, .13], f), y)


def lawn(out):
    """Straight-down lawn for behind the board; quiet, so leaves and dogs stand out."""
    w, h = 10, 21
    reset(N(20), (round(108 * w * SCALE), round(108 * h * SCALE)), transparent=False)
    lights(world=.70, key=3.0)
    ortho_cam(h, (0, 0, 0), math.radians(50))
    hh = h * K / 2
    grass(-w / 2 - .3, w / 2 + .3, -hh - .4, hh + .4, 1500, .13, .0085)
    rng = np.random.default_rng(12)
    daisies([(x, y) for x, y in zip(rng.uniform(-4.7, 4.7, 40), rng.uniform(-hh, hh, 40))], 1.0)
    render(out)


def fence(y, x0, x1, h=1.45):
    m = mat('wood', '#fffdf6', rough=.5, coat=.1)
    for i, x in enumerate(np.arange(x0, x1, .52)):
        v = np.array([(-.19, 0), (.19, 0), (.19, h - .22), (0, h), (-.19, h - .22)])
        P = np.vstack([np.c_[v[:, 0] + x, np.full(5, y - .05), v[:, 1]], np.c_[v[:, 0] + x, np.full(5, y + .05), v[:, 1]]])
        me = bpy.data.meshes.new('pk'); me.from_pydata(P.tolist(), [], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(j, (j + 1) % 5, (j + 1) % 5 + 5, j + 5) for j in range(5)])
        me.materials.append(m); o = bpy.data.objects.new('pk', me); bpy.context.scene.collection.objects.link(o)
        b = o.modifiers.new('b', 'BEVEL'); b.width = .035; b.segments = 3
    for z in (.42, .98):
        v, f = tube([(x0 - .3, y + .1, z), (x1, y + .1, z)], .07, 12); make('rail', (v, f), m)


def bush(c, r, rng, col='#4aa64a'):
    v, f = sphere(c, r, 40, 56)
    n = v - np.asarray(c)
    v = v + n * (.07 * np.sin(v[:, :1] * 5) * np.sin(v[:, 2:] * 5 + 1))
    k = np.clip((v[:, 2:] - c[2]) / r[2] * .5 + .5, 0, 1)
    cc = lin(col) * (.55 + .6 * k)
    o = make('bush', (v, f), mat('bush', attr='col', rough=.8), np.hstack([cc, np.ones((len(v), 1))]))
    fur(o, int(9000 * r[0] * r[2]), .22, .022, mat('bf', attr='col', rough=.7, glow=.1), (0, -.2, 1), .5, .7, None, colvar=.2, lift=.8)


def title(out):
    W, H = round(1080 * SCALE), round(2160 * SCALE)
    reset(N(48), (W, H)); lights(world=.72, key=3.4, fill=.8, rim=1.5)
    ortho_cam(10.4, (0, 2.5, 0), math.radians(22))
    rng = np.random.default_rng(4)
    grass(-3.2, 3.2, -12.5, 6.4, 1900, .20, .012)
    fence(5.6, -3.2, 3.3)
    for x, y, z, rx, rz, c in ((-2.4, 7.6, .75, 1.35, 1.25, '#58b04c'), (2.5, 7.8, .55, 1.4, 1.15, '#4aa64a'), (.1, 8.6, .2, 1.6, .95, '#6cbf57')):
        bush((x, y, z), (rx, 1.0, rz), rng, c)
    # the dreaded bath
    r = empty(); tub(r)
    suds_line(r, [(x, -.45, 1.0) for x in np.linspace(-1.3, 1.3, 10)], .25, 22)
    suds_line(r, [(x, .15, 1.12) for x in np.linspace(-1.2, 1.2, 8)], .34, 24, 5)
    suds_line(r, [(-1.35, -.55, .82), (1.0, -.82, .84), (1.38, -.5, .72)], .18, 24, 9)
    duck(r, .70, (.55, -.45, 1.22))
    r.location = (.75, 3.5, 0); r.scale = (.95,) * 3
    bubbles(empty(), [(-.75, 3, 2.35, .15), (-.35, 3, 2.72, .08), (2.25, 3, 2.15, .12), (1.65, 3, 2.62, .17), (.6, 3, 2.7, .10)])
    # the hiding place
    core(0, .3, 1.95, 1.75, 1.35, 'orange', .9)
    leaves(heap(0, .3, 2.08, 1.85, 1.50, 2300, rng, 2.2), 'orange', rng, (.17, .26))
    scatter = np.c_[rng.uniform(-2.9, 2.9, 90), rng.uniform(-6.5, 1.5, 90), np.full(90, .19), np.zeros((90, 2)), np.ones(90)]
    leaves(scatter, 'orange', rng, (.15, .24))
    heads = [('noodle', -1.10, -.80, 1.14, 'sneaky', 14, -8), ('pickle', .02, -.95, 1.62, 'open', -4, 6), ('waffles', 1.14, -.80, 1.10, 'sneaky', -16, 8)]
    for n, x, y, z, fc, yw, rl in heads:
        head(n, (x, y, z), fc, yaw=yw, roll=rl, foam=False, wet=0, fuzz=1.2, pitch=10, s=1.32)
        a = np.linspace(-2.5, 2.5, 34)
        ring = np.c_[x + .55 * np.sin(a) + rng.normal(0, .03, 34), y - .12 - .05 * np.cos(a), z - .40 - .15 * np.cos(a) + rng.normal(0, .04, 34), np.sin(a) * .5, np.full(34, -.8), np.full(34, .5)]
        leaves(ring, 'orange', rng, (.15, .22))
    # somebody has left his bottom sticking out
    b = dog('bean', 'open', length=2.0)
    b.rotation_euler = (0, math.radians(-58), math.radians(172)); b.location = (-.95, .75, .10)
    # and somebody is far too long
    l = dog('limo', 'sneaky', length=8.5, yaw=66, pitch=12)
    l.location = (-2.32, -3.7, 0); l.scale = (1.12,) * 3
    render(out)
    # sky
    im = Image.open(out).convert('RGBA')
    t = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([72, 182, 240.]), np.array([214, 242, 255.])
    g = np.clip(t / .42, 0, 1); sky = np.repeat((top * (1 - g) + bot * g)[:, None], W, 1)
    bg = Image.fromarray(np.dstack([sky, np.full((H, W), 255)]).astype('uint8'), 'RGBA')
    cl = Image.new('L', (W, H), 0); a = np.zeros((H, W))
    yy, xx = np.mgrid[0:H, 0:W] / W
    for cx, cy, s in ((.16, .20, 1), (.88, .12, 1.2), (.62, .47, .9), (.05, .52, .8)):
        for dx, dy, q in ((0, 0, .085), (.09, .012, .065), (-.09, .015, .06), (.03, -.045, .06), (-.04, -.03, .05), (.16, .025, .04)):
            a = np.maximum(a, np.clip((q * s - np.hypot((xx - cx - dx * s), (yy - cy - dy * s) * 1.15)) * W / 5, 0, 1))
    cl = Image.fromarray((a * 215).astype('uint8')).filter(ImageFilter.GaussianBlur(2 * SCALE + .5))
    bg.paste((255, 255, 255, 255), (0, 0), cl)
    bg.alpha_composite(im); bg.convert('RGB').save(out)


def letters(txt, size, col, x, z, stretch={}, tilt=0, depth=.10):
    """Lay out chunky letters one by one; stretch[i] widens letter i."""
    font = bpy.data.fonts.load(os.path.abspath(os.environ['LOGO_FONT']))
    m = mat('L' + txt, col, rough=.22, coat=.8)
    objs, cur = [], 0
    for i, ch in enumerate(txt):
        if ch == ' ':
            cur += size * .30; continue
        c = bpy.data.curves.new('t', 'FONT'); c.font = font; c.body = ch; c.size = size
        c.extrude = depth; c.bevel_depth = .035; c.bevel_resolution = 4; c.materials.append(m)
        o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        bb = np.array(o.bound_box); w = bb[:, 0].max() - bb[:, 0].min(); s = stretch.get(i, 1)
        o.scale = (s, 1, 1); o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (cur - bb[:, 0].min() * s, 0, 0); cur += w * s + size * .035
        objs.append((o, i))
    for o, i in objs:
        o.location.x += x - cur / 2; o.location.z = z + (.03 * (-1) ** i if tilt else 0)
        if tilt: o.rotation_euler = (math.pi / 2, math.radians(tilt * (-1) ** i), 0)
    return cur


def outline(path, px, col):
    im = Image.open(path).convert('RGBA'); a = im.split()[3].point(lambda v: 255 if v > 90 else 0)
    g = a.filter(ImageFilter.GaussianBlur(px / 2)).point(lambda v: max(0, min(255, (v - 8) * 12)))
    base = Image.new('RGBA', im.size, col + (0,)); base.putalpha(g)
    base.alpha_composite(im); base = base.crop(base.getbbox()); base.save(path)


def logo(out):
    reset(N(64), (round(1200 * SCALE), round(900 * SCALE))); lights(world=.85, key=3.2)
    ortho_cam(6.6, (0, 0, 1.28), math.radians(9))
    letters('LONG', 1.62, '#ffd02e', 0, 2.08, {1: 2.35})
    letters('DOGS', 1.42, '#ffd02e', 0, .98, tilt=3)
    letters('HATE', .80, '#ffffff', -1.58, .16)
    letters('BATHS', .80, '#38b6ee', 1.22, .16)
    rng = np.random.default_rng(3)
    r = empty()
    suds(r, [((x, -.10, .74 + .03 * math.sin(x * 9)), rng.uniform(.10, .16), 20) for x in np.arange(.12, 2.38, .16)], rng)
    suds(r, [((x, -.16, .10), .10, 12) for x in (.12, .28, 1.70, 2.28)], rng)
    render(out); outline(out, 26 * SCALE, (74, 38, 62))


def icon(out):
    reset(N(64), (768, 768), transparent=False); lights(world=.85, key=3.0, world_col='#8fdcff')
    ortho_cam(1.42, (0, 0, .10), math.radians(12))
    m = mat('wall', '#39b4e8', rough=1, emit=.35)
    v, f = grid(np.array([[(-4, 2, -4), (-4, 2, 4)], [(4, 2, -4), (4, 2, 4)]], float)); make('wall', (v, f), m)
    head('waffles', (0, 0, .02), 'happy', yaw=5, roll=-5, wet=.1, fuzz=1.5, s=1.12)
    r = empty()
    suds_line(r, [(x, -.55, -.47 + .10 * abs(x)) for x in np.linspace(-.75, .75, 8)], .20, 26)
    bubbles(r, [(-.52, -.3, .55, .09), (.55, -.3, .50, .12), (.42, -.3, .70, .05)])
    render(out)


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    for a in sys.argv[2:]:
        t = time.time(); globals()[a](f'{out}/{a}.png'); print('DONE', a, round(time.time() - t, 1), flush=True)
