# 집안일 로봇 v6 의 부품을 솔리드웍스에 만든다(스케치 + 피처). 전용 솔리드웍스가 켜져 있어야 한다(_sw_pid.txt).
# 실행: C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 build_parts.py [부품이름 ...]   (이름이 없으면 전부)
# 결과: ../parts/*.SLDPRT, ../out/부품_기록.json
import sys, os, json, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from swlib import *
from dims import *

PARTS = os.path.normpath(os.path.join(HERE, '..', 'parts')); OUT = os.path.normpath(os.path.join(HERE, '..', 'out'))
REG = {}          # 이름 -> (함수, 구분)   구분: 출력 / 구매 / 보유
def part(name, kind):
    def deco(fn): REG[name] = (fn, kind); return fn
    return deco
def P(name, define): return Part(name, PARTS, define=define)
def ys(s, a, b): return tuple(sorted((s * a, s * b)))
def along(axis, tol=1e-3):
    i = 'xyz'.index(axis)
    return lambda p0, p1: all(abs(p0[j] - p1[j]) < tol for j in range(3) if j != i) and abs(p0[i] - p1[i]) > tol
def near(v, t, tol=1e-3): return abs(v - t) < tol

# ================= 구매 부품 (모양은 바깥 치수와 구멍 자리만) =================
def profile(p, axis, a, b, cu, cv, wu, wv):
    """20 계열 프로파일. 단면 가운데 (cu, cv), 크기 wu x wv"""
    p.add('몸통', axis, a, b, [('rect', cu - wu / 2, cu + wu / 2, cv - wv / 2, cv + wv / 2)])
    nu, nv = int(round(wu / 20)), int(round(wv / 20)); cut = []
    for i in range(nu):
        u = cu - wu / 2 + 10 + 20 * i
        cut += [('rect', u - 3.1, u + 3.1, cv - wv / 2 - 1, cv - wv / 2 + 6), ('rect', u - 3.1, u + 3.1, cv + wv / 2 - 6, cv + wv / 2 + 1)]
    for j in range(nv):
        v = cv - wv / 2 + 10 + 20 * j
        cut += [('rect', cu - wu / 2 - 1, cu - wu / 2 + 6, v - 3.1, v + 3.1), ('rect', cu + wu / 2 - 6, cu + wu / 2 + 1, v - 3.1, v + 3.1)]
    cut += [('circle', cu - wu / 2 + 10 + 20 * i, cv - wv / 2 + 10 + 20 * j, 4.2) for i in range(nu) for j in range(nv)]
    p.sub('홈', axis, None, None, cut)

KGM = {(20, 20): 0.50, (20, 40): 0.85}     # 프로파일 1 m 무게(어림)
def prof_part(name, axis, a, b, cu, cv, wu, wv, expect):
    p = P(name, False); profile(p, axis, a, b, cu, cv, wu, wv)
    m = KGM[tuple(sorted((int(wu), int(wv))))] * abs(b - a) / 1000
    return p, p.finish(C_ALU, mass=m, expect=expect, props={'설명': f'알루미늄 프로파일 {int(min(wu, wv))}{int(max(wu, wv))}, 길이 {abs(b - a):g} mm', '구분': '구매'})

ZM = (ZB + ZT) / 2
@part('옆세로대_2040_L530', '구매')
def _(): return prof_part('옆세로대_2040_L530', 'x', SR_X[0], SR_X[1], SR_Y, ZM, 40, 20, (SR_X[0], SR_X[1], SR_Y - 20, SR_Y + 20, ZB, ZT))
# 폭 80 자리(앞 가로대, 기둥 받침대, 어깨 막대)는 2040 두 줄이다. 부품은 뒤쪽 줄 자리에 만들고 조립에서 x +40 으로 한 줄 더 넣는다
@part('앞가로대_2040_L400', '구매')
def _(): return prof_part('앞가로대_2040_L400', 'y', -FB_Y, FB_Y, FB_X[0] + 20, ZM, 40, 20, (FB_X[0], FB_X[0] + 40, -FB_Y, FB_Y, ZB, ZT))
@part('기둥받침대_2040_L230', '구매')
def _(): return prof_part('기둥받침대_2040_L230', 'y', -MB_Y, MB_Y, MB_X[0] + 20, ZM, 40, 20, (MB_X[0], MB_X[0] + 40, -MB_Y, MB_Y, ZB, ZT))
@part('뒤가로대_2040_L230', '구매')
def _(): return prof_part('뒤가로대_2040_L230', 'y', -MB_Y, MB_Y, (RB_X[0] + RB_X[1]) / 2, ZM, 40, 20, (RB_X[0], RB_X[1], -MB_Y, MB_Y, ZB, ZT))
@part('축받침_2040_L80', '구매')
def _(): return prof_part('축받침_2040_L80', 'x', AXS_X[0], AXS_X[1], SR_Y, ZB - AXS_H / 2, 40, 20, (AXS_X[0], AXS_X[1], SR_Y - 20, SR_Y + 20, ZB - AXS_H, ZB))
@part('기둥_2040_L800', '구매')
def _(): return prof_part('기둥_2040_L800', 'z', UP_Z[0], UP_Z[1], (UP_X[0] + UP_X[1]) / 2, UP_Y, 40, 20, (UP_X[0], UP_X[1], UP_Y - 10, UP_Y + 10, UP_Z[0], UP_Z[1]))
@part('어깨막대_2040_L420', '구매')
def _(): return prof_part('어깨막대_2040_L420', 'y', -BAR_Y, BAR_Y, BAR_X[0] + 20, (BAR_Z[0] + BAR_Z[1]) / 2, 40, 20, (BAR_X[0], BAR_X[0] + 40, -BAR_Y, BAR_Y, BAR_Z[0], BAR_Z[1]))
@part('카메라대_2020_L260', '구매')
def _(): return prof_part('카메라대_2020_L260', 'z', MAST_Z[0], MAST_Z[1], (MAST_X[0] + MAST_X[1]) / 2, 0, 20, 20, (MAST_X[0], MAST_X[1], -10, 10, MAST_Z[0], MAST_Z[1]))

@part('축누름틀', '출력')
def _():
    p = P('축누름틀', True); zt = ZB - AXS_H - CLAMP_GAP; zc = RW - AXLE_FLAT - AXP_T; z0 = zc - CLAMP_H; y0, y1 = SR_Y - 19, SR_Y + 19     # 왼쪽. 오른쪽은 같은 부품
    p.box('몸', CLAMP_X[0], CLAMP_X[1], y0, y1, z0, zt)
    p.cutbox('축길', -10.4, 10.4, y0 - 1, y1 + 1, zc, zt + 1)          # 폭 20.8: 바닥에 스테인리스 깔판(폭 15)이 깔리고 그 위에 축(지름 16)이 놓인다
    p.sub('볼트구멍_M5', 'z', z0, zt, [('circle', sx * CLAMP_BOLT_X, y, 5.5) for sx in (1, -1) for y in SLOT_Y])
    return fin(p, (CLAMP_X[0], CLAMP_X[1], y0, y1, z0, zt), '축 누름틀: 허브 모터 축을 밑에서 받쳐 M5 x 50 4개로 축 받침 밑면 홈에 당긴다. 축의 깎인 면이 축 받침(알루미늄)에 눌려 돌지 못한다. 속을 다 채워 뽑는다')

@part('축깔판', '구매')
def _():
    p = P('축깔판', False); zf = RW - AXLE_FLAT
    p.box('판', -AXP_W / 2, AXP_W / 2, SR_Y - AXP_L / 2, SR_Y + AXP_L / 2, zf - AXP_T, zf)
    p.sub('구멍', 'z', None, None, [('circle', 0, y, 5.5) for y in SLOT_Y])
    return p, p.finish(C_STEEL, mass=0.012, expect=(-AXP_W / 2, AXP_W / 2, SR_Y - AXP_L / 2, SR_Y + AXP_L / 2, zf - AXP_T, zf), props={'설명': '20 계열 일자 이음판 2구멍(스테인리스, 35 x 15, 두께는 어림 3): 축의 아래 깎인 면과 누름틀 사이에 깔아 플라스틱이 패이지 않게 한다', '구분': '구매'})

@part('이음판_2구멍', '구매')
def _():
    p = P('이음판_2구멍', False); zc = ZB                       # 왼쪽 앞. 세로대 안쪽 면 홈과 축 받침 안쪽 면 홈을 잇는다
    p.box('판', LINK_X - AXP_W / 2, LINK_X + AXP_W / 2, SR_Y - 20 - AXP_T, SR_Y - 20, zc - AXP_L / 2, zc + AXP_L / 2, axis='y')
    p.sub('구멍', 'y', None, None, [('circle', LINK_X, zc - 10, 5.5), ('circle', LINK_X, zc + 10, 5.5)])
    return p, p.finish(C_STEEL, mass=0.012, expect=(LINK_X - AXP_W / 2, LINK_X + AXP_W / 2, SR_Y - 20 - AXP_T, SR_Y - 20, zc - AXP_L / 2, zc + AXP_L / 2), props={'설명': '20 계열 일자 이음판 2구멍(스테인리스, 35 x 15, 구멍 간격 20, M5. 두께는 어림 3)', '구분': '구매'})

@part('허브모터바퀴_8인치', '구매')
def _():
    p = P('허브모터바퀴_8인치', False)
    p.add('타이어', 'y', WY - TIRE_W / 2, WY + TIRE_W / 2, [('circle', 0, RW, 2 * RW - 16)])
    p.add('타이어접지면', 'y', WY - TIRE_W / 2 + 7, WY + TIRE_W / 2 - 7, [('circle', 0, RW, 2 * RW)])
    p.add('모터몸통', 'y', WY - HUB_W / 2, WY + HUB_W / 2, [('circle', 0, RW, HUB_D)])
    p.add('축', 'y', AXLE_Y0, WY - HUB_W / 2 + 1, [('circle', 0, RW, AXLE_D)])
    y1 = WY - HUB_W / 2 - 0.5                                   # 축의 깎인 면 두 곳(위·밑): 위쪽 면이 축 받침 밑면에 닿는다
    p.cutbox('축평면_위', -AXLE_D, AXLE_D, AXLE_Y0 - 1, y1, RW + AXLE_FLAT, RW + AXLE_D, axis='y')
    p.cutbox('축평면_밑', -AXLE_D, AXLE_D, AXLE_Y0 - 1, y1, RW - AXLE_D, RW - AXLE_FLAT, axis='y')
    return p, p.finish(C_TIRE, mass=M_HUB, expect=(-RW, RW, AXLE_Y0, WY + HUB_W / 2, 0, 2 * RW), props={'설명': '호버보드 허브 모터 8 인치(타이어 포함 지름 200, 한쪽 축 지름 16, 홀 센서 내장)', '구분': '구매'})

@part('캐스터_100', '구매')
def _():
    p = P('캐스터_100', False); cx, cy = CAS_X, CAS_Y; wx = cx - CAS_OFF; H = CAS_H
    p.box('판', cx - 42.5, cx + 42.5, cy - 52.5, cy + 52.5, H - 3, H)
    p.add('회전부', 'z', 102, H - 2, [('circle', cx, cy, 60)])
    p.box('포크윗판', wx - 22, cx + 22, cy - 21, cy + 21, 99, 104)
    p.add('포크옆판', 'y', cy + 17, cy + 21, [('poly', [(wx - 18, 104), (cx + 20, 104), (wx + 14, 36), (wx - 14, 36)])])
    p.add('포크옆판2', 'y', cy - 21, cy - 17, [('poly', [(wx - 18, 104), (cx + 20, 104), (wx + 14, 36), (wx - 14, 36)])])
    p.add('바퀴', 'y', cy - CAS_W / 2, cy + CAS_W / 2, [('circle', wx, CAS_D / 2, CAS_D)])
    p.add('바퀴축', 'y', cy - 21, cy + 21, [('circle', wx, CAS_D / 2, 10)])
    p.sub('판구멍', 'z', H - 3, H, [('circle', cx + sx * 30, cy + sy * 40, 9) for sx in (1, -1) for sy in (1, -1)])
    return p, p.finish(C_STEEL, mass=0.5, expect=(wx - 50, cx + 42.5, cy - 52.5, cy + 52.5, 0, H), props={'설명': '평판 회전 캐스터 지름 100 (전고 127~128, 판 105 x 85, 구멍 80 x 60)', '구분': '구매'})

@part('브래킷_2020', '구매')
def _():
    p = P('브래킷_2020', False)            # 모서리가 원점, 다리는 +x 와 +z, 폭은 y ±8.5
    p.add('몸', 'y', -8.5, 8.5, [('poly', [(0, 0), (20, 0), (20, 4), (4, 20), (0, 20)])])
    p.sub('볼트자리1', 'z', 4, 30, [('circle', 12, 0, 10)])
    p.sub('볼트자리2', 'x', 4, 30, [('circle', 0, 12, 10)])
    p.sub('구멍1', 'z', None, None, [('circle', 12, 0, 5.5)])
    p.sub('구멍2', 'x', None, None, [('circle', 0, 12, 5.5)])
    return p, p.finish(C_ALU, mass=0.012, expect=(0, 20, -8.5, 8.5, 0, 20), props={'설명': '20 계열 ㄴ자 이음쇠(다리 20, 폭 17, M5 2개)', '구분': '구매'})

@part('레일_MGN12_L800', '구매')
def _():
    p = P('레일_MGN12_L800', False)
    p.box('레일', RAIL_X[0], RAIL_X[1], UP_Y - 6, UP_Y + 6, RAIL_Z[0], RAIL_Z[1], axis='z')
    p.sub('구멍', 'x', None, None, [('circle', UP_Y, RAIL_Z[0] + 12.5 + 25 * i, 3.5) for i in range(32)])
    return p, p.finish(C_STEEL, mass=0.52, expect=(RAIL_X[0], RAIL_X[1], UP_Y - 6, UP_Y + 6, RAIL_Z[0], RAIL_Z[1]), props={'설명': 'MGN12 레일 800 mm (구멍 간격 25, M3)', '구분': '구매'})

@part('블록_MGN12H', '구매')
def _():
    p = P('블록_MGN12H', False); zc = BLK_Z[0]
    p.box('몸', BLK_X[0], BLK_X[1], UP_Y - BLK_W / 2, UP_Y + BLK_W / 2, zc - BLK_L / 2, zc + BLK_L / 2, axis='z')
    p.sub('레일자리', 'z', None, None, [('rect', BLK_X[0] - 1, RAIL_X[1] + 0.5, UP_Y - 6.4, UP_Y + 6.4)])
    p.sub('나사구멍', 'x', BLK_X[1] - 3.5, BLK_X[1], [('circle', UP_Y + a, zc + b, 2.5) for a in (-10, 10) for b in (-10, 10)])
    return p, p.finish(C_STEEL, mass=0.054, expect=(BLK_X[0], BLK_X[1], UP_Y - 13.5, UP_Y + 13.5, zc - 22.7, zc + 22.7), props={'설명': 'MGN12H 블록 (27 x 45.4, M3 4개 20 x 20)', '구분': '구매'})

@part('승강나사_T8_L750', '구매')
def _():
    p = P('승강나사_T8_L750', False)
    p.add('나사', 'z', SCREW_Z[0], SCREW_Z[1], [('circle', XS, 0, 8)])
    return p, p.finish(C_STEEL, mass=0.27, props={'설명': '사다리꼴 나사 T8, 리드 2 mm(피치 2, 1줄), 길이 750', '구분': '구매'})

@part('나사너트_T8', '구매')
def _():
    p = P('나사너트_T8', False)          # 이동부 기준 z
    p.add('턱', 'z', 74.5, 78, [('circle', XS, 0, 22)])
    p.add('몸', 'z', 77, 89.5, [('circle', XS, 0, 10.2)])
    p.sub('나사구멍', 'z', None, None, [('circle', XS, 0, 8.2)] + [('circle', XS + 8 * math.cos(math.radians(a)), 8 * math.sin(math.radians(a)), 3.5) for a in (45, 135, 225, 315)])
    return p, p.finish(C_BRASS, mass=0.02, props={'설명': 'T8 리드 2 황동 너트(턱 지름 22, 구멍 4개 지름 16 원)', '구분': '구매'})

@part('승강모터_NEMA17_폐루프', '구매')
def _():
    p = P('승강모터_NEMA17_폐루프', False)
    p.box('몸', XS - 21, XS + 21, -21, 21, 176, 216)
    p.box('구동보드', XS - 19, XS + 19, -19, 19, 156, 177)
    p.add('앞턱', 'z', 215, 218, [('circle', XS, 0, 22)])
    p.add('축', 'z', 215, 240, [('circle', XS, 0, 5)])
    return p, p.finish(C_MOTOR, mass=M_LIFT, expect=(XS - 21, XS + 21, -21, 21, 156, 240), props={'설명': 'NEMA17 스테퍼 + 폐루프 구동 보드(MKS SERVO42D 급), 24 V (승압기에서)', '구분': '구매'})

@part('커플러_5-8', '구매')
def _():
    p = P('커플러_5-8', False)
    p.add('몸', 'z', 228, 253, [('circle', XS, 0, 19)])
    p.sub('구멍', 'z', None, None, [('circle', XS, 0, 8)])
    return p, p.finish(C_ALU, mass=0.02, props={'설명': '유연 커플러 5 mm - 8 mm (지름 19, 길이 25)', '구분': '구매'})

@part('베어링_608', '구매')
def _():
    p = P('베어링_608', False); z1 = UP_Z[1] + 14
    p.add('몸', 'z', z1 - 7, z1, [('circle', XS, 0, 22)])
    p.sub('구멍', 'z', None, None, [('circle', XS, 0, 8)])
    return p, p.finish(C_STEEL, mass=0.012, props={'설명': '베어링 608ZZ (8 x 22 x 7)', '구분': '구매'})

@part('축칼라_8', '구매')
def _():
    p = P('축칼라_8', False); z0 = UP_Z[1] + 14
    p.add('몸', 'z', z0, z0 + 8, [('circle', XS, 0, 16)])
    p.sub('구멍', 'z', None, None, [('circle', XS, 0, 8)])
    return p, p.finish(C_STEEL, mass=0.01, props={'설명': '축 칼라 안지름 8 (나사를 위에서 매다는 턱)', '구분': '구매'})

@part('배터리_12V20Ah', '구매')
def _():
    p = P('배터리_12V20Ah', False); p.box('몸', *BAT)
    return p, p.finish(C_BAT, mass=M_BAT, expect=BAT, props={'설명': '리튬인산철 12.8 V 20 Ah, BMS 내장 (181 x 77 x 170). 눕혀서 단자를 앞으로 둔다', '구분': '구매'})

def lump(name, box, color, mass, desc, kind='구매'):
    p = P(name, False); p.box('몸', *box)
    return p, p.finish(color, mass=mass, expect=box, props={'설명': desc, '구분': kind})
def post(name, x, y, z1, depth, d, dh, color, mass, desc):
    """패널에 꽂는 둥근 부품: 몸(지름 d, 윗면 z1 아래로 depth) 위에 머리(지름 dh, 높이 3)"""
    p = P(name, False); p.add('몸', 'z', z1 - depth, z1, [('circle', x, y, d)]); p.add('머리', 'z', z1, z1 + 3, [('circle', x, y, dh)])
    return p, p.finish(color, mass=mass, props={'설명': desc, '구분': '구매'})

ZE = DK_Z[1] + 5        # 전장 부품 밑면 (전장판 위 5 mm 받침)
@part('컴퓨터_Pi5_NPU', '보유')
def _(): return lump('컴퓨터_Pi5_NPU', (-55, 30, 20, 76, ZE, ZE + 32), C_PCB, 0.12, '라즈베리파이 5 + DX-M1 NPU (85 x 56)', '보유')
@part('구동보드_2축', '구매')
def _(): return lump('구동보드_2축', (40, 90, -145, -5, ZE, ZE + 22), C_PCB, 0.09, '허브 모터 2축 구동 보드(홀 센서 입력, 140 x 50). 컴퓨터와는 UART 로 잇는다')
@part('강압기_12V', '구매')
def _(): return lump('강압기_12V', (-55, 15, -75, -30, ZE, ZE + 30), C_MOTOR, 0.15, '서보 전원 12 V 정전압기 20 A')
@part('강압기_5V', '구매')
def _(): return lump('강압기_5V', (-55, -5, -125, -98, ZE, ZE + 22), C_MOTOR, 0.06, '컴퓨터·USB 허브 전원 5 V 10 A 강압기')
@part('승압기_24V', '구매')
def _(): return lump('승압기_24V', (100, 160, 100, 135, ZE, ZE + 22), C_MOTOR, 0.08, '승강 모터 전원 24 V 승압기 (12 -> 24 V, 5 A)')
@part('제동저항', '구매')
def _(): return lump('제동저항', (100, 160, 60, 80, ZE, ZE + 16), C_ALU, 0.05, '구동 보드 제동 저항 2 옴 50 W (알루미늄 몸)')
@part('퓨즈릴레이', '구매')
def _(): return lump('퓨즈릴레이', (35, 95, 70, 110, ZE, ZE + 35), C_MOTOR, 0.10, '퓨즈 40 A + 릴레이 2개(주 전원, 모터 전원) + 사전 충전 저항')
@part('관성센서', '보유')
def _(): return lump('관성센서', (-10, 10, -20, -5, ZE, ZE + 3), C_PCB, 0.003, 'ICM-42688-P 보드: 구동 축 가운데 위에 둔다', '보유')
@part('팬_4010', '구매')
def _(): return lump('팬_4010', (FAN_XY[0] - 20, FAN_XY[0] + 20, FAN_XY[1] - 20, FAN_XY[1] + 20, DK_Z[1], DK_Z[1] + 10), C_MOTOR, 0.02, '팬 40 x 40 x 10, 12 V: 전장판 구멍으로 아래로 뺀다')
@part('서보보드', '구매')
def _(): return lump('서보보드', BRD_BOX, C_PCB, 0.02, 'Waveshare Bus Servo Adapter (A): 팔마다 하나, 팔 바로 뒤 (왼쪽 것은 보유)')
@part('USB허브', '구매')
def _(): return lump('USB허브', HUB_BOX, C_MOTOR, 0.06, '전원 넣는 USB 3 허브 4구: 카메라와 서보 보드 2개를 모아 USB 3 선 하나로 내려보낸다')
@part('케이블체인_10x15', '구매')
def _(): return lump('케이블체인_10x15', (CHAIN_X[0], CHAIN_X[1], CHAIN_Y[0], CHAIN_Y[1], 200, CHAIN_ZF + 10), C_MOTOR, 0.12, '케이블 체인 안 10 x 15, 굽힘 반지름 18, 400 mm (USB 3 선 + 12 V 선). 그림은 맨 아래 높이에서 체인이 지나는 자리')
@part('카메라_D435', '보유')
def _(): return lump('카메라_D435', (CAM_X + 12, CAM_X + 37, -45, 45, CAM_Z - 12.5, CAM_Z + 12.5), C_STEEL, 0.072, 'RealSense D435 (90 x 25 x 25, 뒤 M3 2개 간격 45)', '보유')
@part('끝스위치_위', '구매')
def _(): return lump('끝스위치_위', SWT_BOX, C_MOTOR, 0.003, '지렛대 달린 마이크로 스위치(20 x 10 x 6.4, 굴림 바퀴 없는 것): 어깨 막대 뒷면의 윗모서리가 맨 위 바로 위에서 스치며 민다')
@part('끝스위치_아래', '구매')
def _(): return lump('끝스위치_아래', SWB_BOX, C_MOTOR, 0.003, '지렛대 달린 마이크로 스위치(20 x 10 x 6.4, 굴림 바퀴 없는 것): 어깨 막대 뒷면의 밑모서리가 맨 아래 바로 밑에서 스치며 민다(원점 잡기)')
@part('충전대스위치', '구매')
def _(): return lump('충전대스위치', (DOCK_X[0] + SW_ROLL_X + 6.2, DOCK_X[0] + SW_ROLL_X + 6.2 + SW_BODY[0], SW_TOP_Y - SW_BODY[1], SW_TOP_Y, PIN_Z - SW_BODY[2] / 2, PIN_Z + SW_BODY[2] / 2), C_MOTOR, 0.02, '마이크로 스위치 V-156-1C25(15 A, 굴림 지렛대): 지렛대 면이 왼쪽 접점 볼트를 보고 눕는다. 볼트 꼬리의 캠이 굴림 바퀴를 밀어 올리면 접점에 전기가 들어간다')
@part('뒤롤러', '출력')
def _():
    p = P('뒤롤러', True); zc = TIP_GAP + TIP_D / 2
    p.add('몸', 'y', SR_Y - TIP_W / 2, SR_Y + TIP_W / 2, [('circle', TIP_X, zc, TIP_D)])
    p.sub('구멍', 'y', None, None, [('circle', TIP_X, zc, 8.4)])
    return fin(p, (TIP_X - TIP_D / 2, TIP_X + TIP_D / 2, SR_Y - TIP_W / 2, SR_Y + TIP_W / 2, zc - TIP_D / 2, zc + TIP_D / 2), '뒤 굴림 바퀴(지름 40, 폭 18): 넘어짐 막이의 M8 x 45 볼트에 끼워 헛돈다. 로봇이 뒤로 기울 때만 바닥에 닿는다')
@part('전원스위치', '구매')
def _(): return post('전원스위치', PANEL_HOLE_X, -35, PANEL[5], 30, 20, 23, C_MOTOR, 0.02, '둥근 전원 스위치 20 mm (주 릴레이를 켠다)')
@part('전압계', '구매')
def _(): return post('전압계', PANEL_HOLE_X, 0, PANEL[5], 20, 29, 33, C_MOTOR, 0.02, '둥근 전압계 29 mm (배터리 남은 양을 전압으로 본다)')
@part('충전단자', '구매')
def _(): return post('충전단자', PANEL_HOLE_X, 35, PANEL[5], 25, 16, 20, C_STEEL, 0.02, '충전 단자 GX16 2핀 (충전대 없이 충전기를 바로 꽂는 자리)')

@part('서보_STS3215', '구매')
def _():
    p = P('서보_STS3215', False)
    p.box('몸', CAM_X - 34, CAM_X + 11.2, 54, 86, CAM_Z - 12.35, CAM_Z + 12.35)
    p.add('혼', 'y', 47.5, 54.5, [('circle', CAM_X, CAM_Z, 20)])
    return p, p.finish(C_MOTOR, mass=0.055, props={'설명': 'Feetech STS3215 12 V (45.2 x 24.7 x 35), 카메라 끄덕임', '구분': '구매'})

@part('팔_SO101', '보유')
def _():
    # 왼팔. 실제 형상: make_arm_mesh.py 가 공개 URDF 메시를 접는 자세(팔 검사와 같은 자세)로 놓아 쓴 STL 을 그래픽 바디로 불러온다.
    # 피처가 없고 간섭 탐지에 잡히지 않는다(팔과 뼈대의 틈은 check_arm.py 가 같은 메시로 잰다). 무게와 무게중심은 URDF 값을 지정한다
    src = os.path.join(PARTS, '팔_SO101_접음.STL'); mj = json.load(open(os.path.join(OUT, '팔_메시.json')))
    s = app(); old = (s.GetUserPreferenceIntegerValue(208), s.GetUserPreferenceIntegerValue(210)); e, w = (VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0) for _ in range(2))
    s.SetUserPreferenceIntegerValue(208, 0); s.SetUserPreferenceIntegerValue(210, 0)          # STL 을 그래픽 바디로, mm 로
    try: m = s.LoadFile4(src, 'r', VARIANT(pythoncom.VT_DISPATCH, None), e)
    finally: s.SetUserPreferenceIntegerValue(208, old[0]); s.SetUserPreferenceIntegerValue(210, old[1])
    if m is None: raise RuntimeError(f'STL 불러오기 실패 {e.value}')
    ext = m.Extension; c = mj['com']; mp = call(ext, 'CreateMassProperty')
    mp.OverrideMass = True; mp.SetOverrideMassValue(mj['mass'], 2, NIL); mp.OverrideCenterOfMass = True
    mp.SetOverrideCenterOfMassValue(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [c[1] / 1000, c[2] / 1000, c[0] / 1000]), '', 2, NIL)
    cp = ext.CustomPropertyManager('')
    for k, val in {'설명': 'SO-101 팔(접은 자세). 공개 URDF 메시를 불러온 것, 0.63 kg', '구분': '보유'}.items(): cp.Add3(k, 30, val, 2)
    b = call(m, 'GetPartBox', True); bb = [round(v, 3) for v in s2r(b[0:3]) + s2r(b[3:6])]; ok = all(abs(a - q) < 0.05 for a, q in zip(bb, mj['bbox']))
    got = round(call(ext, 'CreateMassProperty').Mass, 4); nb = len(m.GetBodies2(-1, False) or [])
    set_color(m, C_ARM); call(m, 'ViewDisplayShaded'); m.ShowNamedView2('*Isometric', 7); m.ViewZoomtofit2()
    saved = ext.SaveAs(os.path.join(PARTS, '팔_SO101.SLDPRT'), 0, 1, NIL, e, w)
    info = dict(name='팔_SO101', bodies=1, mesh_bodies=nb, volume_cm3=0.0, density=0.0, mass_kg=got, bbox=bb, bbox_ok=ok and abs(got - mj['mass']) < 1e-3, saved=bool(saved), err=e.value)
    print(('OK ' if info['bbox_ok'] and saved else '!! ') + f"팔_SO101: 메시 바디 {nb}, {got} kg, 상자 {bb}", flush=True)
    class Mesh:
        log = ['공개 URDF 메시(접는 자세) STL 을 그래픽 바디로 불러옴', '무게·무게중심 지정']
        def close(self): app().CloseDoc(call(m, 'GetTitle'))
    return Mesh(), info

@part('바구니', '구매')
def _():
    p = P('바구니', False); x0, x1 = CV_X[0] + 5, CV_X[0] + 205
    p.box('몸', x0, x1, -150, 150, CV_Z1, CV_Z1 + 140)
    p.cutbox('속', x0 + 2.5, x1 - 2.5, -147.5, 147.5, CV_Z1 + 2.5, CV_Z1 + 141)
    return p, p.finish(C_BASKET, mass=0.35, expect=(x0, x1, -150, 150, CV_Z1, CV_Z1 + 140), props={'설명': '바구니 300 x 200 x 140 (기성품)', '구분': '구매'})

BTN_X = UP_X[0] - 28
@part('비상정지버튼', '구매')
def _():
    p = P('비상정지버튼', False); zt = UP_Z[1] + 14
    p.add('몸', 'z', zt - 45, zt + 1, [('circle', BTN_X, 0, 22)])
    p.add('머리', 'z', zt, zt + 28, [('circle', BTN_X, 0, 40)])
    return p, p.finish(C_RED, mass=0.06, props={'설명': '비상 정지 버튼 22 mm', '구분': '구매'})

@part('충전핀', '구매')
def _():
    p = P('충전핀', False); x0 = BUMP[1] + ROD_PROUD                                   # 충전 자세: 머리가 범퍼의 접점 볼트에 닿아 있다
    p.add('머리', 'x', x0, x0 + CPIN_HEAD, [('circle', PIN_Y, PIN_Z, 9.5)])
    p.add('몸', 'x', x0 + CPIN_HEAD, x0 + CPIN_HEAD + CPIN_L, [('circle', PIN_Y, PIN_Z, 5)])
    return p, p.finish(C_BRASS, mass=0.009, props={'설명': '충전대 접점: 황동 M5 x 50 둥근 머리 볼트. 머리 밑에 압축 스프링(선지름 0.5, 바깥지름 8, 길이 20), 뒤에 너트 2개로 선 단자를 조인다', '구분': '구매'})
@part('접점볼트', '구매')
def _():
    p = P('접점볼트', False); x = BUMP[1] - ROD_IN
    p.add('머리', 'y', BUMP[3], BUMP[3] + CPIN_HEAD, [('circle', x, PIN_Z, 9.5)])
    p.add('몸', 'y', BUMP[3] - ROD_L, BUMP[3], [('circle', x, PIN_Z, ROD_D)])
    return p, p.finish(C_BRASS, mass=0.009, props={'설명': '범퍼 접점: 황동 M5 x 50 둥근 머리 볼트. 범퍼 끝에서 가로로 넣고 안쪽 끝에 선 단자와 너트를 조인다', '구분': '구매'})

# ================= 출력 부품 (검은 PLA) =================
PETG = {'승강모터받침', '축누름틀', '넘어짐막이', '뒤롤러', '배터리걸이_왼', '배터리걸이_오른', '배터리막이', '체인팔', '너트받침', '기둥머리'}   # 열·충격·오래 눌리는 힘을 받는 부품. 나머지는 PLA
FILL = {'이동판': 0.8, '축누름틀': 1.0}          # 촘촘히 뽑는 부품(벽 6겹·속 60 %, 속 100 %). 나머지는 0.6(벽 4겹·속 25 % 쯤)
def fin(p, expect, desc, **kw):
    mat = 'PETG' if p.name in PETG else 'PLA'; fill = FILL.get(p.name, 0.6)          # fill: 속을 다 채운 부피에 대한 실제 무게 비
    return p, p.finish(C_PLA, density=(1270.0 if mat == 'PETG' else 1240.0) * fill, expect=expect, props={'설명': desc, '구분': '출력', '재질': mat + ' 검정'}, **kw)

@part('이동판', '출력')
def _():
    p = P('이동판', True); x0, x1 = PL_X; Y = PL_Y; z0, z1 = PL_Z          # PLA 10 mm 평판. 굽힘은 앞의 세로 살(알루미늄)이 받고 판은 블록과 살 사이를 메운다
    p.box('판', x0, x1, -Y, Y, z0, z1, axis='x')
    for nm, d in (('블록 M3', 3.4), ('살 M5', 5.5), ('막대 M5', 5.5), ('너트 받침 M4', 4.5), ('케이블 체인 M3', 3.4)):
        p.sub('구멍_' + nm.replace(' ', '_'), 'x', x0, x1, [('circle', y, z, dd) for n2, y, z, dd in plate_holes() if n2 == nm])
    p.sub('블록볼트머리자리', 'x', x1 - 3.2, x1, [('circle', y, z, 6.5) for n2, y, z, dd in plate_holes() if n2 == '블록 M3'])
    p.fillet('모서리', 8, lambda a, b: along('x')(a, b) and near(abs(a[1]), Y))
    return fin(p, (x0, x1, -Y, Y, z0, z1), '이동판: 레일 블록 4개(M3 x 10, 머리는 앞면 자리에 묻힘), 세로 살 2개, 어깨 막대, 너트 받침, 체인 팔이 물린다. 벽 6겹, 속 60 % 로 뽑는다')

@part('이동부살_2040_L160', '구매')
def _(): return prof_part('이동부살_2040_L160', 'z', RIB_Z[0], RIB_Z[1], (RIB_X[0] + RIB_X[1]) / 2, RIB_Y, 40, 20, (RIB_X[0], RIB_X[1], RIB_Y - 10, RIB_Y + 10, RIB_Z[0], RIB_Z[1]))

@part('너트받침', '출력')
def _():
    p = P('너트받침', True); xb = PL_X[0]; W = 22.0
    p.box('붙임판', xb - 6, xb, -W, W, 14, 108, axis='y')
    p.box('턱', XS - 16, xb, -W, W, 78, 93, axis='y')
    p.add('쐐기', 'y', -W, W, [('poly', [(xb, 29), (xb, 78), (XS - 16, 78)])])
    p.sub('너트턱자리', 'z', 29, 78, [('circle', XS, 0, 23)])
    p.sub('너트구멍', 'z', 78, 93, [('circle', XS, 0, 10.6)] + [('circle', XS + 8 * math.cos(math.radians(a)), 8 * math.sin(math.radians(a)), 3.4) for a in (45, 135, 225, 315)])
    p.sub('판볼트구멍_M4', 'x', xb - 6, xb, [('circle', y, z, 4.5) for y in (-14, 14) for z in (21, 101)])
    return fin(p, (XS - 16, xb, -W, W, 14, 108), '너트 받침: 이동판 뒷면에 M4 4개로 붙어 승강 나사의 너트를 문다')

@part('기둥머리', '출력')
def _():
    p = P('기둥머리', True); z0 = UP_Z[1]; z1 = z0 + 14; xa, xb = UP_X[0] - 4, RAIL_X[1]
    p.box('판', xa, xb, -79, 79, z0, z1)
    for s, nm in ((1, '왼'), (-1, '오른')):
        y0, y1 = ys(s, 75, 79); p.box('옆귀_' + nm, UP_X[0], UP_X[1], y0, y1, z0 - 30, z0, axis='y')
    p.box('버튼턱', xa - 46, xa, -25, 25, z0, z1)                                   # 판과 같은 두께 14: 버튼을 세게 쳐도 휘지 않는다
    p.sub('베어링자리_608', 'z', z1 - 7, z1, [('circle', XS, 0, 22.1)])
    p.sub('칼라통과구멍', 'z', z0, z1 - 7, [('circle', XS, 0, 17)])                # 아래 칼라(지름 16)가 베어링 안 고리 밑까지 올라온다. 턱 폭 2.5 가 바깥 고리만 받친다
    p.sub('버튼너트자리', 'z', z0, z1 - 5, [('circle', BTN_X, 0, 34)])
    p.sub('버튼구멍_22', 'z', z1 - 5, z1, [('circle', BTN_X, 0, 22.3)])
    p.sub('옆귀볼트구멍_M5', 'y', None, None, [('circle', UP_X[0] + 10, z0 - 15, 5.5), ('circle', UP_X[0] + 30, z0 - 15, 5.5)])
    p.sub('덮개볼트구멍_M3', 'z', z1 - 8, z1, [('circle', XS, 20, 2.6), ('circle', XS, -20, 2.6)])
    p.fillet('모서리', 5, lambda a, b: along('z')(a, b) and near(abs(a[1]), 79) and min(a[2], b[2]) > z0 - 1e-3)
    p.fillet('버튼턱모서리', 5, lambda a, b: along('z')(a, b) and near(abs(a[1]), 25) and near(a[0], xa - 46))
    return fin(p, (xa - 46, xb, -79, 79, z0 - 30, z1), '기둥 머리: 두 기둥을 묶고 승강 나사 위 베어링과 비상 정지 버튼을 받친다')

@part('나사덮개', '출력')
def _():
    p = P('나사덮개', True); z0 = UP_Z[1] + 14
    p.add('턱', 'z', z0, z0 + 3, [('circle', XS, 0, 52)])
    p.add('통', 'z', z0, z0 + 34, [('circle', XS, 0, 30)])
    p.sub('속', 'z', z0, z0 + 31, [('circle', XS, 0, 19)])
    p.sub('볼트구멍_M3', 'z', z0, z0 + 3, [('circle', XS, 20, 3.4), ('circle', XS, -20, 3.4)])
    return fin(p, (XS - 26, XS + 26, -26, 26, z0, z0 + 34), '나사 덮개: 도는 나사 끝과 칼라를 가리고 베어링 바깥 고리를 눌러 나사가 위로 들리지 않게 한다')

@part('승강모터받침', '출력')
def _():
    p = P('승강모터받침', True); z0 = ZT; xa, xb = UP_X[0] + 0.5, XS + 22.5
    prof = [(52, z0), (52, z0 + 5), (29, z0 + 5), (29, 222), (-29, 222), (-29, z0 + 5), (-52, z0 + 5), (-52, z0), (-24, z0), (-24, 216), (24, 216), (24, z0)]
    p.add('몸', 'x', xa, xb, [('poly', prof)])
    p.sub('모터턱구멍', 'z', 216, 222, [('circle', XS, 0, 22.6)] + [('circle', XS + a, b, 3.4) for a in (-15.5, 15.5) for b in (-15.5, 15.5)])
    p.sub('발볼트구멍_M5', 'z', z0, z0 + 5, [('circle', x, y, 5.5) for x in (UP_X[0] + 10, UP_X[0] + 30) for y in (-41, 41)])
    p.sub('옆창', 'y', None, None, [('rect', XS - 14, XS + 14, z0 + 14, 200)])
    p.fillet('발모서리', 3, lambda a, b: along('z')(a, b) and near(abs(a[1]), 52))
    return fin(p, (xa, xb, -52, 52, z0, 222), '승강 모터 받침: 기둥 받침대 위에 서서 모터를 매단다')

PANEL_Z0, PANEL_L = 172.0, 193.0
@part('기둥뒤판', '출력')
def _():
    p = P('기둥뒤판', True); z0 = PANEL_Z0; L = PANEL_L; xa, xb = UP_X[0] - 4, UP_X[0]
    p.box('판', xa, xb, -75, 75, z0, z0 + L, axis='x')
    p.sub('볼트구멍_M5', 'x', None, None, [('circle', sy * UP_Y, z, 5.5) for sy in (1, -1) for z in (z0 + 30, z0 + L - 30)])
    p.sub('체인나사구멍', 'x', None, None, [('circle', (CHAIN_Y[0] + CHAIN_Y[1]) / 2, CHAIN_ZF - PANEL_L + dz, 2.6) for dz in (-10, 10)])
    p.fillet('모서리', 5, lambda a, b: along('x')(a, b))
    return fin(p, (xa, xb, -75, 75, z0, z0 + L), '기둥 뒤판(4단): 두 기둥 뒤를 이어 좌우 흔들림을 막고 나사를 가린다. 밑에서 둘째 판의 작은 구멍 2개에 케이블 체인의 고정 끝을 M3 로 단다')

def hanger(name, s):
    p = P(name, True); x0, x1 = HG_X; zf = BAT[4]; zu = BAT[5] + 0.75
    prof = [(115, ZT), (153, ZT), (153, ZT + 4), (111, ZT + 4), (111, zu + 4), (84, zu + 4), (84, zu), (111, zu), (111, zf + 8), (91.5, zf + 8), (91.5, zf), (58, zf), (58, zf - 4), (115, zf - 4)]
    p.add('몸', 'x', x0, x1, [('poly', [(s * y, z) for y, z in prof])])            # 단면이 한 가지: 배터리가 선반과 위 턱 사이를 앞뒤로 미끄러진다
    y0, y1 = ys(s, 58, 111.5); p.box('앞막이', BAT[1], x1, y0, y1, zf - 4, zf + 18, axis='x')
    p.sub('볼트구멍_M5', 'z', ZT, ZT + 4, [('circle', x, s * y, 5.5) for x in DK_BOLT_X[:2] for y in SLOT_Y])
    ya, yb = ys(s, 110, 116); p.sub('모터선구멍', 'y', ya, yb, [('circle', 0, RW, 24)])
    p.sub('이음판창', 'y', ya, yb, [('rect', sx * LINK_X - 12, sx * LINK_X + 12, ZB - 21, ZT) for sx in (1, -1)])
    p.fillet('턱모서리', 3, lambda a, b: along('z')(a, b) and near(abs(a[1]), 153))
    y0, y1 = ys(s, 58, 153)
    return fin(p, (x0, x1, y0, y1, zf - 4, ZT + 4), '배터리 걸이: 옆 세로대 위에 걸터앉아 배터리 한쪽 끝을 선반과 위 턱으로 문다. 배터리는 뒤에서 밀어 넣는다')
@part('배터리걸이_왼', '출력')
def _(): return hanger('배터리걸이_왼', 1)
@part('배터리걸이_오른', '출력')
def _(): return hanger('배터리걸이_오른', -1)

def deck(name, s):
    p = P(name, True); x0, x1 = DK_X; z0, z1 = DK_Z; y0, y1 = ys(s, 0, DK_Y); fx, fy = FAN_XY; fan = s * fy > 0
    p.box('판', x0, x1, y0, y1, z0, z1)
    ya, yb = ys(s, 115, DK_Y); p.box('앞받침', HG_X[1], x1, ya, yb, ZT, z0)
    p.sub('볼트구멍_M5', 'z', None, None, [('circle', x, s * y, 5.5) for x in DK_BOLT_X for y in SLOT_Y])
    grid = [(x0 + 10 + 20 * i, s * (15 + 20 * j)) for i in range(11) for j in range(5)]
    if fan: grid = [(x, y) for x, y in grid if math.hypot(x - fx, y - fy) > 24]
    p.sub('부품구멍격자_M3', 'z', z0, z1, [('circle', x, y, 3.2) for x, y in grid], define=False)
    p.sub('전선구멍', 'z', z0, z1, [('slot', x1 - 10, s * 8, x1 - 10, s * 22, 12), ('slot', 0, s * 97, 0, s * 107, 12)])
    if fan: p.sub('팬구멍', 'z', z0, z1, [('circle', fx, fy, 38)] + [('circle', fx + a, fy + b, 3.4) for a in (-16, 16) for b in (-16, 16)])
    p.fillet('모서리', 5, lambda a, b: along('z')(a, b) and near(abs(a[1]), DK_Y) and near(max(a[2], b[2]), z1) and near(a[0], x0))
    return fin(p, (x0, x1, y0, y1, ZT, z1), '전장판: 전기 부품을 얹는 구멍 격자판' + (' (팬 40 mm 가 아래로 바람을 뺀다)' if fan else ''))
@part('전장판_왼', '출력')
def _(): return deck('전장판_왼', 1)
@part('전장판_오른', '출력')
def _(): return deck('전장판_오른', -1)

def cover(name, s):
    p = P(name, True); x0, x1 = CV_X; z0 = DK_Z[1]; z1 = CV_Z1; t = 2.4; yo = CV_Y
    y0, y1 = ys(s, 0, yo); p.box('겉', x0, x1, y0, y1, z0, z1)
    ya, yb = ys(s, -1, yo - t); p.cutbox('속', x0 + t, x1 - t, ya, yb, z0, z1 - 3)
    tab = [(yo, z0 + 11), (yo + 5.8, z0 + 5.2), (yo + 5.8, ZB + 2), (yo + 2.2, ZB + 2), (yo + 2.2, z0), (yo, z0)]     # 옆 세로대 바깥 홈에 무는 귀
    p.add('옆귀', 'x', CV_TAB_X - 10, CV_TAB_X + 10, [('poly', [(s * y, z) for y, z in tab])])
    ya, yb = ys(s, yo + 2.2, yo + 5.8); p.sub('옆귀볼트구멍_M5', 'y', ya, yb, [('circle', CV_TAB_X, ZM, 5.5)])
    hook = [(x0 + 1, z0 + 10), (x0 - 3.8, z0 + 6), (x0 - 3.8, ZT + 0.25), (x0 + 3.5, ZT + 0.25), (x0 - 0.2, ZT + 3.95), (x0 - 0.2, z0), (x0 + 1, z0)]   # 전장판 뒤끝 밑에 거는 갈고리(빗면이 판 모서리에 걸린다)
    ya, yb = ys(s, 30, 100); p.add('뒤갈고리', 'y', ya, yb, [('poly', hook)])
    ya, yb = ys(s, yo - t - 1, yo + 1)
    p.sub('바람구멍', 'y', ya, yb, [('slot', xa, z, xa + 30, z, 4) for xa in (-40, 5, 50, 95) for z in (195, 215)], define=False)
    ya, yb = ys(s, 0, 40); p.cutbox('전선길', x1 - t - 1, x1 + 1, ya, yb, z0, 190, axis='x')
    ya, yb = ys(s, 0, 22); p.cutbox('뒤전선길', x0 - 1, x0 + t + 1, ya, yb, z0, z0 + 28, axis='x')
    p.fillet('세로모서리', 6, lambda a, b: along('z')(a, b) and near(abs(a[1]), yo) and near(abs(a[2] - b[2]), z1 - z0))
    y0, y1 = ys(s, 0, yo + 5.8)
    return fin(p, (x0 - 3.8, x1, y0, y1, ZB + 2, z1), '뒤 덮개: 전기 부품을 덮고 윗면에 바구니를 얹는다. 뒤는 갈고리를 전장판 밑에 걸고, 앞은 옆 귀를 세로대 바깥 홈에 M5 볼트 1개로 잠근다')
@part('뒤덮개_왼', '출력')
def _(): return cover('뒤덮개_왼', 1)
@part('뒤덮개_오른', '출력')
def _(): return cover('뒤덮개_오른', -1)

@part('앞범퍼', '출력')
def _():
    p = P('앞범퍼', True); xa, xb, ya, yb, z0, z1 = BUMP; n0, n1 = ROD_NUT_Y
    p.box('몸', xa, xb, ya, yb, z0, z1, axis='x')
    p.sub('가로대볼트구멍_M5', 'x', xa, xb, [('circle', s * 70, ZM, 5.5) for s in (1, -1)])
    p.sub('볼트머리자리', 'x', xb - 5.5, xb, [('circle', s * 70, ZM, 9.5) for s in (1, -1)])
    p.fillet('앞모서리', 2, lambda a, b: along('z')(a, b) and near(a[0], xb) and near(abs(a[1]), yb))
    p.sub('너트자리', 'x', xa, xb, [('rect', min(s * n0, s * n1), max(s * n0, s * n1), PIN_Z - 8, PIN_Z + 8) for s in (1, -1)])
    p.sub('접점홈_왼', 'y', n1, yb, [('circle', xb - ROD_IN, PIN_Z, ROD_D + 0.4)])       # 앞이 열린 둥근 홈: 볼트를 범퍼 끝에서 밀어 넣는다
    p.sub('접점홈_오른', 'y', ya, -n1, [('circle', xb - ROD_IN, PIN_Z, ROD_D + 0.4)])
    return fin(p, BUMP, '앞 범퍼: 앞 가로대 앞면 홈에 M5 2개로 붙는다. 충전 접점인 황동 M5 x 50 볼트 2개가 양 끝에서 가로로 들어가 앞으로 1 mm 나온다')

@part('카메라머리받침', '출력')
def _():
    p = P('카메라머리받침', True); mx0, mx1 = MAST_X; zt = MAST_Z[1]
    p.box('소켓', mx0 - 4, mx1 + 4, -14, 14, zt - 35, zt + 4)
    p.box('등뼈', mx0 - 4, mx0 + 14, -54, 90, zt - 10, zt + 4)
    p.box('서보받침', mx0 + 3, CAM_X + 13, 50, 90, zt - 6, zt + 4)
    p.box('서보옆벽', mx0 - 4, CAM_X + 13, 86.2, 90, zt + 4, CAM_Z + 4, axis='y')
    p.box('핀귀받침', mx0 + 14, CAM_X + 10, -54, -48.5, zt - 6, zt + 4)
    p.box('핀귀', mx0 - 4, CAM_X + 10, -54, -48.5, zt + 4, CAM_Z + 12, axis='y')
    p.cutbox('대자리', mx0 - 0.15, mx1 + 0.15, -10.15, 10.15, zt - 35, zt, axis='z')
    p.sub('대볼트구멍_M5', 'y', -14, 14, [('circle', (mx0 + mx1) / 2, zt - 18, 5.5)])
    p.sub('핀구멍', 'y', -54, -48.5, [('circle', CAM_X, CAM_Z, 6.1)])
    p.sub('서보묶음구멍', 'z', zt - 6, zt + 4, [('slot', CAM_X - 28, 56, CAM_X - 28, 84, 4), ('slot', CAM_X + 4, 56, CAM_X + 4, 84, 4)])
    return fin(p, (mx0 - 4, CAM_X + 13, -54, 90, zt - 35, CAM_Z + 12), '카메라 머리 받침: 카메라 대 끝에 씌우고 끄덕임 서보와 반대쪽 핀을 받친다')

@part('카메라요람', '출력')
def _():
    p = P('카메라요람', True); zc = CAM_Z; xb = CAM_X + 8
    p.box('등판', xb, xb + 4, -47, 47, zc - 13, zc + 13, axis='x')
    for s, nm, (ya, yb) in ((1, '혼쪽', (43, 47)), (-1, '핀쪽', (-47, -43))):
        p.add('축받이_' + nm, 'y', ya, yb, [('circle', CAM_X, zc, 24)])
        p.add('팔_' + nm, 'y', ya, yb, [('rect', CAM_X, xb + 4, zc - 10, zc + 10)])
    p.add('핀', 'y', -55, -43, [('circle', CAM_X, zc, 5.8)])
    p.sub('카메라볼트구멍_M3', 'x', xb, xb + 4, [('circle', -22.5, zc, 3.4), ('circle', 22.5, zc, 3.4)])
    p.sub('혼볼트구멍', 'y', 43, 47, [('circle', CAM_X + 7 * math.cos(math.radians(a)), zc + 7 * math.sin(math.radians(a)), 2.4) for a in (0, 90, 180, 270)] + [('circle', CAM_X, zc, 6)])
    return fin(p, (CAM_X - 12, xb + 4, -55, 47, zc - 13, zc + 13), '카메라 요람: D435 뒤 M3 2개로 물고 서보 혼과 핀에 걸려 끄덕인다')

@part('충전대', '출력')
def _():
    p = P('충전대', True); xf, xw = DOCK_X; xm = xw - 8; sl, sh, st = SW_BODY; zs = PIN_Z - st / 2; lo, hi, zw = DOCK_LOW_Y, DOCK_NOSE_Y, DOCK_STEP_Z; zf = zw + 1
    nose = lambda w: [(xf, -w), (xf, w), (xm, w), (xm, DOCK_WING_Y), (xw, DOCK_WING_Y), (xw, -DOCK_WING_Y), (xm, -DOCK_WING_Y), (xm, -w)]
    p.add('몸', 'z', 0, 180, [('poly', nose(lo))])                                            # 아래쪽 코는 좁다: 앞 캐스터 바퀴가 도는 자리를 비운다
    p.add('윗몸', 'z', zw, 180, [('poly', nose(hi))])                                         # 접점 높이의 코는 넓다
    for s in (1, -1): p.add('받침살_' + ('왼' if s > 0 else '오른'), 'x', xf, xm, [('poly', [(s * lo, zw - (hi - lo)), (s * hi, zw), (s * lo, zw)])])   # 넓은 코 밑의 45 도 살(받침 없이 뽑힌다)
    p.box('표지판', xw - 6, xw, -60, 60, 180, 240, axis='x')
    p.cutbox('속', xf + 8, xw - 6, -lo + 4, lo - 4, 4, 181)                                    # 위가 열린 통: 선을 위로 빼고 받침 없이 뽑힌다
    for s in (1, -1): p.cutbox('윗속_' + ('왼' if s > 0 else '오른'), xf + 8, xw - 6, min(s * (lo - 5), s * (hi - 4)), max(s * (lo - 5), s * (hi - 4)), zf, 181)
    for s, nm in ((1, '왼'), (-1, '오른')):       # 접점 볼트 안내: 앞벽 8 에 속 기둥을 더해 길이 14. 기둥 밑은 45 도라 받침 없이 뽑힌다
        p.add('핀안내_' + nm, 'y', s * PIN_Y - 7, s * PIN_Y + 7, [('poly', [(xf + 7, PIN_Z - 8 - (CPIN_GUIDE - 7)), (xf + CPIN_GUIDE, PIN_Z - 8), (xf + CPIN_GUIDE, PIN_Z + 8), (xf + 7, PIN_Z + 8)])])
    x0 = xf + SW_ROLL_X + 4                                                                    # 스위치대: 바닥에서 올라온 기둥. 윗면에 스위치를 눕혀(지렛대 면이 왼쪽 접점 볼트를 본다) M3 2개로 조인다
    p.box('스위치대', x0, xw - 5, SW_TOP_Y - sh - 3, lo - 2, 3, zs)
    p.sub('핀구멍', 'x', xf, xf + CPIN_GUIDE, [('circle', PIN_Y, PIN_Z, 5.6), ('circle', -PIN_Y, PIN_Z, 5.6)])
    p.sub('스프링자리', 'x', xf, xf + 5, [('circle', PIN_Y, PIN_Z, 9.0), ('circle', -PIN_Y, PIN_Z, 9.0)])
    yh = SW_TOP_Y - 10.3                                                                       # 스위치 구멍 줄. 긴 구멍으로 좌우 8 을 옮겨 눌리는 깊이를 맞춘다
    p.sub('스위치긴구멍', 'z', zs - 9, zs, [('rect', xf + SW_ROLL_X + 6.2 + 2.8 + k * 22.2 - 1.3, xf + SW_ROLL_X + 6.2 + 2.8 + k * 22.2 + 1.3, yh - 4, yh + 4) for k in (0, 1)])
    p.sub('벽나사구멍', 'x', xm, xw, [('circle', s * 76, 40, 4.5) for s in (1, -1)] + [('circle', s * (hi + DOCK_WING_Y) / 2, 140, 4.5) for s in (1, -1)])
    p.fillet('앞모서리', 6, lambda a, b: along('z')(a, b) and near(a[0], xf) and near(abs(a[1]), lo) and min(a[2], b[2]) < 1)
    p.fillet('날개모서리', 3, lambda a, b: along('z')(a, b) and near(abs(a[1]), DOCK_WING_Y) and near(a[0], xm))
    return fin(p, (xf, xw, -DOCK_WING_Y, DOCK_WING_Y, 0, 240), '충전대: 벽에 나사 4개로 붙고, 스프링으로 미는 황동 M5 볼트 2개를 로봇 앞 범퍼의 접점 볼트에 댄다. 왼쪽 볼트가 밀려 들어오면 꼬리의 캠이 스위치의 굴림 바퀴를 밀어 올린다. 아래쪽 코는 좁아 앞 캐스터가 도는 자리를 비운다. 표지판에 위치 표식을 붙인다')

@part('스위치캠', '출력')
def _():
    p = P('스위치캠', True); xa = DOCK_X[0] + CAM_X0 + (CPIN_FREE + ROD_PROUD - (DOCK_X[0] - BUMP[1])); xb = xa + CAM_L        # 충전 자세(볼트가 6 들어온 자리)
    p.add('몸', 'x', xa, xb, [('circle', PIN_Y, PIN_Z, CAM_D)])
    p.sub('구멍_M5', 'x', None, None, [('circle', PIN_Y, PIN_Z, 5.3)])
    p.chamfer_circle('비탈', CAM_C, lambda c, r: near(c[0], xb, 0.01) and near(r, CAM_D / 2, 0.01))
    return fin(p, (xa, xb, PIN_Y - CAM_D / 2, PIN_Y + CAM_D / 2, PIN_Z - CAM_D / 2, PIN_Z + CAM_D / 2), '스위치 캠: 충전대 왼쪽 접점 볼트의 꼬리에 M5 너트 2개로 문다. 볼트가 밀려 들어오면 비탈이 스위치의 굴림 바퀴를 밀어 올린다')

@part('넘어짐막이', '출력')
def _():
    p = P('넘어짐막이', True); x0 = SR_X[0]; zc = TIP_GAP + TIP_D / 2; zb = zc - 10          # 왼쪽. 오른쪽은 같은 부품을 옮겨 단다
    p.box('붙임판', x0, x0 + 58, SR_Y - 18, SR_Y + 18, ZB - 6, ZB)
    p.box('몸', x0, x0 + 36, SR_Y - 16, SR_Y + 16, zb, ZB - 6)
    p.cutbox('바퀴자리', x0 - 1, x0 + 37, SR_Y - TIP_W / 2 - 0.75, SR_Y + TIP_W / 2 + 0.75, zb - 1, zc + TIP_D / 2 + 3)
    p.sub('바퀴축구멍_M8', 'y', None, None, [('circle', TIP_X, zc, 8.3)])
    p.sub('볼트구멍_M5', 'z', ZB - 6, ZB, [('circle', x0 + 48, y, 5.5) for y in SLOT_Y])
    return fin(p, (x0, x0 + 58, SR_Y - 18, SR_Y + 18, zb, ZB), '넘어짐 막이: 옆 세로대 뒤끝 밑면에 M5 2개로 붙어 굴림 바퀴를 문다. 뒤로 기울면 바퀴가 바닥에 닿아 받친다(누르는 힘은 몸통이 세로대로 바로 전한다)')

@part('배터리막이', '출력')
def _():
    p = P('배터리막이', True); x0, x1 = STOP_X; zt = ZB
    prof = [(x0, zt - 8), (x0, zt), (x1, zt), (x1, 60), (x1 - 6, 60), (x1 - 6, zt - 14), (x1 - 12, zt - 8)]
    p.add('몸', 'y', -50, 50, [('poly', prof)])
    p.sub('막이볼트구멍_M5', 'z', zt - 8, zt, [('circle', RB_X[0] + 30, y, 5.5) for y in (-30, 30)])
    return fin(p, (x0, x1, -50, 50, 60, zt), '배터리 막이: 뒤 가로대 밑면에 M5 볼트 2개로 붙어 배터리가 뒤로 빠지지 않게 막는다. 이것만 빼면 배터리가 뒤로 나온다')

@part('조작판', '출력')
def _():
    p = P('조작판', True); x0, x1, y0, y1, z0, z1 = PANEL; t = 3.0; bx = (RB_X[0] + 10, RB_X[0] + 30)
    p.box('겉', x0, x1, y0, y1, z0, z1)
    for s, nm in ((1, '왼'), (-1, '오른')):
        p.add('발_' + nm, 'x', RB_X[0], RB_X[1], [('poly', [(s * (y1 - 1), z0), (s * (y1 + 18), z0), (s * (y1 + 18), z0 + 4), (s * (y1 - 1), z0 + 23)])])
    p.cutbox('속', x0 + t, x1 - t, y0 + t, y1 - t, z0, z1 - t)
    p.cutbox('앞전선길', x1 - t - 1, x1 + 1, -22, 22, z0, z0 + 36, axis='x')
    p.sub('발볼트구멍_M5', 'z', z0, z0 + 4, [('circle', x, s * (y1 + 9), 5.5) for x in bx for s in (1, -1)])
    p.sub('발볼트머리자리', 'z', z0 + 4, z0 + 26, [('circle', x, s * (y1 + 9), 10.5) for x in bx for s in (1, -1)])
    p.sub('패널구멍', 'z', z1 - t, z1, [('circle', PANEL_HOLE_X, -35, 20.2), ('circle', PANEL_HOLE_X, 0, 29.2), ('circle', PANEL_HOLE_X, 35, 16.2)])
    return fin(p, (x0, x1, y0 - 18, y1 + 18, z0, z1), '조작판: 뒤 가로대 위에 M5 4개로 붙는다. 윗면에 전원 스위치, 전압계, 충전 단자. 배터리 선이 이 속으로 올라와 앞 구멍으로 전장 칸에 들어간다')

@part('체인팔', '출력')
def _():
    p = P('체인팔', True); za, zb, zt = CHAIN_ARM; ya, yb, yc = CHAIN_ARM_Y; xr = CHAIN_X[0]; xp = PL_X[0]      # 이동부 좌표(높이 0)
    p.box('붙임귀', xp - 6, xp, ya, yc, za, zt)
    p.box('옆띠', xr - 4, xp, yb, yc, zb, zt)
    p.box('뒤띠', xr - 4, xr, yb, CHAIN_Y[1], zb, zt)
    p.sub('판볼트구멍_M3', 'x', xp - 6, xp, [('circle', -89.0, z, 3.4) for z in (45.0, 70.0)])
    p.sub('체인볼트구멍_M3', 'x', xr - 4, xr, [('circle', (CHAIN_Y[0] + CHAIN_Y[1]) / 2, z, 3.4) for z in (61.0, 72.0)])
    return fin(p, (xr - 4, xp, ya, CHAIN_Y[1], za, zt), '체인 팔: 이동판 뒷면 오른쪽에 M3 2개로 붙어 오른쪽 기둥 바깥을 돌아 기둥 뒤에서 케이블 체인의 움직이는 끝을 잡는다')

@part('보드받침', '출력')
def _():
    p = P('보드받침', True); y0, y1 = BRD_Y                    # 왼쪽. 오른쪽은 같은 부품을 옮겨 단다
    p.box('판', RIB_X[0] + 2, RIB_X[1], y0, y1, 30, 110, axis='y')
    p.sub('살볼트구멍_M5', 'y', y0, y1, [('circle', RIB_X[0] + 10, 100, 5.5), ('circle', RIB_X[0] + 30, 38, 5.5)])
    return fin(p, (RIB_X[0] + 2, RIB_X[1], y0, y1, 30, 110), '보드 받침: 세로 살 바깥 홈에 M5 2개로 붙고 서보 보드를 작은 나사로 문다(구멍은 보드를 대고 뚫는다)')

def sw_slots(p, zc):
    xc = SW_X[1] - 7.3          # 스위치 구멍(간격 9.5)은 지렛대 면에서 7.3 안쪽. 긴 구멍이라 막대 뒷면까지 거리를 ±1.5 맞춘다
    p.sub('스위치나사구멍_M2', 'y', SW_WALL_Y[0], SW_WALL_Y[1], [('slot', xc - 1.5, z, xc + 1.5, z, 2.3) for z in (zc - 4.75, zc + 4.75)])

@part('스위치받침', '출력')
def _():
    p = P('스위치받침', True); x0, x1, y0, y1, z0, z1 = SWB_PAD; zt = SWB_BOX[5] + 1
    p.box('판', *SWB_PAD)
    p.box('벽', x0, SW_WALL_X[1], SW_WALL_Y[0], SW_WALL_Y[1], z0, zt)
    p.sub('볼트구멍_M5', 'z', z0, z1, [('circle', MB_X[0] + 70, 101, 5.5), ('circle', 284, SLOT_Y[0], 5.5)])
    sw_slots(p, (SWB_BOX[4] + SWB_BOX[5]) / 2)
    return fin(p, (x0, x1, y0, y1, z0, zt), '아래 스위치 받침: 기둥 받침대 윗면 홈과 왼쪽 세로대 윗면 홈에 M5 하나씩으로 붙고, 선 벽에 아래 끝 스위치를 M2 2개로 문다')

@part('스위치팔', '출력')
def _():
    p = P('스위치팔', True); x0, x1, y0, y1, z0, z1 = SWT_ARM
    p.box('붙임판', x0, SW_WALL_X[0] + 5, y0, y0 + 6, z0, z1)          # 왼쪽 기둥 바깥 면(y 75)
    p.box('건넘', SW_WALL_X[0], SW_WALL_X[0] + 5, y0, y1, z0, z1)      # 블록이 지나는 자리(x 273~283)보다 뒤에서 바깥으로 건넌다
    p.box('벽', SW_WALL_X[0], x1, SW_WALL_Y[0], y1, z0, z1)
    p.sub('기둥볼트구멍_M5', 'y', y0, y0 + 6, [('circle', x, (z0 + z1) / 2, 5.5) for x in (UP_X[0] + 10, UP_X[0] + 30)])
    sw_slots(p, (z0 + z1) / 2)
    return fin(p, SWT_ARM, '위 스위치 팔: 왼쪽 기둥 바깥 홈 두 줄에 M5 2개로 붙고, 벽에 위 끝 스위치를 M2 2개로 문다. 홈을 따라 밀어 눌리는 높이를 맞춘다')

def main():
    names = [a for a in sys.argv[1:]] or list(REG)
    os.makedirs(PARTS, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    rec_path = os.path.join(OUT, '부품_기록.json')
    rec = json.load(open(rec_path, encoding='utf-8')) if os.path.exists(rec_path) else {}
    rec = {k: v for k, v in rec.items() if k in REG}
    s = app()
    for n in names:
        Part.last = None
        try:
            p, info = REG[n][0]()
            info['kind'] = REG[n][1]; info['features'] = p.log
            rec[n] = info
            p.close()
        except Exception as e:
            print('!! 실패', n, repr(e)[:300], flush=True); traceback.print_exc()
            rec[n] = {'name': n, 'error': repr(e)[:300]}
            if Part.last is not None:
                try: s.CloseDoc(call(Part.last.m, 'GetTitle'))
                except Exception: pass
        json.dump(rec, open(rec_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bad = [n for n in names if rec[n].get('error') or not rec[n].get('bbox_ok') or rec[n].get('bodies') != 1 or rec[n].get('saved') is False]      # 저장 실패(조립품에 열려 있는 부품)도 문제로 센다
    print('끝. 부품', len(names), '문제', bad, flush=True)

if __name__ == '__main__':
    main()
