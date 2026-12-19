"""집안일 로봇 v4 모델 (build123d). 좌표 x 앞, y 왼쪽, z 위(mm). x=0 구동 바퀴 축, z=0 바닥.
구성: 뒤 구동 바퀴 2(지름 200 기어 모터) + 앞 옴니휠 2(시소 막대) / 2040 두 줄 기둥 + MGN12 레일 2줄 + 가운데 T10 나사 /
이동부(팔 2, 가슴, 끄덕이는 카메라) / 24 V / 바닥 접점 충전.
실행: python -X utf8 v4.py [step]  -> out/ 에 STL·index.json·부품표.json (step 을 붙이면 조립 STEP 2개)
꼬리표 t: frame 뼈대·기계, cover 덮개, bolt 나사, elec 전기 부품, wire 전선, dock 충전대, acc 딸린 물건"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

# ---- 주요 치수 ----
RW, WY, WW = 100.0, 178.0, 40.0          # 구동 바퀴 반지름, 좌우 자리, 폭
XFW, RF, FWY, FWW = 340.0, 50.0, 169.2, 39.4   # 앞 옴니휠 x, 반지름, 좌우 자리, 폭
ZF0, ZF1 = 34.0, 74.0                    # 바닥 뼈대(2040 세움) 밑·윗면
UPX0, UPX1, UPY, UPZ1 = 198.0, 238.0, 65.0, 854.0   # 기둥 2040 두 줄
XR, XBK, XF = 246.0, 251.0, 256.0        # 레일 앞면, 블록 윗면(=이동판 뒷면), 이동판 앞면
ARM_X, ARM_Y = XF + 33.86, 148.0         # 팔 바닥판 원점
H_LOW, H_HIGH = 200.0, 820.0             # 팔 바닥판 밑면 높이 범위
BLK = (-140.0, -60.0)                    # 레일 블록 가운데 높이(h 기준)
SX = 220.0                               # 승강 나사 축 x (y=0)
CH_Y, CH_XF, CH_XM, CH_R, CH_ZA, CH_LEN, CH_DZ = -96.5, 155.0, 211.0, 28.0, 480.0, 500.0, 26.0   # 케이블 체인
XB0, XB1, YB, ZB0, ZB1 = -130.0, 240.0, 212.0, 28.0, 210.0    # 몸통 덮개
XN = 398.0
XFC, XSB = 326.0, 352.0                  # 앞 가로대·시소 막대 가운데 x                               # 앞 끝(범퍼)
CAM_X, CAM_UP = 318.0, 250.0             # 카메라 끄덕임 축 (x, h 기준 높이)
T = 2.4                                  # 덮개 두께
BAT = (-52.5, 52.5, -90.0, 90.0, 124.0, 201.0)   # 배터리 105 x 180 x 77 (NT-LiFePO4 25.6 V 10 Ah 상품 치수)
XC0 = 134.0                              # 기둥 옆 덮개 뒤 끝
ES = (165.0, 96.5)                       # 비상 정지 버튼 자리

def corner(P, n, c, da, db, w0, w1):
    """ㄴ자 이음쇠(20 계열 기성품, 다리 20, 두께 3)와 M5 볼트 2개. c 모서리, da·db 두 다리 방향('+x' 꼴), 나머지 축으로 w0~w1"""
    def vec(a): v = np.zeros(3); v['xyz'.index(a[1])] = 1 if a[0] == '+' else -1; return v
    va, vb = vec(da), vec(db); wi = ({0, 1, 2} - {'xyz'.index(da[1]), 'xyz'.index(db[1])}).pop(); c = np.array(c, float)
    def leg(v, tv):
        lo = c.copy(); hi = c + 20 * v + 3 * tv; lo[wi], hi[wi] = w0, w1
        a, b = np.minimum(lo, hi), np.maximum(lo, hi); return box(a[0], b[0], a[1], b[1], a[2], b[2])
    P.add(n, '구매', 'bolt', leg(va, vb) + leg(vb, va), 'frame', mat='alu')
    for v, tv in ((va, vb), (vb, va)):
        p = c + 10 * v + 3 * tv; p[wi] = (w0 + w1) / 2
        P.bolt(n + ' 볼트 M5', p, ('-' if tv.sum() > 0 else '+') + 'xyz'[int(np.argmax(np.abs(tv)))], 8)

def Yr(s, a, b): return sorted((s * a, s * b))
def D(s, out=True): return ('+' if (s > 0) == out else '-') + 'y'

def fixed_parts():
    P = Parts()
    # ---- 1. 바닥 뼈대 (2040 세움, 높이 34~74) ----
    P.g = 1; zc = (ZF0 + ZF1) / 2
    P.prof('뒤 가로대 2040', 20, 40, -150, 150, 'y', (-100, zc))
    P.prof('가운데 가로대 2040', 20, 40, -150, 150, 'y', (50, zc))
    P.prof('기둥 뒤 가로대 2040', 20, 40, -75, 75, 'y', (186, zc))
    P.prof('앞 가로대 2040', 20, 40, -101, 101, 'y', (XFC, zc))
    for s, nm in ((1, '왼'), (-1, '오른')):
        P.prof(f'옆 세로대 2040 {nm}', 20, 40, -90, 40, 'x', (s * 140, zc))
        P.prof(f'앞 세로대 2040 {nm}', 20, 40, 60, XFC - 10, 'x', (s * 91, zc))
        for z in (44, 64):
            P.bolt('뼈대 볼트 M5', (-110, s * 140, z), '+x', 30); P.bolt('뼈대 볼트 M5', (60, s * 140, z), '-x', 30)
            P.bolt('뼈대 볼트 M5', (40, s * 91, z), '+x', 30); P.bolt('뼈대 볼트 M5', (XFC + 10, s * 91, z), '-x', 30)
    belly = box(-110, 60, -150, 150, 31, 34) + box(60, XFC + 10, -101, 101, 31, 34) - cyl((246, 42, 32), 'z', 3.2, 8) - cyl((246, -42, 32), 'z', 3.2, 8)
    P.add('바닥판(알루미늄 3T, 레이저 재단)', '가공', 'alu', belly, mat='alu')
    for x, y in ((-100, 120), (-100, -120), (50, 120), (50, -120), (XFC, 80), (XFC, -80), (186, 0), (120, 91), (120, -91), (250, 91), (250, -91), (-30, 140), (-30, -140)):
        P.bolt('바닥판 볼트 M5', (x, y, 31), '+z', 8)
    # ---- 2. 구동: 기어 모터 + 지름 200 바퀴. 바퀴는 안쪽 판(모터)과 바깥 판(베어링) 사이에서 양쪽으로 받친다 ----
    for s, nm in ((1, '왼'), (-1, '오른')):
        P.g = 2.0; o, i_ = D(s), D(s, False)
        y0, y1 = Yr(s, 150, 154)
        inner = box(-108, 112, y0, y1, ZF0, 205) - cyl((0, s * 152, RW), 'y', 12.5, 6) - cyl((0, s * 152, 165), 'y', 22, 6)
        P.add(f'바퀴 안쪽 판(알루미늄 4T) {nm}', '가공', 'alu', inner, mat='alu')
        for z in (44, 64):
            P.bolt('안쪽 판-가운데 가로대 볼트 M5', (50, s * 154, z), i_, 14)
            if z == 64: P.bolt('안쪽 판-뒤 가로대 볼트 M5', (-100, s * 154, z), i_, 14)
            P.bolt('안쪽 판-세로대 볼트 M5', (-30, s * 154, z), i_, 10)
        gm = cyl((0, s * 124, RW), 'y', 21, 52) + cyl((0, s * 64.5, RW), 'y', 22.25, 67) + cyl((0, s * 23, RW), 'y', 20, 16)
        P.add(f'구동 기어 모터 24 V(지름 42 유성 감속 1/100 + 엔코더) {nm}', '구매', 'motor', gm, 'elec', m=0.75)
        for a in range(4):
            ang = math.pi / 4 + a * math.pi / 2; P.bolt('모터 앞면 볼트 M4(접시머리)', (18 * math.cos(ang), s * 154, RW + 18 * math.sin(ang)), i_, 10, 4, flat=True)
        P.g = 2.3
        P.add(f'모터 축(지름 8) {nm}', '구매', 'steel', cyl((0, s * 161, RW), 'y', 4, 22), m=0.01)
        P.add(f'안쪽 허브(플랜지 커플링 8) {nm}', '구매', 'steel', cyl((0, s * 156.5, RW), 'y', 16, 3) + cyl((0, s * 164, RW), 'y', 8, 12) - cyl((0, s * 162, RW), 'y', 4, 20), m=0.04)
        P.add(f'구동 바퀴 지름 200 {nm}', '구매', 'tire', cyl((0, s * WY, RW), 'y', RW, WW) - cyl((0, s * WY, RW), 'y', 8, WW + 2), m=0.55)
        P.add(f'바깥 허브(플랜지 커플링 10 + 지름 10 축) {nm}', '구매', 'steel', cyl((0, s * 199.5, RW), 'y', 16, 3) + cyl((0, s * 192, RW), 'y', 8, 12) + cyl((0, s * 205, RW), 'y', 5, 8), m=0.06)
        P.g = 2.6
        y0, y1 = Yr(s, 202, 208)
        outer = box(-108, 112, y0, y1, ZF0, 185) - cyl((0, s * 205, RW), 'y', 11, 8) - cyl((-50, s * 205, 110), 'y', 26, 8) - cyl((50, s * 205, 110), 'y', 26, 8) - cyl((0, s * 205, 152), 'y', 20, 8)
        P.add(f'바퀴 바깥 판(알루미늄 6T) {nm}', '가공', 'alu', outer, mat='alu')
        P.add(f'바깥 베어링 6900ZZ {nm}', '구매', 'steel', cyl((0, s * 205, RW), 'y', 11, 6) - cyl((0, s * 205, RW), 'y', 5, 7), m=0.01)
        for x, z, fr in ((-100, 44, 1), (106, 44, 0), (-88, 176, 0), (88, 176, 0)):
            P.add('바퀴 판 버팀 기둥(알루미늄 지름 10, 48)', '구매', 'alu', cyl((x, s * 178, z), 'y', 5, 48) - cyl((x, s * 178, z), 'y', 3.2, 50), mat='alu')
            if fr: P.bolt('버팀 기둥·뒤 가로대 볼트 M5x70(접시머리)', (x, s * 208, z), i_, 70, 5, flat=True)       # 바깥 판 - 기둥 - 안쪽 판 - 가로대 끝 나사산
            else: P.bolt('버팀 기둥 볼트 M6(접시머리, 너트)', (x, s * 208, z), i_, 62, 6, flat=True)
    P.g = 2.1
    for x in (-36, 36):
        P.prof('배터리 받침대 2020', 20, 20, -150, 150, 'y', (x, 114))
        for s in (1, -1): P.bolt('받침대 볼트 M5', (x, s * 154, 114), D(s, False), 14)
    for x in (-84, 84):
        P.prof('상판 받침대 2020', 20, 20, -150, 150, 'y', (x, 195))
        for s in (1, -1): P.bolt('받침대 볼트 M5', (x, s * 154, 195), D(s, False), 14)
    # ---- 3. 기둥: 2040 두 줄 + 뒤판 + 발판 + 머리판 + 레일 ----
    P.g = 3
    for s, nm in ((1, '왼'), (-1, '오른')):
        o, i_ = D(s), D(s, False)
        P.prof(f'기둥 2040 {nm}', 40, 20, ZF0, UPZ1, 'z', ((UPX0 + UPX1) / 2, s * UPY))
        P.bolt('기둥 밑 볼트 M5', (208, s * UPY, 31), '+z', 16); P.bolt('기둥 밑 볼트 M5', (228, s * UPY, 31), '+z', 16)
        y0, y1 = Yr(s, 75, 81)
        foot = poly_xz(y0, y1, [(84, 34), (238, 34), (238, 300), (198, 300), (84, 76)]) - cyl((150, s * 78, 130), 'y', 28, 10)
        P.add(f'기둥 발판(알루미늄 6T) {nm}', '가공', 'alu', foot, mat='alu')
        for x in (208, 228):
            for z in (100, 160, 220, 280): P.bolt('발판-기둥 볼트 M5', (x, s * 81, z), i_, 10)
        for x in (100, 130, 160):
            for z in (44, 64): P.bolt('발판-세로대 볼트 M5', (x, s * 75, z), o, 10)
        for z in (44, 64): corner(P, '발판-가로대 이음쇠', (176, s * 75, z), '-x', i_, z - 9, z + 9)
        P.add(f'레일 MGN12 800 {nm}', '구매', 'steel', box(UPX1, XR, s * UPY - 6, s * UPY + 6, 36, 836), mat='steel')
        for z in range(60, 830, 150): P.bolt('레일 볼트 M3', (XR - 3, s * UPY, z), '-x', 8, 3)
    back = box(196, 198, -75, 75, ZF0, UPZ1) - box(195, 199, 26, 46, 80, 110) - box(195, 199, -46, -26, 80, 110)
    P.add('기둥 뒤판(알루미늄 2T)', '가공', 'alu', back, mat='alu')
    for s in (1, -1):
        for z in (120, 300, 480, 660, 830): P.bolt('뒤판-기둥 볼트 M5', (196, s * UPY, z), '+x', 8)
        P.bolt('뒤판-가로대 볼트 M5', (198, s * 44, 64), '-x', 8)
    P.add('기둥 머리판(알루미늄 4T)', '가공', 'alu', box(UPX0, 237, -75, 75, UPZ1, UPZ1 + 4) - cyl((SX, 0, UPZ1 + 2), 'z', 6, 6), mat='alu')
    for s in (1, -1):
        for x in (208, 228): P.bolt('머리판 볼트 M5', (x, s * UPY, UPZ1 + 4), '-z', 16)
    # ---- 4. 승강: 모터(밑) - 축 이음 - 받침 베어링 + 칼라(무게를 받음) - T10 나사 - 위 베어링 ----
    P.g = 4
    for nm, z in (('승강 모터 판(알루미늄 4T)', 118), ('나사 받침 판(알루미늄 4T)', 160)):
        P.add(nm, '가공', 'alu', box(UPX0, 236, -55, 55, z, z + 4) - cyl((SX, 0, z + 2), 'z', 11.5 if z == 118 else 6, 6), mat='alu')
        for s in (1, -1): corner(P, '판 이음쇠', (208, s * 55, z), D(s, False), '-z', 199, 217)
    P.add('승강 모터 MKS SERVO42D(NEMA17 + 구동 보드)', '구매', 'motor', box(SX - 21.15, SX + 21.15, -21.15, 21.15, 58, 118) + cyl((SX, 0, 127), 'z', 2.5, 18), 'elec', m=0.42)
    for sx in (1, -1):
        for sy in (1, -1): P.bolt('모터 볼트 M3', (SX + sx * 15.5, sy * 15.5, 122), '-z', 8, 3)
    P.add('축 이음(커플러 5-10)', '구매', 'steel', cyl((SX, 0, 136.5), 'z', 9.5, 25) - cyl((SX, 0, 130), 'z', 2.5, 13) - cyl((SX, 0, 143.2), 'z', 5, 13), m=0.03)
    P.add('아래 베어링 KFL000(무게 받음)', '구매', 'steel', box(SX - 17, SX + 17, -30, 30, 164, 169.5) + cyl((SX, 0, 172), 'z', 14, 15) - cyl((SX, 0, 172), 'z', 5, 20), m=0.07)
    for s in (1, -1): P.bolt('베어링 볼트 M6', (SX, s * 22.5, 169.5), '-z', 9, 6)
    P.add('축 고정 칼라(내경 10)', '구매', 'steel', cyl((SX, 0, 185), 'z', 10, 10) - cyl((SX, 0, 185), 'z', 5, 12), m=0.02)
    P.add('사다리꼴 나사 T10 리드 2 (750 을 737 로 자름)', '구매', 'steel', cyl((SX, 0, (137 + 874) / 2), 'z', 5, 737), m=0.39)
    P.add('위 베어링 KFL000', '구매', 'steel', box(SX - 17, SX + 17, -30, 30, 858, 863.5) + cyl((SX, 0, 866), 'z', 14, 15) - cyl((SX, 0, 866), 'z', 5, 20), m=0.07)
    for s in (1, -1): P.bolt('베어링 볼트 M6', (SX, s * 22.5, 863.5), '-z', 9, 6)
    # ---- 5. 앞바퀴: 옴니휠 2개를 시소 막대 양 끝에. 막대는 가운데 볼트 하나로 돌고(좌우 약 2도), 그 뒤로는 멈춤 판에 닿는다 ----
    P.g = 5
    P.prof('시소 막대 2040', 20, 40, -140, 140, 'y', (XSB, zc))
    P.add('시소 축 사이 끼움 고리 6', '구매', 'steel', cyl((XFC + 13, 0, zc), 'x', 9, 6) - cyl((XFC + 13, 0, zc), 'x', 4, 7), m=0.008)
    P.bolt('시소 축 볼트 M8(나일론 너트)', (XSB + 12, 0, zc), '-x', 56, 8)
    P.add('시소 축 머리 와셔', '구매', 'steel', cyl((XSB + 11, 0, zc), 'x', 9, 2) - cyl((XSB + 11, 0, zc), 'x', 4, 3), m=0.003)
    P.add('시소 멈춤 판(알루미늄 3T)', '가공', 'alu', box(XFC - 10, XSB + 12, -76, 76, 76.7, 79.7), mat='alu')
    for s, nm in ((1, '왼'), (-1, '오른')):
        P.add('멈춤 판 받침 고리 2.7', '구매', 'steel', cyl((XFC, s * 60, 75.35), 'z', 6, 2.7) - cyl((XFC, s * 60, 75.35), 'z', 2.6, 4), m=0.003)
        P.bolt('멈춤 판 볼트 M5', (XFC, s * 60, 79.7), '-z', 16)
        y0, y1 = Yr(s, 140, 148); P.g = 5.0
        P.add(f'앞바퀴 축 판(알루미늄 8T) {nm}', '가공', 'alu', box(XFW - 16, XSB + 16, y0, y1, 34, 74) - cyl((XFW, s * 144, RF), 'y', 5, 10), mat='alu')
        for z in (44, 64): P.bolt('축 판 볼트 M5(접시머리)', (XSB, s * 148, z), D(s, False), 20, flat=True)
        P.g = 5.5
        P.add(f'앞바퀴 축(어깨 볼트 지름 12, 나사 M10) {nm}', '구매', 'steel', cyl((XFW, s * 144, RF), 'y', 5, 8) + cyl((XFW, s * 168.5, RF), 'y', 6, 41) + cyl((XFW, s * 192, RF), 'y', 9, 6), m=0.05)
        P.add(f'앞 옴니휠 지름 100 {nm}', '구매', 'tire', cyl((XFW, s * FWY, RF), 'y', RF, FWW) - cyl((XFW, s * FWY, RF), 'y', 6, FWW + 2), m=0.35)
        y0, y1 = Yr(s, 30, 70); yp0, yp1 = Yr(s, 34, 66)
        car = box(262, 312, y0, y1, 26, 31) - box(266, 308, yp0, yp1, 25, 27.5) - poly_xz(y0 - 1, y1 + 1, [(311, 25), (313, 25), (313, 30)])
        P.add(f'충전 접점 받침 {nm}', '출력', 'pla', car, 'frame', mat='pla')
        P.add(f'충전 접점 판(황동 1.5T) {nm}({"+" if s > 0 else "-"})', '구매', 'brass', box(266, 308, yp0, yp1, 26, 27.5), 'elec', mat='brass')
        for x in (264, 310): P.bolt('접점 받침 볼트 M3', (x, s * 50, 34), '-z', 7, 3)
    # ---- 6. 전기 부품 판 (가운데 가로대와 기둥 뒤 가로대 위) + 배터리 ----
    P.g = 1.5; zt = ZF1 + 3
    P.add('전기 부품 판', '출력', 'pla', box(42, 194, -72, 72, ZF1, zt), 'frame', mat='pla')
    for x in (50, 186):
        for s in (1, -1): P.bolt('부품 판 볼트 M5', (x, s * 50, zt), '-z', 8)
    P.g = 6
    E = lambda n, x0, x1, y0, y1, hgt, m: P.add(n, '구매', 'board', box(x0, x1, y0, y1, zt, zt + hgt), 'elec', m=m)
    E('구동 모터 드라이버 2채널(MDD10A)', 66, 150, -70, -8, 25, 0.10)
    E('바퀴 제어 보드(엔코더 읽기, USB)', 66, 118, 6, 28, 10, 0.02)
    E('전원 릴레이 40 A(비상 정지가 끊음)', 126, 156, 6, 36, 30, 0.05)
    E('퓨즈 30 A', 66, 96, 40, 70, 20, 0.03)
    E('이상 다이오드(충전 역류 막음)', 106, 156, 42, 70, 12, 0.02)
    P.add('배터리 25.6 V 10 Ah 리튬인산철(BMS 내장, KC)', '구매', 'batt', box(*BAT), 'elec', m=2.54)
    P.add('배터리 누름 띠(벨크로)', '구매', 'pla', box(-12, 12, -93, 93, 201, 203) + box(-12, 12, 90, 93, 124, 203) + box(-12, 12, -93, -90, 124, 203), 'elec', m=0.02)
    # ---- 7. 리미트 스위치 (왼쪽 기둥 옆, 이동부의 누름 막대가 누른다) ----
    P.g = 7
    P.add('리미트 스위치 아래', '구매', 'board', box(218, 238, 81, 91, 166, 192), 'elec', m=0.005)
    for x, z in ((223, 172), (233, 184)): P.bolt('스위치 볼트 M3', (x, 91, z), '-y', 14, 3)
    P.add('리미트 스위치 위', '구매', 'board', box(216, 236, 75, 85, 830, 852), 'elec', m=0.005)
    for x, z in ((221, 838), (231, 846)): P.bolt('스위치 볼트 M3', (x, 85, z), '-y', 14, 3)
    # ---- 9. 덮개 ----
    P.g = 9
    outer = rbox(XB0, XB1, -YB, YB, ZB0, ZB1, 24) - rbox(XB0 + T, XB1 - T, -YB + T, YB - T, ZB0 - 1, ZB1 + 1, 24 - T) - box(XB1 - T - 1, XB1 + 1, -114, 114, ZB0 - 1, ZB1 + 1)
    outer -= sum((box(XB0 - 1, XB0 + T + 1, y - 2, y + 2, 120, 180) for y in range(-60, 61, 12)), box(0, 0.1, 0, 0.1, 0, 0.1))     # 뒤 바람 틈
    for s in (1, -1):
        y0, y1 = Yr(s, 92, 108); outer += box(XB0 + T, -110, y0, y1, 36, 52) - cyl((-120, s * 100, 44), 'x', 2.7, 30)
    for nm, bx in (('뒤 왼', box(XB0 - 5, 64, 0, YB + 5, 0, 300)), ('뒤 오른', box(XB0 - 5, 64, -YB - 5, 0, 0, 300)), ('앞 왼', box(64, XB1 + 5, 0, YB + 5, 0, 300)), ('앞 오른', box(64, XB1 + 5, -YB - 5, 0, 0, 300))):
        P.add(f'몸통 덮개 {nm}', '출력', 'pla', outer & bx, 'cover', mat='pla')
    for s in (1, -1):
        i_ = D(s, False)
        P.bolt('덮개 볼트 M5(뒤 가로대로)', (XB0, s * 100, 44), '+x', 24)
        for x in (-96, -60, 80, 104): P.bolt('덮개 볼트 M3(바깥 판으로)', (x, s * YB, 150), i_, 8, 3)
        P.bolt('덮개-앞코 볼트 M3', (XB1 - T, s * 160, 100), '+x', 10, 3)
    deck = rbox(XB0 + T + 0.3, XB1 - T - 0.3, -YB + T + 0.3, YB - T - 0.3, 205, 208, 24 - T) - box(XC0 - 1, 250, -114, 114, 200, 212)
    for nm, bx in (('뒤 왼', box(-200, 64, 0, 300, 0, 300)), ('뒤 오른', box(-200, 64, -300, 0, 0, 300)), ('앞 왼', box(64, 300, 0, 300, 0, 300)), ('앞 오른', box(64, 300, -300, 0, 0, 300))):
        P.add(f'상판 {nm}', '출력', 'pla', deck & bx, 'cover', mat='pla')
    for x in (-84, 84):
        for y in (-120, -40, 40, 120): P.bolt('상판 볼트 M3', (x, y, 208), '-z', 8, 3)
    def nose_solid(d):
        e = 1 if d else 0; zb = ZB0 - 6 * e; plan = rbox(180, XN - d, -YB + d, YB - d, -50, 400, 30 - d)
        cen = poly_xz(-YB, YB, [(XB1 - e, zb), (XN + 1, zb), (XN + 1, 70 - 1.3 * d), (382 - 0.5 * d, 100 - 1.3 * d), (300, 124 - 1.2 * d), (262, 132 - 1.1 * d), (XB1 - e, 132 - 1.1 * d)])
        fpts = [(XB1 - e, zb), (300, zb), (300, 124 - 1.2 * d), (262, 150 - 1.7 * d), (XB1 - e, 200 - 2.5 * d)]
        return (cen + poly_xz(114 + d, YB, fpts) + poly_xz(-YB, -114 - d, fpts)) & plan
    nose_o = nose_solid(0)
    nose = nose_o - nose_solid(T) - box(XB1 - 1, 258.2, -114, 114, 20, 300)
    nose += box(258.2, 260.6, -114, 114, 35, 126) - box(257, 262, 80.5, 101.5, 33, 75) - box(257, 262, -101.5, -80.5, 33, 75)      # 앞 가림벽: 내려온 이동판 밑으로 손이 못 들어가게
    for s, nm in ((1, '왼'), (-1, '오른')):
        y0, y1 = Yr(s, 80, 98); b0, b1 = Yr(s, 150, 170)
        rib = (box(XFC - 8, XFC + 8, y0, y1, 74, 150) & nose_o) + box(XB1, 252, b0, b1, 90, 110)
        half = (nose & box(XB1 - 5, XN + 5, min(0, s * 300), max(0, s * 300), 0, 300)) + rib - cyl((XFC, s * 89, 125), 'z', 5.5, 70) - cyl((XFC, s * 89, 85), 'z', 2.8, 30)
        P.add(f'앞코 덮개 {nm}', '출력', 'pla', half, 'cover', mat='pla')
        P.bolt('앞코 볼트 M5(앞 가로대로)', (XFC, s * 89, 90), '-z', 22)
    # 기둥 옆 덮개(오른쪽 속: 케이블 체인과 올라가는 선 / 왼쪽 속: 비상 정지·리미트 선), 기둥 앞 가림판, 머리 덮개
    TAB = ((305, 380), (440, 584), (670, 798))
    for k, (z0, z1) in enumerate(((208, 425), (425, 640), (640, UPZ1))):
        for s, nm in ((1, '왼'), (-1, '오른')):
            def B(x0, x1, a, b, za=z0, zb=z1): y0, y1 = Yr(s, a, b); return box(x0, x1, y0, y1, za, zb)
            cov = B(XC0, XB1, 112 - T, 112) + B(XC0, XC0 + T, 81, 112) + B(XC0, 196, 81, 81 + T) + B(XB1 - T, XB1, 105, 112) + B(XB1 - T, 250.5, 79.5, 82)
            for zt_ in TAB[k]: cov += B(196 - T, 196, 55, 81 + T, zt_, zt_ + 26)
            if s < 0 and k == 1: cov += B(146, 166, 81 + T, 112 - T, CH_ZA + 1, CH_ZA + 9) - box(150, 160, -106, -87, CH_ZA, CH_ZA + 10)      # 체인 고정 턱(선이 지나는 구멍)
            P.add(f'기둥 옆 덮개 {k + 1} {nm}', '출력', 'pla', cov, 'cover', mat='pla')
            for zt_ in TAB[k]: P.bolt('옆 덮개 볼트 M5', (196 - T, s * UPY, zt_ + 13), '+x', 10)
            y0, y1 = Yr(s, 5, 55); t0, t1 = Yr(s, 51, 55); l0, l1 = Yr(s, 48.5, 50.5); r0, r1 = Yr(s, 0.4, 7)
            fa = box(236, 240, y0, y1, z0, z1) + box(222, 240, t0, t1, z0 + 60, z0 + 80) + box(240, 250.5, l0, l1, z0, z1)
            P.add(f'솔 띠(가운데 틈 가림) {k + 1} {nm}', '구매', 'motor', box(240, 243, r0, r1, z0, z1), 'cover', m=0.01)
            P.add(f'기둥 앞 가림판 {k + 1} {nm}', '출력', 'pla', fa, 'cover', mat='pla')
            P.bolt('가림판 볼트 M5', (228, s * 51, z0 + 70), D(s), 8)
    cap = box(XC0, XB1, -112, 112, UPZ1, 890) - box(XC0 + T, XB1 - T, -112 + T, 112 - T, UPZ1 - 1, 890 - T) - cyl((ES[0], ES[1], 885), 'z', 11.2, 20)
    cap += box(220, 236, 37, 53, UPZ1 + 4, 889) + box(220, 236, -53, -37, UPZ1 + 4, 889)
    cap -= cyl((228, 45, 878), 'z', 4, 28) + cyl((228, -45, 878), 'z', 4, 28) + cyl((228, 45, 860), 'z', 1.7, 12) + cyl((228, -45, 860), 'z', 1.7, 12)
    P.add('기둥 머리 덮개', '출력', 'pla', cap, 'cover', mat='pla')
    for s in (1, -1): P.bolt('머리 덮개 볼트 M3', (228, s * 45, 864), '-z', 10, 3)
    P.add('비상 정지 버튼(지름 22, 패널 밑 44)', '구매', 'red', cyl((ES[0], ES[1], 902), 'z', 20, 24) + cyl((ES[0], ES[1], 868), 'z', 11, 44), 'elec', m=0.095)
    return P

def carriage_parts(h):
    """기둥을 타고 오르내리는 부품. h = 팔 바닥판 밑면 높이"""
    P = Parts(); P.g = 0; P.gi = 7     # 0: 책상 위에서 먼저 묶는 것(이동판 + 어깨 막대 + 목 기둥)
    plate = box(XBK, XF, -79, 79, h - 163, h + 10) + box(XBK, XF, -40, 40, h + 10, h + 170) + box(XBK, XF, -109, -79, h - 8, h + 10) + box(XBK, XF, 79, 109, h - 8, h + 10)
    plate -= sum((cyl((XBK + 2.5, y, h - 100), 'x', 14, 8) for y in (-22, 22)), cyl((XBK + 2.5, 0, h - 140), 'x', 12, 8))
    P.add('이동판(알루미늄 5T, 레이저 재단)', '가공', 'alu', plate, mat='alu')
    P.prof('어깨 막대 2040', 40, 20, -210, 210, 'y', (XF + 20, h - 20))
    for y in (-40, -20, 20, 40): P.bolt('어깨 막대 볼트 M5(판 뒤에서)', (XBK, y, h - 20), '+x', 12)
    for s in (1, -1):
        corner(P, '어깨 막대 밑 이음쇠', (XF, s * 30, h - 30), '+x', '-z', s * 30 - 9, s * 30 + 9)
    P.prof('목 기둥 2020', 20, 20, h - 10, h + CAM_UP - 20, 'z', (XF + 10, 0))
    for dz in (40, 100, 160): P.bolt('목 기둥 볼트 M5(판 뒤에서)', (XBK, 0, h + dz), '+x', 12)
    P.gi = None; P.g = 7  # 기둥에 올리기: 블록, 너트 받침, 체인 팔, 누름 막대
    for s, nm in ((1, '왼'), (-1, '오른')):
        for i, dz in enumerate(BLK):
            zc = h + dz
            P.add(f'레일 블록 MGN12H {nm}{i + 1}', '구매', 'steel', box(240, XBK, s * UPY - 13.5, s * UPY + 13.5, zc - 22.7, zc + 22.7) - box(237, XR, s * UPY - 6, s * UPY + 6, zc - 30, zc + 30), m=0.054)
            for dy in (-10, 10):
                for dz2 in (-10, 10): P.bolt('블록 볼트 M3', (XF, s * UPY + dy, zc + dz2), '-x', 8, 3)
    zb0, zb1 = h - 4, h + 16
    br = box(206, 234, -12, 12, zb0, zb1) + box(234, 247, -4, 4, zb0, zb1) + box(247, XBK, -30, 30, zb0, zb1) - cyl((SX, 0, h + 6), 'z', 8, 30)
    P.add('너트 받침(알루미늄, 틈을 지나는 목은 폭 8)', '가공', 'alu', br, mat='alu')
    for s in (1, -1): P.bolt('너트 받침 볼트 M4', (XF, s * 22, h + 6), '-x', 9, 4)
    P.add('나사 너트 T10(황동)', '구매', 'brass', cyl((SX, 0, h + 6), 'z', 8, 20) + cyl((SX, 0, zb1 + 2), 'z', 14, 4) - cyl((SX, 0, h + 8), 'z', 5, 30), m=0.06)
    arm_ = box(222, XBK, -104, -86, h - 8, h + 10) + box(199, 222, -108.5, -84.5, h + 2, h + 10) + box(199, 203.5, -108.5, -84.5, h - CH_DZ - 20, h + 2)
    P.add('체인 팔(체인 끝을 뒷면에 나사로 묾)', '출력', 'pla', arm_, 'frame', mat='pla')
    P.bolt('체인 팔 볼트 M4', (XF, -95, h + 1), '-x', 14, 4)
    P.add('스위치 누름 막대(알루미늄 각재 12 x 18)', '가공', 'alu', box(215, XBK, 86, 98, h - 8, h + 10), mat='alu')
    P.bolt('누름 막대 볼트 M4', (XF, 92, h + 1), '-x', 14, 4)
    P.g = 8  # 팔 받침(솔리드웍스 부품), 가슴, 머리
    for s, nm in ((1, '왼'), (-1, '오른')):
        yc = s * ARM_Y
        P.add(f'팔 받침 {nm}', '출력', 'pla', Plane(origin=(ARM_X - 6.36, yc, h), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location * seat_solid(), 'frame', mat='pla')
        for sx_ in (53, -53):
            for sz_ in (-17.5, 2.5): P.bolt('받침 볼트 M5x16', (ARM_X - 6.36 + sz_, yc + sx_, h), '-z', 16)
    z0, z1, CY = h - 10, h + 150, 66.0
    chest = box(XF, 340 - T, -CY, CY, z0, z1) - box(XF + T, 341, -CY + T, CY - T, z0 + T, z1 - T) - box(XF - 1, XF + 25, -10.3, 10.3, z0 - 1, z1 + 1)
    chest -= box(XF - 1, XF + 6, -30, 30, z0 - 1, h + 14) + box(327.5, 334.5, -61.5, -39.5, z0 - 1, z0 + T + 1)          # 너트 받침 볼트 머리 자리, 바닥의 선 들어오는 창
    for s in (1, -1):
        chest -= cyl((300, s * (CY - 1), h + 54.5), 'y', 3.5, 8)                                                         # 팔 서보 선 구멍
        b0, b1 = Yr(s, CY - T - 8, CY - T); chest += box(327.6, 340 - T, b0, b1, h + 110, h + 126)
    chest -= sum((box(288 + i * 9, 292 + i * 9, -30, 30, z1 - T - 1, z1 + 1) for i in range(1, 5)), box(288, 292, -30, 30, z1 - T - 1, z1 + 1))
    P.add('가슴 통(뒤는 이동판에, 밑은 어깨 막대에)', '출력', 'pla', chest, 'cover', mat='pla')
    P.add('가슴 앞 뚜껑(나사 2개)', '출력', 'pla', box(340 - T, 340, -CY, CY, z0, z1), 'cover', mat='pla')
    P.bolt('가슴 통 볼트 M5(어깨 막대로)', (286, 0, z0 + T), '-z', 8)
    for s in (1, -1):
        P.bolt('가슴 통 볼트 M5(이동판으로)', (XF + T, s * 34, h + 120), '-x', 7)
        P.bolt('가슴 뚜껑 볼트 M3', (340, s * (CY - T - 4), h + 118), '-x', 10, 3)
    zf = z0 + T
    P.g = 8.5
    P.add('라즈베리파이 5 + DX-M1(겹침, 세움)', '보유', 'board', box(268, 324, -52, -17, zf, zf + 85), 'elec', m=0.20)
    P.add('강압 24→12 V 20 A(서보용)', '구매', 'board', box(262, 336, 16, 48, zf, zf + 74), 'elec', m=0.20)
    P.add('강압 24→5 V 5 A(컴퓨터용)', '구매', 'board', box(291, 337, -13.5, 13.5, zf, zf + 14), 'elec', m=0.03)
    for s, nm in ((1, '왼'), (-1, '오른')):
        y0, y1 = Yr(s, CY - T - 10.6, CY - T)
        P.add(f'서보 보드 {nm} 팔', '구매', 'board', box(285, 327, y0, y1, h + 95, h + 128), 'elec', m=0.02)
    P.add('팬 40 mm', '구매', 'motor', box(290, 330, -20, 20, z1 - T - 10, z1 - T), 'elec', m=0.02)
    P.g = 8; zt = h + CAM_UP
    yoke = box(XF - 4, XF + 28, -18, 18, h + CAM_UP - 42, h + CAM_UP - 16) - box(XF, XF + 20, -10, 10, h + CAM_UP - 45, h + CAM_UP - 20)
    yoke += box(XF + 20, XF + 28, -54, 54, h + CAM_UP - 16, h + CAM_UP - 10) + box(XF + 20, CAM_X + 12, 48, 54, h + CAM_UP - 16, h + CAM_UP - -21) + box(XF + 20, CAM_X + 12, -54, -48, h + CAM_UP - 16, h + CAM_UP - -21)
    yoke -= cyl((CAM_X, 51, zt), 'y', 10.2, 8) + cyl((CAM_X, -51, zt), 'y', 3.0, 8)
    P.add('머리 받침(목 기둥 끝을 물고 카메라를 받침)', '출력', 'pla', yoke, 'frame', mat='pla')
    P.bolt('머리 받침 볼트 M5', (XF + 28, 0, h + CAM_UP - 29), '-x', 10)
    r = h + CAM_UP; nc = box(276, 292.4, -14, 14, z1, r - 42) - box(275, 290, -11.6, 11.6, z1 - 1, r - 41) + box(276, 290, -3.5, 3.5, z1 + 10, z1 + 18)
    nc += box(284, 292.4, -14, 14, r - 42, r - 16) - box(283, 290, -11.6, 11.6, r - 43, r - 15)
    P.add('목 덮개(카메라 선을 감춤)', '출력', 'pla', nc, 'cover', mat='pla')
    P.bolt('목 덮개 볼트 M3', (292.4, 0, z1 + 14), '-x', 20, 3)
    P.add('끄덕임 서보 STS3215', '구매', 'motor', box(CAM_X - 34, CAM_X + 11.2, 54, 86, zt - 12.35, zt + 12.35) + cyl((CAM_X, 50.75, zt), 'y', 10, 6.5), 'elec', m=0.055)
    hood = box(XF + 6, CAM_X + 16, -92, 92, h + CAM_UP - -21, h + CAM_UP - -21 + T) + box(XF + 6, XF + 6 + T, -92, 92, h + CAM_UP - 16, h + CAM_UP - -21) + box(XF + 6, CAM_X + 16, 92 - T, 92, h + CAM_UP - 16, h + CAM_UP - -21) + box(XF + 6, CAM_X + 16, -92, -92 + T, h + CAM_UP - 16, h + CAM_UP - -21)
    hood -= box(XF + 5, XF + 28.2, -54.2, 54.2, h + CAM_UP - 17, h + CAM_UP - 9.8)
    P.add('머리 덮개(챙)', '출력', 'pla', hood, 'cover', mat='pla')
    for s in (1, -1): P.bolt('머리 덮개 볼트 M3', (CAM_X - 20, s * 51, h + CAM_UP - -21 + T), '-z', 8, 3)
    return P

def camera_parts(h, tilt):
    """카메라와 요람. tilt: 수평 아래로 숙인 각(도). 축은 왼쪽 서보 혼, 오른쪽 핀"""
    P = Parts(); P.g = 8; zt = h + CAM_UP; R = Pos(CAM_X, 0, zt) * Rot(0, tilt, 0)
    P.add('D435 카메라', '보유', 'motor', R * (Box(25, 90, 25) + Pos(13, 0, 0) * Box(1, 80, 16)), 'elec', m=0.072)
    cr = Pos(-14.25, 0, 0) * Box(3.5, 95, 25) + Pos(-5.5, 46.25, 0) * Box(21, 2.5, 20) + Pos(-5.5, -46.25, 0) * Box(21, 2.5, 20)
    P.add('카메라 요람(뒤 M3 2개로 카메라를 물고 서보 혼에 물림)', '출력', 'pla', R * cr + cyl((CAM_X, -51, zt), 'y', 2.9, 7), 'frame', mat='pla')
    return P

def chain_path(h, n=8):
    zm = h - CH_DZ; zb = (CH_ZA + zm + math.pi * CH_R - CH_LEN) / 2; xc = (CH_XF + CH_XM) / 2; zc = zb + CH_R
    pts = [(CH_XF, CH_ZA)] + [(xc - CH_R * math.cos(t), zc - CH_R * math.sin(t)) for t in [math.pi * i / n for i in range(n + 1)]] + [(CH_XM, zm)]
    return pts, zb
LANE = ((-4.5, 'red', '24 V(모터용·컴퓨터용·접지 3가닥)'), (0, 'blue', 'USB(바퀴 보드)'), (4.5, 'blue', 'RS485(승강 모터)'))
def flex_parts(h):
    """높이에 따라 모양이 바뀌는 것: 케이블 체인과 그 속의 선"""
    P = Parts(); pts, zb = chain_path(h); ch = None
    pts = [(pts[0][0], pts[0][1] - 0.4)] + pts[1:-1] + [(pts[-1][0], pts[-1][1] - 1.0)]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        v = Vector(x1 - x0, 0, z1 - z0)
        seg = Location(Plane(origin=((x0 + x1) / 2, CH_Y, (z0 + z1) / 2), z_dir=v.normalized(), x_dir=(0, 1, 0))) * (Box(22, 15, v.length + 0.6) - Box(15, 10, v.length + 2))
        ch = seg if ch is None else ch + seg
    P.add('케이블 체인 10 x 15', '구매', 'motor', ch, 'frame', m=0.12)
    for dy, col, nm in LANE: P.add('체인 속 ' + nm, '구매', col, tube([(x, CH_Y + dy, z) for x, z in pts], 3.6), 'wire', m=0.02)
    return P

def wires_fixed():
    P = Parts(); W = lambda n, col, pts, d=4.5: P.add(n, '구매', col, tube(pts, d), 'wire', m=0.01)
    W('배터리 → 퓨즈(24 V)', 'red', [(56, 60, 150), (62, 60, 150), (81, 55, 112), (81, 55, 100.5)], 6)
    W('퓨즈 → 릴레이', 'red', [(90, 55, 100.5), (118, 40, 114), (131, 27, 111.5)], 6)
    W('릴레이 → 드라이버', 'red', [(131, 12, 111.5), (131, -10, 112), (125, -30, 105.5)], 6)
    W('이상 다이오드 → 배터리(충전)', 'red', [(110, 60, 92.5), (100, 68, 118), (62, 74, 140), (56, 74, 140)], 5)
    for s, nm in ((1, '왼'), (-1, '오른')):
        W(f'드라이버 → 구동 모터 {nm}(전원 + 엔코더)', 'green', [(72, -30 + 12 * s, 105.5), (62.5, -30 + 12 * s, 105.5), (62, 24 * s, 90), (30, 24 * s, 90), (23.5, 23 * s, 99)])
        pre = [(259.6, 50 * s, 28.6), (246, 42 * s, 28.6), (246, 42 * s, 52), (215, 40 * s, 87), (197, 40 * s, 87)]
        W(f'충전 접점 {nm} → 이상 다이오드', 'red', pre + ([(184, 50, 88), (152, 50, 92.5)] if s > 0 else [(176, -36, 100), (176, 60, 100), (142, 64, 92.5)]), 4)
    W('드라이버 → 바퀴 제어 보드', 'blue', [(100, -10, 105.5), (100, 17, 90)])
    W('릴레이 → 승강 모터(24 V)', 'red', [(151, 29, 110.5), (170, 30, 112), (190, 31, 98), (197, 31, 96), (206, 30, 80), (214, 25, 62)])
    yl = [CH_Y + d for d, _, _ in LANE]; up = lambda y: [(141.5, y, CH_ZA + 20), (CH_XF, y, CH_ZA + 20), (CH_XF, y, CH_ZA + 2)]
    W('릴레이·퓨즈 → 체인(24 V 3가닥)', 'red', [(151, 12, 110.5), (156, -4, 116), (158, -40, 116), (146, -66, 112), (141.5, -82, 114), (141.5, yl[0], 124)] + up(yl[0]), 4)
    W('바퀴 제어 보드 USB → 체인', 'blue', [(120.5, 17, 84), (121, -1, 84), (164, -1, 86), (160, -66, 126), (141.5, -82, 128), (141.5, yl[1], 138)] + up(yl[1]), 4)
    W('승강 모터 RS485 → 체인', 'blue', [(220, -25, 64), (206, -31, 99), (197, -31, 99), (186, -40, 110), (152, -66, 138), (141.5, -82, 140), (141.5, yl[2], 150)] + up(yl[2]), 4)
    W('비상 정지 선(왼쪽 덮개 속 → 릴레이)', 'orange', [(ES[0], ES[1], 843.5), (150, 96.5, 820), (150, 96.5, 160), (142, 84, 128), (142, 70, 128), (141, 40, 118), (141, 33, 110.5)], 4)
    W('리미트 스위치 선(위)', 'blue', [(214, 80, 842), (180, 100, 838), (182, 104, 800), (182, 104, 170), (164, 84, 122), (164, 70, 122), (186, 52, 108), (197, 41, 104), (210, 34, 104), (226, 24.5, 100)], 3)
    W('리미트 스위치 선(아래)', 'blue', [(216, 86, 178), (210, 100, 118), (150, 84, 108), (150, 70, 108), (158, 66, 114)], 3)
    return P

def wires_carriage(h):
    P = Parts(); W = lambda n, col, pts, d=4.0: P.add(n, '구매', col, tube(pts, d), 'wire', m=0.01)
    zm = h - CH_DZ
    tails = ([(331, -58, h + 84), (310, -10, h + 86), (300, 30, h + 69)], [(326.2, -45, h + 30)], [(326.2, -36, h + 50)])
    for (dy, col, nm), xk, yk, tail in zip(LANE, (271, 266.5, 262), (-58, -50.5, -43), tails):
        y = CH_Y + dy
        W('체인 끝 → 가슴: ' + nm, col, [(CH_XM, y, zm), (CH_XM, y, h - 20), (232, y, h - 30), (246, y, h - 40), (xk, y, h - 40), (xk, yk, h - 40), (318, yk, h - 40), (331, yk, h - 24), (331, yk, h + 10)] + tail)
    r = h + CAM_UP
    W('D435 USB 3(목 덮개 속)', 'blue', [(296, -35, h + 80), (290, -14, h + 95), (278.2, -7, h + 110), (278.2, -7, r - 47), (287, -7, r - 43), (287, -7, r - 21), (294, -20, r - 7)])
    W('끄덕임 서보 선(목 덮개 속)', 'orange', [(290, 50.8, h + 120), (282, 16, h + 134), (279, 7, h + 142), (279, 7, r - 49), (288, 8, r - 43), (288, 8, r - 12), (288, 40, r - 6), (272, 44, r - 6), (272, 60, r - 6), (281.5, 70, r - 6)], 3)
    for s, nm in ((1, '왼'), (-1, '오른')):
        W(f'팔 서보 선 {nm}(12 V + 버스)', 'orange', [(300, s * 58, h + 93), (300, s * 58, h + 60), (300, s * 70, h + 50), (300, s * 72.7, h + 40)])
    return P

def dock_parts():
    """충전대: 바닥 띠(좌우 2조각) + 뒷벽(표지·전기 상자) + 뒤 뚜껑. 평소 접점 0 V"""
    P = Parts(); P.g = 20; XW = XN + 2
    for s, nm in ((1, '왼'), (-1, '오른')):
        pts = [(180, 0), (180, s * 96), (262, s * 136), (XW, s * 136), (XW, 0)]
        st = poly_xy(0, 18, pts) - poly_xz(min(0, s * 140), max(0, s * 140), [(179, 19), (179, 3), (215, 19)])
        y0, y1 = Yr(s, 38, 62)
        st += box(275, 299, y0, y1, 18, 22) - cyl((287, s * 50, 16), 'z', 3.2, 14)
        P.add(f'충전대 바닥 띠 {nm}', '출력', 'pla', st, 'dock', mat='pla')
        P.add(f'충전 스프링 핀 {nm}({"+" if s > 0 else "-"})', '구매', 'brass', cyl((287, s * 50, 17.5), 'z', 3, 17), 'dock', m=0.005)
        P.bolt('충전대 볼트 M4', (XW + 3, s * 60, 9), '-x', 12, 4)
    wall = box(XW, XW + 30, -127, 127, 0, 170) - box(XW + 3, XW + 31, -124, 124, 3, 167)
    P.add('충전대 뒷벽(속에 릴레이·리드 스위치, 앞에 표지)', '출력', 'pla', wall, 'dock', mat='pla')
    P.add('충전대 뒤 뚜껑', '출력', 'pla', box(XW + 27, XW + 30, -124, 124, 3, 167), 'dock', mat='pla')
    P.add('충전대 릴레이 보드', '구매', 'board', box(XW + 3, XW + 21, -60, 0, 60, 100), 'dock', m=0.04)
    P.add('리드 스위치(로봇 앞코의 자석을 느낌)', '구매', 'board', box(XW + 3, XW + 7, -10, 10, 104, 110), 'dock', m=0.002)
    P.add('표지(ArUco 80 mm)', '출력', 'arm', box(XW - 1, XW, -40, 40, 70, 150), 'dock', m=0.002)
    return P

def acc_parts():
    P = Parts()
    bk = rbox(-120, 128, -195, 195, 208, 360, 20) - rbox(-117, 125, -192, 192, 211, 361, 17)
    P.add('바구니(기성품 예시 248 x 390 x 150)', '구매', 'basket', bk, 'acc', m=0.35)
    return P

def all_parts(h, tilt=0.0, dock=False):
    return fixed_parts() + carriage_parts(h) + camera_parts(h, tilt) + flex_parts(h) + wires_fixed() + wires_carriage(h) + (dock_parts() if dock else [])

if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'stl'), exist_ok=True)
    for f in os.listdir(os.path.join(OUT, 'stl')): os.remove(os.path.join(OUT, 'stl', f))
    fx, ca, cam = fixed_parts(), carriage_parts(0.0), camera_parts(0.0, 0.0)
    rows = []
    for p in fx + carriage_parts(H_LOW) + camera_parts(H_LOW, 0) + dock_parts() + acc_parts():
        if p['t'] in ('bolt', 'wire'): continue
        bb = p['s'].bounding_box(); sz = [round(v, 1) for v in (bb.size.X, bb.size.Y, bb.size.Z)]; s3 = sorted(sz, reverse=True)
        rows.append(dict(name=p['n'], kind=p['k'], tag=p['t'], size=sz, mass_kg=round(p['m'], 3), volume_cm3=round(p['s'].volume / 1000, 1),
                         fits_printer=bool(s3[0] <= 256 and s3[1] <= 256 and s3[2] <= 256) if p['k'] == '출력' else None))
    json.dump(rows, open(os.path.join(OUT, '부품표.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    names = {}
    def dump(grp, items, pre):
        for i, p in enumerate(items):
            fn = f'{pre}_{i:03d}.stl'; save_via_temp(export_stl, p['s'], os.path.join(OUT, 'stl', fn), tolerance=0.05, angular_tolerance=0.3)
            names[fn] = dict(name=p['n'], kind=p['k'], color=[round(v, 3) for v in tuple(p['c'])[:3]], group=grp, tag=p['t'], mass=round(p['m'], 4))
    dump('fixed', fx + wires_fixed(), 'fixed'); dump('carriage', ca + wires_carriage(0.0), 'carriage'); dump('camera', cam, 'camera'); dump('dock', dock_parts(), 'dock'); dump('acc', acc_parts(), 'acc')
    for h in (H_LOW, 450.0, 740.0, H_HIGH):
        for i, p in enumerate(flex_parts(h)):
            fn = f'flex_{h:.0f}_{i}.stl'; save_via_temp(export_stl, p['s'], os.path.join(OUT, 'stl', fn), tolerance=0.05, angular_tolerance=0.3)
            names[fn] = dict(name=p['n'], kind=p['k'], color=[round(v, 3) for v in tuple(p['c'])[:3]], group='flex', h=h, tag=p['t'], mass=round(p['m'], 4))
    json.dump(names, open(os.path.join(OUT, 'stl', 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    out = [r for r in rows if r['fits_printer'] is False]
    print('부품', len(rows), 'STL', len(names), '프린터에 안 들어가는 출력 부품', [(r['name'], r['size']) for r in out])
    if 'step' in sys.argv:
        def L(items):
            res = []
            for p in items:
                s = p['s']; s.label = f"[{p['k']}] {p['n']}"; s.color = p['c']; res.append(s)
            return res
        for nm, h, tilt, dk in (('조립_내림_충전대포함', H_LOW, 30.0, True), ('조립_올림_식탁', 740.0, 45.0, False)):
            bases = arm_base_step(ARM_X, ARM_Y, h)
            for b, n2 in zip(bases, ('왼', '오른')): b.label = f'[보유·출력] SO-101 바닥판 {n2}(원본 STEP)'; b.color = C['arm']
            save_via_temp(export_step, Compound(label='home_robot_v4_' + ('down' if dk else 'up'), children=L(all_parts(h, tilt, dk) + acc_parts()) + bases), os.path.join(OUT, nm + '.step'))
        print('STEP 저장')
