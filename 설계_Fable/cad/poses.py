"""보여 주고 검사할 자세. 이름 -> (팔 바닥판 높이 mm, 관절 각도 rad, 손마다 든 무게 kg)"""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P
from so101 import SO101
_a = SO101()
def solve(h, x_fwd, z_world, down_deg):
    """손끝이 팔 바닥판 원점 앞 x_fwd, 세계 높이 z_world, 접근 방향이 수직에서 down_deg 인 자세를 찾는다"""
    from scipy.optimize import minimize
    tgt = np.array([x_fwd / 1000, (z_world - h) / 1000]); d = np.radians(down_deg); dirv = np.array([np.sin(d), -np.cos(d)])
    def cost(v):
        T = _a.tip({'shoulder_lift': v[0], 'elbow_flex': v[1], 'wrist_flex': v[2]})
        return 1e3 * np.sum((T[[0, 2], 3] - tgt) ** 2) + 0.05 * np.sum((T[[0, 2], 2] - dirv) ** 2)
    best = None
    for s0 in np.linspace(-1.5, 1.5, 6):
        for e0 in np.linspace(-1.5, 1.5, 6):
            r = minimize(cost, [s0, e0, 0.5], bounds=[_a.lim['shoulder_lift'], _a.lim['elbow_flex'], _a.lim['wrist_flex']])
            if best is None or r.fun < best.fun: best = r
    return {'shoulder_lift': best.x[0], 'elbow_flex': best.x[1], 'wrist_flex': best.x[2], 'gripper': 0.6}, best.fun
FOLD = {'shoulder_lift': -1.74, 'elbow_flex': 1.0, 'wrist_flex': -1.65, 'gripper': 0.0}   # 여러 자세 중 앞으로 가장 덜 나오는 접음(팔 원점 앞 89 mm)
STRETCH = {'shoulder_lift': 0.0, 'elbow_flex': 0.0, 'wrist_flex': 0.0, 'gripper': 0.6}
Q_FLOOR, _e1 = solve(P.H_LOW, 230, 15, 10)
Q_TABLE, _e2 = solve(P.H_HIGH - 80, 330, 800, 40)     # 식탁 750 위 50 mm
POSES = {
    '주행(내림·접음)': (P.H_LOW, FOLD, 0.0),
    '바닥 줍기(내림)': (P.H_LOW, Q_FLOOR, 0.15),
    '식탁 잡기(올림)': (P.H_HIGH - 80, Q_TABLE, 0.15),
    '맨 위·양팔 뻗음': (P.H_HIGH, STRETCH, 0.15),
    '맨 위·뻗음·0.5 kg 씩': (P.H_HIGH, STRETCH, 0.5),
}
if __name__ == '__main__':
    for n, (h, q, _) in POSES.items():
        T = _a.tip(q); print(n, 'h', h, {k: round(float(v), 2) for k, v in q.items()}, '손끝 x(축 기준)', round(P.ARM_X + T[0, 3] * 1000), 'z', round(h + T[2, 3] * 1000), '접근방향', np.round(T[[0, 2], 2], 2))
    print('풀이 오차', _e1, _e2)
