"""견고함 계산: 손끝이 얼마나 처지고 흔들리는지 (mm). 보(beam) 공식으로 손계산한 값이다.
실행: python -X utf8 stiffness.py  -> out/계산_견고함.txt
프로파일 단면 값은 가벼운 등급 카탈로그 값보다 낮게 잡은 [어림]. 팔(SO-101) 자체의 처짐·서보 유격은 넣지 않았다(구조만)."""
import os, math
import params as P
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
E, G, g = 69000.0, 26000.0, 9.81           # 알루미늄 N/mm2
SEC = {  # 단면 2차 모멘트 mm4 (약한 쪽, 강한 쪽), 비틀림 상수 mm4  [어림, 낮게]
    '2040': (0.7e4 * 1.6, 4.5e4, 1.0e4), '3030': (2.6e4, 2.6e4, 1.5e4), '4040': (8.0e4, 8.0e4, 4.0e4), '4080': (1.4e5, 5.0e5, 1.2e5), '2020': (0.65e4, 0.65e4, 0.3e4)}
L = []; W = L.append
REACH = 400.0                               # 어깨에서 손끝까지 앞으로 뻗은 거리
x_col = -155.0
arm_off = P.ARM_X - x_col                   # 기둥 가운데에서 어깨까지
tip_off = arm_off + REACH                   # 기둥 가운데에서 손끝까지

def static(col, Lc, payload, base_rot, bar_free):   # bar_free: 어깨 막대에서 붙잡힌 곳과 팔 받침 첫 볼트 사이 길이(v3 는 등뼈 이음쇠가 y 50 까지, 받침 볼트가 y 72 부터)
    """맨 위, 양팔 앞으로 뻗음, 한 손에 payload kg. 손끝 처짐 성분(mm)"""
    Iy = SEC[col][1]
    M = g * (P.M_CARRIAGE * 80 + 2 * P.M_ARM * (arm_off + 150) + payload * tip_off)           # N·mm, 기둥을 앞으로 꺾는 모멘트
    th_col = M * Lc / (E * Iy)                                                                  # 기둥 끝 기울기 rad
    Marm = g * (P.M_ARM * 150 + payload * REACH)                                                # 어깨 막대를 비트는 모멘트(한 팔)
    th_bar = Marm * bar_free / (G * SEC['2040'][2])
    th_blk = 2 * 0.010 / P.BLK_GAP                                                              # 블록 틈 0.01 mm 씩 [어림]
    th_base = M / base_rot
    return M / 1000, dict(기둥_휨=th_col * tip_off, 기둥_밑_이음=th_base * tip_off, 레일_블록_틈=th_blk * tip_off, 어깨_막대_비틀림=th_bar * REACH)

# 기둥 밑 이음의 회전 강성 (N·mm/rad)
# v3: 기둥이 바닥(160)과 허리(285) 두 높이에서 잡힘. 간격 125 mm. 허리 가로대 3030(길이 350, 가운데 하중) + 몸통 기둥 2020 두 개(높이 120)
kx_waist = 1 / (350 ** 3 / (48 * E * SEC['3030'][0]) + 120 ** 3 / (2 * 3 * E * SEC['2020'][0]) + 1 / 4000.0)   # 마지막 항: 볼트 이음 미끄러짐 여유 [어림]
k_strut = 1 / (2 / 5000.0 + 260 / (E * 150.0))      # 버팀대 하나: 양 끝 꺾쇠 이음 5,000 N/mm 씩 [어림] + 2020 늘어남
kx_strut, ky_strut = 2 * k_strut * 0.79 ** 2, 2 * k_strut * 0.50 ** 2   # 버팀대 방향 성분: 앞뒤 0.79, 좌우 0.50
base_v3 = (kx_waist + kx_strut) * 125 ** 2
# v2: 4040 이 3030 위에 브래킷 2개로만 섬(받침 폭 40 mm) + 버팀대 2020 두 개가 중간(높이 약 400)까지
base_v2 = (1 / (1 / 4000.0 + 1 / 6000.0)) * 40 ** 2 + 2 * E * 78.0 / 500 * 0.5 * 240 ** 2 * 0.05   # 버팀대는 끝 이음이 약해 5 % 만 유효 [어림]

W('견고함 계산 (구조만. SO-101 팔 자체의 처짐과 서보 유격은 따로다)')
W(f'가정: 알루미늄 E {E:.0f} N/mm2, 이동부 {P.M_CARRIAGE} kg, 팔 {P.M_ARM} kg x 2, 손끝은 어깨 앞 {REACH:.0f} mm')
W('')
W('1) 맨 위에서 양팔을 앞으로 뻗고 한 손에 0.5 kg 을 들 때 손끝 처짐')
for name, col, Lc, br, bf in (('v2 (기둥 4040, 밑에서만 잡힘)', '4040', 825 + 55 - 160, base_v2, 105.0), ('v3 (기둥 4080 x 900, 밑 + 허리 가로대 + 벌어진 버팀대 2 개)', '4080', 825 + 95 - 300, base_v3, 35.0)):
    M0, d0 = static(col, Lc, 0.0, br, bf); M1, d1 = static(col, Lc, 0.5, br, bf)
    W(f'  {name}: 기둥을 꺾는 힘 {M1:.1f} N·m')
    for k in d1: W(f'     {k.replace("_", " ")}: {d1[k]:.2f} mm (물건을 들어서 늘어난 몫 {d1[k] - d0[k]:.2f})')
    W(f'     합계 {sum(d1.values()):.2f} mm, 그중 0.5 kg 을 들 때 더 처지는 양 {sum(d1.values()) - sum(d0.values()):.2f} mm')
W('')
W('2) 급정거 (넘어지기 직전인 4.0 m/s2 로 멈출 때) 손끝이 앞뒤로 흔들리는 양과 흔들림 빠르기')
m_top = P.M_CARRIAGE + 2 * P.M_ARM + 0.5
for name, col, Lc, br in (('v2', '4040', 720.0, base_v2), ('v3', '4080', 620.0, base_v3)):
    F = m_top * 4.0; k_col = 3 * E * SEC[col][1] / Lc ** 3; k_base = br / (Lc + 140) ** 2
    k = 1 / (1 / k_col + 1 / k_base); f = math.sqrt(k * 1000 / m_top) / (2 * math.pi)
    W(f'  {name}: 관성력 {F:.0f} N, 기둥 위 끝 밀림 {F / k:.2f} mm (기둥 휨 {F / k_col:.2f} + 밑 이음 {F / k_base:.2f}), 앞뒤 흔들림 고유 진동수 약 {f:.0f} Hz')
W('   고유 진동수가 높을수록 멈춘 뒤 떨림이 빨리 가라앉는다. 10 Hz 아래면 눈에 보이게 출렁인다.')
W('')
W('3) 손끝을 옆으로 10 N (약 1 kg 무게) 으로 밀 때 옆으로 밀리는 양 (v3, 맨 위)')
Lc = 620.0
d_bend = 10 * Lc ** 3 / (3 * E * SEC['4080'][0]); T = 10 * tip_off; d_tw = T * Lc / (G * SEC['4080'][2]) * tip_off
d_roll = 0.02 / 10.0 * tip_off             # 블록 좌우 틈 0.02 mm, 볼 줄 사이 10 mm [어림]
W(f'  기둥 옆 휨 {d_bend:.2f} + 기둥 비틀림 {d_tw:.2f} + 레일 블록 틈(힘과 상관없는 헐거움) 최대 {d_roll:.2f} = {d_bend + d_tw + d_roll:.2f} mm')
W(f'  레일 블록이 버티는 비틀림 정격 2 개 합 약 76 N·m, 걸리는 값 {T / 1000:.1f} N·m')
W(f'  허리 버팀대의 좌우 강성 {ky_strut:.0f} N/mm (앞뒤 {kx_strut:.0f} N/mm): 밑 이음 몫 {10 * (Lc + 140) ** 2 / (ky_strut * 125 ** 2) * tip_off / (Lc + 140):.2f} mm 는 위 합계와 별도')
W('  헐거움이 거슬리면 가벼운 예압(Z1) 블록을 고르거나 MGN15 로 바꾼다(값 차이 몇 천 원).')
W('')
W('4) 문턱을 넘을 때 (바퀴 하나에 평소의 3 배 힘이 걸린다고 봄)')
Fw = 6.2 * g * 3; arm_ = 235 - 190.0; M = Fw * arm_
sig = 32 * M / (math.pi * P.AXLE_D ** 3)
W(f'  바퀴 하나 힘 {Fw:.0f} N, 고정대 밖으로 나온 축 길이 {arm_:.0f} mm, 축을 꺾는 힘 {M / 1000:.1f} N·m')
W(f'  축(강철 지름 {P.AXLE_D:.0f}) 응력 {sig:.0f} N/mm2 (강철 항복 250 이상, 여유 {250 / sig:.0f} 배)')
pr = (M / (37 * 2 / 3) + Fw) / (P.AXLE_D * 37 / 2)
W(f'  출력 고정대(폭 37 mm)가 축에 눌리는 압력 {pr:.1f} N/mm2 (PLA 약 50, 여유 {50 / pr:.0f} 배). 속을 꽉 채워 출력')
Tq = Fw * 60.0; th = Tq * 210 / (G * SEC['3030'][2])
W(f'  옆 가로대 3030 비틀림 {math.degrees(th):.2f}° (평소 {math.degrees(th) / 3:.2f}°) -> 바퀴가 그만큼 기운다. 바퀴 끝에서 {th * 82.5:.2f} mm')
Fb = Fw * 60 / 46.0 / 2
W(f'  고정대 볼트 M5 4 개: 볼트 하나에 약 {Fb:.0f} N (M5 허용 약 3,000 N). 모터가 도는 반대 힘은 축의 깎인 면을 고정대 구멍이 물어서 받는다')
d_frame = (17.0 * g) * 480 ** 3 / (48 * E * 2 * SEC['3030'][0])
W(f'  틀 전체 처짐(옆 가로대 2 개, 바퀴와 뒤 바퀴 사이 480 mm 가운데에 17 kg): {d_frame:.2f} mm')
W('')
W('5) 승강 나사가 받는 힘')
W(f'  올리는 무게 {m_top * g:.0f} N. T10 너트(황동) 허용 수백 N 이상, 급정거 관성은 레일이 받고 나사는 위아래 힘만 받는다')
W('')
W('못 넣은 것: 볼트 이음의 실제 미끄러짐, 출력 부품의 층 사이 강도, 프로파일의 실제 단면 값(판매처마다 다름). 조립 뒤 손끝에 추를 달아 재면 바로 확인된다.')
open(os.path.join(OUT, '계산_견고함.txt'), 'w', encoding='utf-8').write('\n'.join(L))
print('\n'.join(L))
