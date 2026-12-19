"""카메라를 어디에 달까: 팔 바닥판 위 높이 u 를 바꿔 가며 실제 팔 메시로 비교. 실행: python -X utf8 cam_study.py -> out/검사_카메라위치.txt
A = 어깨 가로축 가운데(가슴 앞면 아래, u 10), B = 짧은 목(u 200~250), C = 높은 머리(u 300~415)
보는 것: 손끝까지 거리(D435 최소 깊이 거리 280 mm), 손끝을 화면 가운데에 두는 끄덕임 각, 작업면(바닥·식탁·조리대)을 내려다보는 각,
집은 물건(손끝 둘레 40 mm 상자의 점 27개)과 물건 둘레 작업면(손끝 앞뒤좌우 60 mm 점 25개)이 팔·가슴에 가려지지 않고 보이는 비율"""
import sys, os, json, math, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arm_check as AC, poses as PZ
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s)
def vis(cam, pts, occ):
    d = pts - cam; n = np.linalg.norm(d, axis=1); ok = np.ones(len(pts), bool)
    for m in occ:
        loc, ir, _ = m.ray.intersects_location(np.repeat([cam], len(pts), 0), d / n[:, None])
        for p, i in zip(loc, ir):
            if np.linalg.norm(p - cam) < n[i] - 8: ok[i] = False
    return ok.mean()
CASES = [('바닥 줍기', PZ.H_LOW, PZ.Q_FLOOR, 0.0), ('식탁 750', 740.0, PZ.Q_TABLE, 750.0), ('조리대 900', PZ.H_HIGH, PZ.Q_SINK, 900.0)]
g = np.array([-20.0, 0.0, 20.0]); OBJ = np.array([[x, y, z] for x in g for y in g for z in g]); s5 = np.linspace(-60, 60, 5)
say('u = 카메라 축이 팔 바닥판 밑면보다 높은 거리(mm). 카메라 x: u 10 은 가슴 앞(352), 나머지는 목 앞(330). 끄덕임 범위 -20 ~ 75 도.')
res = {}
for u in (10, 200, 250, 300, 350, 415):
    cx = 352.0 if u < 50 else 330.0; row = []
    for name, h, q, surf in CASES:
        cam = np.array([cx, 0.0, h + u]); base = np.array([PZ.ARM_X, PZ.ARM_Y, h + 2.4]); tp = base + AC.arm.tip(q)[:3, 3] * 1000
        occ = [m for s in (1, -1) for ln, m in AC.links(h, q, s).items()]
        occ += [m for n, m in AC.scene(h, acc=False, skip=('D435', '요람', '머리', '끄덕임', '목 기둥', 'USB 3', '서보 선')) if '가슴' in n or '어깨 막대' in n or '팔 받침' in n or '앞코' in n]
        v = tp - cam; dist = float(np.linalg.norm(v)); down = math.degrees(math.atan2(-v[2], math.hypot(v[0], v[1]))); side = abs(math.degrees(math.atan2(v[1], v[0])))
        graze = math.degrees(math.atan2(cam[2] - surf, math.hypot(tp[0] - cam[0], tp[1])))
        fo = vis(cam, tp + OBJ, occ); SURF = np.array([[tp[0] + a, tp[1] + b, surf + 2] for a in s5 for b in s5]); fs = vis(cam, SURF, occ)
        ok = dist >= 280 and -20 <= down <= 75 and side < 34.5 and graze >= 25 and fo >= 0.5
        row.append(ok)
        say(f'  u {u:3d} | {name}: 카메라 높이 {cam[2]:.0f}, 손끝까지 {dist:.0f} mm{"" if dist >= 280 else "(너무 가까움)"}, 끄덕임 {down:.0f}도{"" if -20 <= down <= 75 else "(범위 밖)"}, 옆 {side:.0f}도{"" if side < 34.5 else "(컬러 밖)"}, 작업면을 보는 각 {graze:.0f}도, 물건 보임 {fo * 100:.0f} %, 둘레 작업면 보임 {fs * 100:.0f} % -> {"됨" if ok else "안 됨"}')
    z0 = PZ.H_LOW + u; near = cx + z0 / math.tan(math.radians(74)) - PZ.XN
    occ = [m for s in (1, -1) for ln, m in AC.links(PZ.H_LOW, PZ.FOLD, s).items()]
    FL = np.array([[cx + a, b, 0.0] for a in (600, 1000, 1500) for b in (-400, -200, 0, 200, 400)]); ff = vis(np.array([cx, 0.0, z0]), FL, occ)
    say(f'  u {u:3d} | 이동(내림·접음): 카메라 높이 {z0:.0f}, 45도 숙이면 범퍼 앞 {max(0, near):.0f} mm 부터 바닥이 보임, 앞 바닥(0.6~1.5 m, 좌우 ±0.4 m) 보임 {ff * 100:.0f} %; 세 작업 모두 {"됨" if all(row) else "안 됨"}; 전체 높이(맨 아래) {z0 + 25:.0f} mm')
    res[u] = all(row)
say('판정 기준: 손끝까지 280 mm 이상, 끄덕임 범위 안, 컬러 옆 시야(±34.5도) 안, 작업면을 25도 이상 내려다봄, 집은 물건이 절반 이상 보임.')
say('조건을 다 채우는 가장 낮은 u:', min([u for u, v in res.items() if v], default='없음'))
open(os.path.join(AC.OUT, '검사_카메라위치.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
