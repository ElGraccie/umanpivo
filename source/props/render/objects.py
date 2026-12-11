"""Procedural 3D props for the Уманьпиво hero, rendered with Cycles on a transparent background.
Run: python objects.py OUTDIR [names...]"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Euler

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/r3d/out'
ONLY = sys.argv[2:]
os.makedirs(OUT, exist_ok=True)
RES = int(os.environ.get('RES', 900))
SAMPLES = int(os.environ.get('SPP', 160))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 16
    sc.cycles.transmission_bounces = 16
    sc.cycles.transparent_max_bounces = 16
    sc.render.film_transparent = True
    sc.render.resolution_x = RES
    sc.render.resolution_y = RES
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Punchy'
    # studio world: warm bright top, dark bottom (gives the glass and metal something to reflect)
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    r = ramp.color_ramp
    warm = os.environ.get('WARM') == '1'
    r.elements[0].position = 0.45; r.elements[0].color = (0.16, 0.09, 0.035, 1) if warm else (0.012, 0.008, 0.005, 1)
    r.elements[1].position = 0.85; r.elements[1].color = (1.0, 0.82, 0.6, 1)
    e = r.elements.new(0.6); e.color = (0.3, 0.17, 0.07, 1) if warm else (0.09, 0.055, 0.025, 1)
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs[1].default_value = -1; mp.inputs[2].default_value = 1
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs[2], mp.inputs[0])
    nt.links.new(mp.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    # lights
    def area(name, loc, size, energy, col):
        d = bpy.data.lights.new(name, 'AREA'); d.size = size; d.energy = energy; d.color = col
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area('key', (-3.2, -3.0, 3.6), 2.6, 650, (1.0, 0.86, 0.68))
    area('rim', (3.4, 2.2, 1.6), 1.6, 520, (1.0, 0.62, 0.22))
    area('fill', (2.6, -3.4, -0.6), 3.0, 110, (0.78, 0.84, 1.0))
    area('top', (0, 0.4, 4.5), 1.4, 160, (1, 0.95, 0.88))
    cam = bpy.data.cameras.new('C'); cam.lens = 85
    co = bpy.data.objects.new('C', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = (0, -9.5, 0.9)
    co.rotation_euler = (math.radians(85), 0, 0)
    return sc


def mat(name, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    for key, v in k.items():
        b.inputs[key].default_value = v
    return m


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def lathe(name, prof, segs=96):
    """profile: list of (r, z) from bottom centre to top; returns object revolved around Z"""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    for i in range(segs):
        A, B = rings[i], rings[(i + 1) % segs]
        for j in range(len(prof) - 1):
            try:
                bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    return link(o)


def frame(objs, tilt=(0, 0, 0), margin=1.12):
    """parent objects to an empty, tilt it, then fit the camera (ortho-like framing via distance)"""
    e = bpy.data.objects.new('root', None); link(e)
    for o in objs:
        o.parent = e
    e.rotation_euler = Euler([math.radians(t) for t in tilt])
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2
    e.location -= c
    size = max(mx.x - mn.x, mx.z - mn.z) * margin
    cam = bpy.context.scene.camera
    fov = 2 * math.atan(36 / 2 / cam.data.lens)
    dist = size / 2 / math.tan(fov / 2)
    cam.location = (0, -dist - (mx.y - mn.y) / 2, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)


def render(name):
    sc = bpy.context.scene
    sc.render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True)
    print('rendered', name, flush=True)


# ---------------------------------------------------------------- objects
def glass_of_beer():
    reset()
    # tall curved pilsner-ish glass (outer profile), wall thickness via inner profile
    outer = [(0.0, 0.0), (0.62, 0.0), (0.66, 0.05), (0.64, 0.14), (0.52, 0.3), (0.5, 0.9), (0.56, 1.7), (0.7, 2.5), (0.82, 3.1), (0.86, 3.5)]
    inner = [(0.83, 3.5), (0.79, 3.1), (0.67, 2.5), (0.53, 1.7), (0.47, 0.9), (0.47, 0.42), (0.0, 0.36)]
    prof = outer + inner
    g = lathe('glass', prof, 128)
    g.data.materials.append(mat('glass', **{'Base Color': (1, 1, 1, 1), 'Roughness': 0.02, 'IOR': 1.5, 'Transmission Weight': 1.0}))
    # beer: slightly inside the inner wall, up to 2.75
    def r_at(z):
        pts = sorted([(zz, rr) for rr, zz in inner if rr > 0])
        if z <= pts[0][0]:
            return pts[0][1]          # below the lowest wall point: keep the bottom radius (was the widest one: a black disc stuck out)
        for (z0, r0), (z1, r1) in zip(pts, pts[1:]):
            if z0 <= z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return pts[-1][1]
    zs = [0.37 + i * (2.78 - 0.37) / 24 for i in range(25)]
    bprof = [(0.0, 0.37)] + [(r_at(z) - 0.006, z) for z in zs] + [(0.0, 2.78)]
    beer = lathe('beer', bprof, 128)
    bm = bpy.data.materials.new('beer'); bm.use_nodes = True
    nt = bm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1.0, 0.7, 0.18, 1)
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.03
    b.inputs['IOR'].default_value = 1.34
    vol = nt.nodes.new('ShaderNodeVolumeAbsorption'); vol.inputs[0].default_value = (1.0, 0.62, 0.1, 1); vol.inputs[1].default_value = 0.45
    nt.links.new(vol.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    beer.data.materials.append(bm)
    # foam: a puffy cap from 2.74 to ~3.15 with a bumpy top
    fz = [2.74 + i * 0.03 for i in range(11)]
    fprof = [(0.0, 2.74)] + [(r_at(min(z, 3.08)) - 0.004, z) for z in fz[:-1]] + [(r_at(3.08) - 0.06, 3.1), (0.55, 3.2), (0.25, 3.25), (0.0, 3.26)]
    foam = lathe('foam', fprof, 128)
    tex = foam.modifiers.new('d', 'DISPLACE')
    t = bpy.data.textures.new('n', 'CLOUDS'); t.noise_scale = 0.09; tex.texture = t; tex.strength = 0.035
    sub = foam.modifiers.new('s', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
    foam.modifiers.move(1, 0)
    fm = mat('foam', **{'Base Color': (0.98, 0.95, 0.88, 1), 'Roughness': 0.55, 'Subsurface Weight': 0.6, 'Subsurface Radius': (0.3, 0.25, 0.2)})
    foam.data.materials.append(fm)
    # bubbles
    R = random.Random(4)
    bub = mat('bub', **{'Base Color': (1, 0.9, 0.7, 1), 'Roughness': 0.0, 'IOR': 1.1, 'Transmission Weight': 1.0})
    for i in range(70):
        z = R.uniform(0.5, 2.65); a = R.uniform(0, 2 * math.pi); rr = R.uniform(0.05, r_at(z) - 0.06)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R.uniform(0.008, 0.02), location=(rr * math.cos(a), rr * math.sin(a), z), segments=12, ring_count=8)
        bpy.context.object.data.materials.append(bub)
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    frame(objs, tilt=(0, -11, 0))
    render('glass')


def crown_cap():
    reset()
    # top disc + crimped skirt (21 flutes)
    bm = bmesh.new()
    N, flutes = 252, 21
    rows = []
    prof = [(0.0, 0.32), (0.86, 0.32), (0.96, 0.29), (1.0, 0.25), (1.02, 0.12), (1.08, 0.0)]
    for i in range(N):
        a = 2 * math.pi * i / N
        k = 1 + 0.07 * max(0, math.cos(a * flutes)) ** 0.6
        row = []
        for r, z in prof:
            kk = 1 + (k - 1) * max(0, (0.27 - z) / 0.27)
            row.append(bm.verts.new((r * kk * math.cos(a), r * kk * math.sin(a), z)))
        rows.append(row)
    for i in range(N):
        A, B = rows[i], rows[(i + 1) % N]
        for j in range(len(prof) - 1):
            try:
                bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new('cap'); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = link(bpy.data.objects.new('cap', me))
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.03
    # white painted cap with the brand lettering printed on top (texture from source/props/render/cap_tex.png)
    m = bpy.data.materials.new('capw'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.24; b.inputs['Coat Weight'].default_value = 0.6; b.inputs['Coat Roughness'].default_value = 0.08
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.5, 0.5, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    im = nt.nodes.new('ShaderNodeTexImage'); im.extension = 'EXTEND'
    im.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cap_tex.png'))
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], im.inputs['Vector']); nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
    o.data.materials.append(m)
    frame([o], tilt=(38, 0, 10), margin=1.18)
    render('cap')


def hop_cone():
    reset()
    R = random.Random(11)
    green = mat('hop', **{'Base Color': (0.13, 0.4, 0.02, 1), 'Roughness': 0.4, 'Subsurface Weight': 0.12, 'Subsurface Radius': (0.2, 0.4, 0.1), 'Sheen Weight': 0.3})
    tip = mat('hoptip', **{'Base Color': (0.5, 0.62, 0.14, 1), 'Roughness': 0.5, 'Subsurface Weight': 0.3})
    objs = []
    n = 46
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        t = i / (n - 1)
        z = 2.2 * t
        rad = 0.62 * math.sin(math.pi * (0.12 + 0.82 * t)) ** 0.8 + 0.05
        a = i * ga
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=12)
        b = bpy.context.object
        for v in b.data.vertices:
            if v.co.z < 0: v.co.x *= (1 + v.co.z * 0.85)   # pointed lower end
        sx, sy, sz = 0.36 * (0.55 + 0.6 * rad), 0.05, 0.42 * (0.6 + 0.5 * rad)
        b.scale = (sx, sy, sz)
        # bend: shift up so bracts point downward/outward like scales
        b.location = (rad * math.cos(a), rad * math.sin(a), z)
        b.rotation_euler = (math.radians(-28 + R.uniform(-6, 6)), 0, a + math.pi / 2)
        b.rotation_mode = 'ZXY'
        b.rotation_euler = (math.radians(-30), 0, a - math.pi / 2)
        b.data.materials.append(green if t > 0.12 else tip)
        objs.append(b)
    # stem
    bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.5, location=(0, 0, 2.45))
    st = bpy.context.object; st.data.materials.append(tip); objs.append(st)
    frame(objs, tilt=(0, 0, 0), margin=1.15)
    e = objs[0].parent
    e.rotation_euler = (math.radians(180 + 20), math.radians(10), 0)   # hangs tip down, slight tilt
    bpy.context.view_layer.update()
    frame(objs, tilt=(180, -14, 0), margin=1.15)
    render('hop')


def barley():
    reset()
    gold = mat('barley', **{'Base Color': (0.95, 0.66, 0.24, 1), 'Roughness': 0.35, 'Subsurface Weight': 0.25, 'Sheen Weight': 0.4})
    stemm = mat('stem', **{'Base Color': (0.86, 0.6, 0.26, 1), 'Roughness': 0.45})
    objs = []
    R = random.Random(3)
    for k, rot in enumerate([-16, 0, 15]):
        parts = []
        L0 = 2.4 + R.uniform(-0.15, 0.15)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=L0, vertices=12, location=(0, 0, L0 / 2))
        s_ = bpy.context.object; s_.data.materials.append(stemm); parts.append(s_)
        n = 9
        for i in range(n):
            z = L0 + i * 0.2
            for side in (-1, 1):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=20, ring_count=12)
                g = bpy.context.object
                taper = 1 - i / (n + 3)
                g.scale = (0.11 * taper, 0.1 * taper, 0.2 * taper)
                g.location = (side * 0.085 * taper, 0, z + (0.1 if side > 0 else 0))
                g.rotation_euler = (0, math.radians(side * -22), 0)
                g.data.materials.append(gold); parts.append(g)
                L = 0.9 + 0.35 * taper
                ang = math.radians(side * 12)
                bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=L, vertices=6)
                aw = bpy.context.object
                aw.rotation_euler = (0, -ang, 0)
                aw.location = (side * 0.1 * taper + math.sin(ang) * L / 2, 0, z + 0.15 + (0.1 if side > 0 else 0) + math.cos(ang) * L / 2)
                aw.data.materials.append(gold); parts.append(aw)
        e = bpy.data.objects.new('ear%d' % k, None); link(e)
        for q in parts:
            q.parent = e
        e.location = (0, -0.1 * k, 0)
        e.rotation_euler = (0, math.radians(rot), 0)
        objs += parts
    frame(objs, tilt=(0, -12, 0), margin=1.08)
    render('barley')


def opener():
    """flat steel bottle opener: rounded bar, a mouth with the lip that catches the cap, the brand engraved along the handle"""
    reset()
    cv = bpy.data.curves.new('op', 'CURVE'); cv.dimensions = '2D'; cv.fill_mode = 'BOTH'
    cv.extrude = 0.045; cv.bevel_depth = 0.03; cv.bevel_resolution = 6; cv.resolution_u = 24
    def loop(pts, vector=False):
        sp = cv.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
        for bp, (x, y) in zip(sp.bezier_points, pts):
            bp.co = (x, y, 0); bp.handle_left_type = bp.handle_right_type = 'VECTOR' if vector else 'AUTO'
        sp.use_cyclic_u = True
    W, L, R = 0.36, 2.3, 0.62           # half width of the handle, handle length, head radius
    body = [(W, 0.0)]
    body += [(W, L * 0.55), (W + 0.06, L * 0.85)]
    for i in range(29):                  # round head
        a = math.radians(-35 + 250 * i / 28)
        body.append((R * math.cos(a), L + 0.3 + R * math.sin(a)))
    body += [(-W - 0.06, L * 0.85), (-W, L * 0.55), (-W, 0.0)]
    for i in range(1, 12):               # rounded tail
        a = math.radians(180 + 180 * i / 12)
        body.append((W * math.cos(a), W * math.sin(a) * 0.9))
    loop(body)
    # mouth: a rounded opening whose upper edge has a flat tooth (the lip that lifts the cap)
    cy = L + 0.36; hole = []
    for i in range(24):
        a = math.radians(200 + 300 * i / 23)
        hole.append((0.33 * math.cos(a), cy + 0.27 * math.sin(a)))
    hole += [(0.13, cy + 0.17), (-0.13, cy + 0.17)]
    loop(hole)
    # key ring hole in the tail
    loop([(0.1 * math.cos(2 * math.pi * i / 12), 0.05 + 0.1 * math.sin(2 * math.pi * i / 12)) for i in range(12)])
    o = link(bpy.data.objects.new('op', cv))
    m = bpy.data.materials.new('steel'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Metallic'].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp_ = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp_.inputs[0])
    # logo strip along the handle: u runs up the handle, v across it
    u = nt.nodes.new('ShaderNodeMapRange'); u.inputs[1].default_value = 0.35; u.inputs[2].default_value = L * 0.98
    v = nt.nodes.new('ShaderNodeMapRange'); v.inputs[1].default_value = 0.2; v.inputs[2].default_value = -0.2
    nt.links.new(sp_.outputs[1], u.inputs[0]); nt.links.new(sp_.outputs[0], v.inputs[0])
    cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(u.outputs[0], cb.inputs[0]); nt.links.new(v.outputs[0], cb.inputs[1])
    im = nt.nodes.new('ShaderNodeTexImage'); im.extension = 'CLIP'
    im.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logo_strip.png'))
    nt.links.new(cb.outputs[0], im.inputs['Vector'])
    inv = nt.nodes.new('ShaderNodeInvert'); nt.links.new(im.outputs['Color'], inv.inputs['Color'])
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(inv.outputs[0], bw.inputs[0])
    # only on the flat face (normal along z), not on the bevel
    nz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Normal'], nz.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(nz.outputs[2], ab.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.95; nt.links.new(ab.outputs[0], gt.inputs[0])
    mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; nt.links.new(bw.outputs[0], mk.inputs[0]); nt.links.new(gt.outputs[0], mk.inputs[1])
    mk2 = nt.nodes.new('ShaderNodeMath'); mk2.operation = 'MULTIPLY'; nt.links.new(mk.outputs[0], mk2.inputs[0]); nt.links.new(im.outputs['Alpha'], mk2.inputs[1]); mk = mk2
    col = nt.nodes.new('ShaderNodeMixRGB'); col.inputs[1].default_value = (0.93, 0.93, 0.92, 1); col.inputs[2].default_value = (0.1, 0.09, 0.08, 1)
    nt.links.new(mk.outputs[0], col.inputs[0]); nt.links.new(col.outputs[0], b.inputs['Base Color'])
    rg = nt.nodes.new('ShaderNodeMapRange'); rg.inputs[3].default_value = 0.12; rg.inputs[4].default_value = 0.55
    nt.links.new(mk.outputs[0], rg.inputs[0]); nt.links.new(rg.outputs[0], b.inputs['Roughness'])
    o.data.materials.append(m)
    frame([o], tilt=(74, 8, -36), margin=1.1)
    render('opener')


JOBS = {'glass': glass_of_beer, 'cap': crown_cap, 'hop': hop_cone, 'barley': barley, 'opener': opener}
for n, f in JOBS.items():
    if ONLY and n not in ONLY:
        continue
    f()
