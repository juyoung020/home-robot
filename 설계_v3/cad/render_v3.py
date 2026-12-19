"""Blender 배경 실행으로 v3 그림을 만든다.  blender -b -P render_v3.py -- <view>
view: front rear floor table dock wiresA wiresB j_base j_wheel j_sh
이름표 자리를 화면 좌표로 바꿔 out/stl/labels_<view>.json 에 적는다(글자는 label_v3.py 가 쓴다)"""
import bpy, sys, os, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
view = sys.argv[-1]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '..', 'out')); STL = os.path.join(OUT, 'stl')
idx = json.load(open(os.path.join(STL, 'index.json'), encoding='utf-8')); flex = json.load(open(os.path.join(STL, 'flex.json'), encoding='utf-8'))
META = json.load(open(os.path.join(STL, 'render_meta.json'), encoding='utf-8'))
# view: (자세, 감출 꼬리표, 카메라 자리, 보는 곳, 렌즈, 해상도)
V = {
 'front':  ('hero', (), (2.55, -2.05, 1.55), (-0.13, 0, 0.53), 98, (1200, 1500)),
 'rear':   ('hero', (), (-2.75, 1.85, 1.55), (-0.13, 0, 0.53), 98, (1200, 1500)),
 'floor':  ('low', (), (2.25, -1.95, 1.35), (-0.08, 0, 0.42), 78, (1200, 1500)),
 'table':  ('high', (), (2.2, -2.3, 1.55), (0.0, 0, 0.60), 68, (1200, 1500)),
 'dock':   ('dock', (), (-0.75, -2.3, 1.25), (-0.10, 0, 0.42), 78, (1200, 1350)),
 'wiresA': ('hero', ('cover',), (-2.1, -1.75, 1.75), (-0.18, 0, 0.50), 80, (1200, 1500)),
 'wiresB': ('hero', ('cover',), (1.9, 1.7, 1.25), (-0.10, 0, 0.42), 80, (1200, 1350)),
 'j_base': ('hero', ('cover',), (-1.05, 0.80, 0.80), (-0.27, 0.02, 0.24), 62, (1200, 1000)),
 'j_wheel':('hero', ('cover',), (0.62, -0.22, 0.36), (0.07, 0.18, 0.115), 62, (1200, 1000)),
 'j_sh':   ('high', ('cover',), (-0.30, 1.05, 1.12), (-0.10, 0.04, 0.84), 62, (1200, 1000)),
}
L = {
 'front': [('머리: D435 카메라(고정 각도, 안에 끄덕임 서보 자리)', (-18, 0, 815)), ('가슴: 라즈베리파이 5 + DX-M1', (6, 0, 550)), ('SO-101 팔 2개(받침에 볼트 4개씩)', (-30, -125, 560)),
           ('기둥 4080 + 덮개(나사·체인·전선이 속에)', (-112, -66, 960)), ('몸통 덮개(배터리·구동 보드·버팀대가 속에)', (-250, -198, 240)), ('구동 바퀴 + 흙받기와 이어진 가로대 덮개', (80, -262, 120)),
           ('충전 접점(왼 +, 오른 -)', (170, -175, 145))],
 'rear':  [('기둥 4080 x 900 mm', (-197, 0, 800)), ('비상 정지 버튼', (-400, 120, 320)), ('뚜껑(자석, 열면 배터리)', (-300, -60, 303)), ('바람 틈(옆·뒤)', (-443, 0, 240)),
           ('뒤 보조 바퀴 125 mm', (-445, 0, 70)), ('구동 바퀴 + 흙받기', (80, 262, 120)), ('머리(D435)', (-90, 0, 840))],
 'floor': [('손끝이 바닥에 닿음', (238, -125, 30)), ('이동부가 맨 아래(팔 바닥판 195 mm)', (-76, -40, 180)), ('충전 접점', (170, -175, 145)), ('D435 가 손끝을 내려다봄', (-8, 0, 557))],
 'table': [('식탁 75 cm 위 물건 잡기', (268, -125, 800)), ('이동부(팔 바닥판 745 mm, 맨 위는 825 mm)', (-76, -60, 725)), ('기둥 덮개 앞 틈으로 이동부가 오르내림', (-112, -62, 500)), ('바퀴는 식탁 밑으로 들어감', (80, -235, 150))],
 'dock':  [('충전 접점(가로대 앞 끝, 왼+ 오른-)', (168, -175, 145)), ('충전대(벽에 붙임)', (202, -215, 60)), ('스프링 접점 2개(350 mm 떨어짐)', (178, -175, 220)), ('위치 표지(D435 로 보고 맞춤)', (182, 0, 200))],
 'wiresA': [('케이블 체인: 오르내려도 선 길이가 그대로', (-183, -52, 520)), ('체인 끝 → 가슴(컴퓨터)', (-110, -40, 580)), ('배터리 36 V', (-330, -60, 235)), ('퓨즈·충전 역류 차단', (-280, -150, 185)),
            ('구동 보드', (-255, -75, 190)), ('충전 선: 가로대 윗홈 속으로', (20, -175, 157)), ('바퀴 모터 선: 가로대 밑으로', (0, -175, 123)), ('D435 USB 3: 등뼈 앞홈 속 → 머리', (-58, 0, 700)), ('팔 서보 선', (-100, -100, 490))],
 'wiresB': [('강압 36→12 V', (-270, 150, 195)), ('승강 모터 전원·통신', (-205, 100, 262)), ('충전 선(+): 가로대 윗홈 → 몸통 → 퓨즈', (20, 175, 157)), ('바퀴 모터 선: 속 빈 축에서 나와 고정대 옆으로', (40, 152, 118)),
            ('팔 서보 선(가슴 옆 → 팔 바닥 뒤)', (-102, 100, 490)), ('나사 T10 + 너트(선 없는 쪽)', (-150, 42, 520))],
 'j_base': [('기둥 밑 이음쇠 4개(볼트 8개)', (-180, 50, 175)), ('허리 가로대 3030 + 이음쇠', (-210, 100, 290)), ('벌어진 버팀대 2020 2개', (-310, 92, 242)), ('버팀대 꺾쇠', (-385, 140, 205)),
            ('가로대 끝 관통 볼트 M8', (-180, 192, 145)), ('뒤 가로대 이음쇠', (-371, 175, 170)), ('몸통 뼈대 2020', (-267, 175, 292))],
 'j_wheel': [('축 고정대 위(ㄴ자, 가로대 밑면+옆면)', (80, 153, 140)), ('옆 볼트 M5 2개', (58, 148, 145)), ('축 고정대 아래', (80, 153, 68)), ('긴 볼트 M6 2개(밑에서)', (102, 175, 54)),
             ('모터 선', (40, 150, 120)), ('옆 가로대 3030', (0, 162, 150)), ('충전 접점 코', (150, 162, 145))],
 'j_sh':  [('레일 블록 2개(간격 160 mm)', (-108, 14, 920)), ('맞춤판 알루미늄 6T', (-99, 20, 860)), ('등뼈 4040 + 이음쇠', (-76, 20, 800)), ('어깨 막대 2040', (-76, 80, 725)),
           ('팔 받침(M5 4개 + M4 4개)', (-70, 185, 745)), ('나사 너트 + 귀', (-150, 42, 860)), ('체인 끝 귀', (-127, -38, 860)), ('레일 MGN12', (-107, 0, 600))],
}
pose, hide, camloc, tgt, lens, res = V[view]; meta = META[pose]; h = meta['h']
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
    elif wires and tag != 'elec': m = mat('ghost', (0.50, 0.51, 0.53) if c[0] > 0.3 else (0.28, 0.29, 0.31), 0.8)
    elif tag == 'bolt': m = mat('bolt', c, 0.38, 0.75)
    elif kind == '출력': m = mat('printed', (0.035, 0.036, 0.04), 0.33)
    elif tag == 'cover': m = mat('shell', tuple(min(v, 0.80) for v in c), 0.45)
    elif gray and 0.5 < c[0] < 0.8: m = mat('metal', c, 0.33, 0.85)
    else: m = mat('p', c, 0.55)
    mats[k] = m; return m
for fn, d in idx.items():
    if d['group'] == 'dock' and view != 'dock': continue
    if d['tag'] in hide: continue
    if view == 'j_wheel' and ('바퀴 왼' in d['name'] and '구동' in d['name']): pass
    load(os.path.join(STL, fn), M(d['color'], d['tag'], d['kind']), h / 1000 if d['group'] == 'carriage' else 0.0)
for fn, d in flex.items():
    if abs(d['h'] - h) < 0.5: load(os.path.join(STL, fn), M(d['color'], d['tag']))
if wires:
    load(os.path.join(STL, f'arms_{pose}_body.stl'), mat('armbody', (0.55, 0.56, 0.58), 0.8)); load(os.path.join(STL, f'arms_{pose}_motor.stl'), mat('armmotor', (0.30, 0.30, 0.32), 0.8))
else:
    load(os.path.join(STL, f'arms_{pose}_body.stl'), mat('armbody', (0.93, 0.93, 0.90), 0.5)); load(os.path.join(STL, f'arms_{pose}_motor.stl'), mat('armmotor', (0.05, 0.05, 0.06), 0.6))
def box(c, s, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s; o.data.materials.append(m); return o
bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(mat('floor', (0.86, 0.87, 0.88), 0.95))
tip = [v / 1000 for v in meta['tip']]
if view == 'dock':
    box((0.4, 0, 0.6), (0.02, 3.0, 1.2), mat('wall', (0.85, 0.84, 0.8), 0.9)).location.x = 0.202
elif view == 'floor':
    for s, col in ((1, (0.1, 0.55, 0.3)), (-1, (0.85, 0.1, 0.1))): box((tip[0], s * abs(tip[1]), 0.0125), (0.025, 0.025, 0.025), mat('obj%d' % s, col))
elif view == 'table':
    wood = mat('wood', (0.72, 0.52, 0.32), 0.6); x0 = 0.1225
    box((x0 + 0.35, 0, 0.735), (0.70, 1.6, 0.03), wood)
    for sx in (0.04, 0.66):
        for sy in (-0.76, 0.76): box((x0 + sx, sy, 0.36), (0.04, 0.04, 0.72), wood)
    for s, col in ((1, (0.1, 0.55, 0.3)), (-1, (0.85, 0.1, 0.1))): box((tip[0], s * abs(tip[1]), 0.775), (0.03, 0.03, 0.05), mat('obj%d' % s, col))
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
pts = {n: list(w2c(sc, cam, Vector([v / 1000 for v in p])))[:2] for n, p in L[view]}
json.dump(pts, open(os.path.join(STL, f'labels_{view}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
bpy.ops.render.render(write_still=True); print('RENDER_DONE', view)
