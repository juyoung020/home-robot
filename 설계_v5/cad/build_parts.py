# 집안일 로봇 v5 의 부품을 솔리드웍스에 만든다(스케치 + 피처). 전용 솔리드웍스가 켜져 있어야 한다(_sw_pid.txt).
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

KGM = {(20, 20): 0.50, (20, 40): 0.85, (20, 80): 1.60}     # 프로파일 1 m 무게(어림)
def prof_part(name, axis, a, b, cu, cv, wu, wv, expect):
    p = P(name, False); profile(p, axis, a, b, cu, cv, wu, wv)
    m = KGM[tuple(sorted((int(wu), int(wv))))] * abs(b - a) / 1000
    return p, p.finish(C_ALU, mass=m, expect=expect, props={'설명': f'알루미늄 프로파일 {int(min(wu, wv))}{int(max(wu, wv))}, 길이 {abs(b - a):g} mm', '구분': '구매'})

ZM = (ZB + ZT) / 2
@part('옆세로대_2040_L455', '구매')
def _(): return prof_part('옆세로대_2040_L455', 'x', SR_X[0], SR_X[1], SR_Y, ZM, 40, 20, (SR_X[0], SR_X[1], SR_Y - 20, SR_Y + 20, ZB, ZT))
@part('앞가로대_2080_L400', '구매')
def _(): return prof_part('앞가로대_2080_L400', 'y', -FB_Y, FB_Y, (FB_X[0] + FB_X[1]) / 2, ZM, 80, 20, (FB_X[0], FB_X[1], -FB_Y, FB_Y, ZB, ZT))
@part('기둥받침대_2080_L230', '구매')
def _(): return prof_part('기둥받침대_2080_L230', 'y', -MB_Y, MB_Y, (MB_X[0] + MB_X[1]) / 2, ZM, 80, 20, (MB_X[0], MB_X[1], -MB_Y, MB_Y, ZB, ZT))
@part('기둥_2040_L800', '구매')
def _(): return prof_part('기둥_2040_L800', 'z', UP_Z[0], UP_Z[1], (UP_X[0] + UP_X[1]) / 2, UP_Y, 40, 20, (UP_X[0], UP_X[1], UP_Y - 10, UP_Y + 10, UP_Z[0], UP_Z[1]))
@part('어깨막대_2080_L420', '구매')
def _(): return prof_part('어깨막대_2080_L420', 'y', -BAR_Y, BAR_Y, (BAR_X[0] + BAR_X[1]) / 2, (BAR_Z[0] + BAR_Z[1]) / 2, 80, 20, (BAR_X[0], BAR_X[1], -BAR_Y, BAR_Y, BAR_Z[0], BAR_Z[1]))
@part('카메라대_2020_L260', '구매')
def _(): return prof_part('카메라대_2020_L260', 'z', MAST_Z[0], MAST_Z[1], (MAST_X[0] + MAST_X[1]) / 2, 0, 20, 20, (MAST_X[0], MAST_X[1], -10, 10, MAST_Z[0], MAST_Z[1]))

@part('축고정쇠_SK16', '구매')
def _():
    p = P('축고정쇠_SK16', False); y0, y1 = SK_Y[0] - SK_L / 2, SK_Y[0] + SK_L / 2; zm = RW + SK_H      # 붙는 면(위) = 뼈대 밑면
    p.box('발', -SK_W / 2, SK_W / 2, y0, y1, zm - SK_G, zm, axis='y')
    p.box('몸', -14, 14, y0, y1, zm - SK_F, zm - SK_G + 1, axis='y')
    p.sub('축구멍', 'y', None, None, [('circle', 0, RW, 16.0)])
    p.sub('조임틈', 'y', None, None, [('rect', -1, 1, zm - SK_F - 1, RW - 7)])
    p.sub('볼트구멍', 'z', None, None, [('circle', -SK_B / 2, SK_Y[0], SK_S), ('circle', SK_B / 2, SK_Y[0], SK_S)])
    p.sub('조임구멍', 'x', None, None, [('circle', SK_Y[0], RW - 12, 4.3)])
    return p, p.finish(C_ALU, mass=0.07, expect=(-24, 24, y0, y1, zm - SK_F, zm), props={'설명': '축 고정쇠 SK16 (지름 16 축, 조임 볼트 M4, 고정 볼트 M5 2개 간격 38)', '구분': '구매'})

@part('허브모터바퀴_8인치', '구매')
def _():
    p = P('허브모터바퀴_8인치', False)
    p.add('타이어', 'y', WY - TIRE_W / 2, WY + TIRE_W / 2, [('circle', 0, RW, 2 * RW - 16)])
    p.add('타이어접지면', 'y', WY - TIRE_W / 2 + 7, WY + TIRE_W / 2 - 7, [('circle', 0, RW, 2 * RW)])
    p.add('모터몸통', 'y', WY - HUB_W / 2, WY + HUB_W / 2, [('circle', 0, RW, HUB_D)])
    p.add('축', 'y', AXLE_Y0, WY - HUB_W / 2 + 1, [('circle', 0, RW, AXLE_D)])
    return p, p.finish(C_TIRE, mass=3.5, expect=(-RW, RW, AXLE_Y0, WY + HUB_W / 2, 0, 2 * RW), props={'설명': '호버보드 허브 모터 8 인치(타이어 포함 지름 200, 한쪽 축 지름 16, 홀 센서 내장)', '구분': '구매'})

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
    return p, p.finish(C_MOTOR, mass=0.36, expect=(XS - 21, XS + 21, -21, 21, 156, 240), props={'설명': 'NEMA17 스테퍼 + 폐루프 구동 보드(MKS SERVO42D 급), 12 V', '구분': '구매'})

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
    return p, p.finish(C_BAT, mass=2.3, expect=BAT, props={'설명': '리튬인산철 12.8 V 20 Ah, BMS 내장 (181 x 77 x 170)', '구분': '구매'})

def lump(name, box, color, mass, desc, kind='구매'):
    p = P(name, False); p.box('몸', *box)
    return p, p.finish(color, mass=mass, expect=box, props={'설명': desc, '구분': kind})

ZE = DK_Z[1] + 5        # 전장 부품 밑면 (전장판 위 5 mm 받침)
@part('컴퓨터_Pi5_NPU', '보유')
def _(): return lump('컴퓨터_Pi5_NPU', (-55, 30, 20, 76, ZE, ZE + 32), C_PCB, 0.12, '라즈베리파이 5 + DX-M1 NPU (85 x 56)', '보유')
@part('구동보드_2축', '구매')
def _(): return lump('구동보드_2축', (80, 130, -145, -5, ZE, ZE + 22), C_PCB, 0.09, '허브 모터 2축 구동 보드(홀 센서 입력, 140 x 50)')
@part('강압기_12V', '구매')
def _(): return lump('강압기_12V', (-55, 15, -75, -30, ZE, ZE + 30), C_MOTOR, 0.15, '서보 전원 12 V 정전압기 10 A')
@part('강압기_5V', '구매')
def _(): return lump('강압기_5V', (30, 80, -112, -85, ZE, ZE + 15), C_MOTOR, 0.03, '컴퓨터 전원 5 V 5 A 강압기')
@part('퓨즈릴레이', '구매')
def _(): return lump('퓨즈릴레이', (35, 95, 70, 110, ZE, ZE + 35), C_MOTOR, 0.08, '퓨즈 40 A + 전원 릴레이')
@part('서보보드', '구매')
def _(): return lump('서보보드', (100, 142, 30, 63, ZE, ZE + 12), C_PCB, 0.02, 'Waveshare Bus Servo Adapter (A)')
@part('케이블체인_10x15', '구매')
def _(): return lump('케이블체인_10x15', (UP_X[0] + 4, UP_X[0] + 36, -93, -78, 330, 800), C_MOTOR, 0.18, '케이블 체인 10 x 15, 1 m (서보 선 + 카메라 USB)')
@part('카메라_D435', '보유')
def _(): return lump('카메라_D435', (CAM_X + 12, CAM_X + 37, -45, 45, CAM_Z - 12.5, CAM_Z + 12.5), C_STEEL, 0.072, 'RealSense D435 (90 x 25 x 25, 뒤 M3 2개 간격 45)', '보유')

@part('서보_STS3215', '구매')
def _():
    p = P('서보_STS3215', False)
    p.box('몸', CAM_X - 34, CAM_X + 11.2, 54, 86, CAM_Z - 12.35, CAM_Z + 12.35)
    p.add('혼', 'y', 47.5, 54.5, [('circle', CAM_X, CAM_Z, 20)])
    return p, p.finish(C_MOTOR, mass=0.055, props={'설명': 'Feetech STS3215 12 V (45.2 x 24.7 x 35), 카메라 끄덕임', '구분': '구매'})

@part('팔_SO101', '보유')
def _():
    p = P('팔_SO101', False); ox, oy, oz = ARM_X, ARM_Y, 2.4      # 왼팔. ㄱ 자로 접은 자세의 링크 상자(URDF 메시에서 잼)
    for nm, (x0, x1, y0, y1, z0, z1) in (('바닥', (-31.0, 64.6, -55.5, 55.5, -2.4, 69.6)), ('어깨', (26.6, 89.4, -26.4, 28.7, 16.2, 126.8)),
                                          ('위팔', (-60.9, 81.2, -31.8, 35.5, 104.6, 154.8)), ('아래팔', (-55.3, 101.8, -30.3, 34.1, 129.6, 166.5)),
                                          ('손목', (79.6, 157.4, -27.3, 35.0, 134.1, 169.8)), ('집게', (151.7, 257.1, -28.7, 24.3, 114.0, 180.9))):
        p.box(nm, ox + x0, ox + x1, oy + y0, oy + y1, oz + z0, oz + z1)
    return p, p.finish(C_ARM, mass=0.632, expect=(ox - 60.9, ox + 257.1, oy - 55.5, oy + 55.5, 0, oz + 180.9), props={'설명': 'SO-101 팔(ㄱ 자로 접은 자세의 차지 공간), 0.63 kg', '구분': '보유'})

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
    p = P('충전핀', False)
    p.add('핀', 'x', BUMP[1], BUMP[1] + 20, [('circle', PIN_Y, PIN_Z, 6)])
    return p, p.finish(C_BRASS, mass=0.005, props={'설명': '스프링 접점 핀 지름 6 (10 A)', '구분': '구매'})

# ================= 출력 부품 (검은 PLA) =================
def fin(p, expect, desc, **kw):
    return p, p.finish(C_PLA, density=RHO_PLA, expect=expect, props={'설명': desc, '구분': '출력', '재질': 'PLA 검정'}, **kw)

SH_X1, SH_Y = BAR_X[0] + 58, 84.0        # 윗 누름턱 앞끝, 반폭
@part('이동판', '출력')
def _():
    p = P('이동판', True); x0, x1 = PL_X; Y = PL_Y; z0, z1 = PL_Z; zs0, zs1 = BAR_Z[1] + 0.2, BAR_Z[1] + 6.2
    p.box('판', x0, x1, -Y, Y, z0, z1, axis='x')
    p.box('아래받침턱', x1, BAR_X[1], -Y, Y, z0, BAR_Z[0], axis='z')
    p.box('윗누름턱', x1, SH_X1, -SH_Y, SH_Y, zs0, zs1, axis='z')
    for i, (ya, yb) in enumerate(((79, 84), (24, 30), (-30, -24), (-84, -79))):
        p.add(f'버팀살{i + 1}', 'y', ya, yb, [('poly', [(x1, zs1), (SH_X1, zs1), (x1, zs1 + 58)])])
    bh = [(sy * (UP_Y + a), zc + b) for sy in (1, -1) for a in (-10, 10) for zc in BLK_Z for b in (-10, 10)]
    p.sub('블록볼트구멍_M3', 'x', x0, x1, [('circle', y, z, 3.4) for y, z in bh])
    p.sub('블록볼트머리자리', 'x', x1 - 3.2, x1, [('circle', y, z, 6.2) for y, z in bh])
    p.sub('아래볼트구멍_M5', 'z', z0, BAR_Z[0], [('circle', x, y, 5.5) for x in (BAR_X[0] + 10, BAR_X[0] + 70) for y in (-70, 70)])
    p.sub('윗볼트구멍_M5', 'z', zs0, zs1, [('circle', x, y, 5.5) for x in (BAR_X[0] + 10, BAR_X[0] + 50) for y in (-55, 55)])
    p.sub('너트받침볼트구멍_M4', 'x', x0, x1, [('circle', y, z, 4.5) for y in (-14, 14) for z in (21, 101)])
    p.sub('체인고정구멍_M3', 'x', x0, x1, [('circle', -89, 45, 3.4), ('circle', -89, 70, 3.4)])
    p.fillet('윗모서리', 8, lambda a, b: along('x')(a, b) and near(a[2], z1) and near(abs(a[1]), Y))
    p.fillet('턱모서리', 4, lambda a, b: along('z')(a, b) and near(a[0], BAR_X[1]) and near(abs(a[1]), Y))
    return fin(p, (x0, BAR_X[1], -Y, Y, z0, z1), '이동판: 레일 블록 4개에 물리고, 어깨 막대를 아래 받침턱과 윗 누름턱 사이에 끼워 위아래 볼트로 잠근다')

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
    p.box('버튼턱', xa - 46, xa, -25, 25, z1 - 6, z1)
    p.sub('베어링자리_608', 'z', z1 - 7, z1, [('circle', XS, 0, 22.1)])
    p.sub('나사통과구멍', 'z', z0, z1 - 7, [('circle', XS, 0, 12)])
    p.sub('버튼구멍_22', 'z', z1 - 6, z1, [('circle', BTN_X, 0, 22.3)])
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
    p.sub('속', 'z', z0, z0 + 31, [('circle', XS, 0, 22)])
    p.sub('볼트구멍_M3', 'z', z0, z0 + 3, [('circle', XS, 20, 3.4), ('circle', XS, -20, 3.4)])
    return fin(p, (XS - 26, XS + 26, -26, 26, z0, z0 + 34), '나사 덮개: 도는 나사 끝과 칼라를 가린다')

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
    p.fillet('모서리', 5, lambda a, b: along('x')(a, b))
    return fin(p, (xa, xb, -75, 75, z0, z0 + L), '기둥 뒤판(4단): 두 기둥 뒤를 이어 좌우 흔들림을 막고 나사를 가린다')

def hanger(name, s):
    p = P(name, True); x0, x1 = HG_X; zf = BAT[4]
    prof = [(115, ZT), (153, ZT), (153, ZT + 4), (111, ZT + 4), (111, zf + 8), (91.5, zf + 8), (91.5, zf), (58, zf), (58, zf - 4), (115, zf - 4)]
    p.add('몸', 'x', x0, x1, [('poly', [(s * y, z) for y, z in prof])])
    for xa, xb, nm in ((x0, x0 + 4, '뒤막이'), (x1 - 4, x1, '앞막이')):
        y0, y1 = ys(s, 58, 111.5); p.box(nm, xa, xb, y0, y1, zf - 4, zf + 24, axis='x')
    p.sub('볼트구멍_M5', 'z', ZT, ZT + 4, [('circle', x, s * y, 5.5) for x in DK_BOLT_X[:2] for y in (125, 145)])
    ya, yb = ys(s, 110, 116); p.sub('모터선구멍', 'y', ya, yb, [('circle', 0, RW, 24)])
    p.fillet('턱모서리', 3, lambda a, b: along('z')(a, b) and near(abs(a[1]), 153))
    y0, y1 = ys(s, 58, 153)
    return fin(p, (x0, x1, y0, y1, zf - 4, ZT + 4), '배터리 걸이: 옆 세로대 위에 걸터앉아 배터리 한쪽 끝을 받친다')
@part('배터리걸이_왼', '출력')
def _(): return hanger('배터리걸이_왼', 1)
@part('배터리걸이_오른', '출력')
def _(): return hanger('배터리걸이_오른', -1)

FEET = ((-20, 45), (60, 45))
def deck(name, s):
    p = P(name, True); x0, x1 = DK_X; z0, z1 = DK_Z; y0, y1 = ys(s, 0, DK_Y)
    p.box('판', x0, x1, y0, y1, z0, z1)
    ya, yb = ys(s, 115, DK_Y); p.box('앞받침', HG_X[1], x1, ya, yb, ZT, z0)
    p.add('배터리누름발', 'z', BAT[5] + 1, z0, [('circle', x, s * y, 14) for x, y in FEET])
    p.sub('볼트구멍_M5', 'z', None, None, [('circle', x, s * y, 5.5) for x in DK_BOLT_X for y in (125, 145)])
    grid = [(x0 + 10 + 20 * i, 15 + 20 * j) for i in range(11) for j in range(5)]
    grid = [(x, y) for x, y in grid if all(math.hypot(x - fx, y - fy) > 12 for fx, fy in FEET)]
    p.sub('부품구멍격자_M3', 'z', z0, z1, [('circle', x, s * y, 3.2) for x, y in grid], define=False)
    p.sub('전선구멍', 'z', z0, z1, [('slot', x1 - 10, s * 8, x1 - 10, s * 22, 12), ('slot', 0, s * 97, 0, s * 107, 12)])
    p.fillet('모서리', 5, lambda a, b: along('z')(a, b) and near(abs(a[1]), DK_Y) and near(max(a[2], b[2]), z1) and near(a[0], x0))
    return fin(p, (x0, x1, y0, y1, BAT[5] + 1, z1), '전장판: 전기 부품을 얹는 구멍 격자판. 밑의 발이 배터리를 누른다')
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
    xe = SR_X[0]; rear = [(x0, z0 + 11), (xe - 3.8, z0 + 2.4), (xe - 3.8, ZB + 2), (xe - 0.2, ZB + 2), (xe - 0.2, z0), (x0, z0)]            # 옆 세로대 뒤끝면 구멍에 무는 귀
    ya, yb = ys(s, 136, yo); p.add('뒤귀', 'y', ya, yb, [('poly', rear)])
    p.sub('뒤귀볼트구멍_M5', 'x', xe - 3.8, xe - 0.2, [('circle', s * 145, ZM, 5.5)])
    ya, yb = ys(s, yo - t - 1, yo + 1)
    p.sub('바람구멍', 'y', ya, yb, [('slot', xa, z, xa + 30, z, 4) for xa in (-40, 5, 50, 95) for z in (195, 215)], define=False)
    ya, yb = ys(s, 0, 40); p.cutbox('전선길', x1 - t - 1, x1 + 1, ya, yb, z0, 190, axis='x')
    p.sub('바구니볼트구멍_M4', 'z', z1 - 3, z1, [('circle', x, s * 100, 4.5) for x in (CV_X[0] + 50, CV_X[0] + 160)])
    p.fillet('세로모서리', 6, lambda a, b: along('z')(a, b) and near(abs(a[1]), yo) and near(abs(a[2] - b[2]), z1 - z0))
    y0, y1 = ys(s, 0, yo + 5.8)
    return fin(p, (SR_X[0] - 3.8, x1, y0, y1, ZB + 2, z1), '뒤 덮개: 전기 부품을 덮고 윗면에 바구니를 얹는다. 옆 귀는 옆 세로대 바깥 홈에, 뒤 귀는 세로대 뒤끝면 구멍에 M5 로 잠근다')
@part('뒤덮개_왼', '출력')
def _(): return cover('뒤덮개_왼', 1)
@part('뒤덮개_오른', '출력')
def _(): return cover('뒤덮개_오른', -1)

@part('앞범퍼', '출력')
def _():
    p = P('앞범퍼', True); xa, xb, ya, yb, z0, z1 = BUMP
    p.box('몸', xa, xb, ya, yb, z0, z1, axis='x')
    p.sub('가로대볼트구멍_M5', 'x', xa, xb, [('circle', s * 50, ZM, 5.5) for s in (1, -1)])
    p.sub('볼트머리자리', 'x', xb - 5.5, xb, [('circle', s * 50, ZM, 9.5) for s in (1, -1)])
    p.sub('접점판자리', 'x', xb - 1.5, xb, [('rect', s * PIN_Y - 13, s * PIN_Y + 13, PIN_Z - 13, PIN_Z + 13) for s in (1, -1)])
    p.sub('접점볼트구멍_M4', 'x', xa, xb, [('circle', s * PIN_Y, PIN_Z, 4.3) for s in (1, -1)])
    p.fillet('앞모서리', 5, lambda a, b: along('z')(a, b) and near(a[0], xb) and near(abs(a[1]), yb))
    return fin(p, BUMP, '앞 범퍼: 앞 가로대 앞면 홈에 M5 2개로 붙고 황동 충전 접점판 2장을 문다')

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
    p = P('충전대', True); xf, xw = DOCK_X; xm = xw - 8
    p.add('몸', 'z', 0, 180, [('poly', [(xf, -48), (xf, 48), (xm, 48), (xm, 100), (xw, 100), (xw, -100), (xm, -100), (xm, -48)])])
    p.box('표지판', xw - 6, xw, -60, 60, 180, 240, axis='x')
    p.cutbox('속', xf + 8, xw - 6, -40, 40, 4, 181)                      # 위가 열린 통: 선을 위로 빼고 받침 없이 뽑힌다
    p.sub('핀구멍', 'x', xf, xf + 8, [('circle', PIN_Y, PIN_Z, 6.2), ('circle', -PIN_Y, PIN_Z, 6.2)])
    p.sub('벽나사구멍', 'x', xm, xw, [('circle', s * 75, z, 4.5) for s in (1, -1) for z in (40, 140)])
    p.fillet('앞모서리', 6, lambda a, b: along('z')(a, b) and near(a[0], xf))
    p.fillet('날개모서리', 3, lambda a, b: along('z')(a, b) and near(abs(a[1]), 100) and near(a[0], xm))
    return fin(p, (xf, xw, -100, 100, 0, 240), '충전대: 벽에 나사 4개로 붙고, 로봇 앞 범퍼의 접점판에 스프링 핀 2개를 댄다. 표지판에 위치 표식을 붙인다')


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
    bad = [n for n in names if rec[n].get('error') or not rec[n].get('bbox_ok') or rec[n].get('bodies') != 1]
    print('끝. 부품', len(names), '문제', bad, flush=True)

if __name__ == '__main__':
    main()
