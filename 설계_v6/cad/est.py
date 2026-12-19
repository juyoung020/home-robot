# 솔리드웍스를 켜지 않고 배치와 부품 기록만으로 무게·무게중심·넘어짐 각·문턱을 계산한다.
# 실행: C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 est.py   (부품마다 상자 가운데를 무게중심으로 본 어림. 정밀값은 check_asm.py)
import json, os, math, sys
import build_asm as B
from dims import *
rec = json.load(open(os.path.join(B.OUT, '부품_기록.json'), encoding='utf-8'))
rec['팔받침'] = {'mass_kg': 0.08, 'bbox': [-27.5, -62, -30, 73, 62, 0]}
rec['이동부'] = None
def items(fn):
    out = []
    for it in fn(B.Dry)['items']:
        r = rec.get(it['part'])
        if r is None: continue
        b = r['bbox']; c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2]; R = it['R']; t = it['t']
        out.append((it['label'], r['mass_kg'], [sum(R[j][i] * c[j] for j in range(3)) + t[i] for i in range(3)]))
    return out
def cog(L):
    m = sum(x[1] for x in L); return m, [sum(x[1] * x[2][i] for x in L) / m for i in range(3)]
def tip(c):
    """넘어짐 각(도): 앞(캐스터가 뒤로 끌릴 때 접지점), 뒤(구동 축), 옆(캐스터 제자리 / 안쪽으로 돌았을 때)"""
    x, z = c[0], c[2]
    front = math.degrees(math.atan2(CAS_X - CAS_OFF - x, z)); rear = math.degrees(math.atan2(x, z))
    def side(cx, cy):
        dx, dy = cx, cy - WY; px, py = x, abs(c[1]) - WY
        return math.degrees(math.atan2(abs(px * dy - py * dx) / math.hypot(dx, dy), z))
    return front, rear, side(CAS_X - CAS_OFF, CAS_Y), side(CAS_X, CAS_Y - CAS_OFF)
def step(front_frac, mu, r): 
    t = math.atan(mu * (1 - front_frac) / front_frac); return r * (1 - math.cos(t))
if __name__ == '__main__':
    car = items(B.build_carriage); rob = items(B.build_robot)
    mc, cc = cog(car); mr, cr = cog(rob)
    print(f'이동부 {mc:.2f} kg {[round(v) for v in cc]} / 고정부 {mr:.2f} kg {[round(v) for v in cr]}')
    EXTRA = ('나사·홈 너트·전선(모델에 없음)', 0.8, [cr[0], 0, 250])
    arms = [x for x in car if x[0].startswith('팔_')]; rest = [x for x in car if not x[0].startswith('팔_')]
    def total(h, hand=0.0, stretch=False):
        L = rob + [EXTRA] + [(n, m, [w[0], w[1], w[2] + h]) for n, m, w in rest]
        for n, m, w in arms:
            L.append((n, 0.18, [ARM_X + 15, w[1], h + 35])); L.append((n, m - 0.18, [ARM_X + (190 if stretch else 45), w[1], h + (130 if stretch else 110)]))
        if hand: L.append(('손짐', 2 * hand, [ARM_X + 391, 0, h + 229]))
        return cog(L)
    for nm, h, hand, st in (('주행(맨 아래·접음)', H_LOW, 0, False), ('맨 위·접음', H_HIGH, 0, False), ('맨 위·양팔 앞으로 뻗음·0.5 kg씩', H_HIGH, 0.5, True)):
        m, c = total(h, hand, st); f, r, s1, s2 = tip(c); ff = c[0] / (CAS_X - CAS_OFF)
        print(f'[{nm}] {m:.1f} kg, 무게중심 x {c[0]:.0f} y {c[1]:.0f} z {c[2]:.0f} | 앞 {f:.1f} 뒤 {r:.1f} 옆 {s1:.1f}(캐스터가 안쪽으로 돌면 {s2:.1f}) | 앞 캐스터 짐 {ff * 100:.0f} %')
    m, c = total(H_LOW); ff = c[0] / (CAS_X - CAS_OFF)
    for mu in (0.6, 0.7, 0.8):
        print(f'  마찰 {mu}: 서서 넘는 높이 캐스터(지름 {CAS_D:g}, 뒤에서 밀어 줌) {step(ff, mu, CAS_D / 2):.1f} mm / 구동 바퀴(지름 {2 * RW:g}, 제 힘) {RW * (1 - 1 / math.sqrt(1 + mu * mu)):.1f} mm')
    for n, m_, w in sorted(rob + car, key=lambda x: -x[1])[:12]: print(f'   {n} {m_:.2f} kg x {w[0]:.0f} z {w[2]:.0f}')
