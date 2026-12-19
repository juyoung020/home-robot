# 팔(SO-101 실제 형상)이 바닥을 집거나 접었을 때 차체에 닿는지 본다. 솔리드웍스 없이 돈다.
# 실행: "~\cad\.venv\Scripts\python.exe" -X utf8 check_arm.py   -> ../out/검사_팔.txt, ../out/팔_자세.json
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', '설계_v4', 'cad')); sys.path.insert(0, HERE)
from so101 import SO101
import poses as PV
from dims import *
arm = SO101(); out = []; keep = {}          # keep: 장면 그림에 쓸 자세(이름 -> 높이, 관절). make_arm_mesh.py 장면 이 읽는다
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); out.append(s)
def pts(q, h):
    T = np.eye(4); T[:3, 3] = (ARM_X, ARM_Y, h + 2.4)
    parts = arm.posed_mesh(q, T, per_link=True)
    return {n: np.vstack([m.vertices, m.sample(4000)]) for n, m in parts.items() if n != 'base_link'}
def dbox(p, b):
    """점들에서 상자(x0,x1,y0,y1,z0,z1)까지 가장 가까운 거리(안에 들어가면 음수)"""
    lo = np.array(b[0::2]); hi = np.array(b[1::2]); d = np.maximum(np.maximum(lo - p, p - hi), 0)
    out_d = np.linalg.norm(d, axis=1); inside = np.all((p >= lo) & (p <= hi), axis=1)
    if inside.any(): return -float(np.min(np.minimum(p - lo, hi - p)[inside].min(axis=1)))
    return float(out_d.min())
# 차체 쪽 상자(로봇 좌표). 캐스터는 어느 쪽으로 돌든 지나가는 원통을 상자로 감쌌다
OBS = {'앞 가로대': (FB_X[0], FB_X[1], -FB_Y, FB_Y, ZB, ZT),
       '캐스터가 도는 자리': (CAS_X - CAS_OFF - CAS_D / 2, CAS_X + CAS_OFF + CAS_D / 2, CAS_Y - 88, CAS_Y + 88, 0, 105),
       '범퍼': BUMP, '기둥·레일·블록': (UP_X[0], BLK_X[1], UP_Y - 14, UP_Y + 14, ZT, UP_Z[1]),
       '바닥': (-1000, 2000, -1000, 1000, -50, 0)}
def report(name, q, h, extra=None):
    pp = pts(q, h); res = {}
    obs = dict(OBS); obs.update(extra or {})
    for on, b in obs.items(): res[on] = min(dbox(p, b) for p in pp.values())
    zmin = min(p[:, 2].min() for p in pp.values()); xmax = max(p[:, 0].max() for p in pp.values())
    P(f'  {name}: 가장 낮은 점 z {zmin:.0f}, 가장 앞 x {xmax:.0f} | 틈 ' + ', '.join(f'{k} {v:.0f}' for k, v in res.items()))
    return res
P(f'팔 원점 x {ARM_X:.1f}, y ±{ARM_Y:.0f}. 앞 가로대 앞면 x {FB_X[1]:.0f}, 범퍼 앞면 x {BUMP[1]:.0f}, 캐스터가 앞으로 돌았을 때 앞끝 x {CAS_X + CAS_OFF + CAS_D / 2:.0f}')
P('== 바닥 줍기 (맨 아래 h %g, 손끝 높이 15, 수직에서 20도 기울여 접근) ==' % H_LOW)
ok_range = []
for xf in (140, 170, 200, 230, 260, 290, 300, 320):
    q, err = PV.solve(H_LOW, xf, 15, 20)
    T = arm.tip(q); tx = ARM_X + T[0, 3] * 1000; tz = H_LOW + 2.4 + T[2, 3] * 1000
    P(f' 팔 원점 앞 {xf} (로봇 x {ARM_X + xf:.0f}, 범퍼 앞 {ARM_X + xf - BUMP[1]:.0f}): 풀이 오차 {err:.4f}, 손끝 x {tx:.0f} z {tz:.0f}')
    r = report('틈', q, H_LOW)
    if xf == 260: keep['바닥 줍기'] = (H_LOW, q)
    if err < 1e-3 and min(v for k, v in r.items() if k != '바닥') > 8 and r['바닥'] > 3: ok_range.append(xf)
P(' 닿지 않고 집히는 거리(팔 원점 앞):', ok_range, '-> 범퍼 앞', [round(ARM_X + x - BUMP[1]) for x in ok_range])
P('== 접은 자세 ==')
for h in (H_LOW, H_HIGH): report(f'접음 h {h:g}', PV.FOLD, h, {'이동판': (PL_X[0], PL_X[1], -PL_Y, PL_Y, h + PL_Z[0], h + PL_Z[1]), '카메라 머리': (MAST_X[0] - 4, CAM_X + 37, -54, 90, h + MAST_Z[1] - 35, h + CAM_Z + 13),
    '서보 보드': (BRD_BOX[0], BRD_BOX[1], BRD_BOX[2], BRD_BOX[3], h + BRD_BOX[4], h + BRD_BOX[5]), 'USB 허브': (HUB_BOX[0], HUB_BOX[1], HUB_BOX[2], HUB_BOX[3], h + HUB_BOX[4], h + HUB_BOX[5]),
    '위 끝 스위치': SWT_ARM, '체인 팔(오른팔 쪽, 좌우를 뒤집어 봄)': (CHAIN_X[0] - 4, PL_X[0], -CHAIN_ARM_Y[2], -CHAIN_ARM_Y[0], h + CHAIN_ARM[0], h + CHAIN_ARM[2])})
P('== 식탁(740 -> 손끝 800)·싱크대(맨 위 -> 손끝 950)·뻗음 ==')
for nm, h, q in (('식탁', 740.0, PV.solve(740, 330, 800, 40)[0]), ('싱크대', H_HIGH, PV.solve(H_HIGH, 350, 950, 70)[0]), ('맨 위 뻗음', H_HIGH, PV.STRETCH)):
    keep[nm] = (h, q); T = arm.tip(q); P(f' {nm}: 손끝 x {ARM_X + T[0, 3] * 1000:.0f} (범퍼 앞 {ARM_X + T[0, 3] * 1000 - BUMP[1]:.0f}) z {h + 2.4 + T[2, 3] * 1000:.0f}'); report('틈', q, h)
P('== 뒤 바구니에 넣기 (팔을 어깨 뒤로 넘김. 관절 범위 안에서 무작위 2만 자세, 손끝이 바구니 입구 안쪽 25 mm·테두리 위 120 mm 안에 드는 것만 메시로 검사) ==')
import json
bk = json.load(open(os.path.join(HERE, '..', 'out', '부품_기록.json'), encoding='utf-8'))['바구니']['bbox']
rng = np.random.default_rng(0); names = list(arm.lim); Q = np.stack([rng.uniform(arm.lim[n][0], arm.lim[n][1], 20000) for n in names], axis=1)
tips = np.array([arm.tip(dict(zip(names, q)))[:3, 3] * 1000 for q in Q])
col = (UP_X[0] - 6, BLK_X[1], -(UP_Y + 14), UP_Y + 14, ZT, UP_Z[1] + 60)          # 기둥·레일·뒤판·머리를 한 덩어리로 본다
walls = [(bk[0], bk[3], bk[1], bk[1] + 3, bk[2], bk[5]), (bk[0], bk[3], bk[4] - 3, bk[4], bk[2], bk[5]), (bk[0], bk[0] + 3, bk[1], bk[4], bk[2], bk[5]), (bk[3] - 3, bk[3], bk[1], bk[4], bk[2], bk[5])]
for h in (H_LOW, 300.0, 400.0, 500.0, 600.0):
    w = tips + np.array([ARM_X, ARM_Y, h + 2.4])
    idx = np.where((w[:, 0] > bk[0] + 25) & (w[:, 0] < bk[3] - 25) & (w[:, 1] > bk[1] + 25) & (w[:, 1] < bk[4] - 25) & (w[:, 2] > bk[2] + 40) & (w[:, 2] < bk[5] + 120))[0]
    best = None
    for i in idx[:40]:
        pp = np.vstack(list(pts(dict(zip(names, Q[i])), h).values()))
        gp = min(dbox(pp, col), min(dbox(pp, b) for b in walls), dbox(pp, (PL_X[0], PL_X[1], -PL_Y, PL_Y, h + PL_Z[0], h + PL_Z[1])),
                 dbox(pp, (CHAIN_X[0] - 4, CHAIN_X[1], -CHAIN_Y[1], -CHAIN_Y[0], 200, max(h + CHAIN_ARM[2], CHAIN_ZF + 10))), dbox(pp, (CHAIN_X[0] - 4, PL_X[0], -CHAIN_ARM_Y[2], -CHAIN_ARM_Y[0], h + CHAIN_ARM[0], h + CHAIN_ARM[2])), dbox(pp, SWT_ARM),
                 dbox(pp, (BRD_BOX[0], BRD_BOX[1], BRD_BOX[2], BRD_BOX[3], h + BRD_BOX[4], h + BRD_BOX[5])))
        if best is None or gp > best[0]: best = (gp, w[i], dict(zip(names, (float(v) for v in Q[i]))))
    P(f'  승강 {h:.0f}: 손끝이 입구에 드는 자세 {len(idx)}개' + (f', 가장 여유 있는 자세의 틈(기둥·바구니 벽·이동판·케이블 체인·체인 팔·위 끝 스위치·서보 보드) {best[0]:.0f} mm, 손끝 x {best[1][0]:.0f} y {best[1][1]:.0f} z {best[1][2]:.0f}' if best else ''))
    if h == H_LOW and best: keep['바구니에 넣기'] = (h, best[2])
json.dump({k: {'h': h, 'q': {a: float(b) for a, b in q.items()}} for k, (h, q) in keep.items()}, open(os.path.join(HERE, '..', 'out', '팔_자세.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, '..', 'out', '검사_팔.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
