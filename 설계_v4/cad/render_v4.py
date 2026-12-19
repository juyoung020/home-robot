"""Blender 배경 실행으로 v4 그림을 만든다.  blender -b -P render_v4.py -- <view>
view: front rear floor table sink dock wiresA wiresB explode basket
이름표 자리를 화면 좌표로 바꿔 out/stl/labels_<view>.json 에 적고(글자는 label_v4.py), 이름표 자리가 다른 부품에 가려지면 알린다"""
import bpy, sys, os, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
view = sys.argv[-1]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '..', 'out')); STL = os.path.join(OUT, 'stl')
idx = json.load(open(os.path.join(STL, 'index.json'), encoding='utf-8'))
META = json.load(open(os.path.join(STL, 'render_meta.json'), encoding='utf-8'))
exec(open(os.path.join(HERE, 'views.py'), encoding='utf-8').read())
pose, hide, camloc, tgt, lens, res = V[view]; meta = META[pose]; h = meta['h']
XOFF = -0.45 if view == 'dock' else 0.0      # 충전대 그림: 로봇을 0.45 m 뒤에 두어 충전대가 보이게
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, c, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        try: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
        except Exception: pass
    return m
def load(path, m, dz=0.0):
    bpy.ops.wm.stl_import(filepath=path, global_scale=0.001)
    o = bpy.context.selected_objects[0]; o.location.z += dz; o.data.materials.append(m)
    try: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception: pass
    return o
wires = view.startswith('wires'); mats = {}
def M(c, tag, kind=''):
    c = tuple(c); k = (c, tag, kind)
    if k in mats: return mats[k]
    gray = abs(c[0] - c[1]) < 0.06 and abs(c[1] - c[2]) < 0.08
    if tag == 'wire': m = mat('w', c, 0.45, 0.0, 0.12 if wires else 0.0)
    elif wires and tag not in ('elec',): m = mat('ghost', (0.62, 0.63, 0.65) if c[0] > 0.3 else (0.30, 0.31, 0.33), 0.8)
    elif tag == 'bolt': m = mat('bolt', c, 0.38, 0.75)
    elif kind == '출력' and c[0] < 0.2: m = mat('printed', (0.035, 0.036, 0.04), 0.33)
    elif gray and 0.5 < c[0] < 0.8: m = mat('metal', c, 0.33, 0.85)
    else: m = mat('p', c, 0.55)
    mats[k] = m; return m
def shift(name, grp):
    """분해 그림에서 부품을 떼어 놓는 거리 (m)"""
    if view != 'explode': return (0, 0, 0)
    sy = 1 if '왼' in name else -1 if '오른' in name else 0
    if name.startswith('몸통 덮개'): return (-0.10 if '뒤' in name else 0.0, sy * 0.30, 0)
    if name.startswith('상판'): return (-0.05 if '뒤' in name else 0.0, sy * 0.06, 0.28)
    if name.startswith('앞코'): return (0.30, sy * 0.10, 0)
    if name.startswith('기둥 옆 덮개'): return (-0.05, sy * 0.24, 0)
    if name.startswith('기둥 앞 가림판'): return (0.0, sy * 0.0, 0) if False else (0.14, sy * 0.05, 0.0)
    if name.startswith('기둥 머리 덮개') or name.startswith('비상 정지 버튼'): return (0, 0, 0.16)
    if name.startswith('바구니'): return (-0.25, 0, 0.42)
    if name.startswith('머리 덮개'): return (0.42, 0, 0.18)
    if name.startswith('가슴 앞 뚜껑'): return (0.60, 0, 0)
    if grp in ('carriage', 'pose', 'arms'): return (0.42, 0, 0)
    return (0, 0, 0)
objs = []
def put(path, m, name, grp, dz=0.0):
    o = load(path, m, dz); s = shift(name, grp); o.location.x += s[0] + XOFF; o.location.y += s[1]; o.location.z += s[2]; objs.append((name, o)); return o
for fn, d in idx.items():
    if d['group'] in ('camera', 'flex') or (d['group'] == 'dock' and view != 'dock') or d['tag'] in hide: continue
    if d['group'] == 'acc' and view in ('wiresA', 'wiresB', 'dock'): continue
    o = put(os.path.join(STL, fn), M(d['color'], d['tag'], d['kind']), d['name'], d['group'], h / 1000 if d['group'] == 'carriage' else 0.0)
    if d['group'] == 'dock': o.location.x -= XOFF
for d in meta['parts']:
    if d['tag'] in hide: continue
    put(os.path.join(STL, d['fn']), M(d['color'], d['tag'], d['kind']), d['name'], 'pose')
if wires: ca, cb = (0.62, 0.63, 0.65), (0.30, 0.30, 0.32)
else: ca, cb = (0.93, 0.93, 0.90), (0.05, 0.05, 0.06)
put(os.path.join(STL, f'arms_{pose}_body.stl'), mat('armbody', ca, 0.6), 'SO-101 팔', 'arms'); put(os.path.join(STL, f'arms_{pose}_motor.stl'), mat('armmotor', cb, 0.6), 'SO-101 서보', 'arms')
def box(c, s, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s; o.data.materials.append(m); return o
bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(mat('floor', (0.86, 0.87, 0.88), 0.95))
tip = [v / 1000 for v in meta['tip']]
if view == 'dock':
    box((0.445, 0, 0.6), (0.02, 3.0, 1.2), mat('wall', (0.85, 0.84, 0.8), 0.9))
elif view == 'floor':
    for s, col in ((1, (0.1, 0.55, 0.3)), (-1, (0.85, 0.1, 0.1))): box((tip[0], s * abs(tip[1]), 0.0125), (0.025, 0.025, 0.025), mat('obj%d' % s, col))
elif view == 'table':
    wood = mat('wood', (0.72, 0.52, 0.32), 0.6); x0 = 0.42
    box((x0 + 0.35, 0, 0.735), (0.70, 1.6, 0.03), wood)
    for sx in (0.04, 0.66):
        for sy in (-0.76, 0.76): box((x0 + sx, sy, 0.36), (0.04, 0.04, 0.72), wood)
    for s, col in ((1, (0.1, 0.55, 0.3)), (-1, (0.85, 0.1, 0.1))): box((tip[0], s * abs(tip[1]), 0.775), (0.03, 0.03, 0.05), mat('obj%d' % s, col))
elif view == 'sink':
    st = mat('stone', (0.80, 0.80, 0.78), 0.5); x0 = 0.405
    box((x0 + 0.30, 0, 0.44), (0.60, 1.6, 0.88), mat('cab', (0.93, 0.92, 0.88), 0.7)); box((x0 + 0.29, 0, 0.89), (0.62, 1.6, 0.02), st)
    for s, col in ((1, (0.1, 0.55, 0.3)), (-1, (0.85, 0.1, 0.1))): box((tip[0], s * abs(tip[1]), 0.925), (0.03, 0.03, 0.05), mat('obj%d' % s, col))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.55
def light(loc, e, size, at=(0, 0, 0.4)):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = e; d.size = size; o = bpy.data.objects.new('l', d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cl = Vector(camloc); T = Vector(tgt); d = (cl - T).length; side = Vector((-(cl - T).y, (cl - T).x, 0)).normalized()
k = 0.74 * (d / 3.2) ** 2
light(tuple(T + (cl - T) * 0.55 + side * 0.9 * d / 3.2 + Vector((0, 0, 1.3 * d / 3.2))), 100 * k, 2.0 * d / 3.2, tuple(T))
light(tuple(T + (cl - T) * 0.5 - side * 1.3 * d / 3.2 + Vector((0, 0, 0.5 * d / 3.2))), 34 * k, 2.5 * d / 3.2, tuple(T))
light(tuple(T - (cl - T) * 0.6 + side * 1.0 * d / 3.2 + Vector((0, 0, 1.2 * d / 3.2))), 90 * k, 1.2 * d / 3.2, tuple(T))
light(tuple(T - (cl - T) * 0.5 + Vector((0, 0, 1.6 * d / 3.2))), 60 * k, 2.0 * d / 3.2, tuple(T))
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = camloc; cam.rotation_euler = (T - cl).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.02
sc.render.resolution_x, sc.render.resolution_y = res
for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 48
except Exception: pass
sc.view_settings.view_transform = 'Standard'
sc.render.filepath = os.path.join(OUT, f'_r_{view}.png'); bpy.context.view_layer.update()
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
pts = {}; warn = []
for n, p in L[view]:
    P3 = Vector([v / 1000 for v in p]) + Vector((XOFF if not n.startswith('@') else 0, 0, 0)); n = n.lstrip('@')
    pts[n] = list(w2c(sc, cam, P3))[:2]
    dirv = (P3 - cl).normalized(); hit, loc, nrm, fi, ob, mx = sc.ray_cast(dg, cl, dirv)
    if hit and (loc - cl).length < (P3 - cl).length - 0.012: warn.append((n, round(((P3 - cl).length - (loc - cl).length) * 1000)))
json.dump(pts, open(os.path.join(STL, f'labels_{view}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('LABEL_HIDDEN', view, warn)
bpy.ops.render.render(write_still=True); print('RENDER_DONE', view)
