# 강성·승강·주행 계산 (솔리드웍스 질량 결과 out/질량.json 을 읽는다). 실행: python calc.py  -> ../out/계산.txt (새로 씀)
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dims import *
OUT = os.path.join(HERE, '..', 'out'); L = []
def P(*a):
    t = ' '.join(str(x) for x in a); print(t); L.append(t)
q = json.load(open(os.path.join(OUT, '질량.json'))); mc, cc = q['carriage']; mr, cr = q['robot_low']
g = 9.81; xm = (UP_X[0] + UP_X[1]) / 2
P('== 강성 (맨 위, 양팔 앞으로 뻗음, 손마다 0.5 kg) ==')
arm_x = ARM_X + 138 - xm; hand_x = ARM_X + 391 - xm; rest = mc - 2 * M_ARM; rest_x = (mc * cc[0] - 2 * M_ARM * (ARM_X + 45)) / rest - xm
M = (2 * M_ARM * arm_x + 2 * 0.5 * hand_x + rest * rest_x) * g / 1000
P(f'  기둥에 걸리는 모멘트: 팔 2 x {M_ARM:.2f} kg x {arm_x:.0f} mm + 손짐 2 x 0.5 kg x {hand_x:.0f} mm + 이동부 나머지 {rest:.2f} kg x {rest_x:.0f} mm = {M:.2f} N*m')
E, I = 70e9, 2 * 2.9e-8; Lm = (H_HIGH + 60 - ZT) / 1000; slope = M * Lm / (E * I)
d1 = slope * hand_x; P(f'  (가) 기둥 굽힘: 2040 두 줄만 셈(레일·뒤판 도움은 뺌, 한 줄 2.9 cm4), 길이 {Lm * 1000:.0f} mm -> 기울기 {slope * 1000:.2f} mrad, 손끝 처짐 {d1:.2f} mm')
wb = CAS_X - CAS_OFF; dF = M / (wb / 1000); tilt = (dF / (2 * 50) + dF / (2 * 100)) / wb
d2 = tilt * hand_x; P(f'  (나) 바퀴 눌림: 앞뒤 짐 이동 {dF:.0f} N, 바퀴 하나 스프링 상수 앞 50·뒤 100 N/mm(추정) -> 차체 기울기 {tilt * 1000:.2f} mrad, 손끝 {d2:.2f} mm')
d3 = 0.05 / (BLK_Z[1] - BLK_Z[0]) * hand_x; P(f'  (다) 레일 블록 유격: 블록 사이 {BLK_Z[1] - BLK_Z[0]:.0f} mm, 유격 0.05 mm(싼 레일 가정) -> 손끝 {d3:.2f} mm')
T = (M_ARM * 138 + 0.5 * 391) * g / 1000; Lt = (ARM_Y - PL_Y) / 1000; Fs = T / 0.040; th = 2 * Fs * Lt ** 3 / (3 * E * 1.3e-8) / 0.040   # 두 줄이 위아래로 엇갈려 휘며 비틀림을 받는다
d4 = th * 391; P(f'  (라) 어깨 막대 비틀림: 2040 두 줄을 위·밑 이음판으로 묶음. 팔 하나 {T:.2f} N*m 을 두 줄(간격 40 mm)이 {Fs:.0f} N 씩 엇갈려 받음, 길이 {Lt * 1000:.0f} mm, 약한 축 1.3 cm4(추정), 낱개 비틀림 강성은 뺌 -> 손끝 {d4:.2f} mm')
aa = BLK_Z[0] - (BAR_Z[0] + BAR_Z[1]) / 2; Lb = BLK_Z[1] - BLK_Z[0]; bend = M * (aa + Lb / 3) / 1000          # 막대에서 아래 블록까지는 모멘트 전부, 블록 사이는 0 까지 줄어든다
th5 = bend / (E * 2 * 2.9e-8); arms = [(b - RIB_X[0]) / 1000 for b in (*RIB_BKT_IN, RIB_BKT_OUT)]; tb = M / (2 * 3.0e6 * sum(v * v for v in arms))
Fb = M / 2 / (Lb / 1000); Lp = (UP_Y - 10 - RIB_Y) / 1000; tp = PL_X[1] - PL_X[0]; Ip = 0.045 * (tp / 1000) ** 3 / 12; Ep = 2.3e9
dp = Fb * Lp ** 3 / (12 * Ep * Ip) + 1.2 * Fb * Lp / (Ep / 2.6 * 0.045 * tp / 1000); thp = 2 * dp / (Lb / 1000)      # 판이 살 볼트 줄(y 36)과 블록 나사 줄(y 55) 사이에서 휘고 밀리는 양
d5 = (th5 + tb + thp) * hand_x
P(f'  (마) 이동판과 세로 살: 판(PLA {tp:.0f} mm 출력)은 블록과 살 사이를 메우고 굽힘은 살 2040 두 줄이 받는다(한 줄 2.9 cm4). 막대~아래 블록 {aa:.0f} mm, 블록 사이 {Lb:.0f} mm -> 기울기 {th5 * 1000:.2f} mrad. 살 밑동 이음쇠 6개(하나 3 kN/mm 로 가정, 살 뒤 모서리에서 10·30·30 mm) {tb * 1000:.2f} mrad. 판이 살 볼트와 블록 나사 사이 {Lp * 1000:.0f} mm 에서 휘는 몫(블록 한 쌍에 {Fb:.0f} N, PLA 2.3 GPa) {thp * 1000:.2f} mrad -> 손끝 {d5:.2f} mm')
kb = 3.0e6; rr = [(UP_X[1] - x) / 1000 for x in (UP_X[0] - 12, UP_X[0] + 10, UP_X[0] + 30)]; t6 = M / (2 * kb * sum(v * v for v in rr)); d6 = t6 * hand_x
P(f'  (바) 기둥 밑동 이음쇠: 기둥마다 3개(하나 3 kN/mm 로 가정), 기둥 앞 모서리에서 {", ".join(f"{v * 1000:.0f}" for v in rr)} mm -> 기울기 {t6 * 1000:.2f} mrad, 손끝 {d6:.2f} mm')
L7 = (MB_Y - UP_Y - 10) / 1000; t7 = 2 * ((M / 2) / 0.040) * L7 ** 3 / (3 * E * 1.3e-8) / 0.040 + (M / 2) / (kb * 2 * 0.04 ** 2); d7 = t7 * hand_x
P(f'  (사) 기둥 받침대: 기둥 발에서 옆 세로대까지 {MB_Y - UP_Y - 10:.0f} mm 를 2040 두 줄이 위아래로 엇갈려 휘며 받음(약한 축 1.3 cm4 추정)과 양 끝 이음쇠 2개씩 -> 기울기 {t7 * 1000:.2f} mrad, 손끝 {d7:.2f} mm')
P(f'  합계 약 {d1 + d2 + d3 + d4 + d5 + d6 + d7:.1f} mm (우리 구조 몫. SO-101 팔 자체의 처짐·서보 유격은 따로이고 이보다 크다)')
kx = 3 * E * 2.9e-8 / Lm ** 3; kyaw = 2 * kx * (UP_Y / 1000) ** 2
P(f'  세로축 비틀림(손으로 옆을 밀 때): 기둥 두 줄만 세면 {kyaw:.0f} N*m/rad. 손끝에서 옆으로 5 N 이면 {5 * hand_x / 1000:.1f} N*m -> {5 * hand_x / 1000 / kyaw * 1000:.0f} mrad, 손끝 {5 * hand_x / 1000 / kyaw * hand_x:.1f} mm. 기둥 뒤판 4단이 전단을 받으면 이보다 단단하지만 그 몫은 재 보기 전에는 모른다(닦기처럼 옆으로 미는 일은 낮은 높이에서 한다)')
P('== 승강 (T8 리드 2 mm, 폐루프 스테퍼 NEMA17, 승압기로 24 V) ==')
lam = math.atan(2 / (math.pi * 7.0))
for mu in (0.1, 0.2):
    phi = math.atan(mu / math.cos(math.radians(15))); eta = math.tan(lam) / math.tan(lam + phi)
    for load in (mc, mc + 1.0):
        tq = load * g * 0.002 / (2 * math.pi * eta)
        P(f'  마찰 {mu}: 효율 {eta * 100:.0f} %, {load:.1f} kg 을 올리는 토크 {tq:.3f} N*m, 나사 올림각 {math.degrees(lam):.1f}도 < 마찰각 {math.degrees(phi):.1f}도 -> 전원이 꺼져도 안 내려감')
P(f'  속도: 12 V 로는 역기전력 때문에 400~500 rpm 이 한계이고 12 V 밑으로 떨어지면 구동 보드가 저전압 오류로 선다. 24 V 승압기(5 A)로 먹이면 750 rpm 에서도 토크가 남는다 -> 25 mm/s, 오르내림 {H_HIGH - H_LOW:.0f} mm 에 {(H_HIGH - H_LOW) / 25:.0f} 초')
P(f'  승압기 전류: 모터 출력 0.10 N*m x 750 rpm = {0.10 * 750 * 2 * math.pi / 60:.0f} W, 구동 손실까지 20 W 로 보면 배터리에서 {20 / 12.0:.1f} A')
P(f'  끝 여유: 쓰는 범위 {H_LOW:g}~{H_HIGH:g}. 아래 스위치는 {SWB_Z + 40:.0f} 쯤에서, 위 스위치는 {SWT_Z + 20:g} 쯤에서 눌린다(어깨 막대 뒷면이 옆을 스치며 누르므로 지나쳐도 스위치는 멀쩡하다). 기계 끝은 검사_조립.txt 의 끝 여유')
d = 5.5e-3; f = (3.927 ** 2 / (2 * math.pi)) * (d / 4) * math.sqrt(200e9 / 7850) / 0.75 ** 2
P(f'  나사는 위 베어링에 매달려 당겨지므로 좌굴이 없다. 흔들림(위험 속도) 약 {f * 60:.0f} rpm > 750 rpm (골 지름 5.5, 길이 750, 한쪽 고정·한쪽 받침)')
P('== 주행 (허브 모터 8 인치, 12.8 V) ==')
m = mr + 1.0
P(f'  속도: 호버보드 모터 무부하 약 16 rpm/V(흔한 값, 확인 필요) -> 12.8 V 에서 약 205 rpm = {205 / 60 * math.pi * 0.2:.1f} m/s. 쓰는 속도 0.5 m/s = 48 rpm')
P(f'  힘: 토크 상수 약 0.6 N*m/A(16 rpm/V 에서 계산) -> 바퀴마다 10 A 면 6 N*m, 바퀴 둘의 미는 힘 {2 * 6 / RW * 1000:.0f} N. 로봇 무게 {m:.1f} kg 의 {2 * 6 / RW * 1000 / (m * g) * 100:.0f} %')
fw = 2 * math.sqrt((AXLE_D / 2) ** 2 - AXLE_FLAT ** 2); Fc = 4 * 750.0           # M5 를 0.75 N*m 로 조이면 볼트 하나 약 750 N (T = 0.2 F d)
Zc = (2 * 19) * CLAMP_H ** 2 / 6; sp = lambda F: F * 2 * CLAMP_BOLT_X / 4 / Zc          # 누름틀(폭 38, 축 밑 두께 CLAMP_H)의 굽힘 응력 MPa
P(f'  축 고정: 축의 깎인 면(폭 {fw:.1f} mm)이 축 받침(알루미늄) 밑면에, 아래 깎인 면이 알루미늄 깔판에 닿는다. 누름틀(PETG 출력, 축 밑 두께 {CLAMP_H:.0f})을 M5 4개로 0.75 N*m 씩 조이면 누르는 힘 약 {Fc / 1000:.0f} kN')
P(f'   돌림: 면이 들뜨기 시작하는 토크 {Fc * fw / 2 / 1000:.0f} N*m (전류 제한 10 A 의 6 N*m 의 {Fc * fw / 2 / 1000 / 6:.1f}배). 그보다 큰 순간 토크 15 N*m 에서는 벌리는 힘 {15 / (fw / 2000) / 1000:.1f} kN 을 누름틀과 볼트가 받는다')
P(f'   누름틀 굽힘 응력: 조임 힘에 {sp(Fc):.1f} MPa, 순간 토크에 {sp(15 / (fw / 2000)):.1f} MPa (출력물은 오래 걸리는 힘 10 MPa 아래, 순간 힘 30 MPa 아래로 잡는다). 깔판이 틀을 누르는 압력 {Fc / (AXP_W * AXP_L):.1f} MPa')
P('   틀이 눌려 조임이 풀리는 것은 스프링 와셔가 받아 주고, 처음 한 달 뒤 한 번 다시 조인다. 볼트가 풀려도 축은 틀의 홈 안에 있어 빠지지 않는다')
P(f'  배터리: 12.8 V x 20 Ah = 256 Wh')
P(f'  달려와서 넘기: 속도 0.3 m/s 의 운동 에너지 {0.5 * m * 0.09:.2f} J, 0.5 m/s {0.5 * m * 0.25:.2f} J. 앞쪽을 20 mm 드는 데 {m * (cr[0] / (CAS_X - CAS_OFF)) * g * 0.02:.2f} J (모터가 미는 일은 따로 더해짐)')
P(f'  밑면 틈: 배터리 걸이 밑 {BAT[4] - 4:.0f} mm, 뼈대 밑 {ZB:.0f} mm, 범퍼 밑 {BUMP[4]:.0f} mm. 20 mm 문턱에 배가 걸리지 않는다')

P('== 가속 한계 (뒤로 들림) ==')
import re
F = 2 * 6 / RW * 1000
for nm, r in re.findall(r'^\[(.+?)\].*?뒤 ([\d.]+)도', open(os.path.join(OUT, '검사_조립.txt'), encoding='utf-8').read(), re.M):
    at = g * math.tan(math.radians(float(r)))
    P(f'  [{nm}] 뒤 넘어짐 각 {r}도 -> 앞으로 {at:.1f} m/s2 넘게 가속하면(뒤로 가다 급히 서도 같다) 앞 캐스터가 뜬다. 모터가 낼 수 있는 가속 {F / m:.1f} m/s2 -> {"모터 힘으로는 못 넘긴다" if F / m < at else "모터 힘이 이 값을 넘는다: 가속 제한이 꼭 필요"}')
P(f'  -> 넘어짐 막이가 있어 가속 제한을 잘못 넣어도 뒤로 넘어가지 않는다(검사_조립.txt 의 괄호 값). 구동 보드 가속 제한(높이 400 위 1.5 m/s2, 아래 3 m/s2)은 흔들림을 줄이려고 그대로 둔다')

P('== 충전 자세 (로봇이 충전대에 닿은 채, 부품 바깥 상자로 셈) ==')
rec = json.load(open(os.path.join(OUT, '부품_기록.json'), encoding='utf-8')); asm = json.load(open(os.path.join(OUT, '조립_기록.json'), encoding='utf-8'))
def world(it, dz=0.0):
    b = rec[it['part']]['bbox']; R, t = it['R'], it['t']
    pts = [[sum(R[i][j] * c[j] for j in range(3)) + t[i] for i in range(3)] for c in ((b[a], b[1 + bb], b[2 + cc]) for a in (0, 3) for bb in (0, 3) for cc in (0, 3))]
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    return (lo[0], hi[0], lo[1], hi[1], lo[2] + dz, hi[2] + dz)
xf, xw = DOCK_X
zg = DOCK_STEP_Z - (DOCK_NOSE_Y - DOCK_LOW_Y)          # 넓은 코 밑 45 도 살이 시작하는 높이
dock = (('충전대 아래', (xf, xw, -DOCK_LOW_Y, DOCK_LOW_Y, 0, zg)), ('충전대 위', (xf, xw, -DOCK_NOSE_Y, DOCK_NOSE_Y, zg, 180)), ('벽판', (xw - 8, xw, -DOCK_WING_Y, DOCK_WING_Y, 0, 180)), ('표지판', (xw - 6, xw, -60, 60, 180, 240)), ('벽', (xw, xw + 500, -2000, 2000, 0, 3000)))
def gap(a, b):          # 두 상자 사이 틈(겹치면 음수)
    return max(max(a[2 * i] - b[2 * i + 1], b[2 * i] - a[2 * i + 1]) for i in range(3))
for h in (H_LOW, H_HIGH):
    boxes = [(it['comp'], world(it)) for it in asm['로봇']['items'] if it['part'] in rec] + [(it['comp'], world(it, h)) for it in asm['이동부']['items'] if it['part'] in rec]
    hit = [(n, dn) for n, b in boxes for dn, d in dock if gap(b, d) < -0.01]
    near = sorted(((gap(b, d), n, dn) for n, b in boxes for dn, d in dock))[:4]
    P(f'  승강 {h:.0f}: 부품 {len(boxes)}개, 충전대·벽에 겹치는 것 {hit if hit else "없음"}. 가장 가까운 곳: ' + ', '.join(f'{n} ~ {dn} {gp:.0f} mm' for gp, n, dn in near))
def cas_gap(w, r):          # 캐스터 회전축에서 코 모서리(앞면 xf, 반폭 w)까지 거리 - 그 높이의 바퀴 회전 반지름
    return math.hypot(max(xf - CAS_X, 0), max(CAS_Y - w, 0)) - r
low = cas_gap(DOCK_LOW_Y, CAS_OFF + CAS_D / 2)
mid = min(cas_gap(DOCK_LOW_Y + (z - zg), math.hypot(CAS_OFF + math.sqrt(max((CAS_D / 2) ** 2 - (z - CAS_D / 2) ** 2, 0)), CAS_W / 2)) for z in [zg + 0.5 * i for i in range(int((min(DOCK_STEP_Z, CAS_D) - zg) * 2) + 1)])
P(f'  앞 캐스터가 한 바퀴 돌 때 충전대까지 가장 가까운 틈: 아래쪽 코(반폭 {DOCK_LOW_Y:.0f}) {low:.0f} mm, 45 도 살(높이 {zg:.0f}~{DOCK_STEP_Z:.0f}) {mid:.0f} mm. 넓은 코(높이 {DOCK_STEP_Z:.0f} 위)는 바퀴(높이 {CAS_D:.0f}) 위다')
open(os.path.join(OUT, '계산.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
