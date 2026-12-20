# 팔받침.STL 을 다시 읽어 치수·덩어리·구멍 자리를 재고, 실제 SO-101 메시·2040 막대·볼트와 조립 자세로 놓아 겹침과 공구 자리를 본다.
# 실행: "~\cad\.venv\Scripts\python.exe" -X utf8 seat_check.py
import os, sys, json, math
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '설계_Fable', 'cad'))
import seat_params as P
from so101 import SO101
import poses
out = []
def log(*a): out.append(' '.join(str(x) for x in a))
REF = os.path.join(HERE, '..', 'ref', 'arm', 'SO-ARM100')
seat = trimesh.load(os.path.join(HERE, '팔받침.STL'), force='mesh')
if seat.extents.max() < 1: seat.apply_scale(1000); log('STL 단위가 m 라서 1000 배 함')
log('== 1. STL 다시 읽기')
log('상자', seat.bounds.round(3).tolist(), '기대 [-62,-30,%s]~[62,0,73]' % P.PLATE_REAR + '')
log('덩어리 수', len(seat.split(only_watertight=False)), '| 닫힌 면', seat.is_watertight, '| 삼각형', len(seat.faces))
tw = json.load(open(os.path.join(HERE, 'seat_twin_stages.json')))[-1]
log('부피', round(seat.volume, 1), '쌍둥이', round(tw['vol'], 1), '차', round(seat.volume - tw['vol'], 1), '(STL 은 원을 다각형으로 잘라 조금 다르다)')
def loops(mesh, y):
    s = mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0]); r = []
    for e in s.entities:
        p = s.vertices[e.points][:, [0, 2]]; c = (p.min(0) + p.max(0)) / 2; d = p.max(0) - p.min(0)
        if d.max() < 12: r.append((round(float(c[0]), 2), round(float(c[1]), 2), round(float(d[0]), 2), round(float(d[1]), 2)))
    return sorted(r)
log('통과 구멍(Y=-2 단면) 중심 X,Z · 폭 X,Z:'); [log('  ', l) for l in loops(seat, -2.0)]
log('너트 자리(Y=-8 단면):'); [log('  ', l) for l in loops(seat, -8.0)]
base = trimesh.load(os.path.join(REF, 'STL', 'SO101', 'Individual', 'Base_SO101.stl'), force='mesh')
bh = [l for l in loops(base, 8.0) if abs(l[2] - 5) < 0.1 and abs(l[3] - 6.07) < 0.15]
log('팔 바닥판 원본의 지름 5 구멍(Y=8 단면, 물방울이라 Z 폭이 더 김):'); [log('  ', l) for l in bh]
sh = [l for l in loops(seat, -2.0) if abs(l[2] - P.ARM_HOLE_D) < 0.2]
for b in bh:
    # 물방울 구멍의 둥근 쪽 중심: X 는 상자 중심, Z 는 최소값 + 반지름
    bz = b[1] - b[3] / 2 + b[2] / 2
    d = min(math.hypot(b[0] - s[0], bz - s[1]) for s in sh)
    log('   바닥판 구멍', (b[0], round(bz, 2)), '과 받침 구멍 중심 어긋남', round(d, 3), 'mm')

log('== 2. 조립 자세 겹침 (받침 좌표 = 바닥판 원본 좌표)')
BT = np.array([[0, 1, 0, 0], [0, 0, 1, 2.4], [1, 0, 0, 6.36], [0, 0, 0, 1.0]])   # URDF(x 앞,y 왼,z 위) -> 받침 좌표(X 좌우,Y 위,Z 앞), mm
arm = SO101()
def cyl(x, z, d, y0, y1):
    c = trimesh.creation.cylinder(radius=d / 2, height=y1 - y0, sections=48)
    c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])); c.apply_translation([x, (y0 + y1) / 2, z]); return c
def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box([x1 - x0, y1 - y0, z1 - z0]); b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); return b
from scipy.spatial import cKDTree
def ovl(a, b):
    """두 닫힌 메시의 겹친 부피(mm3)"""
    r = trimesh.boolean.intersection([a, b], engine='manifold'); return 0.0 if r.is_empty else float(r.volume)
_tree = {}
def gap(name, m, pts):
    """링크 표면(촘촘한 점 12 만 개)에서 pts 까지 가장 가까운 거리(mm). 점 간격 탓에 약 0.5 mm 까지는 오차"""
    if name not in _tree: _tree[name] = cKDTree(np.vstack([m.vertices, m.sample(120000)]))
    return float(_tree[name].query(pts)[0].min())
bar = box(-185, 185, -P.T - P.BAR_H, -P.T, P.Z_REAR - P.BAR_W, P.BAR_FRONT)   # 2040 두 줄
log('2040 막대 <-> 받침 겹친 부피', round(ovl(seat, bar), 2), 'mm3')
links = arm.posed_mesh(poses.FOLD, BT, per_link=True)
bl = links['base_link'] if 'base_link' in links else list(links.values())[0]
log('URDF 로 놓은 팔 바닥 링크 상자', bl.bounds.round(2).tolist(), '| 원본 바닥판 상자', base.bounds.round(2).tolist())
log('팔 전체에서 가장 낮은 점 Y:')
for nm, q in (('접음', poses.FOLD), ('뻗음', poses.STRETCH)):
    for pan in (-1.9, -1.0, 0.0, 1.0, 1.9):
        qq = dict(q); qq['shoulder_pan'] = pan
        pm = arm.posed_mesh(qq, BT, per_link=True)
        lowest = min((m.bounds[0][1], n) for n, m in pm.items())
        # 받침 위(판 범위 안)에서 Y<0 인 점
        bad = 0
        for n, m in pm.items():
            v = m.vertices; inside = (np.abs(v[:, 0]) < P.HALF_W) & (v[:, 2] > P.Z_REAR) & (v[:, 2] < P.Z_FRONT) & (v[:, 1] < -0.05) & (v[:, 1] > -P.T - P.BAR_H)
            bad += int(inside.sum())
        log(f'  {nm} 어깨회전 {pan:+.1f} rad: 최저 Y {lowest[0]:.2f} ({lowest[1]}), 받침 속으로 들어간 꼭짓점 {bad}')

log('== 3. 볼트·공구 자리')
for sg in (1, -1):
    for x, z in P.ARM_HOLES:
        tool = cyl(sg * x, z, 8.0, 17.6, 150)          # 드라이버 자루 지름 8 이 내려오는 길
        pts = np.vstack([tool.vertices, tool.sample(4000)])
        r = {k: round(gap(k, m, pts), 1) for k, m in links.items()}
        log(f'  팔 볼트 ({sg * x:+.2f}, {z:+.2f}) 위 드라이버 길(지름 8, 높이 150 까지): 가장 가까운 링크 {min(r, key=r.get)} 틈 {min(r.values())} mm')
    for z in P.SLOT_Z_ALL:
        both = trimesh.util.concatenate([cyl(sg * P.BAR_HOLE_X, z, 10.0, 0.0, 6.0), cyl(sg * P.BAR_HOLE_X, z, 8.0, 6.0, 150)])   # 와셔·머리 + 드라이버 길
        pts = np.vstack([both.vertices, both.sample(5000)])
        r = {k: round(gap(k, m, pts), 1) for k, m in links.items()}
        log(f'  프로파일 볼트 ({sg * P.BAR_HOLE_X:+.1f}, {z:+.1f}) 머리·드라이버 길: 가장 가까운 링크 {min(r, key=r.get)} 틈 {min(r.values())} mm')
log('  (팔 자세 = 접음, 어깨 회전 0. 움직이는 링크가 가리면 어깨를 돌려 비키면 된다)')
HEAD_Y = 16.5      # M4 접시머리(머리 지름 8) 윗면: 접시 자리(지름 5@Y15 -> 10@Y17.5)에서 지름 8 이 되는 높이
L = 25.0
tip = HEAD_Y - L
log(f'팔 볼트 M4x{L:.0f} 접시머리: 머리 윗면 Y {HEAD_Y}, 끝 Y {tip} | 너트(두께 3.2) Y {-P.T + P.NUT_DEPTH - 3.2:.1f}~{-P.T + P.NUT_DEPTH:.1f} | 받침 밑면 Y {-P.T} -> 볼트 끝과 막대 윗면 틈 {tip + P.T:.1f} mm, 너트 위 살 {P.T - P.NUT_DEPTH:.1f} mm')
log(f'프로파일 볼트 M5x16 + 와셔 1: 판 {P.T} 를 지나 홈 속으로 {16 - 1 - P.T:.1f} mm (20 계열 홈 깊이 약 6 은 실물 확인)')
open(os.path.join(HERE, '검사_팔받침.txt'), 'w', encoding='utf-8').write('\n'.join(out))
# 출력 방향 STL: 받침 윗면을 판에 대고(윗면 Y0 -> z0), 리브가 위로
pr = seat.copy(); pr.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]]))
pr.apply_translation([0, 0, -pr.bounds[0][2]]); pr.export(os.path.join(HERE, '팔받침_출력방향.stl'))
print(len(out), '줄 기록, 출력방향 상자', pr.bounds.round(2).tolist())
