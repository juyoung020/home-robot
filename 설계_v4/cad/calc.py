"""v4 계산: 무게·무게중심, 넘어짐(네 방향, 앞바퀴 시소 포함), 강성, 승강, 문턱, 충전대 여유. 실행: python -X utf8 calc.py -> out/계산.txt
먼저 v4.py 를 돌려 out/stl 이 있어야 한다."""
import sys, os, json, math, numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from so101 import SO101
import poses as PZ
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
idx = json.load(open(os.path.join(OUT, 'stl', 'index.json'), encoding='utf-8'))
arm = SO101(); LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s)
G = 9.81; EXTRA = (0.5, np.array([100.0, 0.0, 100.0]))      # 모델에 없는 홈 너트·단자·남은 전선(추정 0.5 kg)
grp = {}; FILL = 0.5      # 덮개가 아닌 출력 부품(받침·판·충전대)은 벽 + 채움 15 % 로 뽑아 속을 다 채운 무게의 약 절반으로 봄
for fn, v in idx.items():
    if v['group'] == 'flex' and v['h'] != 450.0: continue
    m = trimesh.load(os.path.join(OUT, 'stl', fn), force='mesh')
    c = m.center_mass if m.is_watertight else m.bounds.mean(0)
    mm = v['mass'] * (FILL if v['kind'] == '출력' and v['tag'] != 'cover' else 1.0)
    grp.setdefault(v['group'], []).append((mm, np.array(c), v['name'], v['kind'], v['tag']))
def msum(g): return sum(x[0] for x in grp[g]), sum(x[0] * x[1] for x in grp[g]) / max(1e-9, sum(x[0] for x in grp[g]))
def com(h, ql, qr, kg=0.0, basket=0.0):
    """(전체 무게, 무게중심). 팔 2개와 손에 든 무게, 바구니 짐 포함"""
    items = []
    mf, cf = msum('fixed'); items.append((mf, cf)); mc, cc = msum('carriage'); mk, ck = msum('camera')
    items.append((mc, cc + [0, 0, h])); items.append((mk, ck + [0, 0, h])); mx, cx = msum('flex'); items.append((mx, cx)); items.append(EXTRA)
    ma, ca = msum('acc'); items.append((ma + basket, ca))
    for s, q in ((1, ql), (-1, qr)):
        q = dict(q)
        if s < 0 and 'shoulder_pan' in q: q['shoulder_pan'] = -q['shoulder_pan']
        c, m = arm.com_of(q); base = np.array([PZ.ARM_X, s * PZ.ARM_Y, h + 2.4]); items.append((m, base + c * 1000))
        if kg: items.append((kg, base + arm.tip(q)[:3, 3] * 1000))
    M = sum(i[0] for i in items); return M, sum(i[0] * i[1] for i in items) / M
RW_Y, FW_X, FW_Y = 178.0, 340.0, 169.2
TRI = [(0, RW_Y), (FW_X, 0), (0, -RW_Y)]; QUAD = [(0, RW_Y), (FW_X, FW_Y), (FW_X, -FW_Y), (0, -RW_Y)]
def edge_dist(poly, p):
    """볼록 다각형 안의 점에서 각 변까지 거리 (바깥이면 음수). 변마다 (거리, 변 가운데 방향 이름)"""
    res = []; n = len(poly)
    for i in range(n):
        a = np.array(poly[i]); b = np.array(poly[(i + 1) % n]); e = b - a; nrm = np.array([e[1], -e[0]]) / np.linalg.norm(e)
        d = float(np.dot(np.array(p) - a, nrm)); res.append(d if np.dot(np.mean(poly, 0) - a, nrm) > 0 else -d)
    return res
SEESAW = math.degrees(math.atan(2.7 / 76.0))
if __name__ == '__main__':
    say('== 1. 무게 ==')
    for g, nm in (('fixed', '하체·기둥(고정부)'), ('carriage', '이동부(판·어깨·가슴·머리)'), ('camera', '카메라'), ('flex', '케이블 체인'), ('acc', '바구니'), ('dock', '충전대(로봇 무게에 안 넣음)')):
        m, c = msum(g); say(f'  {nm}: {m:.2f} kg, 무게중심 x {c[0]:.0f} y {c[1]:.0f} z {c[2]:.0f}')
    big = sorted(grp['fixed'] + grp['carriage'], key=lambda x: -x[0])[:14]
    say('  무거운 부품:', ', '.join(f'{n[:18]} {m:.2f}' for m, c, n, k, t in big))
    pm = sum(x[0] for g in grp for x in grp[g] if x[3] == '출력'); pd = sum(x[0] for x in grp['dock'] if x[3] == '출력')
    say(f'  출력 부품 무게(덮개는 벽 두께 그대로, 받침·충전대는 벽 + 채움 15 % 로 보아 꽉 찬 무게의 절반): 전체 {pm:.2f} kg, 그중 충전대 {pd:.2f} kg  /  팔 1개 {sum(arm.mass.values()):.3f} kg')
    M0, C0 = com(PZ.H_LOW, PZ.FOLD, PZ.FOLD)
    say(f'  로봇 전체(팔 2개 포함, 짐 없음): {M0:.1f} kg. 모델에 없는 홈 너트·단자·남은 전선 {EXTRA[0]} kg 추정 포함')
    mcar = msum('carriage')[0] + msum('camera')[0] + 2 * sum(arm.mass.values())
    say(f'  승강 나사가 드는 무게: {mcar:.2f} kg (양손 0.5 kg 씩 들면 {mcar + 1.0:.2f} kg)')
    say('\n== 2. 넘어짐 (네 방향) ==')
    say(f'받침점: 뒤 구동 바퀴 (0, ±{RW_Y:.0f}), 앞 옴니휠 ({FW_X:.0f}, ±{FW_Y:.0f}). 앞바퀴는 시소 막대에 달려 좌우 {SEESAW:.1f}도까지는 가운데 축 하나처럼 움직인다.')
    say('그래서 옆 방향은 두 값을 따로 적는다. (가) 기울기 시작: 무게중심이 삼각형(뒤 바퀴 둘 + 앞 가운데)을 벗어나는 각. 이때 차체가 멈춤 판에 닿을 때까지 최대 2.0도 더 눕는다.')
    say(f'(나) 실제 넘어짐: 멈춤 판에 닿은 뒤 네 바퀴 사각형을 벗어나는 각 = atan(사각형 변까지 거리 / 무게중심 높이) - 더 누운 {SEESAW:.1f}도.')
    out = {}
    q_side = dict(PZ.STRETCH); q_side['shoulder_pan'] = -1.57
    cases = [('주행(내림·접음)', PZ.H_LOW, PZ.FOLD, PZ.FOLD, 0, 0), ('주행 + 바구니 짐 2 kg', PZ.H_LOW, PZ.FOLD, PZ.FOLD, 0, 2.0), ('바닥 줍기(양손 0.15 kg)', PZ.H_LOW, PZ.Q_FLOOR, PZ.Q_FLOOR, 0.15, 0),
             ('식탁(양손 0.15 kg)', 740.0, PZ.Q_TABLE, PZ.Q_TABLE, 0.15, 0), ('싱크대(양손 0.15 kg)', PZ.H_HIGH, PZ.Q_SINK, PZ.Q_SINK, 0.15, 0),
             ('맨 위·접음', PZ.H_HIGH, PZ.FOLD, PZ.FOLD, 0, 0), ('맨 위·양팔 앞으로 뻗음·0.5 kg 씩', PZ.H_HIGH, PZ.STRETCH, PZ.STRETCH, 0.5, 0),
             ('맨 위·왼팔만 옆(바깥 90도)으로 뻗음·0.5 kg', PZ.H_HIGH, q_side, PZ.FOLD, None, 0)]
    for n, h, ql, qr, kg, bk in cases:
        if kg is None:
            M, C = com(h, ql, qr, 0, bk); base = np.array([PZ.ARM_X, PZ.ARM_Y, h + 2.4]); tp = base + arm.tip(ql)[:3, 3] * 1000; C = (M * C + 0.5 * tp) / (M + 0.5); M += 0.5
        else: M, C = com(h, ql, qr, kg, bk)
        z = C[2]; f = math.degrees(math.atan((FW_X - C[0]) / z)); b = math.degrees(math.atan(C[0] / z))
        dq = edge_dist(QUAD, C[:2]); dt = edge_dist(TRI, C[:2])
        left_q, right_q = dq[0], dq[2]; left_t, right_t = dt[0], dt[1]
        A = lambda d: math.degrees(math.atan(d / z))
        say(f'[{n}] {M:.1f} kg, 무게중심 x {C[0]:.0f} y {C[1]:.0f} z {z:.0f} | 앞 {f:.1f}도, 뒤 {b:.1f}도 | 왼쪽: 기울기 시작 {A(left_t):.1f}도, 넘어짐 {A(left_q) - SEESAW:.1f}도 | 오른쪽: 기울기 시작 {A(right_t):.1f}도, 넘어짐 {A(right_q) - SEESAW:.1f}도 | 앞바퀴 짐 {C[0] / FW_X * 100:.0f} %')
        out[n] = dict(M=M, C=[float(v) for v in C], front=f, back=b)
    say('  멈출 때: 앞 넘어짐 여유가 a 도면 견디는 감속은 g x tan(a). 예) 17도 = 3.0 m/s2, 25도 = 4.6 m/s2. 최고 속도 0.5 m/s 에서 0.2 초 안에 서도 2.5 m/s2.')
    say('  네온 안(뒤 캐스터 2개 시소) 검토: 시소가 돌 수 있는 동안은 캐스터 2개가 가운데 축 하나와 같다. 그 안의 치수(구동 바퀴 x 0 좌우 ±175, 캐스터 축 x -300)로 삼각형 변까지 거리를 구하면')
    for cx, cz in ((-60, 300), (-60, 420)):
        d = edge_dist([(0, 175), (0, -175), (-300, 0)], (cx, 0)); say(f'    무게중심이 구동축 뒤 {-cx} mm, 높이 {cz} mm 일 때 옆으로 기울기 시작 {math.degrees(math.atan(d[1] / cz)):.1f}도 (네온 안의 23.8도는 캐스터가 고정 받침일 때의 값). 또 캐스터가 뒤로 돌면(오프셋 약 40 mm) 받침점이 그만큼 안으로 들어온다.')
    say('  v4 는 앞바퀴가 옴니휠이라 받침점이 돌지 않는다(회전 오프셋 0).')
    say('\n== 3. 강성 (맨 위, 양팔 뻗음, 손마다 0.5 kg) ==')
    ma, ca = arm.com_of(PZ.STRETCH); tipx = arm.tip(PZ.STRETCH)[0, 3] * 1000; xm = 218.0
    mc, cc = msum('carriage')
    marm = sum(arm.mass.values()); xa = PZ.ARM_X + ma[0] * 1000; xt = PZ.ARM_X + tipx
    Mom = G * (2 * marm * (xa - xm) + 2 * 0.5 * (xt - xm) + mc * (cc[0] - xm)) / 1000        # N*m, 기둥 가운데(x 218)에 대한 모멘트. 양팔·양손 모두 넣음
    say(f'  기둥에 걸리는 모멘트: 팔 2 x {marm:.3f} kg x {xa - xm:.0f} mm + 손짐 2 x 0.5 kg x {xt - xm:.0f} mm + 이동부 {mc:.2f} kg x {cc[0] - xm:.0f} mm = {Mom:.2f} N*m')
    E_AL, I1 = 70e3, 2.5e4; L = PZ.H_HIGH - 60 - 200       # 2040 한 줄의 센 방향 단면 2차 모멘트 약 2.5 cm4(추정, 제조사 표 확인 필요), 발판 위쪽(z 200)부터 블록 가운데까지
    th1 = Mom * 1e3 * L / (E_AL * 2 * I1); d1 = th1 * (xt - xm)
    say(f'  (가) 기둥 굽힘: 2040 두 줄만 셈(레일·뒤판 도움은 뺌), 길이 {L:.0f} mm -> 기울기 {th1 * 1e3:.2f} mrad, 손끝 처짐 {d1:.2f} mm')
    k_t = 50.0; dF = Mom * 1e3 / FW_X; th2 = (dF / 2 / k_t + dF / 2 / (2 * k_t)) / FW_X; d2 = th2 * (xt - 170)
    say(f'  (나) 바퀴 눌림: 앞뒤 짐 이동 {dF:.0f} N, 바퀴 스프링 상수 앞 {k_t:.0f}·뒤 {2 * k_t:.0f} N/mm(추정) -> 손끝 {d2:.2f} mm')
    th3 = 0.05 / 80.0; d3 = th3 * (xt - 251)
    say(f'  (다) 레일 블록 유격: 블록 사이 80 mm, 유격 0.05 mm(싼 레일 가정) -> 손끝 {d3:.2f} mm. 레일이 2줄(130 mm 떨어짐)이라 좌우 비틀림은 유격 0.05/130 = 0.4 mrad')
    T1 = G * (marm * (xa - 276) + 0.5 * (xt - 276)) / 1000; GJ = 26e3 * 6e3; th4 = T1 * 1e3 * 60 / GJ; d4 = th4 * (xt - 276)
    say(f'  (라) 어깨 막대 비틀림: 팔 하나 {T1:.2f} N*m, 비틀림 길이 60 mm, 비틀림 상수 6000 mm4(추정) -> 손끝 {d4:.2f} mm')
    say(f'  합계 약 {d1 + d2 + d3 + d4:.1f} mm (우리 구조 몫. SO-101 팔 자체의 처짐·서보 유격은 따로이고 이보다 크다)')
    say('\n== 4. 승강 (T10 리드 2 mm, MKS SERVO42D, 24 V) ==')
    lam = math.atan(2 / (math.pi * 9.0))
    for mu in (0.1, 0.2):
        phi = math.atan(mu / math.cos(math.radians(15))); eta = math.tan(lam) / math.tan(lam + phi)
        for mload in (mcar, mcar + 1.0):
            Tq = mload * G * 0.002 / (2 * math.pi * eta); say(f'  마찰 {mu}: 효율 {eta * 100:.0f} %, {mload:.1f} kg 을 올리는 토크 {Tq:.3f} N*m, 나사 올림각 {math.degrees(lam):.1f}도 < 마찰각 {math.degrees(phi):.1f}도 -> 전원이 꺼져도 안 내려감')
    Lm, Im = 0.0028, 1.7
    for V in (12, 24): say(f'  {V} V: 토크가 꺾이기 시작하는 속도 약 {V / (2 * Lm * Im * 200) * 60:.0f} rpm (모터 상수는 흔한 NEMA17 40 mm 값 1.7 A·2.8 mH 로 추정, MKS 문서에서 못 찾음)')
    say(f'  쓰는 속도 600 rpm = 20 mm/s -> 오르내림 620 mm 에 31 초. 24 V 에서는 꺾이는 속도보다 낮다. 12 V 에서는 꺾이는 속도의 1.6 배라 토크가 약 60 % 로 줄고 여유가 작다 -> 승강 모터는 24 V 로 돌린다.')
    d = 7.5; I = math.pi * d ** 4 / 64; Pcr = math.pi ** 2 * 200e3 * I / 640 ** 2
    say(f'  나사 좌굴: 아래 베어링이 무게를 받아 너트 아래쪽이 눌린다. 골 지름 7.5 mm, 길이 640 mm 양끝 핀 -> 좌굴 하중 {Pcr:.0f} N, 짐 {(mcar + 1) * G:.0f} N 의 {Pcr / ((mcar + 1) * G):.0f} 배. 흔들림(위험 속도) 약 2800 rpm > 600 rpm.')
    say('\n== 5. 문턱 ==')
    M, C = com(PZ.H_LOW, PZ.FOLD, PZ.FOLD); Wf = M * G * C[0] / FW_X; Wd = M * G - Wf
    say(f'  주행 자세 짐 나눔: 앞 옴니휠 {Wf:.0f} N ({Wf / M / G * 100:.0f} %), 뒤 구동 바퀴 {Wd:.0f} N. 모터 정격 토크 4.9 N*m(1/100, 같은 급 자료) -> 바퀴 둘의 미는 힘 정격 {2 * 4.9 / 0.1:.0f} N')
    for mu in (0.6, 0.7, 0.8):
        hf = max(h for h in np.arange(0, 50, 0.1) if Wf * math.tan(math.acos((50 - h) / 50)) <= mu * Wd)
        hf127 = max(h for h in np.arange(0, 63, 0.1) if Wf * math.tan(math.acos((63.5 - h) / 63.5)) <= mu * Wd)
        hr = 100 * (1 - 1 / math.sqrt(1 + mu * mu))
        say(f'  마찰 {mu}: 서 있다가 넘는 높이 = 앞바퀴(지름 100, 뒤에서 밀어 줌) {hf:.1f} mm / 지름 127 로 바꾸면 {hf127:.1f} mm / 뒤 구동 바퀴(지름 200, 제 힘) {hr:.1f} mm')
    for v in (0.3, 0.5): say(f'  달려와서 넘기: 속도 {v} m/s 의 운동 에너지 {0.5 * M * v * v:.2f} J, 앞쪽을 20 mm 드는 데 {Wf * 0.02:.2f} J, 뒤쪽 {Wd * 0.02:.2f} J (모터가 미는 일은 따로 더해짐)')
    say('  밑면 틈: 덮개 밑 28, 충전 접점 26, 뼈대 34 mm. 바퀴 사이 거리 340 mm 라 20 mm 문턱에 배가 걸리지 않는다.')
    say('\n== 6. 충전대 여유 ==')
    say(f'  접점 판 42(앞뒤) x 32(좌우) mm, 스프링 핀 지름 6 -> 앞뒤 ±18, 좌우 ±13 mm 어긋나도 닿는다.')
    say(f'  바닥 띠 폭 ±136 과 앞바퀴 안쪽 면 ±{FW_Y - 39.4 / 2:.1f} 사이 틈 {FW_Y - 39.4 / 2 - 136:.1f} mm: 띠가 길잡이라 좌우 어긋남이 이 값을 넘지 못한다(접점 여유 13 mm 와 맞춤). 띠 입구는 ±96 으로 좁아 들어오며 바로잡는다.')
    say('  앞뒤는 앞코가 뒷벽에 닿아 멈춘다(틈 2 mm). 접점은 평소 0 V: 뒷벽의 리드 스위치가 앞코 자석을 느껴야 충전대 릴레이가 붙고, 로봇 쪽은 이상 다이오드가 배터리 전압이 접점으로 나오는 것을 막는다.')
    say('  충전: 29.2 V 2 A 충전기로 10 Ah 를 약 5.5 시간.')
    json.dump(out, open(os.path.join(OUT, '_com.json'), 'w'))
    open(os.path.join(OUT, '계산.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
