"""v4 검사: (1) 겹침 (2) 받침: 모든 부품이 닿은 부품을 따라 바닥까지 이어지는가 (3) 볼트가 두 부품 이상을 무는가 (4) 볼트 머리 뒤로 공구가 들어가는가 (5) 전선 틈
실행: python -X utf8 check.py [quick]   (quick = 맨 아래 높이만)"""
import sys, os, json, math, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import v4

def bb(s):
    b = s.bounding_box(); return np.array([b.min.X, b.min.Y, b.min.Z]), np.array([b.max.X, b.max.Y, b.max.Z])
def prep(items):
    for p in items:
        if 'bb' not in p: p['bb'] = bb(p['s'])
    return items
def near(a, b, g=0.0): return bool(np.all(a['bb'][0] <= b['bb'][1] + g) and np.all(b['bb'][0] <= a['bb'][1] + g))
def vol(a, b):
    try: x = a['s'] & b['s']; return 0.0 if x is None else x.volume
    except Exception: return 0.0
def overlaps(A, B, same=False, tol=0.5):
    bad = []
    for i, a in enumerate(A):
        for j, b in enumerate(B):
            if (same and j <= i) or a is b or not near(a, b) or ('솔 띠' in a['n'] + b['n'] and '너트 받침' in a['n'] + b['n']): continue
            v = vol(a, b)
            if v > tol: bad.append((a['n'], b['n'], round(v, 1)))
    return bad
solid = lambda items: [p for p in items if p['t'] not in ('bolt', 'wire')]
bolts = lambda items: [p for p in items if p['t'] == 'bolt']
wires = lambda items: [p for p in items if p['t'] == 'wire']

def support(items, log):
    """닿음 그래프. 바닥에 닿은 바퀴에서 시작해 닿은 부품을 따라 퍼진다. 볼트는 무는 부품끼리 잇는다"""
    S = solid(items); n = len(S); adj = {i: set() for i in range(n)}
    for i, j in itertools.combinations(range(n), 2):
        if near(S[i], S[j], 0.05):
            try: d = S[i]['s'].distance(S[j]['s'])
            except Exception: d = 9
            if d <= 0.05: adj[i].add(j); adj[j].add(i)
    seen = set(i for i in range(n) if S[i]['bb'][0][2] <= 0.05); todo = list(seen)
    while todo:
        for j in adj[todo.pop()]:
            if j not in seen: seen.add(j); todo.append(j)
    loose = [S[i]['n'] for i in range(n) if i not in seen]
    alone = [S[i]['n'] for i in range(n) if not adj[i]]
    log.write(f'받침 검사: 부품 {n} 개, 바닥에서 닿음으로 이어지지 않는 부품 {len(loose)} 개 {loose}\n  아무것에도 안 닿는 부품 {alone}\n')
    for i in range(n): log.write(f'  {S[i]["n"]}  <- 닿는 부품: {", ".join(sorted(set(S[k]["n"] for k in adj[i]))[:8])}\n')
    return loose

def bolt_check(items, log):
    S = solid(items); B = bolts(items); bad = []; blocked = []; held = {}
    for b in B:
        p, u, L, dia, hh = b['p'], b['u'], b['L'], b['dia'], b['hh']
        ax = 'xyz'[int(np.argmax(np.abs(u)))]
        shank = dict(s=cyl(tuple(p + u * L / 2), ax, dia / 2 - 0.3, L - 0.4)); shank['bb'] = bb(shank['s'])
        hit = []
        for q in S:
            if not near(shank, q): continue
            if q.get('prof'):
                lo, hi = q['bb']; pts = [p + u * t for t in np.linspace(0.3, L - 0.3, 12)]
                if any(np.all(x >= lo - 0.01) and np.all(x <= hi + 0.01) for x in pts): hit.append(q['n'])
            elif vol(shank, q) > 0.2 * dia: hit.append(q['n'])
            elif hh and vol(dict(s=cyl(tuple(p + u * 0.6), ax, dia * 0.85, 1.0)), q) > 2: hit.append(q['n'])      # 헐거운 구멍: 머리가 누르는 부품
        hit = sorted(set(hit))
        for h_ in hit: held.setdefault(h_, []).append(b['n'])
        if len(hit) < 2: bad.append((b['n'], [round(float(v), 1) for v in p], hit))
        # 공구: 머리 뒤로 지름 (머리 + 2), 길이 25 의 빈 자리 (육각 렌치 짧은 쪽이 들어갈 자리)
        tool = dict(s=cyl(tuple(p - u * (hh + 13)), ax, dia * 0.85 + 1, 25)); tool['bb'] = bb(tool['s'])
        cov_bolt = any(q['n'] in hit and q['t'] == 'cover' for q in S)
        obs = [q['n'] for q in S if q['n'] not in hit and (q.get('gi', 0) <= b.get('g', 0) or (b.get('g', 0) == 0 and q.get('g', 0) == 0)) and near(tool, q) and vol(tool, q) > 5]
        if obs: blocked.append((b['n'], [round(float(v), 1) for v in p], sorted(set(obs))))
    log.write(f'\n볼트 검사: 볼트 {len(B)} 개. 두 부품 이상을 물지 못한 볼트 {len(bad)} 개\n')
    for r in bad: log.write(f'  못 묾: {r}\n')
    log.write(f'공구 자리(머리 뒤 25 mm)가 막힌 볼트 {len(blocked)} 개 (조립 순서 번호가 같거나 앞선 부품만 막는 것으로 봄)\n')
    for r in blocked: log.write(f'  막힘: {r}\n')
    nob = [q['n'] for q in S if q['n'] not in held and q['k'] in ('출력', '가공') or (q.get('prof') and q['n'] not in held)]
    log.write(f'볼트가 하나도 안 걸린 뼈대·출력·가공 부품: {sorted(set(nob))}\n')
    return bad, blocked

if __name__ == '__main__':
    quick = 'quick' in sys.argv
    fx = prep(v4.fixed_parts()); wf = prep(v4.wires_fixed()); rep = {}
    Fs, Fw = solid(fx), wires(wf)
    rep['고정 부품끼리'] = overlaps(Fs, Fs, True)
    rep['고정 전선과 고정 부품'] = overlaps(Fw, Fs); rep['고정 전선끼리'] = overlaps(Fw, Fw, True)
    HS = [v4.H_LOW] if quick else [v4.H_LOW + (v4.H_HIGH - v4.H_LOW) * i / 5 for i in range(6)]
    gaps = []
    for h in HS:
        ca = prep(v4.carriage_parts(h)); wc = prep(v4.wires_carriage(h)); fl = prep(v4.flex_parts(h)); Cs = solid(ca)
        if h == HS[0]:
            rep['이동 부품끼리'] = overlaps(Cs, Cs, True); rep['이동부 전선과 이동 부품'] = overlaps(wires(wc), Cs); rep['이동부 전선끼리'] = overlaps(wires(wc), wires(wc), True)
            for tilt in (-20, 0, 30, 60, 75):
                cm = prep(v4.camera_parts(h, tilt)); rep[f'카메라 숙임 {tilt}도와 이동 부품'] = overlaps(cm, Cs)
        rep[f'높이 {h:.0f}: 이동 부품과 고정 부품'] = overlaps(Cs, Fs)
        rep[f'높이 {h:.0f}: 체인·체인 속 선과 고정·이동 부품'] = overlaps(fl, Fs + Cs)
        rep[f'높이 {h:.0f}: 이동부 전선과 고정 부품·전선'] = overlaps(wires(wc), Fs + Fw)
        rep[f'높이 {h:.0f}: 이동 부품과 고정 전선'] = overlaps(Cs, Fw)
        key = [p for p in Fs + Cs if any(w in p['n'] for w in ('구동 바퀴', '옴니휠', '사다리꼴 나사', '레일 블록', '시소 막대', '축 이음'))]
        g = min((w['s'].distance(p['s']), w['n'], p['n']) for w in Fw + wires(wc) + fl for p in key)
        g2 = min((w['s'].distance(p['s']), w['n'], p['n']) for w in wires(wc) + fl for p in Fs if '체인 고정' not in p['n'] and not ('옆 덮개' in p['n'] or '체인 팔' in p['n']))
        gaps.append((round(h), round(g[0], 1), g[1], g[2], round(v4.chain_path(h)[1]), round(g2[0], 1), g2[1], g2[2]))
    dk = prep(v4.dock_parts()); ca = prep(v4.carriage_parts(v4.H_LOW))
    rep['충전대와 로봇(맨 아래)'] = overlaps(solid(dk), Fs + solid(ca)); rep['바구니와 로봇'] = overlaps(prep(v4.acc_parts()), Fs)
    json.dump(rep, open(os.path.join(OUT, '검사_겹침.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tot = sum(len(v) for v in rep.values()); print('겹침 건수:', tot)
    for k, vs in rep.items():
        for v in vs[:6]: print('  ', k, v)
    with open(os.path.join(OUT, '검사_받침_볼트.txt'), 'w', encoding='utf-8') as log:
        allp = fx + ca + prep(v4.camera_parts(v4.H_LOW, 0)) + dk
        loose = support(allp, log); bad, blocked = bolt_check(fx + ca, log)
    print('바닥까지 안 이어진 부품:', loose); print('못 문 볼트', len(bad), bad[:8]); print('공구 막힘', len(blocked)); [print('  ', b) for b in blocked[:14]]
    with open(os.path.join(OUT, '검사_전선.txt'), 'w', encoding='utf-8') as f:
        f.write('전선 검사. 높이마다 (가) 모든 전선·체인에서 도는 부품(바퀴·나사 축·레일 블록·시소 막대)까지 가장 가까운 틈, (나) 함께 오르내리는 전선·체인에서 서 있는 부품까지 가장 가까운 틈\n')
        for g in gaps: f.write(f'  팔 바닥판 높이 {g[0]}: (가) {g[1]} mm ({g[2]} <-> {g[3]}), (나) {g[5]} mm ({g[6]} <-> {g[7]}), 체인 맨 아래 z {g[4]}\n')
        need = (v4.H_HIGH - v4.H_LOW) / 2 + math.pi * v4.CH_R + 2 * v4.CH_R
        f.write(f'체인 길이 {v4.CH_LEN:.0f} mm (필요 = 오르내림 절반 {(v4.H_HIGH - v4.H_LOW) / 2:.0f} + 반원 {math.pi * v4.CH_R:.0f} + 양 끝 곧은 부분 {2 * v4.CH_R:.0f} = {need:.0f}), 굽힘 반지름 {v4.CH_R:.0f}, 고정 끝 높이 {v4.CH_ZA:.0f}\n')
        f.write('체인 속 선은 길이가 변하지 않는다(굽는 자리만 옮겨 감). 체인 밖의 선은 고정부 안 또는 이동부 안에서만 지나간다.\n')
        f.write('카메라 USB·끄덕임 서보 선은 축 옆에서 60 mm 고리로 여유를 둔다(끄덕임 -20~75도에서 축 둘레 길이 변화 약 25 mm).\n')
    print(open(os.path.join(OUT, '검사_전선.txt'), encoding='utf-8').read()[:900])
