# 팔(SO-101 실제 형상)이 바닥을 집거나 접었을 때 차체에 닿는지 본다. 솔리드웍스 없이 돈다.
# 실행: "~\cad\.venv\Scripts\python.exe" -X utf8 check_arm.py   -> ../out/검사_팔.txt
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', '설계_v4', 'cad')); sys.path.insert(0, HERE)
from so101 import SO101
import poses as PV
from dims import *
arm = SO101(); out = []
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
    if err < 1e-3 and min(v for k, v in r.items() if k != '바닥') > 8 and r['바닥'] > 3: ok_range.append(xf)
P(' 닿지 않고 집히는 거리(팔 원점 앞):', ok_range, '-> 범퍼 앞', [round(ARM_X + x - BUMP[1]) for x in ok_range])
P('== 접은 자세 ==')
for h in (H_LOW, H_HIGH): report(f'접음 h {h:g}', PV.FOLD, h, {'이동판': (PL_X[0], PL_X[1], -PL_Y, PL_Y, h + PL_Z[0], h + PL_Z[1]), '카메라 머리': (MAST_X[0] - 4, CAM_X + 37, -54, 90, h + MAST_Z[1] - 35, h + CAM_Z + 13)})
P('== 식탁(740 -> 손끝 800)·싱크대(맨 위 -> 손끝 950)·뻗음 ==')
for nm, h, q in (('식탁', 740.0, PV.solve(740, 330, 800, 40)[0]), ('싱크대', H_HIGH, PV.solve(H_HIGH, 350, 950, 70)[0]), ('맨 위 뻗음', H_HIGH, PV.STRETCH)):
    T = arm.tip(q); P(f' {nm}: 손끝 x {ARM_X + T[0, 3] * 1000:.0f} (범퍼 앞 {ARM_X + T[0, 3] * 1000 - BUMP[1]:.0f}) z {h + 2.4 + T[2, 3] * 1000:.0f}'); report('틈', q, h)
open(os.path.join(HERE, '..', 'out', '검사_팔.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
