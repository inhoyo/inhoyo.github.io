"""
Landing intro "Teaching light to think" (Blender 5.x / bpy, Cycles).

  0.0 - 1.7 s  a light signal flies in through 3D space and enters the brainstem
  1.6 - 3.4 s  a side-view brain draws itself on a flat plane
  2.6 - 5.0 s  nodes light up inside the brain and connect, pulses run between them
  4.9 - 6.4 s  all the light flows together into the LUXONNIC brand mark
  6.4 - 8.0 s  the mark holds (the title is real HTML on top, see index.html)

The video has no text, so the page can set the title responsively.

Env vars:  OUT (PNG dir, required), CUT=landscape|portrait, SCALE (1.0 = full
resolution), SAMPLES (24), FRAMES ("1-240" or "20,60,200").

Encode (glow is added here, Cycles has no bloom):
  ffmpeg -framerate 30 -i OUT/f_%04d.png -filter_complex \
    "format=gbrp,split[a][b];[b]colorlevels=rimin=0.07:gimin=0.07:bimin=0.1,gblur=sigma=14[c];[a][c]blend=all_mode=screen,format=yuv420p" \
    -c:v libx264 -crf 20 -preset slow -movflags +faststart assets/video/teaching-light.mp4
"""
import math
import os
import random

import bpy
import bmesh  # only importable after bpy
from mathutils import Vector

OUT = os.environ["OUT"]
CUT = os.environ.get("CUT", "landscape")
SCALE = float(os.environ.get("SCALE", 1.0))
SAMPLES = int(os.environ.get("SAMPLES", 24))
FRAMES = os.environ.get("FRAMES", "1-240")
FPS, LAST = 30, 240
random.seed(5)


def F(t):
    return int(round(t * FPS)) + 1


def clamp(u):
    return min(max(u, 0.0), 1.0)


def ease(u):
    u = clamp(u)
    return u * u * (3.0 - 2.0 * u)


def lin(c):
    return tuple(((v / 255 + 0.055) / 1.055) ** 2.4 if v / 255 > 0.04045 else v / 255 / 12.92
                 for v in c) + (1.0,)


# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = (1920, 1080) if CUT == "landscape" else (900, 1600)
r.resolution_percentage = int(SCALE * 100)
r.fps = FPS
r.use_persistent_data = True
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Standard"  # keeps the page colour exact

c = scene.cycles
c.samples = SAMPLES
c.use_denoising = False
c.max_bounces = 2
prefs = bpy.context.preferences.addons["cycles"].preferences
for dtype in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = dtype
        prefs.get_devices()
        if any(d.type == dtype for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == dtype
            c.device = "GPU"
            break
    except Exception:
        pass

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = lin((3, 6, 12))


# ------------------------------------------------------------------ helpers
def material(name, rgb, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(rgb)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m, em.inputs["Strength"]


def fade(socket, keys):
    for t, v in keys:
        socket.default_value = v
        socket.keyframe_insert("default_value", frame=F(t))


def link(obj):
    scene.collection.objects.link(obj)
    return obj


def visible(obj, t_from=None, t_to=None):
    """Keyframe render visibility so faded-out objects cannot occlude anything."""
    keys = []
    if t_from is not None:
        keys += [(1, True), (F(t_from), False)]
    if t_to is not None:
        if t_from is None:
            keys.append((1, False))
        keys.append((F(t_to), True))
    for frame, hidden in keys:
        obj.hide_render = hidden
        obj.keyframe_insert("hide_render", frame=frame)


def catmull(pts, closed=False, n=14):
    p = [Vector((x, z)) for x, z in pts]
    ext = [p[-1]] + p + [p[0], p[1]] if closed else [p[0]] + p + [p[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        a, b, cc, d = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(n):
            u = k / n
            out.append(0.5 * (2 * b + (cc - a) * u + (2 * a - 5 * b + 4 * cc - d) * u * u
                              + (3 * b - a - 3 * cc + d) * u ** 3))
    out.append(out[0].copy() if closed else p[-1])
    return out


def arc_lengths(pts):
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + (b - a).length)
    return s


def along(pts, s, d):
    for i in range(1, len(s)):
        if s[i] >= d:
            u = (d - s[i - 1]) / max(s[i] - s[i - 1], 1e-9)
            return pts[i - 1].lerp(pts[i], u)
    return pts[-1].copy()


def resample(pts, step):
    s = arc_lengths(pts)
    n = max(2, int(s[-1] / step) + 1)
    return [along(pts, s, s[-1] * i / (n - 1)) for i in range(n)]


def scallop(pts, depth, period):
    """Bumps along a closed outline so the silhouette reads as gyri."""
    pts = resample(pts, 0.02)
    s = arc_lengths(pts)
    total = s[-1]
    period = total / round(total / period)
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:]))
    out = []
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % len(pts)] - pts[i - 1]).normalized()
        nrm = Vector((t.y, -t.x)) if area > 0 else Vector((-t.y, t.x))
        out.append(p + nrm * depth * abs(math.sin(math.pi * s[i] / period)) ** 0.55)
    return out


def v3(p, y=0.0):
    return Vector((p.x, y, p.y))


def stroke(name, pts, mat, radius):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = 3
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1.0)
    cd.materials.append(mat)
    return link(bpy.data.objects.new(name, cd)), cd


def draw_on(obj, cd, t0, dur):
    for t, v in [(t0, 0.0), (t0 + dur, 1.0)]:
        cd.bevel_factor_end = v
        cd.keyframe_insert("bevel_factor_end", frame=F(t))
    visible(obj, t_from=t0, t_to=5.45)


def sphere_mesh(name, radius, mat, subdiv=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def inside(poly, p):
    hit = False
    for i in range(len(poly)):
        a, b = poly[i], poly[i - 1]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            hit = not hit
    return hit


# ------------------------------------------------------------------ materials
line_mat, line_s = material("line", (120, 220, 255), 1.15)
fold_mat, fold_s = material("fold", (70, 160, 215), 1.0)
edge_mat, edge_s = material("edge", (60, 135, 190), 1.0)
node_mat, node_s = material("node", (225, 248, 255), 1.3)
grid_mat, grid_s = material("grid", (18, 46, 70), 0.0)
dust_mat, _ = material("dust", (60, 120, 160), 0.8)
for s_ in (line_s, fold_s, edge_s, node_s):
    s0 = s_.default_value
    fade(s_, [(4.9, s0), (5.4, 0.0)])
fade(grid_s, [(1.4, 0.0), (2.4, 0.55), (4.9, 0.55), (6.2, 0.2)])

# faint plane behind the drawing
for k in range(-12, 13):
    v = k * 0.45
    stroke(f"gx{k}", [(-7.0, 0.06, v), (7.0, 0.06, v)], grid_mat, 0.0022)
    stroke(f"gz{k}", [(v, 0.06, -6.0), (v, 0.06, 6.0)], grid_mat, 0.0022)

# dust at different depths, for parallax while the signal flies
dust_me = sphere_mesh("dust", 0.008, dust_mat, 1)
for i in range(260):
    o = link(bpy.data.objects.new(f"dust{i}", dust_me))
    o.location = (random.uniform(-6, 6), random.uniform(-5, -0.4), random.uniform(-4, 4))
    visible(o, t_to=random.uniform(4.9, 5.8))

# ------------------------------------------------------------------ brain drawing (side view)
outline_ctrl = [
    (-1.55, 0.05), (-1.49, 0.47), (-1.22, 0.81), (-0.76, 1.06), (-0.2, 1.17), (0.4, 1.12),
    (0.96, 0.92), (1.37, 0.60), (1.55, 0.20), (1.50, -0.15), (1.24, -0.32), (0.72, -0.31),
    (0.30, -0.42), (-0.12, -0.63), (-0.62, -0.65), (-0.95, -0.50), (-0.90, -0.34),
    (-1.18, -0.33), (-1.45, -0.22),
]
base_outline = catmull(outline_ctrl, closed=True)
outline = scallop(base_outline, 0.045, 0.30)

sulci = [
    [(-0.92, -0.33), (-0.55, -0.14), (-0.10, -0.08), (0.28, 0.02), (0.55, 0.20)],
    [(-0.04, 1.12), (0.03, 0.86), (-0.17, 0.63), (-0.02, 0.40), (-0.14, 0.12)],
    [(-0.52, 1.05), (-0.40, 0.82), (-0.62, 0.56), (-0.45, 0.38), (-0.52, 0.22)],
    [(-1.36, 0.45), (-1.10, 0.58), (-0.92, 0.45), (-0.62, 0.55)],
    [(-1.42, 0.05), (-1.15, 0.20), (-0.88, 0.12), (-0.70, 0.28), (-0.45, 0.14)],
    [(-1.05, 0.80), (-0.90, 0.72), (-0.95, 0.60)],
    [(0.36, 1.08), (0.40, 0.84), (0.22, 0.63), (0.38, 0.42), (0.22, 0.22)],
    [(0.46, 0.62), (0.70, 0.72), (0.90, 0.52), (1.20, 0.56)],
    [(0.98, 0.83), (0.86, 0.66), (0.66, 0.90)],
    [(1.42, 0.28), (1.15, 0.28), (0.98, 0.45), (0.78, 0.28), (0.82, 0.14)],
    [(-0.78, -0.47), (-0.45, -0.34), (-0.12, -0.40), (0.14, -0.22), (0.45, -0.18),
     (0.68, 0.00), (0.98, -0.04), (1.22, 0.06), (1.45, -0.06)],
]
cereb_ctrl = [(0.42, -0.42), (0.80, -0.37), (1.20, -0.39), (1.36, -0.52), (1.25, -0.72),
              (0.92, -0.85), (0.56, -0.79), (0.37, -0.62)]
cereb = catmull(cereb_ctrl, closed=True)
striae = [[(0.46, -0.52), (0.85, -0.50), (1.30, -0.52)],
          [(0.46, -0.64), (0.85, -0.63), (1.24, -0.66)],
          [(0.60, -0.74), (0.88, -0.74), (1.08, -0.76)]]
stems = [[(0.16, -0.48), (0.26, -0.75), (0.30, -1.12)],
         [(0.40, -0.66), (0.47, -0.86), (0.50, -1.12)]]

brain_paths = []  # every polyline of the drawing, used to seed the particles


def add_path(name, pts2, mat, radius, t0, dur):
    brain_paths.append(pts2)
    o, cd = stroke(name, [v3(p) for p in pts2], mat, radius)
    draw_on(o, cd, t0, dur)


add_path("stem0", catmull(stems[0])[::-1], line_mat, 0.012, 1.62, 0.3)
add_path("stem1", catmull(stems[1])[::-1], line_mat, 0.012, 1.66, 0.3)
add_path("cereb", cereb, line_mat, 0.012, 1.8, 0.6)
for i, st in enumerate(striae):
    add_path(f"stria{i}", catmull(st), fold_mat, 0.007, 2.15 + 0.1 * i, 0.4)
add_path("outline", outline, line_mat, 0.015, 1.85, 1.3)
for i, sl in enumerate(sulci):
    add_path(f"sulcus{i}", catmull(sl), fold_mat, 0.009, 2.1 + 0.09 * i, 0.7)

# ------------------------------------------------------------------ lights connect inside the brain
nodes = []
while len(nodes) < 34:
    p = Vector((random.uniform(-1.4, 1.4), random.uniform(-0.55, 1.05)))
    if inside(base_outline, p) and all((p - q).length > 0.27 for q in nodes) \
            and all((p - q).length > 0.09 for q in base_outline):
        nodes.append(p)

entry = Vector((0.2, -0.45))
far = max((p - entry).length for p in nodes)
on_at = [2.6 + 1.5 * (p - entry).length / far for p in nodes]

node_me = sphere_mesh("node", 0.034, node_mat, 3)
for i, p in enumerate(nodes):
    o = link(bpy.data.objects.new(f"node{i}", node_me))
    o.location = v3(p, -0.02)
    for t, s in [(on_at[i], 0.01), (on_at[i] + 0.15, 1.8), (on_at[i] + 0.35, 1.0)]:
        o.scale = (s, s, s)
        o.keyframe_insert("scale", frame=F(t))
    visible(o, t_from=on_at[i], t_to=5.45)

edges = set()
for i, p in enumerate(nodes):
    near = sorted(range(len(nodes)), key=lambda j: (nodes[j] - p).length)[1:4]
    for j in near:
        edges.add((i, j) if on_at[i] <= on_at[j] else (j, i))
edges = sorted(edges)
for k, (i, j) in enumerate(edges):
    o, cd = stroke(f"edge{k}", [v3(nodes[i], -0.01), v3(nodes[j], -0.01)], edge_mat, 0.0055)
    draw_on(o, cd, max(on_at[i], on_at[j] - 0.3), 0.3)
    brain_paths.append([nodes[i], nodes[j]])

pulse_mat, _ = material("pulse", (255, 255, 255), 2.0)
pulse_me = sphere_mesh("pulse", 0.022, pulse_mat)
for k in range(46):
    i, j = edges[random.randrange(len(edges))]
    t0 = random.uniform(max(on_at[i], on_at[j]) + 0.05, 4.65)
    dur = random.uniform(0.28, 0.42)
    o = link(bpy.data.objects.new(f"pulse{k}", pulse_me))
    for f in range(F(t0), F(t0 + dur) + 1):
        u = clamp((f - F(t0)) / max(F(t0 + dur) - F(t0), 1))
        o.location = v3(nodes[i].lerp(nodes[j], u), -0.04)
        o.keyframe_insert("location", frame=f)
    visible(o, t_from=t0, t_to=t0 + dur)

# ------------------------------------------------------------------ the 3D signal
path3d = [Vector(p) for p in [(-3.6, -1.6, 1.5), (-1.5, -4.6, 0.2), (1.5, -3.4, 1.0),
                              (1.7, -1.4, -1.4), (0.40, 0.0, -1.12)]]


def spline3(u):
    n = len(path3d) - 1
    x = clamp(u) * n
    i = min(int(x), n - 1)
    t = x - i
    a, b = path3d[max(i - 1, 0)], path3d[i]
    cc, d = path3d[i + 1], path3d[min(i + 2, n)]
    return 0.5 * (2 * b + (cc - a) * t + (2 * a - 5 * b + 4 * cc - d) * t * t
                  + (3 * b - a - 3 * cc + d) * t ** 3)


ARRIVE, TAIL = 1.65, 180
head_mat, _ = material("head", (245, 253, 255), 3.0)
tail_mat, _ = material("tail", (80, 195, 255), 1.2)
for k in range(TAIL):
    w = 1.0 - k / TAIL
    me = sphere_mesh(f"sig{k}", 0.085 if k == 0 else 0.048 * w ** 1.3 + 0.003,
                     head_mat if k < 4 else tail_mat, 3 if k == 0 else 2)
    o = link(bpy.data.objects.new(f"sig{k}", me))
    lag = k * 0.0024
    for f in range(1, F(ARRIVE + 0.45) + 1):
        t = (f - 1) / FPS
        u = (t / ARRIVE) ** 1.15 if t > 0 else 0.0
        o.location = spline3(u * 1.0 - lag)
        o.keyframe_insert("location", frame=f)
    visible(o, t_to=ARRIVE + TAIL * 0.0024 * ARRIVE + 0.02)


# ------------------------------------------------------------------ LUXONNIC brand mark
# paths from luxonnic.github.io/assets/luxonnic_brandmark_icon.svg (viewBox 537)
ICON_SVG = [
    "M311.617 280.508C284.389 292.326 278.712 325.926 278.104 344.724H260.725C259.508 304.868 "
    "242.187 288.184 228.08 281.203C223.011 278.712 217.305 278.104 211.686 278.104H29V428.724"
    "C29 443.381 32.5627 456.937 39.6593 469.363C46.7559 481.355 56.3146 490.914 68.3063 498.01"
    "C80.7325 505.107 94.2885 508.669 108.945 508.669H428.725C443.381 508.669 456.706 505.107 "
    "468.697 498.01C481.124 490.914 490.914 481.355 498.011 469.363C505.107 456.937 508.67 "
    "443.381 508.67 428.724V278.104H326.1C321.147 278.104 316.165 278.567 311.617 280.508Z",
    "M498.011 68.9725C490.914 56.5463 481.124 46.7559 468.697 39.6593C456.706 32.5628 443.381 "
    "29 428.725 29H108.945C94.2885 29 80.7325 32.5628 68.3063 39.6593C56.3146 46.7559 46.7559 "
    "56.5463 39.6593 68.9725C32.5627 80.9642 29 94.2884 29 108.945V260.725H211.686C217.334 "
    "260.725 223.011 260.116 228.08 257.625C242.187 250.673 259.508 233.96 260.725 194.104H278.104"
    "C278.712 212.873 284.389 246.502 311.617 258.291C316.136 260.261 321.089 260.725 326.042 "
    "260.696C361.061 260.696 508.67 260.667 508.67 260.667V108.945C508.67 94.2884 505.107 "
    "80.9642 498.011 68.9725Z",
]
ICON_SIZE, ICON_Z = 2.0, 0.22


def parse_svg(d):
    import re
    tok = re.findall(r"[MCHVLZ]|-?\d+(?:\.\d+)?", d)
    pts, cmd, i, cur = [], None, 0, (0.0, 0.0)

    def num():
        nonlocal i
        i += 1
        return float(tok[i - 1])

    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]
            i += 1
            if cmd == "Z":
                continue
        if cmd in "ML":
            cur = (num(), num())
            pts.append(cur)
        elif cmd == "H":
            cur = (num(), cur[1])
            pts.append(cur)
        elif cmd == "V":
            cur = (cur[0], num())
            pts.append(cur)
        elif cmd == "C":
            p1, p2, p3 = (num(), num()), (num(), num()), (num(), num())
            for k in range(1, 17):
                u = k / 16
                v = 1 - u
                pts.append(tuple(v ** 3 * cur[a] + 3 * v * v * u * p1[a]
                                 + 3 * v * u * u * p2[a] + u ** 3 * p3[a] for a in (0, 1)))
            cur = p3
    k = ICON_SIZE / 479.67
    out = []
    for x, y in pts:
        p = Vector(((x - 268.85) * k, -(y - 268.85) * k + ICON_Z))
        if not out or (p - out[-1]).length > 1e-4:
            out.append(p)
    if (out[0] - out[-1]).length < 1e-3:
        out.pop()
    return out


icon = [parse_svg(d) for d in ICON_SVG]
icon_mat, icon_s = material("icon", (232, 249, 255), 0.0)
rim_mat, rim_s = material("rim", (110, 215, 255), 0.0)
fade(icon_s, [(6.0, 0.0), (6.55, 0.93)])
fade(rim_s, [(5.8, 0.0), (6.3, 1.4)])
for n, poly in enumerate(icon):
    bm = bmesh.new()
    vs = [bm.verts.new(v3(p, 0.01)) for p in poly]
    es = [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, edges=es)
    me = bpy.data.meshes.new(f"icon{n}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(icon_mat)
    visible(link(bpy.data.objects.new(f"icon{n}", me)), t_from=6.0)
    o, _ = stroke(f"rim{n}", [v3(p, -0.01) for p in poly + [poly[0]]], rim_mat, 0.01)
    visible(o, t_from=5.8)

# a last light signal runs through the slit of the mark
slit_mat, _ = material("slit", (130, 225, 255), 2.2)
half = ICON_SIZE / 2 + 0.55
slit_z = ICON_Z - (269.4 - 268.85) * ICON_SIZE / 479.67
o, cd = stroke("slit", [(-half, -0.02, slit_z), (half, -0.02, slit_z)], slit_mat, 0.011)
for t, a, b in [(6.55, 0.0, 0.0), (7.05, 0.0, 1.0)]:
    cd.bevel_factor_start, cd.bevel_factor_end = a, b
    cd.keyframe_insert("bevel_factor_start", frame=F(t))
    cd.keyframe_insert("bevel_factor_end", frame=F(t))
visible(o, t_from=6.55)

# ------------------------------------------------------------------ brain -> mark particles
total = [arc_lengths(p)[-1] for p in brain_paths]
NP = 1100
sources = []
for _ in range(NP):
    k = random.choices(range(len(brain_paths)), weights=total)[0]
    sources.append(along(brain_paths[k], arc_lengths(brain_paths[k]),
                         random.uniform(0, total[k])))

targets = []
rims = [p + [p[0]] for p in icon]
rim_len = [arc_lengths(p)[-1] for p in rims]
for _ in range(NP * 2 // 5):
    k = random.choices((0, 1), weights=rim_len)[0]
    targets.append(along(rims[k], arc_lengths(rims[k]), random.uniform(0, rim_len[k])))
while len(targets) < NP:
    p = Vector((random.uniform(-1, 1), random.uniform(-1, 1) + ICON_Z))
    if any(inside(q, p) for q in icon):
        targets.append(p)

# pair by angle around the centre so the light swirls in without crossing wildly
sources.sort(key=lambda p: math.atan2(p.y - ICON_Z, p.x))
targets.sort(key=lambda p: math.atan2(p.y - ICON_Z, p.x))

part_mat, part_s = material("particle", (165, 232, 255), 1.4)
part_me = sphere_mesh("particle", 0.015, part_mat, 1)
for n, (a, b) in enumerate(zip(sources, targets)):
    o = link(bpy.data.objects.new(f"p{n}", part_me))
    t0 = 4.9 + random.uniform(0.0, 0.3)
    t1 = t0 + random.uniform(0.85, 1.1)
    lift = random.uniform(0.1, 1.3)
    swirl = random.uniform(0.25, 0.6)
    for f in range(F(t0), F(t1) + 1):
        u = ease((f - F(t0)) / (F(t1) - F(t0)))
        p = a.lerp(b, u)
        rel = p - Vector((0, ICON_Z))
        ang = swirl * math.sin(math.pi * u)
        rot = Vector((rel.x * math.cos(ang) - rel.y * math.sin(ang),
                      rel.x * math.sin(ang) + rel.y * math.cos(ang)))
        o.location = v3(rot + Vector((0, ICON_Z)), -0.03 - lift * math.sin(math.pi * u))
        o.keyframe_insert("location", frame=f)
    for t, s in [(t1, 1.0), (6.7, 0.05)]:
        o.scale = (s, s, s)
        o.keyframe_insert("scale", frame=F(t))
    visible(o, t_from=4.9, t_to=6.7)

# ------------------------------------------------------------------ camera
rig = link(bpy.data.objects.new("rig", None))
target = link(bpy.data.objects.new("target", None))
target.location = (0.0, 0.0, -0.12)
cam_data = bpy.data.cameras.new("cam")
cam_data.sensor_fit = "HORIZONTAL"
cam_data.lens = 43.0 if CUT == "landscape" else 75.0
cam = link(bpy.data.objects.new("cam", cam_data))
cam.parent = rig
con = cam.constraints.new("TRACK_TO")
con.target = target
con.track_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"
scene.camera = cam
# turns from a slight angle to face-on, so the mark ends up perfectly square
for t, ang, dist in [(0.0, -17.0, 9.6), (2.2, -9.0, 9.3), (4.6, 7.0, 9.0),
                     (6.2, 0.0, 9.0), (8.0, 0.0, 8.6)]:
    rig.rotation_euler = (0.0, 0.0, math.radians(ang))
    rig.keyframe_insert("rotation_euler", frame=F(t))
    cam.location = (0.0, -dist, 0.0)
    cam.keyframe_insert("location", frame=F(t))

# ------------------------------------------------------------------ render
if "-" in FRAMES:
    a, b = map(int, FRAMES.split("-"))
    scene.frame_start, scene.frame_end = a, b
    r.filepath = os.path.join(OUT, "f_")
    bpy.ops.render.render(animation=True)
else:
    for f in map(int, FRAMES.split(",")):
        scene.frame_set(f)
        r.filepath = os.path.join(OUT, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
print("DONE")
