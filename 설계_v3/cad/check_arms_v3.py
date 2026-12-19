"""실제 SO-101 메시(URDF)로 하는 검사. 실행: python -X utf8 check_arms_v3.py  -> out/겹침검사_팔.txt
1) 팔과 우리 부품(전선 포함) 겹침  2) 바닥 줍기에서 어깨를 돌릴 때 바퀴·흙받기·틀까지 틈과 허용 각도  3) 두 팔끼리 틈"""
import sys, os, json, numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P
from so101 import SO101
from poses import POSES, FOLD
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
idx = json.load(open(os.path.join(OUT, 'stl', 'index.json'), encoding='utf-8'))
parts = {fn: trimesh.load(os.path.join(OUT, 'stl', fn), force='mesh') for fn in idx}
arm = SO101(); rng = np.random.default_rng(0); LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s)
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
def spts(m, n=2500): return np.vstack([m.vertices[rng.choice(len(m.vertices), min(n, len(m.vertices)), replace=False)], m.sample(n)])
def check(name, h, q, extra=(), dock=False, qr=None):
    sc = scene(h, dock) + list(extra); worst = []; minz = 1e9; hits = []
    for s, sn in ((1, '왼팔'), (-1, '오른팔')):
        for ln, lm in arm_links(h, q if s == 1 or qr is None else qr, s).items():
            pts = spts(lm); minz = min(minz, lm.bounds[0, 2])
            for pn, pm in sc:
                b = pm.bounds
                if (lm.bounds[1] < b[0] - 15).any() or (lm.bounds[0] > b[1] + 15).any(): continue
                near = pts[((pts > b[0] - 15) & (pts < b[1] + 15)).all(1)]
                if not len(near): continue
                if pm.is_watertight: dmax = float(trimesh.proximity.signed_distance(pm, near).max())      # 안쪽이 +
                else: dmax = -float(trimesh.proximity.closest_point(pm, near)[1].min()) + 0.3
                if dmax > 0.05: hits.append((sn, ln, pn, round(dmax, 1)))
                else: worst.append((round(-dmax, 1), sn, ln, pn))
    worst.sort(); tip = arm.tip(q)[:3, 3] * 1000
    say(f'[{name}] 팔 바닥판 높이 {h:.0f}: 손끝 x {P.ARM_X + tip[0]:.0f} mm, 높이 {h + 2.4 + tip[2]:.0f} mm, 팔 가장 낮은 곳 z {minz:.0f} mm, 겹침 {len(hits)}건')
    for hrow in hits[:8]: say('    겹침:', hrow)
    for w in worst[:2]: say('    가장 가까운 틈:', w)
    return hits
table = trimesh.creation.box(extents=[600, 900, 30]); table.apply_translation([122.5 + 300, 0, 735])   # 식탁 윗면 750
total = 0
say('=== 1) 팔과 우리 부품 겹침 (전선·덮개 포함)')
FOLD_H = P.H_LOW
for n, (h, q, _) in POSES.items():
    if '접음' in n: h = FOLD_H
    total += len(check(n, h, q, [('식탁 상판', table)] if '식탁' in n else []))
say('--- 접은 채 맨 아래에서 맨 위까지')
for h in np.linspace(FOLD_H, P.H_HIGH, 6): total += len(check('접음', h, FOLD))
say('--- 충전대에 들어간 자세(팔 접음, 맨 아래)')
total += len(check('충전', FOLD_H, FOLD, dock=True))
say('전체 겹침 건수', total)

say(''); say('=== 2) 바닥 줍기 자세에서 어깨를 좌우로 돌릴 때: 팔에서 고정 부품(바퀴·흙받기·틀·충전 코)까지 가장 가까운 틈')
fx = [(idx[fn]['name'], m) for fn, m in parts.items() if idx[fn]['group'] == 'fixed']
big = [(n, cKDTree(np.vstack([m.sample(max(2000, int(m.area / 6))), m.vertices]))) for n, m in fx if m.bounds[1, 0] > -120 and m.bounds[0, 2] < 320]
qf = POSES['바닥 줍기(내림)'][1]; rows = []
for pan in np.round(np.arange(-1.0, 1.001, 0.1), 2):
    q = dict(qf); q['shoulder_pan'] = float(pan); best = (1e9, '')
    A = np.vstack([spts(lm, 1500) for lm in arm_links(P.H_LOW, q, 1).values()]); tip = arm.tip(q)[:3, 3] * 1000
    for n, kd in big:
        d = kd.query(A)[0].min()
        if d < best[0]: best = (d, n)
    rows.append((pan, best[0], best[1], P.ARM_Y + tip[1], P.ARM_X + tip[0]))
for pan, d, n, ty, tx in rows: say(f'  왼팔 어깨 {np.degrees(pan):+4.0f}° : 손끝 y {ty:+5.0f} x {tx:4.0f} | 가장 가까운 틈 {d:5.1f} mm ({n})')
ok = [np.degrees(r[0]) for r in rows if r[1] >= 10.0]
say(f'  틈 10 mm 이상인 범위(왼팔): {min(ok):+.0f}° ~ {max(ok):+.0f}°. 오른팔은 좌우가 뒤집힌 같은 값이다.')

say(''); say('=== 3) 두 팔끼리 가장 가까운 틈 (왼팔 어깨 각 a, 오른팔 어깨 각 b)')
def armpts(h, q, s): return np.vstack([spts(lm, 1500) for lm in arm_links(h, q, s).values()])
for pname in ('바닥 줍기(내림)', '식탁 잡기(올림)', '맨 위·양팔 뻗음'):
    h, q0, _ = POSES[pname]; say(f'  [{pname}]'); angs = np.round(np.arange(-1.0, 1.001, 0.25), 2); Lp = {}; Rp = {}
    for a in angs:
        q = dict(q0); q['shoulder_pan'] = float(a); Lp[a] = armpts(h, q, 1); Rp[a] = cKDTree(armpts(h, q, -1))
    say('     b→   ' + ' '.join(f'{np.degrees(b):+5.0f}' for b in angs))
    lim = []
    for a in angs:
        g = [Rp[b].query(Lp[a])[0].min() for b in angs]; lim.append(g)
        say(f'   a {np.degrees(a):+4.0f}° ' + ' '.join(f'{v:5.0f}' for v in g))
    G = np.array(lim); bad = [(np.degrees(angs[i]), np.degrees(angs[j])) for i in range(len(angs)) for j in range(len(angs)) if G[i, j] < 15]
    say(f'     틈 15 mm 미만 조합 {len(bad)}개' + (': ' + ', '.join(f'({a:+.0f},{b:+.0f})' for a, b in bad[:12]) if bad else ''))
say('접은 자세끼리: ' + f"{cKDTree(armpts(P.H_LOW, FOLD, -1)).query(armpts(P.H_LOW, FOLD, 1))[0].min():.0f} mm")
open(os.path.join(OUT, '겹침검사_팔.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
