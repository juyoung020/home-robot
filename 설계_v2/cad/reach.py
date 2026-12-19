"""닿는 범위: 팔 바닥판 높이 h 마다 바닥·식탁·싱크대에 손끝이 닿는 앞뒤 범위. 실행: python -I reach.py"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from so101 import SO101
a = SO101(); n = 41
G = [np.linspace(*a.lim[k], n) for k in ('shoulder_lift', 'elbow_flex', 'wrist_flex')]
rows = []
for s in G[0]:
    for e in G[1]:
        for w in G[2]:
            fk = a.fk({'shoulder_lift': s, 'elbow_flex': e, 'wrist_flex': w})
            T = fk['gripper_frame_link']; low = min(fk[k][2, 3] for k in ('lower_arm_link', 'wrist_link', 'gripper_link'))
            rows.append((T[0, 3], T[2, 3], T[2, 2], T[0, 2], low, fk['wrist_link'][0, 3]))
R = np.array(rows) * [1000, 1000, 1, 1, 1000, 1000]   # x, z, 접근방향 z성분, x성분, 가장 낮은 관절 z, 손목 x
print('앞으로 가장 멀리', round(R[:, 0].max()), 'mm (바닥판 원점 기준), 아래로 가장 깊이', round(R[:, 1].min()), 'mm')
def span(h, ztip, cone, floor):
    z = R[:, 1] + h
    ok = (abs(z - ztip) < 12) & (-R[:, 2] > np.cos(np.radians(cone))) & (R[:, 4] + h > floor + 25) & (R[:, 0] > 80)
    return (R[ok, 0].min(), R[ok, 0].max()) if ok.any() else None
for name, ztip, cone, floor in (('바닥(손끝 15 mm, 위에서 35도 안)', 15, 35, 0), ('식탁 750 위 50 (위에서 60도 안)', 800, 60, 750), ('식탁 750 위 50 (옆에서도 됨)', 800, 100, 750), ('싱크대 870 위 50 (옆에서도 됨)', 920, 100, 870)):
    print(name)
    for h in range(100, 1001, 50):
        r = span(h, ztip, cone, floor)
        if r: print(f'   바닥판 높이 {h} mm: 바닥판 원점 앞 {r[0]:.0f}~{r[1]:.0f} mm')
