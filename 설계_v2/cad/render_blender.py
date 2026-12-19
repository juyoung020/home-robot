"""Blender 배경 실행으로 그림을 만든다.  blender -b -P render_blender.py -- low|high
이름표 자리를 화면 좌표로 바꿔 out/stl/labels_<자세>.json 에 적는다(글자는 render_label.py 가 그림 위에 쓴다)"""
import bpy, sys, os, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
key = sys.argv[-1]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '..', 'out')); STL = os.path.join(OUT, 'stl')
idx = json.load(open(os.path.join(STL, 'index.json'), encoding='utf-8')); meta = json.load(open(os.path.join(STL, 'render_meta.json'), encoding='utf-8'))[key]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, c, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
def load(path, m, dz=0.0):
    bpy.ops.wm.stl_import(filepath=path, global_scale=0.001)
    o = bpy.context.selected_objects[0]; o.location.z += dz; o.data.materials.append(m)
    try: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception: pass
    return o
mats = {}
for fn, d in idx.items():
    if d['group'] == 'dock' and key != 'dock': continue
    c = tuple(d['color']); k = (c, d['kind'])
    if k not in mats: mats[k] = mat(fn, c, 0.35 if c[0] > 0.6 and abs(c[0] - c[2]) < 0.1 else 0.55, 0.85 if (abs(c[0] - c[1]) < 0.06 and 0.5 < c[0] < 0.8) else 0.0)
    load(os.path.join(STL, fn), mats[k], meta['h'] / 1000 if d['group'] == 'carriage' else 0.0)
load(os.path.join(STL, f'arms_{key}_body.stl'), mat('armbody', (0.93, 0.93, 0.9), 0.5))
load(os.path.join(STL, f'arms_{key}_motor.stl'), mat('armmotor', (0.05, 0.05, 0.06), 0.6))
def box(c, s, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s; o.data.materials.append(m); return o
bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(mat('floor', (0.62, 0.62, 0.62), 0.95))
tip = [v / 1000 for v in meta['tip']]
if key == 'dock':
    box((0.4, 0, 0.6), (0.02, 3.0, 1.2), mat('wall', (0.85, 0.84, 0.8), 0.9)).location.x = 0.202
elif key == 'low':
    for s, col in ((1, (0.1, 0.55, 0.3)), (-1, (0.85, 0.1, 0.1))): box((tip[0], s * abs(tip[1]), 0.0125), (0.025, 0.025, 0.025), mat('obj%d' % s, col))
else:
    wood = mat('wood', (0.72, 0.52, 0.32), 0.6); x0 = 0.0825 + 0.04
    box((x0 + 0.35, 0, 0.735), (0.70, 1.6, 0.03), wood)
    for sx in (0.04, 0.66):
        for sy in (-0.76, 0.76): box((x0 + sx, sy, 0.36), (0.04, 0.04, 0.72), wood)
    for s, col in ((1, (0.1, 0.55, 0.3)), (-1, (0.85, 0.1, 0.1))): box((tip[0], s * abs(tip[1]), 0.775), (0.03, 0.03, 0.05), mat('obj%d' % s, col))
# 빛과 카메라
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.42
def light(loc, e, size):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = e; d.size = size; o = bpy.data.objects.new('l', d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0.4)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light((1.6, -1.6, 2.4), 95, 2.0); light((2.0, 1.8, 1.4), 30, 2.5); light((-1.5, -0.5, 2.0), 25, 2.0)
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((-0.10, 0, 0.47 if key != 'high' else 0.56)); cam.location = (2.05, -1.75, 1.25) if key == 'low' else ((-0.75, -2.3, 1.25) if key == 'dock' else (2.1, -2.1, 1.45))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 70 if key == 'high' else 78
sc.render.resolution_x, sc.render.resolution_y = 1080, 1350
for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 48
except Exception: pass
sc.view_settings.view_transform = 'Standard'
sc.render.filepath = os.path.join(OUT, f'_render_{key}.png'); bpy.context.view_layer.update()
pts = {n: list(w2c(sc, cam, Vector([v / 1000 for v in p])))[:2] for n, p in meta['labels']}
json.dump(pts, open(os.path.join(STL, f'labels_{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
bpy.ops.render.render(write_still=True); print('RENDER_DONE', key)
