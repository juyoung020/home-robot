"""그림 준비: 자세마다 팔·카메라·케이블 체인 메시(STL)와 손끝 자리(JSON). 실행: python -X utf8 prep_v4.py (v4.py 다음에)"""
import sys, os, json, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import v4, poses as PZ
from so101 import SO101
arm = SO101(); S = np.diag([1000, 1000, 1000, 1.0]); cache = {}
def arms(h, ql, qr):
    grp = {'motor': [], 'body': []}
    for s, q in ((1, ql), (-1, qr)):
        q = dict(q)
        if s < 0 and 'shoulder_pan' in q: q['shoulder_pan'] = -q['shoulder_pan']
        fk = arm.fk(q); B = np.eye(4); B[:3, 3] = [PZ.ARM_X, s * PZ.ARM_Y, h + 2.4]
        for ln, items in arm.link_meshes().items():
            for path, Tv in items:
                if path not in cache: cache[path] = trimesh.load(path, force='mesh')
                m = cache[path].copy(); m.apply_transform(B @ S @ fk[ln] @ Tv)
                grp['motor' if 'sts3215' in os.path.basename(path) else 'body'].append(m)
    return {k: trimesh.util.concatenate(v) for k, v in grp.items()}
P_ = PZ.POSES
PO = {'hero': (450.0, PZ.FOLD, PZ.FOLD, 20.0), 'low': (P_['바닥 줍기(내림)'][0], P_['바닥 줍기(내림)'][1], P_['바닥 줍기(내림)'][2], 56.0), 'table': (740.0, PZ.Q_TABLE, PZ.Q_TABLE, 31.0),
      'sink': (PZ.H_HIGH, PZ.Q_SINK, PZ.Q_SINK, 19.0), 'dock': (PZ.H_LOW, PZ.FOLD, PZ.FOLD, 40.0)}
bj = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_basket.json')
if os.path.exists(bj):
    b = json.load(open(bj)); PO['basket'] = (b['h'], b['q'], PZ.FOLD, 30.0)
meta = {}; D = os.path.join(OUT, 'stl')
for key, (h, ql, qr, tilt) in PO.items():
    for k, m in arms(h, ql, qr).items(): m.export(os.path.join(D, f'arms_{key}_{k}.stl'))
    items = v4.camera_parts(h, tilt) + v4.flex_parts(h); names = []
    for i, p in enumerate(items):
        fn = f'pose_{key}_{i}.stl'; save_via_temp(export_stl, p['s'], os.path.join(D, fn), tolerance=0.05, angular_tolerance=0.3)
        names.append(dict(fn=fn, name=p['n'], kind=p['k'], color=[round(v, 3) for v in tuple(p['c'])[:3]], tag=p['t']))
    tip = arm.tip(ql)[:3, 3] * 1000
    meta[key] = dict(h=h, tilt=tilt, tip=[PZ.ARM_X + tip[0], PZ.ARM_Y + tip[1], h + 2.4 + tip[2]], parts=names)
json.dump(meta, open(os.path.join(D, 'render_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({k: (v['h'], [round(x) for x in v['tip']]) for k, v in meta.items()})
