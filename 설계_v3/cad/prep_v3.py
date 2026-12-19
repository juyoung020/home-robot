"""그림 준비: 자세별 팔 메시(STL)와 그림마다 이름표 자리(JSON). 실행: python -X utf8 prep_v3.py"""
import sys, os, json, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P
from so101 import SO101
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
FOLD = POSES['주행(내림·접음)'][1]
PO = {'hero': (450.0, FOLD), 'low': POSES['바닥 줍기(내림)'][:2], 'high': POSES['식탁 잡기(올림)'][:2], 'dock': (P.H_LOW, FOLD)}
meta = {}
for key, (h, q) in PO.items():
    g = arms(h, q)
    for k, m in g.items(): m.export(os.path.join(OUT, 'stl', f'arms_{key}_{k}.stl'))
    tip = arm.tip(q)[:3, 3] * 1000
    meta[key] = dict(h=h, tip=[P.ARM_X + tip[0], P.ARM_Y, h + 2.4 + tip[2]])
json.dump(meta, open(os.path.join(OUT, 'stl', 'render_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({k: (v['h'], [round(x) for x in v['tip']]) for k, v in meta.items()})
