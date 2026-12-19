"""실제 SO-101 메시(URDF)와 우리 부품이 겹치는지, 손끝이 바닥·식탁에 닿는지 검사. 실행: python -I -X utf8 check_arms.py"""
import sys, os, json, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P
from so101 import SO101
from poses import POSES, FOLD
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
idx = json.load(open(os.path.join(OUT, 'stl', 'index.json'), encoding='utf-8'))
parts = {fn: trimesh.load(os.path.join(OUT, 'stl', fn), force='mesh') for fn in idx}
arm = SO101(); rng = np.random.default_rng(0)
def scene(h, dock=False):
    res = []
    for fn, m in parts.items():
        if idx[fn]['group'] == 'dock' and not dock: continue
        m2 = m.copy()
        if idx[fn]['group'] == 'carriage': m2.apply_translation([0, 0, h])
        res.append((idx[fn]['name'], m2))
    return res
def arm_links(h, q, s):
    T = np.eye(4); T[:3, 3] = [P.ARM_X, s * P.ARM_Y, h + 2.4]
    return arm.posed_mesh(q, T, per_link=True)
def check(name, h, q, extra=(), dock=False):
    sc = scene(h, dock) + list(extra); worst = []; minz = 1e9; hits = []
    for s, sn in ((1, '왼팔'), (-1, '오른팔')):
        for ln, lm in arm_links(h, q, s).items():
            pts = np.vstack([lm.vertices[rng.choice(len(lm.vertices), min(2500, len(lm.vertices)), replace=False)], lm.sample(2500)])
            minz = min(minz, lm.bounds[0, 2])
            for pn, pm in sc:
                b = pm.bounds
                if (lm.bounds[1] < b[0] - 15).any() or (lm.bounds[0] > b[1] + 15).any(): continue
                near = pts[((pts > b[0] - 15) & (pts < b[1] + 15)).all(1)]
                if not len(near): continue
                d = trimesh.proximity.signed_distance(pm, near)      # 안쪽이 +
                dmax = float(d.max())
                if dmax > 0.05: hits.append((sn, ln, pn, round(dmax, 1)))
                else: worst.append((round(-dmax, 1), sn, ln, pn))
    worst.sort(); tip = arm.tip(q)[:3, 3] * 1000
    print(f'[{name}] 팔 바닥판 높이 {h:.0f}: 손끝 축 앞 {P.ARM_X + tip[0]:.0f} mm, 높이 {h + 2.4 + tip[2]:.0f} mm, 팔 가장 낮은 곳 z {minz:.0f} mm, 겹침 {len(hits)}건')
    for hrow in hits[:8]: print('    겹침:', hrow)
    for w in worst[:3]: print('    가장 가까운 틈:', w)
    return hits
table = trimesh.creation.box(extents=[600, 900, 30]); table.apply_translation([P.WHEEL_D / 2 + 40 + 300, 0, 735])   # 식탁 윗면 750, 앞 가장자리는 바퀴 앞 40 mm
total = 0
for n, (h, q, _) in POSES.items():
    ex = [('식탁 상판', table)] if '식탁' in n else []
    total += len(check(n, h, q, ex))
print('--- 접은 채 맨 아래에서 맨 위까지')
for h in np.linspace(P.H_LOW, P.H_HIGH, 8): total += len(check('접음', h, FOLD))
print('--- 바닥 줍기 자세로 어깨를 좌우로 돌림')
for pan in (-0.8, -0.4, 0.4, 0.8):
    q = dict(POSES['바닥 줍기(내림)'][1]); q['shoulder_pan'] = pan; total += len(check(f'바닥 줍기 돌림 {pan:+.1f} rad', P.H_LOW, q))
print('--- 충전대에 들어간 자세(팔 접음, 맨 아래)')
total += len(check('충전', P.H_LOW, FOLD, dock=True))
print('전체 겹침 건수', total)
