"""Render game sprites.  Usage: python sprites.py OUT name:dir:state ...
dir: h | v    state: hide | caught | bath"""
import sys, os, time
from lib import *
import lib, bpy
from dogs import *

ELEV = math.radians(50)            # the lawn camera: ground depth shows at sin(ELEV)
K = 1 / math.sin(ELEV)             # so one square on screen is this deep on the ground
PX = int(os.environ.get('PX', 160))                           # pixels per square
PAD, TOP, BOT = .30, .50, .22      # room around the squares for ears, tail and shadow


def stage(w, h, samples=int(os.environ.get('SAMPLES', 56)), px=PX):
    """Camera whose picture covers screen x -PAD..w+PAD and y -BOT..h+TOP, in squares."""
    W, Hh = w + 2 * PAD, h + TOP + BOT
    s = reset(samples, (round(W * px), round(Hh * px)))
    lights(world=.62, key=3.3, fill=.9, rim=1.3, world_col='#cfe4ff')
    ortho_cam(max(W, Hh), (w / 2, (h + TOP - BOT) / 2 * K, 0), ELEV)
    return s


def ground_shadow():
    m = mat('floor', '#7cb84a', rough=1)
    me = bpy.data.meshes.new('floor')
    me.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = bpy.data.objects.new('floor', me)
    bpy.context.scene.collection.objects.link(o)
    o.is_shadow_catcher = True


def clean(path):
    """Fade the faint haze the shadow catcher leaves at the picture's edge."""
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGBA')).astype(float)
    a[..., 3] = np.clip((a[..., 3] - 14) * 255 / 241, 0, 255)
    h, w = a.shape[:2]
    m = .16 * PX
    ex = np.minimum(np.arange(w), np.arange(w)[::-1]) / m
    ey = np.minimum(np.arange(h), np.arange(h)[::-1]) / m
    a[..., 3] *= np.clip(np.minimum(ex[None], ey[:, None]), 0, 1)
    Image.fromarray(a.round().astype('uint8')).save(path)


STATE = {'hide': dict(face='sneaky'), 'caught': dict(face='shock', wet=1.0), 'bath': dict(face='happy', wet=.35, foam=True)}


def sprite(name, d, state, out, **kw):
    n = DOGS[name]['n']
    v = d == 'v'
    stage(1 if v else n, n if v else 1, **kw)
    ground_shadow()
    r = dog(name, vertical=v, length=n * K - .06 if v else n, **STATE[state])
    r.location = (.5, .10, 0) if v else (0, .56, 0)
    render(out)
    clean(out)


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    for a in sys.argv[2:]:
        t = time.time(); n, d, s = a.split(':')
        sprite(n, d, s, f'{out}/{n}_{d}_{s}.png')
        print('DONE', a, round(time.time() - t, 1), flush=True)
