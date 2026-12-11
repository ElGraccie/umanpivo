"""Realistic winter night behind the hero: snowy field, brick brewery with lit windows, firs, moon and stars.
Run: python scene.py OUT.png [newyear]   env RES_X, RES_Y, SPP"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector

OUT = sys.argv[1]
NY = 'newyear' in sys.argv[2:]
RX, RY = int(os.environ.get('RES_X', 1280)), int(os.environ.get('RES_Y', 800))
SPP = int(os.environ.get('SPP', 32))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.0
R = random.Random(7)


def link(o):
    sc.collection.objects.link(o); return o


def mat(name, color=(0.8, 0.8, 0.8), rough=0.5, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    for key, v in k.items():
        b.inputs[key].default_value = v
    return m


def emit(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); return m


def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.data.materials.append(m); return o


# ---------------------------------------------------------------- world: night sky with stars
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld')
tc = nt.nodes.new('ShaderNodeTexCoord')
sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); r = ramp.color_ramp
r.elements[0].position = 0.5; r.elements[0].color = (0.03, 0.045, 0.1, 1)      # horizon: deep blue with a little light
r.elements[1].position = 0.62; r.elements[1].color = (0.002, 0.004, 0.012, 1)    # zenith: near black
nt.links.new(sep.outputs[2], ramp.inputs[0])
# stars: voronoi points thresholded
vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE' if False else 'F1'; vor.inputs['Scale'].default_value = 240
nt.links.new(tc.outputs['Generated'], vor.inputs['Vector'])
st = nt.nodes.new('ShaderNodeMapRange'); st.inputs[1].default_value = 0.0; st.inputs[2].default_value = 0.075; st.inputs[3].default_value = 1; st.inputs[4].default_value = 0
nt.links.new(vor.outputs['Distance'], st.inputs[0])
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 6
nt.links.new(st.outputs[0], pw.inputs[0])
rnd = nt.nodes.new('ShaderNodeMath'); rnd.operation = 'GREATER_THAN'; rnd.inputs[1].default_value = 0.7
nt.links.new(vor.outputs['Color'], rnd.inputs[0])
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
nt.links.new(pw.outputs[0], mul.inputs[0]); nt.links.new(rnd.outputs[0], mul.inputs[1])
hz = nt.nodes.new('ShaderNodeMath'); hz.operation = 'GREATER_THAN'; hz.inputs[1].default_value = 0.53
nt.links.new(sep.outputs[2], hz.inputs[0])
mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; nt.links.new(mul.outputs[0], mul2.inputs[0]); nt.links.new(hz.outputs[0], mul2.inputs[1])
mul3 = nt.nodes.new('ShaderNodeMath'); mul3.operation = 'MULTIPLY'; mul3.inputs[1].default_value = 9.0; nt.links.new(mul2.outputs[0], mul3.inputs[0])
add = nt.nodes.new('ShaderNodeMixRGB'); add.blend_type = 'ADD'; add.inputs[0].default_value = 1
nt.links.new(ramp.outputs[0], add.inputs[1]); nt.links.new(mul3.outputs[0], add.inputs[2])
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 0.7
nt.links.new(add.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])

# moon: cold key light + visible disc
moon_dir = Vector((0.17, 1.0, 0.62)).normalized()
d = bpy.data.lights.new('moon', 'SUN'); d.energy = 1.3; d.color = (0.62, 0.72, 1.0); d.angle = math.radians(1.2)
mo = link(bpy.data.objects.new('moon', d)); mo.rotation_euler = (-moon_dir).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_uv_sphere_add(radius=14, location=moon_dir * 520, segments=48, ring_count=24)
mm = bpy.data.materials.new('moonm'); mm.use_nodes = True; mn = mm.node_tree; mn.nodes.clear()
mo_out = mn.nodes.new('ShaderNodeOutputMaterial'); me = mn.nodes.new('ShaderNodeEmission'); me.inputs[1].default_value = 6
noise = mn.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3.0; noise.inputs['Detail'].default_value = 6
cr = mn.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.55, 0.53, 0.48, 1); cr.color_ramp.elements[1].color = (1, 0.96, 0.86, 1)
cr.color_ramp.elements[0].position = 0.42; cr.color_ramp.elements[1].position = 0.62
mn.links.new(noise.outputs[0], cr.inputs[0]); mn.links.new(cr.outputs[0], me.inputs[0]); mn.links.new(me.outputs[0], mo_out.inputs[0])
bpy.context.object.data.materials.append(mm)

# ---------------------------------------------------------------- snow field
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 120, 0))
g = bpy.context.object
sub = g.modifiers.new('s', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = sub.render_levels = 6
dsp = g.modifiers.new('d', 'DISPLACE'); t = bpy.data.textures.new('dunes', 'CLOUDS'); t.noise_scale = 9; dsp.texture = t; dsp.strength = 0.9
dsp2 = g.modifiers.new('d2', 'DISPLACE'); t2 = bpy.data.textures.new('ripples', 'CLOUDS'); t2.noise_scale = 1.6; dsp2.texture = t2; dsp2.strength = 0.18
snow = bpy.data.materials.new('snow'); snow.use_nodes = True; sn = snow.node_tree; sb = sn.nodes['Principled BSDF']
sb.inputs['Base Color'].default_value = (0.86, 0.9, 0.97, 1); sb.inputs['Roughness'].default_value = 0.55
sb.inputs['Subsurface Weight'].default_value = 0.25; sb.inputs['Subsurface Radius'].default_value = (0.5, 0.6, 0.8)
# sparkle bumps
bn = sn.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.25
nz = sn.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60
sn.links.new(nz.outputs[0], bn.inputs['Height']); sn.links.new(bn.outputs[0], sb.inputs['Normal'])
g.data.materials.append(snow)

# ---------------------------------------------------------------- brewery
brick = bpy.data.materials.new('brick'); brick.use_nodes = True; bt = brick.node_tree; bb = bt.nodes['Principled BSDF']
br = bt.nodes.new('ShaderNodeTexBrick'); br.inputs['Color1'].default_value = (0.3, 0.09, 0.05, 1); br.inputs['Color2'].default_value = (0.2, 0.06, 0.035, 1)
br.inputs['Mortar'].default_value = (0.5, 0.46, 0.42, 1); br.inputs['Scale'].default_value = 1.6; br.inputs['Mortar Size'].default_value = 0.015
tcb = bt.nodes.new('ShaderNodeNewGeometry'); sxyz = bt.nodes.new('ShaderNodeSeparateXYZ'); cxyz = bt.nodes.new('ShaderNodeCombineXYZ')
bt.links.new(tcb.outputs['Position'], sxyz.inputs[0]); bt.links.new(sxyz.outputs[0], cxyz.inputs[0]); bt.links.new(sxyz.outputs[2], cxyz.inputs[1]); bt.links.new(sxyz.outputs[1], cxyz.inputs[2])
bt.links.new(cxyz.outputs[0], br.inputs['Vector'])   # bricks laid on x/z, so walls facing the camera show courses
bt.links.new(br.outputs['Color'], bb.inputs['Base Color']); bb.inputs['Roughness'].default_value = 0.85
bmp = bt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.3; bt.links.new(br.outputs['Fac'], bmp.inputs['Height']); bt.links.new(bmp.outputs[0], bb.inputs['Normal'])
roofsnow = mat('roofsnow', (0.88, 0.92, 0.98), 0.5, **{'Subsurface Weight': 0.2})
win = emit('win', (1.0, 0.5, 0.16), 4.5)
dark = mat('frame', (0.05, 0.04, 0.035), 0.7)
BX, BY = 6.0, 62.0   # building position (right of centre, far)

def hall(x, y, wdt, dep, hgt, nwin):
    box('hall', (x, y, hgt / 2), (wdt, dep, hgt), brick)
    # gable roof as two slabs + snow
    pitch = math.radians(32); half = dep / 2 + 0.4; sl = half / math.cos(pitch)
    for s in (-1, 1):
        box('roof', (x, y + s * half / 2, hgt + half * math.tan(pitch) / 2), (wdt + 0.8, sl, 0.25), roofsnow, rot=(s * -pitch, 0, 0))
    # windows on the front (camera side = -y)
    for i in range(nwin):
        wx = x - wdt / 2 + (i + 0.5) * wdt / nwin
        box('w', (wx, y - dep / 2 - 0.02, hgt * 0.42), (wdt / nwin * 0.42, 0.05, hgt * 0.42), win)
        box('wf', (wx, y - dep / 2 - 0.05, hgt * 0.42), (wdt / nwin * 0.05, 0.03, hgt * 0.42), dark)
        box('ws', (wx, y - dep / 2 - 0.2, hgt * 0.42 - hgt * 0.21 - 0.05), (wdt / nwin * 0.5, 0.4, 0.12), roofsnow)

hall(BX, BY, 22, 9, 6.5, 7)
hall(BX + 15.5, BY + 3, 9, 8, 10, 3)          # taller brew house
box('tower', (BX + 15.5, BY + 3, 13), (4, 4, 6), brick)
box('towercap', (BX + 15.5, BY + 3, 16.2), (4.8, 4.8, 0.5), roofsnow)
for k in range(2):
    box('tw', (BX + 14.6 + k * 1.8, BY + 0.98, 13.2), (0.7, 0.05, 1.6), win)
bpy.ops.mesh.primitive_cylinder_add(radius=1.1, depth=26, location=(BX + 25, BY + 6, 13), vertices=32)
ch = bpy.context.object; ch.data.materials.append(brick)
bpy.ops.mesh.primitive_cylinder_add(radius=1.35, depth=0.6, location=(BX + 25, BY + 6, 26.1), vertices=32)
bpy.context.object.data.materials.append(roofsnow)
# door light
box('door', (BX - 6, BY - 4.52, 1.3), (1.6, 0.05, 2.6), win)
L = bpy.data.lights.new('doorL', 'AREA'); L.energy = 25; L.color = (1, 0.6, 0.25); L.size = 3
lo = link(bpy.data.objects.new('doorL', L)); lo.location = (BX - 6, BY - 6.5, 3.5); lo.rotation_euler = (math.radians(60), 0, 0)
# warm spill from the windows onto the snow
L2 = bpy.data.lights.new('spill', 'AREA'); L2.energy = 0; L2.color = (1, 0.58, 0.25); L2.size = 22; L2.shape = 'RECTANGLE'; L2.size_y = 3
lo2 = link(bpy.data.objects.new('spill', L2)); lo2.location = (BX, BY - 7, 1.2); lo2.rotation_euler = (math.radians(15), 0, 0)

# street lamps
def lamp(x, y):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=5, location=(x, y, 2.5), vertices=12)
    bpy.context.object.data.materials.append(dark)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(x, y, 5.1))
    bpy.context.object.data.materials.append(emit('lampg', (1, 0.7, 0.35), 25))
    P = bpy.data.lights.new('lampP', 'POINT'); P.energy = 120; P.color = (1, 0.66, 0.3); P.shadow_soft_size = 0.3
    po = link(bpy.data.objects.new('lampP', P)); po.location = (x, y, 4.9)
lamp(BX - 13, BY - 9); lamp(BX + 31, BY - 7)

# ---------------------------------------------------------------- firs
fir_m = mat('fir', (0.02, 0.07, 0.04), 0.8)
def fir(x, y, h, lights=False):
    for i in range(5):
        t = i / 5
        bpy.ops.mesh.primitive_cone_add(radius1=h * 0.32 * (1 - t * 0.7), depth=h * 0.38, location=(x, y, h * 0.12 + h * 0.17 * i), vertices=10)
        c = bpy.context.object; c.data.materials.append(fir_m)
        jd = c.modifiers.new('j', 'DISPLACE'); jt = bpy.data.textures.new('jt', 'CLOUDS'); jt.noise_scale = 0.22; jd.texture = jt; jd.strength = h * 0.09
        ss = c.modifiers.new('ss', 'SUBSURF'); ss.levels = ss.render_levels = 2; c.modifiers.move(1, 0)
        c.rotation_euler = (0, 0, R.uniform(0, 3))
        bpy.ops.mesh.primitive_cone_add(radius1=h * 0.26 * (1 - t * 0.7), depth=h * 0.1, location=(x, y + 0.05, h * 0.12 + h * 0.17 * i + h * 0.13), vertices=10)
        sc_ = bpy.context.object; sc_.data.materials.append(roofsnow)
        sd = sc_.modifiers.new('j', 'DISPLACE'); sdt = bpy.data.textures.new('sdt', 'CLOUDS'); sdt.noise_scale = 0.25; sd.texture = sdt; sd.strength = h * 0.06
        s2 = sc_.modifiers.new('ss', 'SUBSURF'); s2.levels = s2.render_levels = 2; sc_.modifiers.move(1, 0)
    if lights:
        cols = [(1, 0.2, 0.15), (1, 0.75, 0.2), (0.4, 0.6, 1), (1, 0.95, 0.8)]
        for i in range(46):
            zz = R.uniform(0.12, 0.92) * h; rad = h * 0.32 * (1 - (zz / h - 0.1) * 0.85) * 0.95; a = R.uniform(-1.9, 1.9) - math.pi / 2
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(x + rad * math.cos(a), y + rad * math.sin(a), zz), segments=8, ring_count=6)
            bpy.context.object.data.materials.append(emit('b%d' % i, R.choice(cols), 40))

for (x, y, h) in [(-30, 74, 13), (-38, 84, 17), (-22, 92, 11), (44, 78, 15), (54, 72, 11), (-10, 100, 9), (38, 96, 10), (-52, 66, 12), (70, 88, 14)]:
    fir(x, y, h)
far_m = mat('farfir', (0.01, 0.02, 0.02), 0.9)
for i in range(140):
    x = -160 + i * 2.4 + R.uniform(-1, 1); y = 150 + R.uniform(0, 30); h = R.uniform(5, 11)
    bpy.ops.mesh.primitive_cone_add(radius1=h * 0.28, depth=h, location=(x, y, h / 2 - 0.5), vertices=7)
    bpy.context.object.data.materials.append(far_m)
if NY:
    fir(BX - 16, BY - 3, 9, lights=True)
    # garland along the front eave of the long hall
    cols = [(1, 0.25, 0.2), (1, 0.78, 0.25), (0.45, 0.65, 1), (0.5, 1, 0.5)]
    for i in range(60):
        xx = BX - 11 + i * 22 / 59; sag = 0.35 * math.sin(math.pi * ((i % 12) / 11))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(xx, BY - 4.75, 6.3 - sag), segments=8, ring_count=6)
        bpy.context.object.data.materials.append(emit('g%d' % i, cols[i % 4], 45))

# ---------------------------------------------------------------- camera: low, wide, horizon low in frame so the sky carries the title
cam = bpy.data.cameras.new('C'); cam.lens = 30; cam.sensor_width = 36
co = link(bpy.data.objects.new('C', cam)); sc.camera = co
co.location = (2, -30, 2.2)
co.rotation_euler = (math.radians(107), 0, math.radians(0))
# light mist near the ground
vol = bpy.data.materials.new('mist'); vol.use_nodes = True; vn = vol.node_tree; vn.nodes.remove(vn.nodes['Principled BSDF'])
vs = vn.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = 0.004; vs.inputs['Color'].default_value = (0.7, 0.78, 1, 1)
vn.links.new(vs.outputs[0], vn.nodes['Material Output'].inputs['Volume'])

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('rendered', OUT, flush=True)
