# 조립 설명서 그림: 단계마다 앞 단계까지 붙은 부품은 옅은 회색, 이번 단계 부품은 색을 입혀 조립 방향으로 띄워 놓고 선 그림으로 찍는다.
# 실행: "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --python render.py -- [단계 번호 ...] [부품]
#   단계 번호를 안 주면 전부. '부품' 을 주면 부품 낱개 그림(img/part_*.png)도 찍는다.
# 입력: %LOCALAPPDATA%\home-robot\robot\*.STL (mesh.py 가 쓴 조립 위치 메시), steps.json
# 결과: %LOCALAPPDATA%\home-robot\raw\step_XX.png (+ .json: 안내선의 그림 위 좌표), part_<부품>.png, steps_parts.json
import bpy, os, sys, json, re, math
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.environ['LOCALAPPDATA'], 'home-robot'); IMG = os.path.join(SRC, 'raw'); os.makedirs(IMG, exist_ok=True)      # 날 그림. compose.py 가 다듬어 img/ 에 쓴다
STEPS = json.load(open(os.path.join(HERE, 'steps.json'), encoding='utf-8'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
W, H = 1500, 1100

# 솔리드웍스 STL 축(X = 로봇 y, Y = 로봇 z, Z = 로봇 x)을 로봇 축으로. 내보낼 때 '양수 공간으로 옮김' 이 걸려 생긴 이동을 되돌린다(옆 세로대로 잼)
OFF = {'robot': (153.5, 223.2, 0.0)}
COL = {'금속': (0.55, 0.68, 0.86), '출력': (0.96, 0.62, 0.22), '전기': (0.33, 0.68, 0.60), '모터': (0.42, 0.44, 0.48), '팔': (0.93, 0.90, 0.80)}
OLD = (0.90, 0.90, 0.90)

def kind(part):
    if re.search(r'2040|2020_L|브래킷|레일|블록|이음판|축깔판|커플러|베어링|축칼라|나사_T8|나사너트|접점볼트|충전핀', part): return '금속'
    if re.search(r'모터|바퀴|캐스터', part): return '모터'
    if part.startswith('팔_SO101'): return '팔'
    rec = KIND.get(part)
    return '출력' if rec == '출력' else '전기'

KIND = {k: v.get('kind') for k, v in json.load(open(os.path.join(HERE, '..', 'out', '부품_기록.json'), encoding='utf-8')).items()}

def part_of(comp): return re.sub(r'-\d+$', '', comp.split(' ')[-1])

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    try: sc.render.engine = 'BLENDER_EEVEE'
    except TypeError: sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.75
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 2.2
    sun.rotation_euler = (math.radians(40), math.radians(-25), math.radians(30)); sc.collection.objects.link(sun)
    for n in ('NEW', 'OLD'): sc.collection.children.link(bpy.data.collections.new(n))
    vl = sc.view_layers[0]; fs = vl.freestyle_settings; fs.crease_angle = math.radians(140)
    for ls in list(fs.linesets): fs.linesets.remove(ls)
    for n, th, c in (('NEW', 1.7, (0.05, 0.05, 0.05)), ('OLD', 1.0, (0.62, 0.62, 0.62))):
        ls = fs.linesets.new(n); ls.select_by_collection = True; ls.collection = bpy.data.collections[n]
        ls.select_silhouette = ls.select_border = ls.select_crease = True
        ls.linestyle.thickness = th; ls.linestyle.color = c
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'ORTHO'; sc.collection.objects.link(cam); sc.camera = cam
    return sc

MATS = {}
def mat(c):
    if c in MATS: return MATS[c]
    m = bpy.data.materials.new('m%d' % len(MATS)); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.85
    MATS[c] = m; return m

def load(path, name, off):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.selected_objects[0]; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    M = Matrix(((0, 0, 1, -off[0]), (1, 0, 0, -off[1]), (0, 1, 0, -off[2]), (0, 0, 0, 1)))
    o.data.transform(M); o.data.update()
    return o

def center(o):
    vs = [v.co for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))); hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return (lo + hi) / 2

def pick(objs, rule):
    """rule: {"re": 부품 이름 정규식, "z": [아래, 위] (선택, 가운데 높이), "y": [..], "x": [..]}"""
    out = []
    for n, o in objs.items():
        if not re.search(rule['re'], n): continue
        if n.startswith('충전대조립 ') != rule.get('dock', False): continue
        c = CEN[n]
        if any(k in rule and not (rule[k][0] <= c['xyz'.index(k)] <= rule[k][1]) for k in 'xyz'): continue
        out.append(n)
    return out

def aim(sc, objs, view, extra=(), minw=420):
    """objs(띄운 자리)와 extra(붙는 자리 점)가 다 들어오게 맞춘다. 너무 작은 부품만 있을 때도 주변이 보이게 폭을 minw mm 이상으로"""
    cam = sc.camera; d = Vector(view).normalized(); bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box] + [Vector(p) for p in extra]
    mid = sum(pts, Vector()) / len(pts)
    cam.location = mid + d * 4000
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_end = 20000
    bpy.context.view_layer.update()
    m = cam.matrix_world.inverted(); q = [m @ p for p in pts]
    wx = max(p.x for p in q) - min(p.x for p in q); wy = max(p.y for p in q) - min(p.y for p in q)
    cam.data.ortho_scale = max(wx * 1.25, wy * 1.25 * W / H, minw)
    cx = (max(p.x for p in q) + min(p.x for p in q)) / 2; cy = (max(p.y for p in q) + min(p.y for p in q)) / 2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0)); bpy.context.view_layer.update()

def px(sc, p):
    v = world_to_camera_view(sc, sc.camera, p); return [round(v.x * W, 1), round((1 - v.y) * H, 1)]

def scene_robot():
    sc = reset(); objs = {}
    for sub, pre in (('robot', ''), ('dock', '충전대조립 ')):           # 충전대 조립품은 따로 내보낸 메시라 위치가 로봇과 상관없다(따로 찍는다)
        d = os.path.join(SRC, sub)
        for f in sorted(os.listdir(d)):
            if f.upper().endswith('.STL'): objs[pre + f[:-4]] = load(os.path.join(d, f), pre + f[:-4], OFF.get(sub, (0, 0, 0)))
    return sc, objs

def shot(sc, path):
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

todo = [a for a in argv if a.isdigit()]
sc, OBJ = scene_robot()
CEN = {n: tuple(center(o)) for n, o in OBJ.items()}
DONE = {'robot': [], 'dock': []}                         # 앞 단계에서 붙은 부품(조립품마다)
for si, st in enumerate(STEPS):
    done = DONE[st.get('scene', 'robot')]
    new = []; moves = {}
    for g in st['parts']:
        for n in pick(OBJ, g):
            if n in done or n in new: continue
            new.append(n); moves[n] = Vector(g.get('move', (0, 0, 0)))
            if g.get('side'):                                   # 왼쪽(+y) 부품은 +, 오른쪽은 - 쪽으로 띄움
                s = 1 if CEN[n][1] > 0 else -1; moves[n] = Vector((moves[n].x, moves[n].y * s, moves[n].z))
    st['_new'] = new
    if todo and str(si + 1) not in todo: done += new; continue
    NEW, OLDc = bpy.data.collections['NEW'], bpy.data.collections['OLD']
    for n, o in OBJ.items():
        for c in o.users_collection: c.objects.unlink(o)
        o.matrix_world = Matrix.Identity(4)
        if n in new:
            NEW.objects.link(o); o.data.materials.clear(); o.data.materials.append(mat(COL[kind(part_of(n))]))
            o.matrix_world = Matrix.Translation(moves[n])
        elif n in done:
            OLDc.objects.link(o); o.data.materials.clear(); o.data.materials.append(mat(OLD))
    ext = [Vector(c) for n in new for c in OBJ[n].bound_box]                  # 붙는 자리(옮기기 전) 상자 꼭짓점
    aim(sc, [OBJ[n] for n in new], st.get('view', (1, 1, 0.8)), ext, st.get('minw', 420))
    guides = []
    for n in new:
        if moves[n].length > 1:
            c = Vector(CEN[n]); guides.append([px(sc, c), px(sc, c + moves[n])])
    tag = 'step_%02d' % (si + 1)
    shot(sc, os.path.join(IMG, tag + '.png'))
    json.dump({'guides': guides, 'new': new, 'W': W, 'H': H}, open(os.path.join(IMG, tag + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('그림', tag, len(new), '개', flush=True)
    done += new

json.dump([{'title': s['title'], 'new': s['_new']} for s in STEPS], open(os.path.join(IMG, 'steps_parts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

if '부품' in argv:                                          # 부품 낱개: 이름마다 하나
    seen = {}
    for n in OBJ:
        seen.setdefault(part_of(n), n)
    NEW = bpy.data.collections['NEW']
    for p, n in seen.items():
        for o in OBJ.values():
            for c in o.users_collection: c.objects.unlink(o)
            o.matrix_world = Matrix.Identity(4)
        o = OBJ[n]; NEW.objects.link(o); o.data.materials.clear(); o.data.materials.append(mat(COL[kind(p)]))
        aim(sc, [o], (1, 0.8, 0.7)); sc.render.resolution_x, sc.render.resolution_y = 480, 360; shot(sc, os.path.join(IMG, 'part_%s.png' % p)); print('부품', p, flush=True)
