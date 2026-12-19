# 강성·승강·주행 계산 (솔리드웍스 질량 결과 out/질량.json 을 읽는다). 실행: python calc.py  -> ../out/계산.txt 에 덧붙임
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dims import *
OUT = os.path.join(HERE, '..', 'out'); L = []
def P(*a):
    t = ' '.join(str(x) for x in a); print(t); L.append(t)
q = json.load(open(os.path.join(OUT, '질량.json'))); mc, cc = q['carriage']; mr, cr = q['robot_low']
g = 9.81; xm = (UP_X[0] + UP_X[1]) / 2
P('== 강성 (맨 위, 양팔 앞으로 뻗음, 손마다 0.5 kg) ==')
arm_x = ARM_X + 138 - xm; hand_x = ARM_X + 391 - xm; rest = mc - 2 * 0.632; rest_x = (mc * cc[0] - 2 * 0.632 * (ARM_X + 45)) / rest - xm
M = (2 * 0.632 * arm_x + 2 * 0.5 * hand_x + rest * rest_x) * g / 1000
P(f'  기둥에 걸리는 모멘트: 팔 2 x 0.632 kg x {arm_x:.0f} mm + 손짐 2 x 0.5 kg x {hand_x:.0f} mm + 이동부 나머지 {rest:.2f} kg x {rest_x:.0f} mm = {M:.2f} N*m')
E, I = 70e9, 2 * 2.9e-8; Lm = (H_HIGH + 60 - ZT) / 1000; slope = M * Lm / (E * I)
d1 = slope * hand_x; P(f'  (가) 기둥 굽힘: 2040 두 줄만 셈(레일·뒤판 도움은 뺌, 한 줄 2.9 cm4), 길이 {Lm * 1000:.0f} mm -> 기울기 {slope * 1000:.2f} mrad, 손끝 처짐 {d1:.2f} mm')
wb = CAS_X - CAS_OFF; dF = M / (wb / 1000); tilt = (dF / (2 * 50) + dF / (2 * 100)) / wb
d2 = tilt * hand_x; P(f'  (나) 바퀴 눌림: 앞뒤 짐 이동 {dF:.0f} N, 바퀴 하나 스프링 상수 앞 50·뒤 100 N/mm(추정) -> 차체 기울기 {tilt * 1000:.2f} mrad, 손끝 {d2:.2f} mm')
d3 = 0.05 / (BLK_Z[1] - BLK_Z[0]) * hand_x; P(f'  (다) 레일 블록 유격: 블록 사이 {BLK_Z[1] - BLK_Z[0]:.0f} mm, 유격 0.05 mm(싼 레일 가정) -> 손끝 {d3:.2f} mm')
T = (0.632 * 138 + 0.5 * 391) * g / 1000; th = T * ((ARM_Y - PL_Y) / 1000) / (26e9 * 18000e-12)
d4 = th * 391; P(f'  (라) 어깨 막대 비틀림: 팔 하나 {T:.2f} N*m, 비틀림 길이 {ARM_Y - PL_Y:.0f} mm, 2080 비틀림 상수 18000 mm4(추정) -> 손끝 {d4:.2f} mm')
d5 = 0.6e-3 * hand_x; P(f'  (마) 이동판(출력물, 탄성 계수 2.3 GPa 가정)과 버팀살: 기울기 0.6 mrad 로 어림 -> 손끝 {d5:.2f} mm. 만든 뒤 재서 확인할 값')
P(f'  합계 약 {d1 + d2 + d3 + d4 + d5:.1f} mm (우리 구조 몫. SO-101 팔 자체의 처짐·서보 유격은 따로이고 이보다 크다)')
P('== 승강 (T8 리드 2 mm, 폐루프 스테퍼 NEMA17, 12 V) ==')
lam = math.atan(2 / (math.pi * 7.0))
for mu in (0.1, 0.2):
    phi = math.atan(mu / math.cos(math.radians(15))); eta = math.tan(lam) / math.tan(lam + phi)
    for load in (mc, mc + 1.0):
        tq = load * g * 0.002 / (2 * math.pi * eta)
        P(f'  마찰 {mu}: 효율 {eta * 100:.0f} %, {load:.1f} kg 을 올리는 토크 {tq:.3f} N*m, 나사 올림각 {math.degrees(lam):.1f}도 < 마찰각 {math.degrees(phi):.1f}도 -> 전원이 꺼져도 안 내려감')
P(f'  속도: 12 V 에서 토크가 꺾이기 시작하는 속도 약 378 rpm(v4 와 같은 모터 가정). 750 rpm 에서 남는 토크 약 0.14 N*m 로 필요한 값의 3배 -> 25 mm/s, 오르내림 {H_HIGH - H_LOW:.0f} mm 에 {(H_HIGH - H_LOW) / 25:.0f} 초')
d = 5.5e-3; f = (3.927 ** 2 / (2 * math.pi)) * (d / 4) * math.sqrt(200e9 / 7850) / 0.75 ** 2
P(f'  나사는 위 베어링에 매달려 당겨지므로 좌굴이 없다. 흔들림(위험 속도) 약 {f * 60:.0f} rpm > 750 rpm (골 지름 5.5, 길이 750, 한쪽 고정·한쪽 받침)')
P('== 주행 (허브 모터 8 인치, 12.8 V) ==')
m = mr + 0.8
P(f'  속도: 호버보드 모터 무부하 약 16 rpm/V(흔한 값, 확인 필요) -> 12.8 V 에서 약 205 rpm = {205 / 60 * math.pi * 0.2:.1f} m/s. 쓰는 속도 0.5 m/s = 48 rpm')
P(f'  힘: 토크 상수 약 0.6 N*m/A(16 rpm/V 에서 계산) -> 바퀴마다 10 A 면 6 N*m, 바퀴 둘의 미는 힘 {2 * 6 / RW * 1000:.0f} N. 로봇 무게 {m:.1f} kg 의 {2 * 6 / RW * 1000 / (m * g) * 100:.0f} %')
P(f'  축 고정쇠가 받는 반력 토크 6 N*m: 고정쇠 볼트 간격 38 mm 로 받으면 볼트 줄마다 {6 / 0.038:.0f} N')
P(f'  배터리: 12.8 V x 20 Ah = 256 Wh (v4 는 25.6 V x 9.9 Ah = 253 Wh)')
P(f'  달려와서 넘기: 속도 0.3 m/s 의 운동 에너지 {0.5 * m * 0.09:.2f} J, 0.5 m/s {0.5 * m * 0.25:.2f} J. 앞쪽을 20 mm 드는 데 {m * (cr[0] / (CAS_X - CAS_OFF)) * g * 0.02:.2f} J (모터가 미는 일은 따로 더해짐)')
P(f'  밑면 틈: 배터리 걸이 밑 {BAT[4] - 4:.0f} mm, 뼈대 밑 {ZB:.0f} mm, 범퍼 밑 {BUMP[4]:.0f} mm. 20 mm 문턱에 배가 걸리지 않는다')
open(os.path.join(OUT, '계산.txt'), 'a', encoding='utf-8').write('\n'.join(L) + '\n')
