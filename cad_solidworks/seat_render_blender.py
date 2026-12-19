"""blender -b -P seat_render_blender.py -- part_top|part_bottom|asm|explode  -> _render/<key>.png, _render/labels_<key>.json"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view as w2c
key = sys.argv[-1]; HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '_render')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, c, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
def load(name, m, dz=0.0, flip=False):
    bpy.ops.wm.stl_import(filepath=os.path.join(R, name + '.stl'), global_scale=0.001)
    o = bpy.context.selected_objects[0]; o.data.materials.append(m)
    if flip: o.rotation_euler = (math.pi, 0, 0)
    o.location.z += dz
    try: bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    except Exception: pass
    return o
M = dict(seat=mat('seat', (0.95, 0.42, 0.05), 0.55), bar=mat('bar', (0.72, 0.73, 0.75), 0.35, 0.9), steel=mat('steel', (0.12, 0.12, 0.14), 0.35, 0.9),
         nut=mat('nut', (0.75, 0.62, 0.2), 0.35, 0.9), body=mat('body', (0.93, 0.93, 0.9), 0.5), motor=mat('motor', (0.05, 0.05, 0.06), 0.6))
def P3(X, Y, Z, dz=0.0, flip=False):      # 받침 좌표(mm) -> Blender(m)
    v = Vector((X, -Z, Y)) / 1000
    if flip: v = Vector((v.x, -v.y, -v.z))
    return v + Vector((0, 0, dz))
labels = []
if key in ('part_top', 'part_bottom'):
    f = key == 'part_bottom'
    load('seat', M['seat'], flip=f)
    if f:
        labels = [('앞턱: 프로파일 앞면에 닿음', P3(0, -22, 15, flip=f)), ('보강 리브 4개', P3(45, -18, 30, flip=f)), ('M4 너트 자리(육각) 4곳', P3(-27.78, -10, 62.28, flip=f)),
                  ('프로파일 볼트 구멍 M5 4곳', P3(-53, -10, -17.5, flip=f)), ('이 면이 프로파일 윗면에 얹힘', P3(-20, -10, -8, flip=f))]
        bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -0.0002)); bpy.context.object.data.materials.append(mat('bed', (0.25, 0.25, 0.27), 0.8))
    else:
        labels = [('팔 볼트 구멍 M4 4곳', P3(-31.75, 0, -7.5)), ('프로파일 볼트 구멍 M5 4곳', P3(53, 0, 2.5)), ('팔 바닥판이 얹히는 면', P3(0, 0, 40)), ('앞턱과 리브', P3(45, -22, 20))]
    tgt = Vector((0, -0.022, 0.012 if f else -0.012)); loc = Vector((0.15, -0.23, 0.17)); lens = 62
else:
    ex = key == 'explode'
    load('seat', M['seat']); load('bar', M['bar'], -0.045 if ex else 0)
    load('arm_body', M['body'], 0.06 if ex else 0); load('arm_motor', M['motor'], 0.06 if ex else 0)
    load('arm_bolts', M['steel'], 0.10 if ex else 0); load('nuts', M['nut'], -0.05 if ex else 0); load('bar_bolts', M['steel'], 0.03 if ex else 0)
    if ex:
        labels = [('M4x25 접시머리 볼트 4개', P3(31.75, 16, -7.5, 0.10)), ('SO-101 바닥판(구멍 4개는 원래 있음)', P3(50, 10, 25, 0.06)), ('M5x16 볼트+와셔 4개 → 홈 너트', P3(53, 5, 2.5, 0.03)),
                  ('팔 받침(출력 1개)', P3(0, -5, 71)), ('M4 너트 4개(밑에서 끼움)', P3(-27.78 - 16, -8, 62.28, -0.05)), ('2040 어깨 막대', P3(120, -20, 12.5, -0.045))]
        tgt = Vector((0, -0.02, 0.055)); loc = Vector((0.33, -0.40, 0.30)); lens = 50
    else:
        labels = [('SO-101 팔(실제 메시)', P3(0, 120, 20)), ('팔 볼트 M4 접시머리(위에서)', P3(27.78, 17, 62.28)), ('프로파일 볼트 M5(팔을 단 채로 조임)', P3(53, 6, 2.5)),
                  ('팔 받침', P3(55, -5, 70)), ('2040 어깨 막대', P3(120, -20, 12.5))]
        tgt = Vector((0, -0.02, 0.05)); loc = Vector((0.27, -0.33, 0.25)); lens = 50
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.62, 0.68, 0.78, 1); bg.inputs[1].default_value = 0.75
def light(loc, e, size):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = e; d.size = size; o = bpy.data.objects.new('l', d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light((0.5, -0.5, 0.8), 7, 0.6); light((-0.6, -0.3, 0.5), 2, 0.8)
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.01
sc.render.resolution_x, sc.render.resolution_y = 1080, 1080 if key.startswith('part') else 1350
for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = e; break
    except TypeError: pass
try: sc.eevee.taa_render_samples = 48
except Exception: pass
sc.view_settings.view_transform = 'Standard'
sc.render.filepath = os.path.join(R, key + '.png'); bpy.context.view_layer.update()
json.dump([[n, list(w2c(sc, cam, p))[:2]] for n, p in labels], open(os.path.join(R, f'labels_{key}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
bpy.ops.render.render(write_still=True); print('RENDER_DONE', key)
