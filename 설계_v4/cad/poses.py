"""v4 에서 보여 주고 검사하는 자세. 이름 -> (팔 바닥판 높이 mm, 왼팔 관절 rad, 오른팔 관절 rad, 손마다 든 무게 kg, 카메라 숙임 도)"""
import numpy as np, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from so101 import SO101
H_LOW, H_HIGH, ARM_X, ARM_Y, XN, CAM_X, CAM_UP = 200.0, 820.0, 289.86, 148.0, 398.0, 318.0, 250.0
_a = SO101()
def solve(h, x_fwd, z_world, down_deg, w=0.05):
    """손끝이 팔 원점 앞 x_fwd, 세계 높이 z_world, 접근 방향이 수직에서 down_deg 기운 자세"""
    from scipy.optimize import minimize
    tgt = np.array([x_fwd / 1000, (z_world - h - 2.4) / 1000]); d = np.radians(down_deg); dirv = np.array([np.sin(d), -np.cos(d)])
    def cost(v):
        T = _a.tip({'shoulder_lift': v[0], 'elbow_flex': v[1], 'wrist_flex': v[2]})
        return 1e3 * np.sum((T[[0, 2], 3] - tgt) ** 2) + w * np.sum((T[[0, 2], 2] - dirv) ** 2)
    best = None
    for s0 in np.linspace(-1.5, 1.5, 6):
        for e0 in np.linspace(-1.5, 1.5, 6):
            r = minimize(cost, [s0, e0, 0.5], bounds=[_a.lim['shoulder_lift'], _a.lim['elbow_flex'], _a.lim['wrist_flex']])
            if best is None or r.fun < best.fun: best = r
    return {'shoulder_lift': float(best.x[0]), 'elbow_flex': float(best.x[1]), 'wrist_flex': float(best.x[2]), 'gripper': 0.6}, float(best.fun)
FOLD = {'shoulder_lift': -1.66, 'elbow_flex': 1.0, 'wrist_flex': -1.65, 'gripper': 0.0}
STRETCH = {'shoulder_lift': 0.0, 'elbow_flex': 0.0, 'wrist_flex': 0.0, 'gripper': 0.6}
_c = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_poses.json')
if os.path.exists(_c): Q = json.load(open(_c))
else:
    Q = {'floor': solve(H_LOW, 300, 15, 20), 'table': solve(740, 330, 800, 40), 'sink': solve(H_HIGH, 350, 950, 70)}
    json.dump(Q, open(_c, 'w'))
Q_FLOOR, Q_TABLE, Q_SINK = Q['floor'][0], Q['table'][0], Q['sink'][0]
POSES = {
    '주행(내림·접음)': (H_LOW, FOLD, FOLD, 0.0, 25.0),
    '바닥 줍기(내림)': (H_LOW, Q_FLOOR, Q_FLOOR, 0.15, 56.0),
    '식탁 잡기': (740.0, Q_TABLE, Q_TABLE, 0.15, 31.0),
    '싱크대(조리대 900) 잡기': (H_HIGH, Q_SINK, Q_SINK, 0.15, 19.0),
    '맨 위·양팔 뻗음·0.5 kg 씩': (H_HIGH, STRETCH, STRETCH, 0.5, 0.0),
}
if __name__ == '__main__':
    for n, (h, q, _, _, _) in POSES.items():
        T = _a.tip(q); print(n, 'h', h, {k: round(float(v), 2) for k, v in q.items()}, '손끝 x', round(ARM_X + T[0, 3] * 1000), '(범퍼 앞', round(ARM_X + T[0, 3] * 1000 - XN), ') z', round(h + 2.4 + T[2, 3] * 1000), '방향', np.round(T[[0, 2], 2], 2))
    print('풀이 오차', {k: round(v[1], 5) for k, v in Q.items()})
