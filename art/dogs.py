"""The long dogs. One body plan, stretched to any length, sculpted as a blended
distance field so legs, neck and snout flow into each other, then furred.

Dogs are built along +x: nose near x=0, tail near x=L, camera side is -y.
Turning the finished dog +90 degrees about z points its nose at the camera.
"""
import math
import numpy as np
from skimage.measure import marching_cubes
from lib import *

DOGS = {   # length in squares, coat, muzzle/tummy, ears, collar, sweater
    'limo':    dict(n=5, coat='#d9743a', pale='#f6c489', ear='#a94f22', collar='#2fa7e0', sweater=None),
    'noodle':  dict(n=4, coat='#4a3a3c', pale='#e79a4c', ear='#352a2e', collar='#ffd23f', sweater=('#ff5a5f', '#fff4e0')),
    'waffles': dict(n=3, coat='#f2c778', pale='#fff0d2', ear='#dda04c', collar='#e8476a', sweater=None),
    'pickle':  dict(n=3, coat='#9aa3b2', pale='#eef0f2', ear='#666f82', collar='#ff9d2e', sweater=('#58b947', '#e9f7c8')),
    'bean':    dict(n=2, coat='#8a5236', pale='#dba06c', ear='#653a26', collar='#7a5be0', sweater=None),
}


HS = 1.30          # big heads read better on a small screen


def lin(h):
    return np.array(srgb(h)[:3])


def caps(P, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def ell(P, c, r, R=None):
    q = P - np.asarray(c, float)
    if R is not None:
        q = q @ R
    r = np.asarray(r, float)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / r ** 2, axis=-1) + 1e-9
    return k0 * (k0 - 1) / k1


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def mesh_sdf(fn, lo, hi, step):
    ax = [np.arange(l, h + step, step) for l, h in zip(lo, hi)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    D = np.concatenate([fn(G[i:i + 40]) for i in range(0, len(G), 40)])
    v, f, _, _ = marching_cubes(D, 0, spacing=(step,) * 3)
    v = v + np.asarray(lo)
    f = np.hstack([f, f[:, -1:]])
    return v, f


def dog(name, face='sneaky', vertical=False, wet=0.0, foam=False, squash=1.0, length=None, fuzz=1.0,
        yaw=None, pitch=None, roll=0, paws_up=False, head_up=0.0, body=True, seed=3):
    """face: sneaky | shock | happy | shut.  length: ground units along the spine."""
    T = DOGS[name]
    rng = np.random.default_rng(seed)
    L = length or T['n']
    root = empty('dog')
    yaw = (58 if not vertical else 4) if yaw is None else yaw
    pitch = (22 if not vertical else 27) if pitch is None else pitch
    H = np.array([.50 if not vertical else .68, -.04 if not vertical else 0, .60 + head_up])
    Rh = rot('z', yaw) @ rot('y', pitch) @ rot('x', roll)              # head looks along local -x
    hp = lambda q: HS * np.asarray(q, float) @ Rh.T + H
    hl = lambda P: (P - H) @ Rh / HS

    skin = mat('skin', attr='col', rough=.8 - .35 * wet, sheen=.25)
    furm = mat('fur', attr='col', rough=.72 - .42 * wet, sheen=.2 * (1 - wet), glow=.14 * (1 - .6 * wet), coat=.5 * wet)
    black = mat('eye', '#140d10', rough=.10, coat=1.0)
    nose_m = mat('nose', '#241a1f', rough=.28, coat=.8)
    white = mat('white', '#ffffff', rough=.3, emit=.9)
    eyew = mat('eyew', '#ffffff', rough=.25, coat=.6)
    tongue = mat('tongue', '#ff7f8e', rough=.35, sss=.3, coat=.3)
    mouth = mat('mouth', '#7c2431', rough=.5)

    rump = L - .47
    tail_base = np.array([rump + .22, 0, .40])

    # ------------------------------------------------ one blended skin
    def torso(P):
        d = caps(P, (.66, 0, .275), (rump, 0, .27), .245, .235)
        d = smin(d, ell(P, (.70, 0, .285), (.27, .275, .265)), .10)          # chest
        d = smin(d, ell(P, (rump, 0, .285), (.285, .29, .28)), .10)          # bottom
        return d

    def legs(P):
        d = np.full(P.shape[:-1], 9.0)
        for s in (-1, 1):
            if paws_up:                                                      # paws over the eyes
                a, b = (.70, s * .30, .16), tuple(hp([-.20, s * .235, -.07]))
                d = np.minimum(d, smin(caps(P, a, b, .115, .10), ell(P, hp([-.235, s * .125, .055]), (.135, .125, .125)), .06))
            else:
                fx = .30 if not vertical else .20
                d = np.minimum(d, smin(caps(P, (.66, s * .20, .16), (fx + .05, s * .235, .085), .105, .078),
                                       ell(P, (fx, s * .235, .075), (.115, .092, .075)), .05))
            hx = rump - .02
            d = np.minimum(d, smin(ell(P, (hx, s * .215, .20), (.20, .125, .185)),
                                   ell(P, (hx - .15, s * .325, .068), (.135, .085, .068)), .07))
        return d

    def headf(P):
        q = hl(P)
        d = ell(q, (0, 0, 0), (.255, .262, .240))
        d = smin(d, ell(q, (-.13, 0, -.085), (.17, .185, .135)), .07)         # cheeks
        d = smin(d, caps(q, (-.14, 0, -.055), (-.355, 0, -.078), .125, .086), .07)
        return d * HS

    neck_top = H + Rh @ np.array([.08, 0, -.13])

    def whole(P):
        d = headf(P)
        if not body:
            return d
        d = smin(d, caps(P, (.72, 0, .33), neck_top, .20, .175), .09)
        b = smin(torso(P), legs(P), .055)
        return smin(d, b, .07)

    lo = (-.12, -.55, -.02) if body else tuple(H - .75)
    hi = (L + .05, .55, 1.12 + head_up) if body else tuple(H + .75)
    v, f = mesh_sdf(whole, lo, hi, .0165)

    # ------------------------------------------------ coat pattern
    def paint(P):
        q = hl(P)
        coat, pale = lin(T['coat']), lin(T['pale'])
        w = np.zeros(len(P))
        inhead = 1 - smooth(-.02, .06, headf(P))
        muz = np.maximum(1 - smooth(.12, .20, np.linalg.norm((q - [-.27, 0, -.10]) / [1.25, .92, .85], axis=1)), 0)
        w = np.maximum(w, muz * inhead)
        for s in (-1, 1):                                                    # eyebrow spots
            w = np.maximum(w, inhead * (1 - smooth(.034, .056, np.linalg.norm((q - [-.185, s * .105, .165]) / [1.3, 1, .8], axis=1))))
        out = 1 - inhead
        w = np.maximum(w, out * (1 - smooth(.10, .20, P[:, 2])) * .9)          # tummy and paws
        w = np.maximum(w, out * (1 - smooth(.16, .28, np.linalg.norm(P - [.50, 0, .26], axis=1))))
        if paws_up:                                                          # pale paws, or they vanish into the face
            for s in (-1, 1):
                w = np.maximum(w, 1 - smooth(.128, .150, np.linalg.norm(P - hp([-.262, s * .125, .055]), axis=1)))
        c = coat * (1 - w[:, None]) + pale * w[:, None]
        if name == 'limo':                                                   # cream patches, so his middle isn't plain
            g = np.random.default_rng(11)
            for i, x in enumerate(np.arange(1.35, L - .6, .78)):
                a_ = g.uniform(-.75, .75); cc = np.array([x + g.uniform(-.1, .1), .25 * math.sin(a_), .27 + .25 * math.cos(a_)])
                e_ = (P - cc) / [g.uniform(.17, .26), g.uniform(.15, .2), .2]
                k = out * (1 - smooth(.85, 1.12, np.linalg.norm(e_, axis=1) + .10 * np.sin(P[:, 0] * 23 + P[:, 1] * 19 + i)))
                c = c * (1 - k[:, None]) + pale * k[:, None]
        if name == 'pickle':                                                 # dapple
            g = np.random.default_rng(5)
            C = np.c_[g.uniform(.5, L, 26), g.uniform(-.3, .3, 26), g.uniform(.25, .6, 26)]
            R = g.uniform(.06, .13, 26)
            k = np.zeros(len(P))
            for cc, rr in zip(C, R):
                k = np.maximum(k, 1 - smooth(rr * .8, rr * 1.15, np.linalg.norm(P - cc, axis=1)))
            k = k * (1 - w) * out
            c = c * (1 - k[:, None]) + lin('#59606f') * k[:, None]
        if name == 'bean':
            k = inhead * (1 - smooth(.035, .06, np.abs(q[:, 1]))) * smooth(-.02, .08, q[:, 2])
            c = c * (1 - k[:, None]) + pale * k[:, None]
        blush = inhead * np.maximum.reduce([np.exp(-(((q[:, 0] + .175) / .07) ** 2 + ((q[:, 1] - s * .185) / .055) ** 2 + ((q[:, 2] + .045) / .05) ** 2)) for s in (-1, 1)]) * .6
        c = c * (1 - blush[:, None]) + lin('#ff8d86') * blush[:, None]
        c = c * (1 - .42 * wet)
        return np.hstack([c, np.ones((len(P), 1))])

    o = make('body', (v, f), skin, paint(v), root)
    sw = None
    if T['sweater'] and body:
        sw = (.92, min(L - .92, .92 + max(.62, L * .42)))
    def comb(P):
        q = hl(P)
        c = np.tile((1.0, 0, -.25), (len(P), 1))
        k = headf(P) < .03
        c[k] = (np.array([[1, 0, -.1]]) @ Rh.T)
        return c
    keep = None
    if sw:
        keep = lambda P: ~((P[:, 0] > sw[0]) & (P[:, 0] < sw[1]) & (P[:, 2] > .10) & (np.abs(P[:, 1]) < .30))
    eye_c = [np.array([-.196, s * .124, .064]) for s in (-1, 1)]
    clear = {'shock': .098, 'happy': .060, 'shut': .060}.get(face, .078)
    knitted = keep
    def keep(P):
        q = hl(P)
        k = np.all([np.linalg.norm((q - e) / [1, 1, 1.12], axis=1) > clear for e in eye_c], axis=0)
        k &= np.linalg.norm(q - [-.43, 0, -.05], axis=1) > .055
        return k if knitted is None else k & knitted(P)
    area = 1.5 * L + 2.0 if body else 1.6
    fl = lambda P: np.where(headf(P) < .02, .55, 1.0) * np.where(np.linalg.norm(hl(P) - [-.33, 0, -.03], axis=1) < .16, .6, 1)
    fur(o, int(30000 * area * fuzz), .034 + .012 * wet, .0044 + .002 * wet, furm, comb, .95, .20 + .1 * wet, root,
        colvar=.10, mask=keep, len_fn=fl, curl=.25 * wet, lift=.72 + .2 * wet)

    # ------------------------------------------------ ears
    for s in (-1, 1):
        flare = {'shock': 52, 'happy': 14}.get(face, 10)
        def ear(P, s=s):
            q = hl(P) - np.array([.045, s * .205, .115])
            R = rot('x', s * flare)
            q = q @ R
            d = ell(q, (.0, s * .035, -.175), (.115, .040, .185))
            return smin(d, ell(q, (.0, 0, -.02), (.075, .045, .065)), .06) * HS
        c0 = hp([.045, s * .25, 0])
        ev, ef = mesh_sdf(ear, c0 - .54, c0 + .54, .017)
        col = np.tile(lin(T['ear']) * (1 - .4 * wet), (len(ev), 1))
        e = make('ear', (ev, ef), skin, np.hstack([col, np.ones((len(ev), 1))]), root)
        fur(e, int(14000 * fuzz), .040, .0046, furm, tuple(Rh @ np.array([0, 0, -1.0])), .9, .2, root, colvar=.12, lift=.74 + .2 * wet, curl=.2 * wet)

    # ------------------------------------------------ tail
    if body:
        t = np.linspace(0, 1, 40)
        up = {'shock': .42, 'happy': .30}.get(face, .34)
        side = -.10 if not vertical else .16
        path = np.stack([tail_base[0] - .06 + .10 * np.sin(t * 2.2), side * t ** 1.6, tail_base[2] - .04 + up * t], 1)
        q, ff = tube(path, .056 * (1 - .62 * t) + .004, 18)
        te = make('tail', (q, ff), skin, np.hstack([np.tile(lin(T['coat']) * (1 - .4 * wet), (len(q), 1)), np.ones((len(q), 1))]), root)
        fur(te, int(5000 * fuzz), .036, .0046, furm, (0, 0, 1), .9, .2, root, lift=.72 + .2 * wet)

    # ------------------------------------------------ face
    q, ff = sphere((0, 0, 0), (.054, .068, .046), 28, 36)
    q[:, 2] += .012 * np.exp(-(q[:, 1] / .04) ** 2)
    make('nose', (hp(q + [-.432, 0, -.040]), ff), nose_m, parent=root)
    q, ff = sphere((-.470, -.022, -.012), (.012, .020, .010), 12, 16); make('nh', (hp(q), ff), white, parent=root)

    for s in (-1, 1):
        n = np.array([-.80, s * .50, .22]); n /= np.linalg.norm(n)
        c = np.array([-.186, s * .120, .064])
        a1 = np.cross([0, 0, 1.0], n); a1 /= np.linalg.norm(a1)
        up = np.cross(n, a1)
        E = np.stack([a1, up, n], 1)                     # local (side, up, out)
        put = lambda q: hp(np.asarray(q, float) @ E.T + c)
        if face == 'sneaky' or face == 'open':
            q, ff = sphere((0, 0, .014), (.070, .082, .040)); make('eye', (put(q), ff), black, parent=root)
            q, ff = sphere((.022, .034, .048), (.024, .027, .011), 14, 18); make('hl', (put(q), ff), white, parent=root)
            q, ff = sphere((-.024, -.030, .048), (.011, .012, .007), 10, 12); make('hl', (put(q), ff), white, parent=root)
        elif face == 'shock':
            q, ff = sphere((0, .010, .014), (.094, .106, .046)); make('eye', (put(q), ff), eyew, parent=root)
            q, ff = sphere((0, .004, .050), (.038, .043, .017)); make('pup', (put(q), ff), black, parent=root)
            q, ff = sphere((.013, .020, .067), (.012, .013, .005), 10, 12); make('hl', (put(q), ff), white, parent=root)
        else:
            sg = 1 if face == 'happy' else -.8
            a = np.linspace(-1, 1, 24)
            path = np.stack([a * .072, sg * (.052 * (1 - a ** 2) - .020), .036 - .014 * a ** 2], 1)
            q, ff = tube(path, .0185 * (1 - .4 * np.abs(a) ** 3), 12); make('lid', (put(q), ff), black, parent=root)
        if face in ('sneaky', 'shock'):
            a = np.linspace(-1, 1, 14)
            tilt = -.16 if face == 'sneaky' else .30       # smug, or horrified
            sx = a * .056 * s
            path = np.stack([sx, ((.150 if s > 0 else .128) if face == 'sneaky' else .150) + a * .050 * -tilt + .010 * (1 - a ** 2), .032 - .012 * a ** 2], 1)
            q, ff = tube(path, .0160 * (1 - .5 * np.abs(a) ** 3), 10)
            make('brow', (put(q), ff), mat('brow', T['ear'], rough=.8), parent=root)

    # mouth: runs round the underside of the snout
    def on_snout(xs, ys, zs):
        return np.stack([xs, ys, zs], 1)
    a = np.linspace(-1, 1, 40)
    if face in ('sneaky', 'open', 'shut'):
        lop = .020 * a if face == 'sneaky' else 0
        path = on_snout(-.408 + .215 * np.abs(a) ** 1.7, .108 * np.sin(a * 1.45) * 1.12, -.122 + .062 * np.abs(a) ** 2.2 + lop - .010 * np.cos(a * math.pi))
        q, ff = tube(path, .0125, 10); make('smile', (hp(q), ff), black, parent=root)
    elif face == 'shock':
        q, ff = sphere((-.372, 0, -.152), (.045, .048, .058)); make('o', (hp(q), ff), mouth, parent=root)
    else:
        q, ff = sphere((-.325, 0, -.150), (.092, .085, .062)); make('grin', (hp(q), ff), mouth, parent=root)
        q, ff = sphere((0, 0, 0), (.080, .052, .020)); q[:, 2] -= .9 * np.clip(-q[:, 0], 0, 1) ** 2 * 4
        make('tongue', (hp(q @ rot('y', -18).T + [-.372, .0, -.185]), ff), tongue, parent=root)

    # ------------------------------------------------ collar, sweater
    if body:
        a0, a1 = np.array([.72, 0, .33]), neck_top
        ax = (a1 - a0) / np.linalg.norm(a1 - a0)
        cc = a0 + (a1 - a0) * .45
        u = np.cross(ax, [0, 1.0, 0]); u /= np.linalg.norm(u); w_ = np.cross(ax, u)
        th = np.linspace(0, 2 * math.pi, 90, endpoint=False)
        ring = cc + .262 * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * w_)
        q, ff = tube(ring, .034, 16, wrap=True)
        make('collar', (q, ff), mat('collar', T['collar'], rough=.4, coat=.4), parent=root)
    if sw:
        x0, x1 = sw
        nu, nv = int(210 * (x1 - x0)), 420
        U = np.linspace(0, 1, nu)[:, None]; V = np.linspace(0, 1, nv, endpoint=False)[None]
        xs = x0 + (x1 - x0) * U
        h = knit(xs * 13, V * 26, .020)
        cuff = np.exp(-((xs - x0 - .045) / .035) ** 2) + np.exp(-((xs - x1 + .045) / .035) ** 2)
        r = .262 + h + .020 * cuff
        ph = V * 2 * math.pi
        P = np.stack([xs * np.ones_like(ph), r * np.sin(ph) * 1.04, .272 + r * np.cos(ph)], -1)
        P[..., 2] = np.maximum(P[..., 2], .012)
        band = (((xs - x0) / .165) % 1 < .5) & (cuff < .4)
        C = np.where((band * np.ones_like(ph))[..., None] > 0, lin(T['sweater'][1]), lin(T['sweater'][0]))
        C = C * (.66 + .34 * np.clip(h / .020, 0, 1))[..., None] * (1 - .35 * wet)
        vv, ff = grid(P, wrap_v=True)
        make('sweater', (vv, ff), mat('knit', attr='col', rough=.95, sheen=.5), np.hstack([C.reshape(-1, 3), np.ones((nu * nv, 1))]), root)

    # ------------------------------------------------ bath foam and drips
    if foam:
        suds(root, [(hp([.03, 0, .20]), .21, 46)] + ([((x, rng.uniform(-.06, .06), .46), rng.uniform(.17, .24), 30) for x in np.arange(1.20, L - .25, .30)] if body else []), rng)
    if wet and not foam and body:
        water = mat('drop', '#9fe0ff', rough=.05, coat=1, emit=.25)
        for _ in range(int(9 * L)):
            x = rng.uniform(.3, L - .25); ph = rng.uniform(-1.2, 1.2)
            p = np.array([x, .275 * math.sin(ph), .275 + .275 * math.cos(ph)])
            r = rng.uniform(.018, .038)
            q, ff = sphere(p, (r, r, r * .8), 12, 16); make('drop', (q, ff), water, parent=root)
    if vertical:
        root.rotation_euler = (0, 0, math.pi / 2)
    return root


def suds(root, heaps, rng):
    """Piles of soap foam: many overlapping bubbles, joined into one mesh so they render fast."""
    BV, BF = sphere((0, 0, 0), 1, 14, 18)
    V, F, k = [], [], 0
    for c, r, n in heaps:
        for i in range(n):
            a, q = rng.uniform(0, 2 * math.pi), rng.random() ** .5
            h = (1 - q ** 2) * r * .70
            rr = r * rng.uniform(.24, .52) * (1.15 - .4 * q)
            V.append(BV * rr + np.asarray(c) + [math.cos(a) * q * r, math.sin(a) * q * r, h - .02])
            F.append(BF + k); k += len(BV)
    make('foam', (np.vstack(V), np.vstack(F)), mat('foam', '#ffffff', rough=.4, coat=.4, emit=.16), parent=root)
