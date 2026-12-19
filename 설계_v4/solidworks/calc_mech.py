"""기구별 손계산. 실행: python -X utf8 calc_mech.py -> 검사/계산_기구.txt  (무게는 솔리드웍스가 적은 검사/무게_로봇.json 에서)"""
import os, json, math
H = os.path.dirname(os.path.abspath(__file__)); O = []
def say(*a): s = ' '.join(str(x) for x in a); O.append(s); print(s)
g = 9.81; M = json.load(open(os.path.join(H, '검사', '무게_로봇.json')))
ARM, ARMX, ARMY, PAY = 0.632, 289.86, 148.0, 0.5
EXTRA = 0.6      # 모델에 없는 볼트·홈 너트·단자·남는 전선(추정)
def total(h, pose, pay=0.0):
    """pose: 'fold' 접음, 'reach' 양팔 앞으로 뻗음, 'side' 왼팔만 옆으로 뻗음. 팔 무게중심은 실제 팔 메시로 구한 v4 검사 값을 어림해 씀(추정)"""
    m0 = M[str(int(h))]; parts = [(m0['kg'], m0['com']), (EXTRA, (100, 0, 150))]
    for s in (1, -1):
        if pose == 'fold': parts.append((ARM, (ARMX + 10, s * ARMY, h + 110)))
        elif pose == 'reach': parts += [(ARM, (ARMX + 170, s * ARMY, h + 140)), (pay, (681, s * ARMY, h + 229))]
        elif pose == 'side':
            if s > 0: parts += [(ARM, (ARMX + 40, ARMY + 170, h + 140)), (pay, (ARMX + 60, ARMY + 390, h + 229))]
            else: parts.append((ARM, (ARMX + 10, s * ARMY, h + 110)))
    m = sum(p[0] for p in parts); c = [sum(p[0] * p[1][i] for p in parts) / m for i in range(3)]
    return m, c
WR, WF, XF = 178.0, 169.2, 339.0; STOP = 2.0
def tip(m, c):
    x, y, z = c
    fwd = math.degrees(math.atan2(XF - x, z)); back = math.degrees(math.atan2(x, z))
    # 옆: 뒷바퀴와 앞바퀴를 잇는 선까지의 거리(시소가 멈춤에 닿은 뒤). 그 전에는 시소 축(앞 가운데)과 뒷바퀴를 잇는 선
    def side(sgn):
        ax, ay, bx, by = 0.0, sgn * WR, XF, sgn * WF
        d = abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / math.hypot(bx - ax, by - ay)
        bx2, by2 = XF, 0.0
        d0 = abs((bx2 - ax) * (ay - y) - (ax - x) * (by2 - ay)) / math.hypot(bx2 - ax, by2 - ay)
        return math.degrees(math.atan2(d0, z)), math.degrees(math.atan2(d, z)) - STOP
    return fwd, back, side(1), side(-1)
say('== 1. 무게와 넘어짐 ==')
say('  솔리드웍스 조립 무게(팔 빼고):', ', '.join(f'높이 {k}: {v["kg"]:.2f} kg (무게중심 x {v["com"][0]:.0f} z {v["com"][2]:.0f})' for k, v in M.items()))
RES = {}
for nm, h, pose, pay in (('주행(내림·접음)', 200, 'fold', 0), ('맨 위·접음', 820, 'fold', 0), ('맨 위·양팔 뻗음·0.5 kg 씩', 820, 'reach', PAY), ('맨 위·왼팔만 옆으로 0.5 kg', 820, 'side', PAY)):
    m, c = total(h, pose, pay); f, b, l, r = tip(m, c); RES[nm] = (m, c, f, b, l, r)
    say(f'  {nm}: {m:.1f} kg, 무게중심 x {c[0]:.0f} y {c[1]:.0f} z {c[2]:.0f} | 넘어지는 기울기: 앞 {f:.1f}도, 뒤 {b:.1f}도, 왼 {l[1]:.1f}도(기울기 시작 {l[0]:.1f}도), 오른 {r[1]:.1f}도(시작 {r[0]:.1f}도)')
say(f'  시소 멈춤각 ±{STOP}도: 옆으로 "기울기 시작" 각을 넘으면 몸이 최대 {STOP}도 더 누운 뒤 멈춤 볼트에 걸려 네 바퀴로 버틴다. 넘어지는 각은 멈춤각을 뺀 값이다.')
m0, c0 = total(200, 'fold'); W = m0 * g; Nf = W * c0[0] / XF; Nr = W - Nf
say('== 2. 구동 ==')
T = 50 * 0.0981; rpm = 45; r = 0.1
say(f'  모터 정격(자료): 50 kg·cm = {T:.1f} N·m, {rpm} rpm -> 바퀴 하나 미는 힘 {T / r:.0f} N, 두 바퀴 {2 * T / r:.0f} N, 속도 {rpm / 60 * 2 * math.pi * r:.2f} m/s')
say(f'  바퀴 짐(주행 자세, {m0:.1f} kg): 앞 두 바퀴 {Nf:.0f} N, 뒤 두 바퀴 {Nr:.0f} N')
say(f'  평지 굴림 저항(계수 0.03 가정) {0.03 * W:.0f} N, 10도 경사 {W * math.sin(math.radians(10)):.0f} N -> 정격 힘 대비 여유 {2 * T / r / (W * math.sin(math.radians(10)) + 0.03 * W):.1f} 배')
def step_h(R, Wn, F):
    """반지름 R 바퀴(짐 Wn)를 수평 힘 F 로 밀 때 서서 넘는 턱 높이: F/Wn = sqrt(h(2R-h))/(R-h)"""
    lo, hi = 0.0, R
    for _ in range(60):
        h = (lo + hi) / 2
        if math.sqrt(h * (2 * R - h)) / (R - h) < F / Wn: lo = h
        else: hi = h
    return lo
for mu in (0.6, 0.7, 0.8):
    F = min(2 * T / r, mu * Nr)
    say(f'  마찰 {mu}: 미는 힘 {F:.0f} N(마찰 한계 {mu * Nr:.0f} N) -> 앞바퀴(지름 100)가 서서 넘는 턱 {step_h(50, Nf, F):.1f} mm, 지름 127 로 바꾸면 {step_h(63.5, Nf, F):.1f} mm')
v = 0.5; say(f'  달려와 넘기: 0.5 m/s 운동 에너지 {0.5 * m0 * v * v:.2f} J, 앞바퀴 짐을 20 mm 올리는 일 {Nf * 0.02:.2f} J, 뒤 {Nr * 0.02:.2f} J -> 20 mm 턱은 0.5 m/s 로 달려와야 넘는다(계산값, 실물 확인 필요)')
say('== 3. 구동 바퀴 받침(바깥 판 + 6900ZZ) ==')
P = Nr / 2 / 2 * 3      # 바퀴 하나 짐을 모터 축과 바깥 베어링이 반씩, 충격 3배
L10 = (2700 / P) ** 3 * 1e6; say(f'  6900ZZ 한 개 하중(충격 3배) {P:.0f} N, 기본 동정격 2,700 N -> 수명 {L10:.2e} 회전 = {L10 / (rpm * 60):.1e} 시간(45 rpm). 수명은 문제가 아니고 모터 축에 굽힘이 안 걸리게 하는 것이 목적')
say('== 4. 앞바퀴 시소 ==')
Fs = Nf * 3; d = 10; Mb = Fs * 0.011; sig = 32 * Mb / (math.pi * (d / 1000) ** 3) / 1e6
say(f'  시소 축(어깨 볼트 지름 10, 강도 12.9 급 항복 약 1,080 MPa): 앞 짐 {Nf:.0f} N x 충격 3 = {Fs:.0f} N, 팔 길이 11 mm -> 굽힘 응력 {sig:.0f} MPa, 안전율 {1080 / sig:.0f}')
say(f'  부싱 면압 {Fs / (10 * 20):.1f} MPa(무급유 부싱 허용 약 20 MPa 이상)')
Fa = Nf / 2 * 3; Ma = Fa * 0.0292; sa = 32 * Ma / (math.pi * 0.012 ** 3) / 1e6
say(f'  앞바퀴 축(어깨 볼트 지름 12, 외팔 29.2 mm): 바퀴 하나 {Nf / 2:.0f} N x 3 = {Fa:.0f} N -> 굽힘 응력 {sa:.0f} MPa, 안전율 {1080 / sa:.0f}. 막대 끝 M10 탭 물림 15 mm(알루미늄 6061)')
say(f'  멈춤 볼트 M6: 한쪽 앞바퀴가 뜰 때 반대쪽 짐 전부({Nf:.0f} N)가 걸린다고 봐도 팔 길이 100/100 이라 볼트 전단 {Nf / (math.pi * 9):.1f} MPa')
say(f'  시소가 주는 것: 좌우 바퀴 높이 차 ±{140 * math.tan(math.radians(STOP)) * 2 / 2 * 169.2 / 140:.1f} mm 까지 네 바퀴가 모두 바닥에 닿음(문턱을 비스듬히 넘을 때·바닥 굴곡)')
say('== 5. 승강(사다리꼴 나사 Tr10 x 2 + 레일 2줄) ==')
mc = M['200']['kg'] - 0; 
lift = 2.17 + 1.1 + 2 * ARM + 0.3      # 이동부 + 가슴 전장 + 팔 2 + 케이블 몫(솔리드웍스 무게 기준 어림)
for pay in (0, 1.0):
    Fz = (lift + pay) * g; dm = 0.009; lead = 0.002; lam = math.atan(lead / (math.pi * dm))
    for mu in (0.1, 0.2):
        phi = math.atan(mu / math.cos(math.radians(15))); Tq = Fz * dm / 2 * math.tan(lam + phi); eff = math.tan(lam) / math.tan(lam + phi)
        say(f'  드는 무게 {lift + pay:.1f} kg, 마찰 {mu}: 올리는 토크 {Tq:.3f} N·m, 효율 {eff * 100:.0f} %, 리드각 {math.degrees(lam):.1f}도 < 마찰각 {math.degrees(phi):.1f}도 -> 전원이 꺼져도 안 내려옴')
say('  NEMA17(유지 토크 약 0.4 N·m, 자료 미확인·추정) 기준 토크 여유 4배 이상. 600 rpm = 20 mm/s -> 620 mm 를 31 초')
E_st, I_s = 200e9, math.pi * 0.0075 ** 4 / 64; Lc = 0.72
Pcr = math.pi ** 2 * E_st * I_s / Lc ** 2; say(f'  나사 좌굴(골지름 7.5, 길이 720, 양 끝 받침): 한계 {Pcr:.0f} N, 드는 힘 {(lift + 1) * g:.0f} N -> 안전율 {Pcr / ((lift + 1) * g):.0f}')
ncr = 60 / (2 * math.pi) * (math.pi / Lc) ** 2 * math.sqrt(E_st * I_s / (7850 * math.pi * 0.0075 ** 2 / 4)); say(f'  나사 위험 속도(양 끝 받침) {ncr:.0f} rpm > 쓰는 속도 600 rpm')
Mh = 2 * (ARM * g * 0.17 + PAY * g * 0.39) + 1.2 * g * 0.06; Fb = Mh / 0.08 / 2
say(f'  이동부가 레일에 거는 모멘트(양팔 뻗음·0.5 kg 씩): {Mh:.1f} N·m -> 위아래 블록 간격 80 mm, 레일 2줄 -> 블록 하나 {Fb:.0f} N, MGN12H 정정격 5,880 N -> 안전율 {5880 / Fb:.0f}')
say('== 6. 기둥 강성(2040 두 줄, 강한 쪽이 앞뒤) ==')
EI = 69e9 * 2 * 2.6e-8; Lm = 0.82; dl = Mh * Lm ** 2 / (2 * EI) * 1000; th = Mh * Lm / EI; reach = 0.39
say(f'  2040 단면 2차 모멘트(강한 축) 2.6 cm^4 x 2(카탈로그 급 값, 추정), 모멘트 {Mh:.1f} N·m -> 기둥 끝 처짐 {dl:.2f} mm, 기울기 {th * 1000:.2f} mrad -> 손끝(팔 길이 {reach * 1000:.0f} mm)에서 {dl + th * reach * 1000:.2f} mm')
say('  여기에 레일 틈·바퀴 눌림·어깨 막대 비틀림(v4 계산: 0.27 + 0.59 + 0.46 mm)을 더하면 손끝 약 2.6 mm. 실물 확인 필요')
say('== 7. 팔 고정(받침 1개에 프로파일 볼트 M5 4개) ==')
Ma1 = ARM * g * 0.17 + PAY * g * 0.39; Fbolt = Ma1 / 0.020 / 2
say(f'  팔 하나가 받침에 거는 모멘트 {Ma1:.1f} N·m, 볼트 줄 간격 20 mm -> 볼트 하나 당김 {Fbolt:.0f} N. M5 홈 너트 허용(홈 턱) 약 1,500 N(추정) -> 안전율 {1500 / Fbolt:.0f}. 앞턱이 프로파일 앞면에 닿아 미는 힘을 따로 받음')
say('== 8. 카메라 끄덕임 ==')
say(f'  카메라 72 g + 요람 15 g, 무게중심이 축에서 5 mm 이내 -> 필요한 토크 {0.087 * g * 0.005:.4f} N·m, STS3215 약 2.9 N·m. 범위 위 20 ~ 아래 75도(메이트 한계)')
say('== 9. 도킹 ==')
say('  황동 접점 42 x 32, 핀 끝 지름 3 -> 앞뒤 ±19.5 mm, 좌우 ±14.5 mm 어긋나도 닿음. 바닥 띠 옆면과 앞바퀴 안쪽 면 틈 한쪽 13.5 mm 가 좌우를 잡는다')
say('  충전대 핀은 평소 0 V(리드 스위치가 로봇 앞코 자석을 느껴야 릴레이가 붙음). 로봇 쪽은 이상 다이오드')
say('== 10. 전원 ==')
say('  배터리 25.6 V 10 Ah = 256 Wh. 주행 평균 40 W + 컴퓨터 15 W + 팔 20 W 가정 -> 약 3.4 시간. 12 V 강압 20 A: 서보 13개 동시 최대 전류(개당 약 2.7 A 정지 토크)는 넘지만 평소 2~4 A')
open(os.path.join(H, '검사', '계산_기구.txt'), 'w', encoding='utf-8').write('\n'.join(O))
