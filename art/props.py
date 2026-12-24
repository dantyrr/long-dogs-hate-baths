"""Leaf piles, balloons, silly finds, tools, the bath tub and the big pictures.
Usage: python props.py OUT thing ..."""
import sys, os, time
import bpy
from lib import *
from dogs import *
import sprites
from sprites import stage, ground_shadow, clean, ELEV as LAWN, K

FALL = {'orange': ['#f28a2e', '#ffb43a', '#e8602f', '#ffd35c', '#d2492c', '#f79a3c'],
        'plum': ['#a04bb8', '#d25fae', '#7b46b3', '#f08bbd', '#8c3f9e', '#c673d2']}


# ---------------------------------------------------------------- leaves
def leaf_shape():
    """A rounded maple leaf: rings from the middle out, so it can curl."""
    th = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    r = .62 + .20 * np.cos(5 * th) + .10 * np.cos(10 * th) + .14 * np.cos(th)
    rings = [0.02, .35, .7, 1.0]
    P = np.array([[(k * rr * math.cos(t), k * rr * math.sin(t), 0) for t, rr in zip(th, r)] for k in rings])
    return grid(P, wrap_v=True)


def leaves(spots, pal, rng, size=(.17, .25), root=None):
    """spots: (n, 6) of position and the direction each leaf faces."""
    LV, LF = leaf_shape()
    V, F, C, k = [], [], [], 0
    cols = [lin(c) for c in FALL[pal]]
    for s in spots:
        p, n = s[:3], s[3:] + rng.normal(0, .33, 3)
        n /= np.linalg.norm(n)
        a = np.cross(n, rng.normal(0, 1, 3)); a /= np.linalg.norm(a); b = np.cross(n, a)
        sz = rng.uniform(*size)
        q = LV.copy()
        q[:, 2] = rng.uniform(-.25, .45) * q[:, 0] ** 2 + rng.uniform(.1, .5) * np.abs(q[:, 1]) ** 1.5
        V.append(p + sz * (q[:, :1] * a + q[:, 1:2] * b + q[:, 2:] * n)); F.append(LF + k); k += len(LV)
        c = cols[rng.integers(len(cols))] * rng.uniform(.85, 1.1)
        rr = np.linalg.norm(LV[:, :2], axis=1)
        vein = np.exp(-(LV[:, 1] / .035) ** 2) * .25
        C.append(np.hstack([np.clip(c[None] * (.82 + .28 * rr[:, None] + vein[:, None]), 0, 1), np.ones((len(LV), 1))]))
    m = mat('leaf', attr='col', rough=.55, sheen=.15, sss=.15, glow=.10)
    return make('leaves', (np.vstack(V), np.vstack(F)), m, np.vstack(C), root)


def heap(cx, cy, rx, ry, h, n, rng, power=2.6):
    """Points on a cushion-shaped mound, facing outward."""
    u = rng.uniform(-1, 1, (n * 3, 2))
    d = (np.abs(u) ** power).sum(1) ** (1 / power)
    u, d = u[d < 1][:n], d[d < 1][:n]
    z = h * (1 - d ** 2.4) ** .6
    N = np.c_[u[:, 0] * .8, u[:, 1] * .8, np.full(len(u), .75)]
    return np.c_[cx + u[:, 0] * rx, cy + u[:, 1] * ry, z + rng.uniform(-.03, .03, len(u)), N]


def core(cx, cy, rx, ry, h, pal, power=.8):
    v, f = sphere((cx, cy, -.02), (rx, ry, h), 40, 56, power)
    v[:, 2] = np.maximum(v[:, 2], 0)
    return make('core', (v, f), mat('core', '#a8481f' if pal == 'orange' else '#5f2f86', rough=.9))


def pile(pal, i, out):
    rng = np.random.default_rng(40 + i)
    stage(1, 1)
    ground_shadow()
    core(.5, .5 * K, .50, .50 * K, .27, pal)
    leaves(heap(.5, .5 * K, .53, .53 * K, .34, 185, rng), pal, rng)
    render(out); clean(out)


def fluff(pal, out):
    """Single loose leaves for the burst when a balloon lands."""
    rng = np.random.default_rng(8)
    stage(6, 1)
    bpy.context.scene.render.film_transparent = True
    sp = np.array([[.5 + i, .5 * K, .1, 0, -.5, .7] for i in range(6)])
    leaves(sp, pal, np.random.default_rng(3), (.40, .46))
    render(out)


# ---------------------------------------------------------------- little models (origin on the ground, facing -y)
def duck(root, s=1.0, at=(0, 0, 0)):
    y = mat('duck', '#ffd02e', rough=.3, coat=.6, sss=.2, sss_r=(1, .7, .1)); o = mat('bill', '#ff7a2a', rough=.35, coat=.5); b = mat('eye', '#1b1216', rough=.1, coat=1)
    def body(P):
        d = ell(P, (0, .05, .20), (.24, .30, .20))
        d = smin(d, ell(P, (0, .34, .32), (.09, .12, .09)), .10)
        d = smin(d, ell(P, (0, -.12, .50), (.185, .185, .18)), .07)
        for q in (-1, 1):
            d = smin(d, ell(P, (q * .22, .08, .24), (.06, .17, .11)), .03)
        return d
    v, f = mesh_sdf(body, (-.36, -.4, -.02), (.36, .5, .75), .016)
    make('duck', (v * s + at, f), y, parent=root)
    v, f = sphere((0, -.33, .47), (.095, .10, .038), 24, 32); make('bill', (v * s + at, f), o, parent=root)
    for q in (-1, 1):
        v, f = sphere((q * .085, -.275, .55), (.030, .020, .036), 16, 20); make('eye', (v * s + at, f), b, parent=root)


def sock(root):
    p = spline([(-.05, .32, .14), (-.05, .05, .14), (-.03, -.12, .14), (.10, -.24, .13), (.30, -.26, .12)], 160)
    t = np.linspace(0, 1, 160)
    r = np.where(t < .5, .150, .150 + .02 * np.sin((t - .5) * 6)) * np.clip((1.02 - t) / .10, 0, 1) ** .45
    v, f = tube(p, r + .003, 80)
    k = np.r_[np.repeat(t, 80), 0, 1]
    c = np.where(((k * 9) % 1 < .5)[:, None], lin('#ffffff'), lin('#2fa7e0'))
    c = np.where((k > .86)[:, None] | (k < .07)[:, None] | (np.abs(k - .55) < .05)[:, None], lin('#ff5a5f'), c)
    v[:, 2] = np.maximum(v[:, 2] * .8, .01)
    make('sock', (v, f), mat('sock', attr='col', rough=.95, sheen=.5, bump=.5, bump_scale=60), np.hstack([c, np.ones((len(c), 1))]), root)
    for a, x in ((.0, -.30), (.6, -.36), (1.1, .02)):      # stink lines
        z = np.linspace(0, 1, 20)
        q, ff = tube(np.stack([x + .035 * np.sin(z * 9 + a), np.full(20, .1), .34 + z * .34], 1), .017 * np.sin(np.pi * (z * .9 + .05)) + .003, 10)
        make('stink', (q, ff), mat('stink', '#b6d84a', rough=.5, emit=.5), parent=root)


def bone(root):
    def f(P):
        d = caps(P, (-.22, 0, .10), (.22, 0, .10), .072, .072)
        for sx in (-1, 1):
            for sy in (-1, 1):
                d = smin(d, np.linalg.norm(P - [sx * .29, sy * .085, .10], axis=-1) - .105, .03)
        return d
    v, g = mesh_sdf(f, (-.45, -.25, -.02), (.45, .25, .25), .014)
    make('bone', (v @ rot('z', 28).T, g), mat('bone', '#fff3dc', rough=.4, coat=.3, sss=.3), parent=root)


def ball(root):
    v, f = sphere((0, 0, .27), .27, 60, 80)
    n = (v - [0, 0, .27]) / .27
    k = np.abs(n[:, 0] * .9 + .55 * np.sin(n[:, 1] * 2.2) * .9 - .1)
    c = np.where((k < .075)[:, None], lin('#ffffff'), lin('#cfe83a'))
    C = np.hstack([c, np.ones((len(c), 1))])
    o = make('ball', (v, f), mat('ball', attr='col', rough=.9, sheen=.4), C, root)
    fur(o, 26000, .022, .004, mat('fz', attr='col', rough=.8, glow=.15), (0, 0, -1), .2, .5, root)


def snail(root):
    sk = mat('snail', '#ffc9a3', rough=.4, sss=.4, coat=.4)
    v, f = tube([(.34, 0, .05), (.12, 0, .07), (-.15, 0, .08), (-.28, -.02, .16), (-.32, -.05, .30)], np.interp(np.linspace(0, 1, 60), [0, .2, .7, 1], [.03, .09, .10, .085]), 24, n=60)
    make('b', (v, f), sk, parent=root)
    v, f = sphere((-.33, -.06, .32), (.115, .11, .105)); make('h', (v, f), sk, parent=root)
    t = np.linspace(0, 1, 240); a = t * 2 * math.pi * 2.6; r = .25 * (1 - t) ** .9 + .02
    path = np.stack([.09 + r * np.cos(a + 2.2), -.01 - .14 * t, .30 + r * np.sin(a + 2.2)], 1)
    v, f = tube(path, .125 * (1 - t) ** .8 + .035, 28)
    k = np.r_[np.repeat(t, 28), 0, 1][:, None]
    make('sh', (v, f), mat('shell', attr='col', rough=.35, coat=.5), np.hstack([lin('#e8604f') * (1 - k) + lin('#ffd35c') * k, np.ones((len(v), 1))]), root)
    for q in (-1, 1):
        e = np.array([-.36, -.06 + q * .06, .52])
        v, f = tube([(-.34, -.06 + q * .04, .38), e], .018, 10, n=8); make('st', (v, f), sk, parent=root)
        v, f = sphere(e + [0, 0, .03], .055, 20, 24); make('e', (v, f), mat('w', '#ffffff', rough=.2, emit=.3), parent=root)
        v, f = sphere(e + [-.02, -.045, .03], .024, 14, 18); make('p', (v, f), mat('k', '#1b1216', rough=.1, coat=1), parent=root)


def gnome(root):
    v, f = lathe([(0, .0), (.22, .0), (.25, .10), (.21, .30), (.12, .40), (0, .42)]); make('coat', (v, f), mat('coat', '#2f8fd6', rough=.7), parent=root)
    v, f = sphere((0, -.04, .44), (.16, .15, .14)); make('head', (v, f), mat('sk', '#ffc9a3', rough=.5, sss=.3), parent=root)
    v, f = lathe([(.21, .50), (.215, .53), (.16, .66), (.075, .86), (.0, .98)]); v[:, 0] += .10 * np.clip(v[:, 2] - .6, 0, 1) ** 1.5 * 2; make('hat', (v, f), mat('hat', '#ef4b46', rough=.6, sheen=.3), parent=root)
    def beard(P):
        d = ell(P, (0, -.13, .30), (.17, .09, .20))
        for x in (-.09, 0, .09):
            d = smin(d, ell(P, (x, -.16, .16 + .02 * (x != 0)), (.05, .05, .08)), .04)
        return d
    v, f = mesh_sdf(beard, (-.3, -.3, 0), (.3, .05, .55), .014); make('beard', (v, f), mat('beard', '#ffffff', rough=.7, sss=.2), parent=root)
    v, f = sphere((0, -.225, .42), (.052, .05, .046)); make('nose', (v, f), mat('n', '#ff9a86', rough=.4, coat=.4), parent=root)
    for q in (-1, 1):
        v, f = sphere((q * .068, -.180, .475), (.021, .016, .026), 14, 18); make('e', (v, f), mat('k', '#1b1216', rough=.1, coat=1), parent=root)
        v, f = sphere((q * .11, -.12, .035), (.10, .14, .06)); make('boot', (v, f), mat('boot', '#5a3a2e', rough=.4, coat=.3), parent=root)


FINDS = dict(duck=duck, sock=sock, bone=bone, ball=ball, snail=snail, gnome=gnome)


def find(name, out):
    stage(1, 1); ground_shadow()
    r = empty(); FINDS[name](r)
    k = {'gnome': .92, 'duck': .95, 'sock': 1.05, 'bone': 1.05, 'ball': .95, 'snail': 1.0}[name]
    r.scale = (k,) * 3; r.location = (.5, .50, 0)
    render(out); clean(out)


def balloon(col, out):
    reset(48, (240, 300)); lights(world=.8); ortho_cam(1.25, (0, 0, .60), math.radians(12))
    m = mat('rubber', {'orange': '#ff8a2a', 'plum': '#b45be0'}[col], rough=.12, coat=1, sss=.5, sss_r=(1, .6, .8), sss_scale=.2)
    v, f = lathe([(0, .0), (.22, .03), (.40, .22), (.42, .46), (.30, .74), (.12, .93), (.045, 1.0), (.04, 1.02)]); make('b', (v, f), m)
    v, f = lathe([(0, 1.0), (.05, 1.0), (.055, 1.03), (.03, 1.05), (.09, 1.12), (.075, 1.125), (0, 1.07)]); make('k', (v, f), m)
    v, f = sphere((-.17, -.33, .58), (.055, .02, .11)); make('hl', (v @ rot('y', 0).T, f), mat('w', '#ffffff', emit=1.2))
    v, f = sphere((-.10, -.375, .40), (.025, .015, .03)); make('hl', (v, f), mat('w', '#ffffff', emit=1.2))
    render(out)


def tool(name, out):
    reset(48, (300, 300)); lights(world=.75); ortho_cam(1.36, (0, 0, .50), math.radians(24))
    if name == 'sprinkler':
        g = mat('g', '#35b96b', rough=.3, coat=.6); br = mat('br', '#ffc23d', rough=.25, metal=.35, coat=.5); w = mat('w', '#8fdcff', rough=.05, coat=1, emit=.35)
        v, f = lathe([(0, 0), (.36, 0), (.40, .05), (.34, .11), (.14, .15), (.09, .30), (.0, .32)]); make('base', (v, f), g)
        v, f = tube([(-.34, 0, .44), (-.30, 0, .36), (0, 0, .34), (.30, 0, .36), (.34, 0, .44)], .045, 20, n=60); make('arm', (v, f), br)
        v, f = sphere((0, 0, .36), (.10, .10, .09)); make('hub', (v, f), br)
        for s in (-1, 1):
            for j, (vx, top) in enumerate(((.10, .55), (.24, .42), (.17, .62))):
                for i in range(1, 7):
                    t = i / 6; r = .046 * (1 - .35 * t)
                    q, ff = sphere((s * (.34 + vx * t * 1.05), (j - 1) * .12 * t, .46 + top * (1.9 * t - 1.35 * t * t)), r, 14, 18); make('d', (q, ff), w)
    else:                                       # squeaky carrot
        r = empty()
        z = np.linspace(0, 1, 120)
        prof = np.interp(z, [0, .04, .5, .85, .95, 1], [0, .05, .17, .235, .19, 0]) - .012 * (np.sin(z * 40) > .75)
        ph = np.linspace(0, 2 * math.pi, 80, endpoint=False)[None]
        P = np.stack([prof[:, None] * np.cos(ph), prof[:, None] * np.sin(ph), z[:, None] * .82 * np.ones_like(ph)], -1)
        v, f = grid(P, wrap_v=True); make('c', (v, f), mat('c', '#ff8426', rough=.28, coat=.7, sss=.2, sss_r=(1, .4, .1)), parent=r)
        for a in (-38, -14, 12, 36):
            q, ff = tube([(0, 0, .78), (.12 * math.sin(math.radians(a)), 0, .93), (.36 * math.sin(math.radians(a)), .02, .82 + .30 * math.cos(math.radians(a)))], .055 * np.sin(np.linspace(.35, 2.9, 24)) + .006, 16, n=24)
            make('t', (q, ff), mat('t', '#46b84a', rough=.35, coat=.5), parent=r)
        k = mat('k', '#1b1216', rough=.1, coat=1)
        for s in (-1, 1):
            q, ff = sphere((s * .075, -.205, .60), (.028, .018, .038), 16, 20); make('e', (q, ff), k, parent=r)
        t = np.linspace(-1, 1, 20); q, ff = tube(np.stack([t * .06, np.full(20, -.205), .50 + .035 * t * t], 1), .011, 10); make('s', (q, ff), k, parent=r)
        r.rotation_euler = (0, math.radians(20), 0); r.location = (-.17, 0, .02)
    render(out)


# ---------------------------------------------------------------- the bath
def tub(root, w=1.55, d=.95, h=1.0):
    en = mat('enamel', '#f7fbff', rough=.12, coat=.8); blue = mat('tubc', '#39b4e8', rough=.25, coat=.7); gold = mat('gold', '#ffc23d', rough=.25, metal=.5, coat=.5)
    ph = np.linspace(0, 2 * math.pi, 160, endpoint=False)
    def ring(k, z, p=2.5):
        c, s = np.cos(ph), np.sin(ph)
        r = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p)
        return np.stack([w * k * r * c, d * k * r * s, np.full_like(ph, z)], 1)
    prof = [(.0, .20), (.55, .20), (.74, .27), (.86, .48), (.93, .78), (.985, h)]
    pr = spline(prof, 40)
    v, f = grid(np.stack([ring(max(k, .001), z) for k, z in pr]), wrap_v=True); make('tub', (v, f), blue, parent=root)
    v, f = grid(np.stack([ring(k, z) for k, z in [(.97, h), (.90, .7), (.8, .5), (.01, .5)]]), wrap_v=True); make('in', (v, f), en, parent=root)
    v, f = tube(ring(1.0, h + .01), .085, 24, wrap=True); make('rim', (v, f), en, parent=root)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = np.array([sx * w * .62, sy * d * .56, .13])
            v, g = sphere(c, (.15, .15, .15)); make('foot', (v, g), gold, parent=root)
            v, g = sphere(c + [sx * .03, -.08, -.06], (.17, .16, .075)); make('foot', (v, g), gold, parent=root)


def head(name, at, face='happy', yaw=0, roll=0, foam=True, wet=.3, fuzz=.8, pitch=8, s=1.0):
    r = dog(name, face, vertical=True, body=False, yaw=yaw, roll=roll, foam=foam, wet=wet, fuzz=fuzz, pitch=pitch)
    r.scale = (s,) * 3
    r.location = np.asarray(at, float) - np.array([0, .68, .60]) * s
    return r


def suds_line(root, pts, r, n, seed=2):
    suds(root, [(p, r, n) for p in pts], np.random.default_rng(seed))


def bath(out):
    reset(int(os.environ.get('SAMPLES', 48)), (1000, 860)); lights(world=.75, key=3.0)
    ortho_cam(4.0, (0, 0, 1.12), math.radians(20))
    bounce_floor(col='#dff0f7')
    r = empty(); tub(r)
    for n, x, y, z, yw, rl in (('limo', -.98, .22, 1.62, 12, -6), ('noodle', .98, .22, 1.64, -12, 6), ('waffles', 0, .30, 1.86, 0, 4), ('pickle', -.50, -.28, 1.36, 8, -4), ('bean', .52, -.28, 1.36, -8, 6)):
        head(n, (x, y, z), yaw=yw, roll=rl)
    xs = np.linspace(-1.32, 1.32, 11)
    suds_line(r, [(x, -.55, 1.0) for x in xs], .24, 22)
    suds_line(r, [(x, .10, 1.05) for x in xs], .30, 20, 5)
    suds_line(r, [(x, .62, 1.08) for x in xs], .30, 16, 7)
    suds_line(r, [(-1.35, -.55, .80), (.15, -.92, .86), (1.30, -.62, .82)], .17, 22, 9)
    duck(r, .62, (1.42, -.60, 1.10))
    bubbles(r, [(-1.55, 0, 2.05, .13), (-1.25, 0, 2.42, .09), (1.50, 0, 2.20, .16), (1.15, 0, 2.52, .07), (.55, 0, 2.60, .11), (-.62, 0, 2.55, .06)])
    render(out)


def bubbles(root, L):
    m = mat('bubble', '#cdefff', rough=.02, coat=1, trans=.0, emit=.15)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    lw = m.node_tree.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35
    m.node_tree.links.new(lw.outputs['Facing'], b.inputs['Alpha'])
    for x, y, z, r in L:
        v, f = sphere((x, y, z), r, 40, 48); make('bub', (v, f), m, parent=root)
        v, f = sphere((x - r * .4, y - r * .75, z + r * .42), (r * .18, r * .06, r * .13), 12, 16); make('hl', (v, f), mat('w', '#ffffff', emit=1.5), parent=root)


def nopeek(name, out):
    reset(int(os.environ.get('SAMPLES', 48)), (800, 720)); lights(world=.75, key=3.0)
    ortho_cam(2.25, (0, .55, .60), math.radians(26))
    bounce_floor(col='#fff0e0')
    r = dog(name, 'shut', vertical=True, paws_up=True, length=2.4, pitch=10, yaw=0)
    render(out)


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    for a in sys.argv[2:]:
        t = time.time(); p = a.split(':'); o = f'{out}/{"_".join(p)}.png'
        {'pile': lambda: pile(p[1], int(p[2]), o), 'fluff': lambda: fluff(p[1], o), 'find': lambda: find(p[1], o), 'balloon': lambda: balloon(p[1], o),
         'tool': lambda: tool(p[1], o), 'bath': lambda: bath(o), 'nopeek': lambda: nopeek(p[1], o)}[p[0]]()
        print('DONE', a, round(time.time() - t, 1), flush=True)
