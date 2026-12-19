"""실제 SO-101 메시(URDF)로 하는 검사와 카메라 시야 검사. 실행: python -X utf8 arm_check.py -> out/검사_팔.txt, out/검사_시야.txt
1) 자세마다 팔과 모든 부품(전선·체인 포함)의 겹침·가장 좁은 틈  2) 접은 채 승강 전 범위  3) 바닥 줍기에서 어깨 회전 허용 범위
4) 두 팔 사이 틈  5) 바구니에 넣는 자세 찾기  6) 카메라에서 손끝이 보이는가(각도와 가림)"""
import sys, os, json, math, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from so101 import SO101
import poses as PZ
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
idx = json.load(open(os.path.join(OUT, 'stl', 'index.json'), encoding='utf-8'))
parts = {fn: trimesh.load(os.path.join(OUT, 'stl', fn), force='mesh') for fn in idx}
arm = SO101(); rng = np.random.default_rng(0); LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s)
def scene(h, dock=False, acc=True, skip=()):
    res = []; hs = sorted(set(v['h'] for v in idx.values() if v['group'] == 'flex')); hf = min(hs, key=lambda x: abs(x - h))
    for fn, m in parts.items():
        g = idx[fn]['group']
        if (g == 'dock' and not dock) or (g == 'acc' and not acc) or (g == 'flex' and idx[fn]['h'] != hf) or any(k in idx[fn]['name'] for k in skip): continue
        m2 = m.copy()
        if g in ('carriage', 'camera'): m2.apply_translation([0, 0, h])
        res.append((idx[fn]['name'], m2))
    return res
def links(h, q, s):
    T = np.eye(4); T[:3, 3] = [PZ.ARM_X, s * PZ.ARM_Y, h + 2.4]
    q = dict(q)
    if s < 0 and 'shoulder_pan' in q: q['shoulder_pan'] = -q['shoulder_pan']
    return arm.posed_mesh(q, T, per_link=True)
def spts(m, n=1500): return np.vstack([m.vertices[rng.choice(len(m.vertices), min(n, len(m.vertices)), replace=False)], m.sample(n)])
def clear(h, ql, qr, sc, floor=True):
    """(겹친 목록, 가장 좁은 틈 mm, 그 짝, 가장 낮은 점)"""
    hits = []; best = (1e9, '', ''); minz = 1e9; L = {}
    for s, sn, q in ((1, '왼팔', ql), (-1, '오른팔', qr)):
        for ln, lm in links(h, q, s).items():
            if ln == 'base': continue
            pts = spts(lm); L[(sn, ln)] = pts; minz = min(minz, lm.bounds[0, 2])
            for pn, pm in sc:
                if pn.startswith('팔 받침') or '팔 서보 선' in pn: continue
                b = pm.bounds
                near = pts[((pts > b[0] - 12) & (pts < b[1] + 12)).all(1)]
                if not len(near): continue
                if pm.is_watertight: d = -float(trimesh.proximity.signed_distance(pm, near).max())
                else: d = float(trimesh.proximity.closest_point(pm, near)[1].min()) - 0.3
                if d < -0.05: hits.append((sn, ln, pn, round(-d, 1)))
                if d < best[0]: best = (round(d, 1), sn + ' ' + ln, pn)
    from scipy.spatial import cKDTree
    A = np.vstack([v for (sn, ln), v in L.items() if sn == '왼팔']); B = np.vstack([v for (sn, ln), v in L.items() if sn == '오른팔'])
    aa = float(cKDTree(A).query(B)[0].min())
    return hits, best, minz, aa
def report(name, h, ql, qr, dock=False, skip=()):
    hits, best, minz, aa = clear(h, ql, qr, scene(h, dock, skip=skip))
    say(f'[{name}] 높이 {h:.0f}: 겹침 {len(hits)} 건, 부품까지 가장 좁은 틈 {best[0]} mm ({best[1]} <-> {best[2]}), 팔의 가장 낮은 점 z {minz:.0f}, 두 팔 사이 {aa:.0f} mm')
    for x in hits[:6]: say('    겹침:', x)
    return len(hits)

if __name__ == '__main__':
    tot = 0
    say('== 1. 자세마다 팔과 부품 ==')
    for n, (h, ql, qr, kg, tilt) in PZ.POSES.items(): tot += report(n, h, ql, qr)
    tot += report('충전대에 들어간 채(접음)', PZ.H_LOW, PZ.FOLD, PZ.FOLD, dock=True)
    say('== 2. 접은 채 승강 전 범위 ==')
    for h in (200, 355, 510, 665, 820): tot += report('접음', float(h), PZ.FOLD, PZ.FOLD)
    say('== 3. 바닥 줍기에서 두 팔을 함께 어깨 회전(바깥쪽 +, 안쪽 -) ==')
    sc = scene(PZ.H_LOW); ok = []
    for deg in range(-60, 61, 10):
        q = dict(PZ.Q_FLOOR); q['shoulder_pan'] = -math.radians(deg)
        hits, best, minz, aa = clear(PZ.H_LOW, q, q, sc)
        good = not hits and aa > 15
        ok.append((deg, good)); say(f'  바깥쪽으로 {deg:+d}도: 겹침 {len(hits)}, 부품 틈 {best[0]} ({best[2]}), 두 팔 사이 {aa:.0f}' + ('' if good else '  <- 못 씀'))
    say('  쓸 수 있는 범위:', [d for d, g in ok if g])
    say('== 4. 바구니에 넣기(등 뒤 바구니 위로 손을 가져감) ==')
    best = None; sc_b = {}; cands = []
    for h in (300.0, 400.0, 500.0):
        sc_b[h] = scene(h)
        for pan in np.radians([0, -15, -30, -45, -60, -80, -100]):       # 바깥쪽으로 돌림
            for sl in np.linspace(-1.75, -0.3, 9):
                for el in np.linspace(-1.69, 1.2, 10):
                    for wf in (-1.2, -0.4, 0.4, 1.2):
                        q = {'shoulder_pan': pan, 'shoulder_lift': sl, 'elbow_flex': el, 'wrist_flex': wf, 'gripper': 0.3}
                        T = np.eye(4); T[:3, 3] = [PZ.ARM_X, PZ.ARM_Y, h + 2.4]; tp = T[:3, 3] + arm.tip(q)[:3, 3] * 1000
                        if not (-100 < tp[0] < 105 and 40 < tp[1] < 175 and 365 < tp[2] < 520): continue
                        cands.append((tp[2], h, q, tp))
    cands.sort(key=lambda c: c[0]); tried = 0
    for c in cands[::max(1, len(cands) // 80)]:
        tried += 1; hits, bb, minz, aa = clear(c[1], c[2], PZ.FOLD, sc_b[c[1]])
        if not hits and bb[0] > 3: best = c; break
    say(f'  손끝이 바구니 위에 오는 자세 후보 {len(cands)} 개 중 {tried} 개를 실제 형상으로 검사')
    if best is None: say('  겹치지 않는 자세를 못 찾음')
    else:
        cand = best; z, h, q, tp = cand
        hits, bb, minz, aa = clear(h, q, PZ.FOLD, sc_b[h])
        say(f'  찾은 자세: 높이 {h:.0f}, 관절 { {k: round(float(v), 2) for k, v in q.items()} }, 손끝 ({tp[0]:.0f}, {tp[1]:.0f}, {tp[2]:.0f}) (바구니 안쪽 x -117~125, y ±192, 윗면 z 360)')
        say(f'  이 자세의 겹침 {len(hits)} 건, 가장 좁은 틈 {bb[0]} mm ({bb[1]} <-> {bb[2]})'); [say('    겹침:', x) for x in hits[:5]]
        json.dump(dict(h=h, q={k: float(v) for k, v in q.items()}), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_basket.json'), 'w')); tot += len(hits)
    say(f'팔 겹침 합계 {tot}')
    open(os.path.join(OUT, '검사_팔.txt'), 'w', encoding='utf-8').write('\n'.join(LOG)); LOG.clear()
    # ---- 카메라 시야 ----
    say('카메라 시야 검사. D435: 컬러 69 x 42 도(위아래 ±21), 깊이 87 x 58 도(위아래 ±29). 끄덕임 범위 위 20 ~ 아래 75 도.')
    say('가림 = 카메라에서 손끝으로 그은 직선이 우리 부품이나 팔(손 제외)에 막히는가')
    for n, (h, ql, qr, kg, tilt) in PZ.POSES.items():
        cam = np.array([PZ.CAM_X + 12.0, 0.0, h + PZ.CAM_UP]); sc = scene(h, skip=('D435', '카메라 요람'))
        for s, sn, q in ((1, '왼손', ql), (-1, '오른손', qr)):
            T = np.eye(4); T[:3, 3] = [PZ.ARM_X, s * PZ.ARM_Y, h + 2.4]; tp = T[:3, 3] + arm.tip(q)[:3, 3] * 1000
            v = tp - cam; dist = np.linalg.norm(v); down = math.degrees(math.atan2(-v[2], math.hypot(v[0], v[1]))); side = math.degrees(math.atan2(v[1], v[0]))
            need = (max(-20.0, down - 21), min(75.0, down + 21))
            blk = []
            for pn, pm in sc + [(sn2 + ' ' + ln, lm) for s2, sn2, q2 in ((1, '왼팔', ql), (-1, '오른팔', qr)) for ln, lm in links(h, q2, s2).items() if not any(k in ln for k in ('gripper', 'jaw', 'wrist', 'base'))]:
                try:
                    loc = pm.ray.intersects_location([cam], [v / dist])[0]
                    if len(loc) and np.min(np.linalg.norm(loc - cam, axis=1)) < dist - 25: blk.append(pn)
                except Exception: pass
            say(f'  [{n}] {sn}: 카메라에서 {dist:.0f} mm, 수평 아래 {down:.1f} 도, 옆 {side:+.1f} 도 -> 컬러에 담기는 끄덕임 {need[0]:.0f} ~ {need[1]:.0f} 도 ({"범위 안" if need[0] <= need[1] else "범위 밖"}), 옆 시야 {"안" if abs(side) < 34.5 else "밖(컬러)" if abs(side) < 43.5 else "밖"}; 가림: {sorted(set(blk)) or "없음"}')
    for h, tilt in ((PZ.H_LOW, 25.0), (PZ.H_LOW, 45.0), (PZ.H_HIGH, 45.0)):
        z = h + PZ.CAM_UP; x0 = PZ.CAM_X + 12; near = x0 + z / math.tan(math.radians(min(89.9, tilt + 29))); far = x0 + z / math.tan(math.radians(tilt - 29)) if tilt > 29 else float('inf')
        say(f'  이동 중 바닥(높이 {h:.0f}, 숙임 {tilt:.0f}): 깊이 영상이 바닥을 보는 범위 = 범퍼 앞 {near - PZ.XN:.0f} mm 부터 {"먼 곳까지(수평선 포함)" if far == float("inf") else f"{far - PZ.XN:.0f} mm 까지"}')
    open(os.path.join(OUT, '검사_시야.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
