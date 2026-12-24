"""Shared Blender helpers: scene, light, materials, numpy -> mesh, plush fur.

Everything in the game is modelled here in code and path-traced with Cycles, so
every sprite shares one light, one camera angle and one set of materials.
"""
import math
import bpy
import bmesh  # only importable once bpy is loaded
import numpy as np

ELEV = math.radians(48)          # iceberg camera; the game's ground plane uses sin() of this
SPRITE_ELEV = math.radians(31)   # characters are seen a little lower so their faces stay readable
RNG = np.random.default_rng(7)


# ---------------------------------------------------------------- scene
def reset(samples=64, res=(320, 320), transparent=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 3
    c.transmission_bounces = 6
    c.transparent_max_bounces = 8
    c.caustics_reflective = False
    c.caustics_refractive = False
    s.render.film_transparent = transparent
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.use_persistent_data = True
    for vt in ('Khronos PBR Neutral', 'Standard'):
        try:
            s.view_settings.view_transform = vt
            break
        except TypeError:
            continue
    return s


def srgb(h, a=1.0):
    h = h.lstrip('#')
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in v) + (a,)


def lights(world=0.55, key=3.4, fill=1.0, rim=1.6, world_col='#bcd9ff'):
    """Warm low sun from the upper left, cool sky fill, peach rim from behind."""
    s = bpy.context.scene
    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    out = w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = srgb(world_col)
    bg.inputs[1].default_value = world

    def sun(name, rot, energy, col, angle):
        l = bpy.data.lights.new(name, 'SUN')
        l.energy, l.color, l.angle = energy, srgb(col)[:3], math.radians(angle)
        o = bpy.data.objects.new(name, l)
        o.rotation_euler = [math.radians(a) for a in rot]
        s.collection.objects.link(o)
        return o
    sun('key', (42, 0, -38), key, '#ffe3bd', 14)     # from front-left, high
    sun('fill', (58, 0, 62), fill, '#cfe0ff', 60)
    sun('rim', (-58, 0, 24), rim, '#ffc7a0', 20)     # from behind


def bounce_floor(z=0.0, col='#e6f3fb', size=60):
    """Snow that lights the characters from below but is not in the picture."""
    m = mat('floor', col, rough=1)
    me = bpy.data.meshes.new('floor')
    me.from_pydata([(-size, -size, z), (size, -size, z), (size, size, z), (-size, size, z)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = bpy.data.objects.new('floor', me)
    bpy.context.scene.collection.objects.link(o)
    o.visible_camera = False
    return o


def ortho_cam(width, target=(0, 0, 1.0), elev=ELEV, dist=30):
    """Orthographic camera. `width` is world units across the longer image side."""
    s = bpy.context.scene
    cd = bpy.data.cameras.new('cam')
    cd.type = 'ORTHO'
    cd.ortho_scale = width
    cd.clip_end = 200
    o = bpy.data.objects.new('cam', cd)
    t = target
    o.location = (t[0], t[1] - dist * math.cos(elev), t[2] + dist * math.sin(elev))
    o.rotation_euler = (math.pi / 2 - elev, 0, 0)
    s.collection.objects.link(o)
    s.camera = o
    return o


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- materials
def _set(b, name, val):
    if name in b.inputs:
        b.inputs[name].default_value = val


def mat(name, col='#ffffff', rough=.6, sss=0.0, sheen=0.0, coat=0.0, metal=0.0, emit=0.0,
        attr=None, trans=0.0, ior=1.45, bump=0.0, bump_scale=30.0, sss_r=(1, .45, .3), sss_scale=.12, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(b.outputs[0], o.inputs[0])
    c = srgb(col) if isinstance(col, str) else col
    _set(b, 'Base Color', c)
    _set(b, 'Roughness', rough)
    _set(b, 'Metallic', metal)
    _set(b, 'IOR', ior)
    _set(b, 'Subsurface Weight', sss)
    _set(b, 'Subsurface Radius', sss_r)
    _set(b, 'Subsurface Scale', sss_scale)
    _set(b, 'Sheen Weight', sheen)
    _set(b, 'Sheen Roughness', .4)
    _set(b, 'Coat Weight', coat)
    _set(b, 'Coat Roughness', .08)
    _set(b, 'Transmission Weight', trans)
    if emit:
        _set(b, 'Emission Color', c)
        _set(b, 'Emission Strength', emit)
    if attr:
        a = nt.nodes.new('ShaderNodeAttribute')
        a.attribute_name = attr
        nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
        if glow:                       # fur shadows itself; a touch of its own colour keeps it clean
            nt.links.new(a.outputs['Color'], b.inputs['Emission Color'])
            _set(b, 'Emission Strength', glow)
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bump_scale
        n.inputs['Detail'].default_value = 4
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = .05
        nt.links.new(n.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- numpy geometry
def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]],
                     'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis], float)


def spline(pts, n):
    """Catmull-Rom through pts, resampled evenly by arc length."""
    p = np.asarray(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, 40, endpoint=False)[:, None]
    seg = []
    for i in range(len(p) - 1):
        a, b, c, d = q[i:i + 4]
        seg.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    s = np.vstack(seg + [p[-1:]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]
    u = np.linspace(0, d[-1], n)
    return np.stack([np.interp(u, d, s[:, k]) for k in range(s.shape[1])], 1)


def grid(P, wrap_u=False, wrap_v=False):
    """P: (nu, nv, 3) -> verts, quads."""
    nu, nv = P.shape[:2]
    iu = np.arange(nu if wrap_u else nu - 1)
    iv = np.arange(nv if wrap_v else nv - 1)
    a, b = np.meshgrid(iu, iv, indexing='ij')
    a2, b2 = (a + 1) % nu, (b + 1) % nv
    f = np.stack([a * nv + b, a2 * nv + b, a2 * nv + b2, a * nv + b2], -1).reshape(-1, 4)
    return P.reshape(-1, 3), f


def sphere(c=(0, 0, 0), r=(1, 1, 1), nu=48, nv=64, power=1.0):
    r = np.broadcast_to(np.asarray(r, float), 3)
    th = np.linspace(0, math.pi, nu)[:, None]
    ph = np.linspace(0, 2 * math.pi, nv, endpoint=False)[None]
    P = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th) * np.ones_like(ph)], -1)
    if power != 1:
        P = np.sign(P) * np.abs(P) ** power
    v, f = grid(P * r + np.asarray(c), wrap_v=True)
    return v, f


def lathe(profile, nu=96, nv=128):
    pr = spline(profile, nu)
    ph = np.linspace(0, 2 * math.pi, nv, endpoint=False)[None]
    r, z = pr[:, :1], pr[:, 1:]
    return grid(np.stack([r * np.sin(ph), -r * np.cos(ph), z * np.ones_like(ph)], -1), wrap_v=True)


def tube(path, radius, nv=24, wrap=False, n=None):
    """Sweep a circle along a path. radius: scalar or per-point array."""
    p = spline(path, n) if n else np.asarray(path, float)
    if wrap:
        T = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        T = np.gradient(p, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    up = np.array([0, 0, 1.0]) if abs(T[0, 2]) < .9 else np.array([0, 1.0, 0])
    N = []
    nrm = np.cross(T[0], up)
    nrm /= np.linalg.norm(nrm)
    for t in T:
        nrm = nrm - t * nrm.dot(t)
        nrm /= np.linalg.norm(nrm) + 1e-9
        N.append(nrm.copy())
    N = np.array(N)
    B = np.cross(T, N)
    a = np.linspace(0, 2 * math.pi, nv, endpoint=False)
    R = np.broadcast_to(np.asarray(radius, float), len(p))[:, None, None]
    P = p[:, None] + R * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])
    v, f = grid(P, wrap_u=wrap, wrap_v=True)
    if not wrap:                       # round-ish caps
        k = len(v)
        v = np.vstack([v, p[0], p[-1]])
        L = (len(p) - 1) * nv
        cap = [(k, (j + 1) % nv, j, j) for j in range(nv)] + [(k + 1, L + j, L + (j + 1) % nv, L + (j + 1) % nv) for j in range(nv)]
        f = np.vstack([f, cap])
    return v, f


def make(name, vf, material, col=None, parent=None, shade=True):
    v, f = vf
    me = bpy.data.meshes.new(name)
    faces = [tuple(dict.fromkeys(map(int, q))) for q in f]
    me.from_pydata(np.asarray(v, float).tolist(), [], [q for q in faces if len(q) > 2])
    me.materials.append(material)
    if shade:
        me.shade_smooth()
    if col is not None:
        a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.asarray(col, np.float32).ravel())
    me.validate()
    bm = bmesh.new()                       # outward normals, whatever order the faces came in
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def empty(name='root'):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- fur
def fur(obj, n, length=.06, radius=.006, material=None, comb=(0, 0, -1), comb_amt=.45, jitter=.35,
        parent=None, colvar=.07, mask=None, seg=4, curl=0.0, lift=.62, len_fn=None):
    """Short plush fur: strands sampled over the mesh, coloured from its 'col' attribute."""
    me = obj.data
    nv = len(me.vertices)
    V = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    N = np.empty(nv * 3, np.float32); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    C = np.ones((nv, 4), np.float32)
    if 'col' in me.color_attributes:
        c = np.empty(nv * 4, np.float32); me.color_attributes['col'].data.foreach_get('color', c); C = c.reshape(-1, 4)
    A = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    t = RNG.choice(len(T), n, p=A / A.sum())
    r1, r2 = np.sqrt(RNG.random((n, 1))), RNG.random((n, 1))
    w = np.hstack([1 - r1, r1 * (1 - r2), r1 * r2])
    tri = T[t]
    P = (V[tri] * w[..., None]).sum(1)
    Nn = (N[tri] * w[..., None]).sum(1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
    Cc = (C[tri] * w[..., None]).sum(1)
    if mask is not None:
        k = mask(P); P, Nn, Cc = P[k], Nn[k], Cc[k]; n = len(P)
    cb = np.asarray(comb(P) if callable(comb) else np.broadcast_to(comb, P.shape), float)
    cb = cb - Nn * (cb * Nn).sum(1, keepdims=True)
    D = Nn + cb * comb_amt + RNG.normal(0, jitter, P.shape)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    L = length * RNG.uniform(.6, 1.15, (n, 1)) * (len_fn(P)[:, None] if len_fn else 1)
    s = np.linspace(0, 1, seg)
    bend = cb * comb_amt * 1.2 + RNG.normal(0, .12 + curl, P.shape)
    pts = P[:, None] + D[:, None] * (L[:, None] * s[None, :, None]) + bend[:, None] * (L[:, None] * (s ** 2)[None, :, None]) * .5
    Cc = Cc.copy()
    Cc[:, :3] = np.clip(Cc[:, :3], 0, 1) ** lift          # fur traps light; lift it back to the skin colour
    Cc[:, :3] *= RNG.uniform(1 - colvar, 1 + colvar, (n, 1))
    hc = bpy.data.hair_curves.new(obj.name + '_fur')
    hc.add_curves([seg] * n)
    hc.position_data.foreach_set('vector', pts.astype(np.float32).ravel())
    rad = np.tile(radius * (1 - .75 * s), n).astype(np.float32)
    ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', rad)
    ca = hc.attributes.new('col', 'FLOAT_COLOR', 'CURVE')
    ca.data.foreach_set('color', Cc.astype(np.float32).ravel())
    hc.materials.append(material)
    o = bpy.data.objects.new(obj.name + '_fur', hc)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


# ---------------------------------------------------------------- knitting
def knit(a, b, depth=1.0):
    """Stocking-stitch height field. a: stitches along the wale, b: wale index (floats)."""
    t = b - np.floor(b)
    lobe = np.sin(math.pi * ((t * 2) % 1)) ** .55
    ph = a + np.abs(t - .5) * 1.1
    return depth * lobe * (.55 + .45 * np.cos(2 * math.pi * ph))
