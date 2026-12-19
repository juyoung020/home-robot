"""그림 준비: 자세별 팔 메시(STL)와 이름표 자리(JSON). 실행: python -I -X utf8 render_prep.py"""
import sys, os, json, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P
from so101 import SO101, _T
from poses import POSES
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
arm = SO101(); S = np.diag([1000, 1000, 1000, 1.0]); cache = {}
def arms(h, q):
    fk = arm.fk(q); grp = {'motor': [], 'body': []}
    for s in (1, -1):
        B = np.eye(4); B[:3, 3] = [P.ARM_X, s * P.ARM_Y, h + 2.4]
        for ln, items in arm.link_meshes().items():
            for path, Tv in items:
                if path not in cache: cache[path] = trimesh.load(path, force='mesh')
                m = cache[path].copy(); m.apply_transform(B @ S @ fk[ln] @ Tv)
                grp['motor' if 'sts3215' in os.path.basename(path) else 'body'].append(m)
    return {k: trimesh.util.concatenate(v) for k, v in grp.items()}
VIEWS = {'low': '바닥 줍기(내림)', 'high': '식탁 잡기(올림)', 'dock': '주행(내림·접음)'}
meta = {}
for key, pn in VIEWS.items():
    h, q, _ = POSES[pn]; g = arms(h, q)
    for k, m in g.items(): m.export(os.path.join(OUT, 'stl', f'arms_{key}_{k}.stl'))
    tip = arm.tip(q)[:3, 3] * 1000; tipw = [P.ARM_X + tip[0], P.ARM_Y, h + 2.4 + tip[2]]
    cx = P.COL_X
    labels = [
        ('SO-101 팔 2개', [P.ARM_X + 60, -P.ARM_Y, h + 110]),
        ('D435 카메라', [cx + 90, 0, h + P.CAM_UP]),
        ('이동판 + 어깨 막대', [cx + 60, 60, h - 16]),
        ('기둥 4040 + 레일 1줄', [cx + 20, 0, min(h + 420, 930) if key == 'low' else 480]),
        ('나사 T10 + 모터(아래)', [cx + 8, 46, 236]),
        ('버팀대 2개', [-280, -90, 350]),
        ('구동 바퀴(호버보드 모터)', [0, -P.TRACK / 2 - 22, 82]),
        ('뒤 보조 바퀴 125 mm', [P.CASTER_X - 40, 0, 62]),
        ('배터리·구동 보드', [-300, -60, 240]),
        ('가슴 바구니', [cx + 150, 0, h - 55]),
        ('라즈베리파이 5 + DX-M1 자리', [cx + 98, 45, h + 190]),
        ('충전 접점(가로대 앞 끝, 왼+ 오른-)', [P.RAIL_X1 + P.NOSE_LEN - 4, -P.RAIL_Y, P.RAIL_Z]),
    ]
    if key == 'dock': labels = [labels[-1], ('충전대(벽에 붙임)', [P.RAIL_X1 + P.NOSE_LEN + 30, -215, 60]), ('스프링 접점 2개(350 mm 떨어짐)', [P.RAIL_X1 + P.NOSE_LEN + 6, -P.RAIL_Y, P.RAIL_Z + 75]), ('위치 표지(D435 로 보고 맞춤)', [P.RAIL_X1 + P.NOSE_LEN + 10, 0, 200]), ('D435 카메라', [cx + 90, 0, h + P.CAM_UP])]
    meta[key] = dict(h=h, tip=tipw, labels=labels)
json.dump(meta, open(os.path.join(OUT, 'stl', 'render_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', {k: v['h'] for k, v in meta.items()})
