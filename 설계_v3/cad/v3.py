"""집안일 로봇 v3 모델 (build123d). 좌표 x 앞, y 왼쪽, z 위. 치수는 params.py + 이 파일 위쪽 상수.
실행: python -X utf8 v3.py [step|wires]   -> out/ 에 STL(그림·검사용), 부품표, 겹침·전선 검사, (step) 조립 STEP. wires 는 전선 겹침만 빨리 본다
꼬리표(tag): frame 뼈대·기계, cover 덮개, bolt 나사·브래킷, elec 전기 부품, wire 전선"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from build123d import *
import params as P
import robot as R0
from robot import box, cyl, profile, wedge_yz, wedge_xz, save_via_temp, labeled, OUT, seat_solid, arm_step
C = dict(R0.C)
C.update(shell=Color(0.90, 0.91, 0.92), dark=Color(0.17, 0.18, 0.20), bolt=Color(0.42, 0.42, 0.45), red=Color(0.85, 0.08, 0.08),
         orange=Color(0.98, 0.42, 0.02), blue=Color(0.08, 0.35, 0.95), green=Color(0.08, 0.62, 0.25), accent=Color(0.95, 0.45, 0.10))
# 기둥 4080 x 900 (앞뒤 80, 좌우 40). 앞면에 MGN12 레일
XC0, XC1 = -195.0, -115.0; ZC0, ZC1 = 160.0, 1060.0
SX, SY = -150.0, 42.0            # 승강 나사 축 (기둥 왼쪽 옆)
CH_Y, CH_XF, CH_XM, CH_R, CH_ZA, CH_LEN = -38.0, -183.0, -127.0, 28.0, 622.0, 468.0   # 케이블 체인: 고정 다리 x, 움직이는 다리 x, 굽힘 반지름, 고정 끝 높이, 길이
XF = -96.0                       # 어깨 막대·등뼈 뒷면
ZB = 300.0                       # 몸통 윗면
YB = 198.0                       # 몸통 덮개 바깥 반폭
AX = P.AXLE_X; RW = P.WHEEL_D / 2; YW = P.TRACK / 2
LUG = 112.0                      # 이동부 귀(나사 너트·체인 끝) 높이 = h + LUG
BLK = (15.0, 175.0)              # 레일 블록 가운데 높이 (h 기준). 간격 160

def wedge_xy(z0, z1, pts):
    pts = R0._ccw(list(pts)); return Pos(0, 0, z0) * extrude(Polygon(*pts, align=None), amount=z1 - z0)
def bolt(c, axis, d=9.0, L=5.0): return cyl(c, axis, d / 2, L)
def lbr(kind, lo, hi, c, a, b, t=4.0):
    """ㄴ자 이음쇠와 그 볼트 2개. kind 는 그리는 평면(xy, xz, yz), lo~hi 는 나머지 축 범위, c 모서리, a·b 두 다리 끝"""
    Wd = {'xy': wedge_xy, 'xz': wedge_xz, 'yz': wedge_yz}[kind]
    c_, a_, b_ = (np.array(v, float) for v in (c, a, b)); la, lb_ = np.linalg.norm(a_ - c_), np.linalg.norm(b_ - c_); u, v = (a_ - c_) / la, (b_ - c_) / lb_
    L = Wd(lo, hi, [tuple(c_), tuple(a_), tuple(b_)]) - Wd(lo - 1, hi + 1, [tuple(c_ + t * (u + v)), tuple(a_ + t * v + 9 * u), tuple(b_ + t * u + 9 * v)])
    mid = (lo + hi) / 2; ax = kind
    def p3(p): return {'xy': (p[0], p[1], mid), 'xz': (p[0], mid, p[1]), 'yz': (mid, p[0], p[1])}[kind]
    def axl(d): return ax[int(np.argmax(np.abs(d)))]
    return L, [bolt(p3(c_ + 0.62 * la * u + (t + 2) * v), axl(v), 8, 4), bolt(p3(c_ + 0.62 * lb_ * v + (t + 2) * u), axl(u), 8, 4)]
def tube(pts, d=6.0):
    ps = []
    for a, b in zip(pts, pts[1:]):
        v = Vector(*b) - Vector(*a)
        if v.length < 0.5: continue
        ps.append(Location(Plane(origin=(Vector(*a) + Vector(*b)) / 2, z_dir=v.normalized())) * Cylinder(d / 2, v.length)); ps.append(Pos(*b) * Sphere(d / 2))
    s = ps[0]
    try:
        for q in ps[1:]: s = s + q
        assert s.volume > 0
        return s
    except Exception:
        return Compound(children=ps)
def rbox(x0, x1, y0, y1, z0, z1, rv=0.0, rt=0.0):
    b = Box(x1 - x0, y1 - y0, z1 - z0)
    if rv > 0: b = fillet(b.edges().filter_by(Axis.Z), rv)
    if rt > 0: b = fillet(b.edges().group_by(Axis.Z)[-1], rt)
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * b
def strut(a, b, w=20.0, cut=12.0):
    v = Vector(*b) - Vector(*a)
    return Location(Plane(origin=(Vector(*a) + Vector(*b)) / 2, z_dir=v.normalized())) * Box(w, w, v.length - 2 * cut)

def fixed_parts():
    o = []; A = lambda n, k, c, s, tag='frame': o.append((n, k, c, s, tag))
    def BR(name, *a):
        L, bs = lbr(*a); A(name, '구매', C['bolt'], L, 'bolt')
        for b in bs: A(name + ' 볼트', '구매', C['bolt'], b, 'bolt')
    for s, nm in ((1, '왼'), (-1, '오른')):
        yw = s * YW; yin = yw - s * (P.WHEEL_W / 2 + 2)
        A(f'구동 바퀴 {nm}(호버보드 6.5인치)', '구매', C['black'], cyl((AX, yw, RW), 'y', RW, P.WHEEL_W) + cyl((AX, yw, RW), 'y', RW * 0.62, P.WHEEL_W + 4))
        A(f'바퀴 축 {nm}', '구매', C['steel'], cyl((AX, yin - s * P.AXLE_LEN / 2, RW), 'y', P.AXLE_D / 2, P.AXLE_LEN))
        # 축 고정대: 가로대 밑면과 안쪽 옆면 두 면을 무는 ㄴ자. 밑에서 긴 볼트 2개, 옆에서 볼트 2개
        y0, y1 = sorted((s * 153.0, s * 190.0)); c0, c1 = sorted((s * 153.0, s * 160.0)); hole = cyl((AX, s * 175, RW), 'y', P.AXLE_D / 2 + 0.2, 60) + box(AX - 31, AX + 4, min(s * 153, s * 161), max(s * 153, s * 161), RW - 4.5, RW + 4.5)   # 축 구멍 + 모터 선이 뒤로 빠지는 홈
        A(f'축 고정대 위 {nm}(ㄴ자)', '출력', C['dark'], box(AX - 30, AX + 30, y0, y1, RW, 130) + box(AX - 30, AX + 30, c0, c1, 130, 160) - hole)
        A(f'축 고정대 아래 {nm}', '출력', C['dark'], box(AX - 30, AX + 30, y0, y1, RW - 27.5, RW) - hole)
        for dx in (-22, 22):
            A(f'축 고정대 긴 볼트 M6 {nm}', '구매', C['bolt'], bolt((AX + dx, s * 175, RW - 30.5), 'z', 11, 6), 'bolt')
            A(f'축 고정대 옆 볼트 M5 {nm}', '구매', C['bolt'], bolt((AX + dx, s * 150.5, 145), 'y', 9, 5), 'bolt')
        A(f'옆 가로대 3030 {nm}', '구매', C['alu'], profile(30, 30, P.RAIL_X1 - P.RAIL_X0, 'x', ((P.RAIL_X0 + P.RAIL_X1) / 2, s * 175, 145)))
        # 가로대 덮개: 가로대·모터 선·충전 선을 감싸는 ㄷ자 통. 흙받기와 한 몸. 바퀴 고정대 자리는 안쪽 벽을 비움
        def yb_(a_, b_): return min(s * a_, s * b_), max(s * a_, s * b_)
        ch = box(-112, 124, *yb_(157, 196), 160.8, 163.8) + box(-112, 124, *yb_(193, 196), 117, 163.8) + box(-98, 38, *yb_(157, 160), 117, 163.8) + box(112, 124, *yb_(157, 160), 117, 163.8)
        ya, yb = sorted((s * 193.0, s * 264.0))
        fen = cyl((AX, (ya + yb) / 2, RW), 'y', RW + 12, 71) - cyl((AX, (ya + yb) / 2, RW), 'y', RW + 8, 73) - box(AX - 120, AX + 120, ya - 2, yb + 2, -20, RW + 30)
        whole = ch + fen
        A(f'가로대 덮개 뒤 {nm}', '출력', C['shell'], whole & box(-200, 28, -400, 400, 0, 400), 'cover')
        A(f'가로대 덮개 앞 + 흙받기 {nm}', '출력', C['shell'], whole & box(28, 300, -400, 400, 0, 400), 'cover')
        for dx in (-38, 38): A(f'덮개 볼트 {nm}', '구매', C['bolt'], bolt((AX + dx, s * 197.5, 145), 'y', 8, 3), 'bolt')
        for dx in (-100, -20): A(f'덮개 볼트 {nm}', '구매', C['bolt'], bolt((dx, s * 197.5, 145), 'y', 8, 3), 'bolt')
        # 충전 접점 코
        x1 = P.RAIL_X1; xn = x1 + P.NOSE_LEN; ya, yb = sorted((s * 160.0, s * 190.0)); pa, pb = sorted((s * 162.0, s * 188.0))
        A(f'충전 접점 코 {nm}', '출력', C['dark'], box(x1, xn, ya, yb, 130, 160) - box(xn - 4.5, xn, pa, pb, 132, 158) - box(x1 - 1, xn - 8, s * 175 - 4, s * 175 + 4, 141, 160.5))
        A(f'충전 접점 판 {nm}({"+" if s == 1 else "-"})', '구매', C['yellow'], box(xn - 4.5, xn - 3.0, pa, pb, 132, 158), 'elec')
        # 몸통 뼈대 2020
        A(f'몸통 앞 기둥 2020 {nm}', '구매', C['alu'], profile(20, 20, 120, 'z', (-135, s * 175, 220)))
        A(f'몸통 뒤 기둥 2020 {nm}', '구매', C['alu'], profile(20, 20, 90, 'z', (-400, s * 175, 235)))
        A(f'몸통 윗 옆대 2020 {nm}', '구매', C['alu'], profile(20, 20, 285, 'x', (-267.5, s * 175, 290)))
        # 이음쇠와 볼트
        for xb_ in (-180.0, -130.0): A(f'가로대 끝 관통 볼트 M8 {nm}', '구매', C['bolt'], bolt((xb_, s * 191.2, 145), 'y', 13, 2.4), 'bolt')
        BR(f'뒤쪽 밑 가로대 이음쇠 {nm}', 'xy', 133, 157, (-195, s * 160), (-223, s * 160), (-195, s * 132))
        ya, yb = sorted((s * 165.0, s * 185.0))
        BR(f'앞 기둥 이음쇠 {nm}', 'xz', ya, yb, (-145, 160), (-173, 160), (-145, 188))
        BR(f'뒤 가로대 이음쇠 {nm}', 'xz', ya, yb, (-385, 160), (-357, 160), (-385, 188))
        BR(f'허리 가로대 끝 이음쇠 {nm}', 'xy', 275, 295, (-225, s * 165), (-253, s * 165), (-225, s * 137))
        for x0_ in (-190, -140): BR(f'기둥 밑 이음쇠 {nm}', 'yz', x0_, x0_ + 20, (s * 20, 160), (s * 50, 160), (s * 20, 190))
        # 버팀대: 기둥 허리에서 뒤 가로대 양 끝으로 벌어져 내려간다(몸통 속). 앞뒤·좌우 힘을 모두 받는다
        a_, b_ = (-238.0, s * 45.0, 280.0), (-385.0, s * 140.0, 200.0)
        A(f'허리 버팀대 2020 {nm}', '구매', C['alu'], strut(a_, b_))
        for e in (a_, b_): A(f'버팀대 꺾쇠(각도 조절) {nm}', '구매', C['bolt'], cyl(e, 'y', 8, 20), 'bolt')
    BR('기둥 허리 이음쇠', 'xz', -10, 10, (-195, 270), (-223, 270), (-195, 242))
    for xb_ in (-180.0, -130.0): A(f'기둥 밑 가로대 3030 ({xb_:.0f})', '구매', C['alu'], profile(30, 30, 320, 'y', (xb_, 0, 145)))
    A('뒤 가로대 3030(위에 얹음)', '구매', C['alu'], profile(30, 30, 380, 'y', (-400, 0, 175)))
    A('기둥 4080', '구매', C['alu'], profile(80, 40, ZC1 - ZC0, 'z', ((XC0 + XC1) / 2, 0, (ZC0 + ZC1) / 2), slot=8.2))
    A('레일 MGN12', '구매', C['steel'], box(XC1, XC1 + P.MGN_RAIL_H, -6, 6, ZC0 + 5, ZC1 - 5))
    A('몸통 윗 뒷대 2020', '구매', C['alu'], profile(20, 20, 330, 'y', (-400, 0, 290)))
    A('기둥 허리 가로대 3030', '구매', C['alu'], profile(30, 30, 330, 'y', (-210, 0, 285)))
    # 승강 구동
    zm = 215.0
    A('승강 모터 NEMA17 + 닫힌 고리 드라이버', '구매', C['black'], box(SX - 21.2, SX + 21.2, SY - 21.2, SY + 21.2, zm - 20, zm + 48))
    A('축 이음(커플러 5-10)', '구매', C['steel'], cyl((SX, SY, zm + 62.5), 'z', 9.5, 25) - cyl((SX, SY, zm + 62.5), 'z', 5.0, 30))
    A('사다리꼴 나사 T10 리드2', '구매', C['steel'], cyl((SX, SY, (zm + 70 + ZC1 - 2) / 2), 'z', P.SCREW_D / 2, ZC1 - 2 - zm - 70))
    A('모터 받침', '출력', C['dark'], box(SX - 22, SX + 22, 20, 64, zm + 48, zm + 54) - cyl((SX, SY, zm + 51), 'z', 11.5, 10) + box(SX - 22, SX + 22, 20, 25, zm + 54, zm + 84))
    A('기둥 머리(나사 베어링 + 덮개)', '출력', C['shell'], rbox(XC0 - 3, XC1 + 3, -73, 73, ZC1, ZC1 + 14, 10, 4) - cyl((SX, SY, ZC1 + 7), 'z', 6.0, 20), 'cover')
    A('체인 고정 끝 받침', '출력', C['dark'], box(CH_XF - 12, CH_XF + 12, -50, -20, CH_ZA, CH_ZA + 10) - box(CH_XF - 4.5, CH_XF + 4.5, CH_Y - 10, CH_Y + 10, CH_ZA - 1, CH_ZA + 11))
    # 뒤 보조 바퀴
    x = P.CASTER_X; r = P.CASTER_D / 2; wx = x - P.CASTER_OFFSET
    A('보조 바퀴 받침', '출력', C['dark'], box(x - 45, x + 45, -55, 55, P.CASTER_H, 160))
    cas = box(x - 40, x + 40, -50, 50, P.CASTER_H - 4, P.CASTER_H) + cyl((x, 0, P.CASTER_H - 12), 'z', 25, 16) + cyl((wx, 0, r), 'y', r, 32)
    for s in (1, -1): cas += box(wx - 14, x + 14, s * 18, s * 21, r - 8, P.CASTER_H - 20)
    A(f'뒤 보조 바퀴 {P.CASTER_D:.0f} mm 회전 캐스터', '구매', C['black'], cas)
    # 몸통 속 전기 부품
    A('바닥판(합판 5T)', '구매', C['wood'], box(-382, -230, -160, 160, 160, 165))
    A('배터리 36 V(새 인증품) + 묶는 띠', '구매', C['batt'], box(-375, -285, -70, 70, 165, 233), 'elec')
    A('구동 보드(호버보드 보드)', '구매', C['blue'], box(-275, -235, -75, 75, 168, 195), 'elec')
    A('강압 36→12 V', '구매', C['steel'], box(-300, -240, 100, 150, 165, 200), 'elec')
    A('퓨즈·충전 역류 차단', '구매', C['steel'], box(-300, -260, -150, -110, 165, 190), 'elec')
    A('비상 정지 버튼', '구매', C['red'], cyl((-400, 120, 311.5), 'z', 15, 16), 'elec')
    # 덮개 (출력). 몸통은 모서리를 둥글린 한 덩어리 모양을 나눠 출력해 뼈대 2020 에 볼트로 붙이고, 뚜껑은 자석으로 얹는다
    X0b, X1b = -443.0, XC1
    shell = rbox(X0b, X1b, -YB, YB, 127, ZB + 3, 23, 6) - rbox(X0b + 3, X1b - 3, -YB + 3, YB - 3, 120, ZB, 20, 0)
    shell -= box(X1b - 4, X1b + 1, -210, 210, 120, 162.5)          # 앞: 가로대 위로 지나감
    for s in (1, -1): shell -= box(X1b - 26, X1b + 1, min(s * 150, s * 210), max(s * 150, s * 210), 120, 162.5)
    shell -= box(X1b - 4, X1b + 1, -21, 21, 120, ZB + 4)           # 앞: 기둥과 레일
    shell -= box(X0b - 1, X0b + 4, -60, 60, 120, 162)              # 뒤: 보조 바퀴 받침
    shell -= box(XC0 - 3, XC1 + 1, -73, 73, ZB - 1, ZB + 4)        # 기둥 자리
    shell -= cyl((-400, 120, ZB), 'z', 11.5, 12)                   # 비상 정지 버튼 구멍
    for s in (1, -1):
        shell -= box(X1b - 4, X1b + 1, min(s * 140, s * 181), max(s * 140, s * 181), 160, 185)                 # 바퀴·충전 선이 나가는 홈
        for i in range(7): shell -= box(-372 + i * 16, -366 + i * 16, min(s * (YB - 4), s * (YB + 1)), max(s * (YB - 4), s * (YB + 1)), 205, 265)   # 옆 바람 틈
    for i in range(5): shell -= box(X0b - 1, X0b + 4, -35 + i * 16, -29 + i * 16, 215, 265)                    # 뒤 바람 틈
    for s in (1, -1):      # 접은 팔의 어깨가 들어오는 자리: 윗모서리를 13 mm 뒤로 물린 오목한 칸
        def yb_(a_, b_): return min(s * a_, s * b_), max(s * a_, s * b_)
        shell -= box(-128, -114, *yb_(85, 160), 275, ZB + 4)
        shell += box(-131, -128, *yb_(82, 163), 272, ZB) + box(-131, -118, *yb_(82, 85), 272, ZB) + box(-131, -118, *yb_(160, 163), 272, ZB) + box(-131, -118, *yb_(82, 163), 272, 275)
    xm = (X0b + X1b) / 2; ZL = ZB - 8
    for qx, (xa, xb_) in (('앞', (xm, X1b + 1)), ('뒤', (X0b - 1, xm))):
        for qy, (ya, yb) in (('왼', (0, YB + 1)), ('오른', (-YB - 1, 0))):
            A(f'몸통 덮개 둘레 {qx}{qy}', '출력', C['shell'], shell & box(xa, xb_, ya, yb, 100, ZL), 'cover')
            A(f'몸통 뚜껑 {qx}{qy}(자석)', '출력', C['shell'], shell & box(xa, xb_, ya, yb, ZL, ZB + 10), 'cover')
    # 기둥 덮개: 나사·체인·전선을 감싼다. 앞은 이동부 귀가 지나는 틈만 열림. 좌우 두 쪽, 높이 190 mm 네 토막
    sh = rbox(XC0 - 2.5, XC1 + 2.5, -72.5, 72.5, ZB + 3, ZC1, 10, 0) - box(XC0, XC1, -70, 70, ZB, ZC1 + 1) - box(XC1 - 0.5, XC1 + 3, -54, 60, ZB, ZC1 + 1)
    A('기둥 덮개 왼(4 토막)', '출력', C['shell'], sh & box(-300, 0, 20, 100, 0, 2000), 'cover')
    A('기둥 덮개 오른(4 토막)', '출력', C['shell'], sh & box(-300, 0, -100, -20, 0, 2000), 'cover')
    return o

def carriage_parts(h):
    """기둥을 타고 오르내리는 부품. h = 팔 바닥판 밑면 높이"""
    o = []; A = lambda n, k, c, s, tag='frame': o.append((n, k, c, s, tag))
    xb = XC1 + P.MGN_TOTAL_H      # 블록 윗면 -102
    for i, dz in enumerate(BLK):
        zc = h + dz
        A(f'레일 블록 MGN12H {i + 1}', '구매', C['steel'], box(XC1 + 3, xb, -13.5, 13.5, zc - 22.7, zc + 22.7) - box(XC1 - 1, XC1 + P.MGN_RAIL_H + 0.3, -6.3, 6.3, zc - 30, zc + 30))
    A('맞춤판(알루미늄 6T)', '구매', C['alu'], box(xb, XF, -20, 20, h - 45, h + 200))
    A('어깨 막대 2040', '구매', C['alu'], profile(P.BAR_W, P.BAR_H, P.BAR_LEN, 'y', (XF + 20, 0, h - 20)))
    A('등뼈 4040', '구매', C['alu'], profile(40, 40, 345, 'z', (XF + 20, 0, h - 10 + 172.5)))
    for s in (1, -1):
        L, bs = lbr('yz', XF + 10, XF + 30, (s * 20, h - 10), (s * 50, h - 10), (s * 20, h + 20))
        A('등뼈 이음쇠', '구매', C['bolt'], L, 'bolt')
        for b in bs: A('등뼈 이음쇠 볼트', '구매', C['bolt'], b, 'bolt')
    # 귀: 나사 너트(왼쪽), 체인 끝(오른쪽). 등뼈 옆면에 볼트
    z0 = h + LUG
    A('나사 귀', '출력', C['dark'], box(XF, XF + 40, 20, 46, z0, z0 + 12) + box(SX - 14, XF, 22, 56, z0, z0 + 12) - cyl((SX, SY, z0 + 6), 'z', 7.7, 14))
    A('나사 너트 T10', '구매', C['yellow'], cyl((SX, SY, z0 - 5), 'z', 7.5, 10) + cyl((SX, SY, z0 + 14), 'z', 13, 4) - cyl((SX, SY, z0), 'z', P.SCREW_D / 2, 40))
    A('체인 귀', '출력', C['dark'], box(XF, XF + 40, -46, -20, z0, z0 + 12) + box(CH_XM - 12, XF, -50, -22, z0, z0 + 12) - box(CH_XM - 4.5, CH_XM + 4.5, CH_Y - 10, CH_Y + 10, z0 - 1, z0 + 13))
    for s in (1, -1): A('귀 볼트', '구매', C['bolt'], bolt((XF + 20, s * 33, z0 + 14), 'z', 8, 4), 'bolt')
    # 가슴(컴퓨터 집)과 머리(카메라)
    A('가슴 덮개(라즈베리파이 5 + DX-M1, 위아래 바람 틈)', '출력', C['shell'], rbox(XF + 40, XF + 100, -40, 40, h + 45, h + 150, 8, 0) - box(XF + 39, XF + 97, -37, 37, h + 44, h + 147) - sum((box(XF + 47 + i * 9, XF + 51 + i * 9, -30, 30, h + 146, h + 151) for i in range(1, 6)), box(XF + 47, XF + 51, -30, 30, h + 146, h + 151)), 'cover')
    A('라즈베리파이 5 + DX-M1 겹침', '보유', C['batt'], box(XF + 42, XF + 94, -28, 28, h + 58, h + 143), 'elec')
    zc = h + P.CAM_UP; xc = XF + 88
    head = rbox(XF, XF + 78, -55, 55, h + 335, h + 392, 12, 6) - box(XF + 3, XF + 79, -52, 52, h + 338, h + 389) - cyl((XF + 35.5, 0, h + 336.5), 'z', 4.0, 6)
    A('머리 덮개(안에 끄덕임 서보 자리)', '출력', C['shell'], head, 'cover')
    A('등뼈 앞홈 덮개 띠(USB 선을 가림)', '구매', C['dark'], box(XF + 38.3, XF + 40, -4.1, 4.1, h + 150, h + 335), 'cover')
    A('카메라 받침', '출력', C['dark'], box(XF + 40, XF + 74, -30, 30, h + 338, h + 350))
    A('D435 카메라', '보유', C['black'], Pos(xc, 0, zc) * Rot(0, P.CAM_TILT, 0) * Box(25, 90, 25), 'elec')
    for s, nm in ((1, '왼'), (-1, '오른')):
        yc = s * P.ARM_Y; pl = Plane(origin=(P.ARM_X - 6.36, yc, h), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location
        A(f'팔 받침 {nm}', '출력', C['dark'], pl * seat_solid())
        for sx_ in (53, -53):
            for sz_ in (-17.5, 2.5): A(f'받침 볼트 M5 {nm}', '구매', C['bolt'], bolt((P.ARM_X - 6.36 + sz_, yc + sx_, h + 2.5), 'z', 9, 5), 'bolt')
    return o

def chain_path(h, n=8):
    zm = h + LUG; zb = (CH_ZA + zm + math.pi * CH_R - CH_LEN) / 2; xc = (CH_XF + CH_XM) / 2; zc = zb + CH_R
    pts = [(CH_XF, CH_ZA)] + [(xc - CH_R * math.cos(t), zc - CH_R * math.sin(t)) for t in [math.pi * i / n for i in range(n + 1)]] + [(CH_XM, zm)]
    return pts, zb
def flex_parts(h):
    """높이에 따라 모양이 바뀌는 것: 케이블 체인과 그 속의 선"""
    pts, zb = chain_path(h); o = []; ch = None; cp = [(pts[0][0], pts[0][1] - 2.5)] + pts[1:-1] + [(pts[-1][0], pts[-1][1] - 2.5)]
    for a, b in zip(cp, cp[1:]):
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 0.5: continue
        v = Vector(b[0] - a[0], 0, b[1] - a[1]); mid = Vector((a[0] + b[0]) / 2, CH_Y, (a[1] + b[1]) / 2)
        seg = Location(Plane(origin=mid, x_dir=(0, 1, 0), z_dir=v.normalized())) * Box(24, 14, v.length + 4)
        ch = seg if ch is None else ch + seg
    o.append(('케이블 체인 10x20', '구매', C['black'], ch, 'frame'))
    o.append(('체인 속 전원선(12 V)', '구매', C['orange'], tube([(x, CH_Y - 6, z) for x, z in pts], 5), 'wire'))
    o.append(('체인 속 신호선(USB 대신 구동 보드 통신)', '구매', C['blue'], tube([(x, CH_Y + 6, z) for x, z in pts], 5), 'wire'))
    return o

def wires_fixed():
    o = []; A = lambda n, c, pts, d=6.0: o.append((n, '구매', C[c], tube(pts, d), 'wire'))
    for s, nm in ((1, '왼'), (-1, '오른')):
        A(f'모터 선 {nm}(3상 + 홀 센서)', 'green', [(-231.5, s * 60, 185), (-228, s * 60, 185), (-228, s * 150, 168), (-108, s * 150, 168), (-108, s * 155.5, 150), (-108, s * 155.5, 124), (-100, s * 175, 123), (44, s * 175, 123), (44, s * 165, 105), (44, s * 157, RW), (AX, s * 157, RW)], 7)
        xn = P.RAIL_X1 + P.NOSE_LEN - 12
        pre = [(xn, s * 175, 145), (xn, s * 175, 155.5), (-121.5, s * 175, 155.5), (-121.5, s * 175, 168), (-121.5, s * 150, 177), (-220, s * 150, 177)]
        end = [(-220, 150, 215), (-220, -100, 215), (-268, -122, 215), (-268, -122, 194)] if s == 1 else [(-220, -150, 205), (-290, -140, 205), (-290, -140, 194)]
        A(f'충전 선 {nm}({"+" if s == 1 else "-"})', 'red', pre + end, 5)
    A('배터리 → 퓨즈(36 V)', 'red', [(-280, -40, 222), (-280, -104, 222), (-280, -130, 205), (-280, -130, 194)])
    A('퓨즈 → 구동 보드(36 V)', 'red', [(-268, -134, 194), (-256, -134, 205), (-256, -60, 205), (-256, -60, 199)])
    A('퓨즈 → 강압(36 V)', 'red', [(-292, -122, 193.5), (-280.5, -110, 206), (-280.5, 100, 206), (-290, 112, 203.5)], 5)
    A('강압 → 체인(12 V)', 'orange', [(-250, 125, 204), (-250, 125, 250), (-226, 125, 250), (-226, -62, 250), (-189, -62, 250), (-189, -62, CH_ZA + 20), (CH_XF, CH_Y - 6, CH_ZA + 20), (CH_XF, CH_Y - 6, CH_ZA)], 5)
    A('구동 보드 → 체인(통신)', 'blue', [(-245, -40, 198.5), (-245, -40, 232), (-234, -64, 232), (-177, -64, 240), (-177, -64, CH_ZA + 29), (CH_XF, CH_Y + 6, CH_ZA + 29), (CH_XF, CH_Y + 6, CH_ZA)], 5)
    A('승강 모터 전원(12 V)', 'orange', [(-262, 135, 204), (-262, 135, 262), (-205, 135, 262), (-205, 70, 262), (-205, 70, 205), (SX - 12, 67, 205)], 5)
    A('승강 모터 통신(RS485)', 'blue', [(-245, 30, 198.5), (-245, 30, 236), (-232, 79, 236), (-205, 79, 236), (-205, 79, 215), (SX - 12, 67.5, 215)], 4)
    return o

def wires_carriage(h):
    o = []; A = lambda n, c, pts, d=5.0: o.append((n, '구매', C[c], tube(pts, d), 'wire')); z0 = h + LUG
    A('체인 끝 → 가슴(12 V)', 'orange', [(CH_XM, CH_Y - 6, z0), (CH_XM, CH_Y - 6, z0 + 22), (XF + 20, -32.5, z0 + 22), (XF + 47, -32.5, z0 + 22)])
    A('체인 끝 → 가슴(통신)', 'blue', [(CH_XM, CH_Y + 6, z0), (CH_XM, CH_Y + 6, z0 + 30), (XF + 20, -32.5, z0 + 30), (XF + 47, -32.5, z0 + 30)])
    A('D435 USB 3', 'blue', [(XF + 35.5, 0, h + 62), (XF + 35.5, 0, h + 345), (XF + 35.5, -42, h + 354), (XF + 80, -48.5, h + P.CAM_UP)], 4)
    for s, nm in ((1, '왼'), (-1, '오른')):
        A(f'팔 서보 선 {nm}(12 V + 버스)', 'blue', [(XF + 60, s * 43.5, h + 60), (XF + 60, s * 56, h + 52), (XF + 10, s * 62, h + 40), (XF - 6, s * 100, h + 40), (XF - 6, s * 118, h + 46)])
    return o

def dock_parts(): return [(n, k, c, s, 'dock') for n, k, c, s in R0.dock_parts()]

def overlaps(Aa, Bb, same=False):
    bad = []
    for i, (n1, _, _, s1, t1) in enumerate(Aa):
        for j, (n2, _, _, s2, t2) in enumerate(Bb):
            if (same and j <= i) or n1 == n2: continue
            b1, b2 = s1.bounding_box(), s2.bounding_box()
            if b1.max.X < b2.min.X or b2.max.X < b1.min.X or b1.max.Y < b2.min.Y or b2.max.Y < b1.min.Y or b1.max.Z < b2.min.Z or b2.max.Z < b1.min.Z: continue
            try: x = s1 & s2; v = 0.0 if x is None else x.volume
            except Exception: v = 0.0
            if v > 0.5: bad.append((n1, n2, round(v, 1)))
    return bad

if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'stl'), exist_ok=True)
    fx = fixed_parts(); lo = carriage_parts(P.H_LOW); wf = wires_fixed()
    if 'wires' in sys.argv:
        wc = wires_carriage(P.H_LOW); fl = flex_parts(P.H_LOW)
        rep = {'고정 전선과 고정 부품': overlaps(wf, fx), '고정 전선끼리': overlaps(wf, wf, True), '이동부 전선과 이동 부품': overlaps(wc, lo), '이동부 전선끼리': overlaps(wc, wc, True),
               '체인과 부품': overlaps(fl[:1], fx + lo), '맨 아래: 이동 부품·전선과 고정 전선': overlaps(lo + wc, wf), '맨 아래: 이동부 전선과 고정 부품': overlaps(wc, fx),
               '고정 부품끼리': overlaps(fx, fx, True), '이동 부품끼리': overlaps(lo, lo, True), '맨 아래: 이동 부품과 고정 부품': overlaps(lo, fx)}
        [print(k, v) for k, vs in rep.items() for v in vs]; print('겹침', sum(len(v) for v in rep.values())); sys.exit()
    for f in os.listdir(os.path.join(OUT, 'stl')): os.remove(os.path.join(OUT, 'stl', f))
    rows = []
    for n, k, c, s, t in fx + lo:
        if t == 'bolt': continue
        bb = s.bounding_box(); sz = sorted([bb.size.X, bb.size.Y, bb.size.Z], reverse=True)
        rows.append(dict(name=n, kind=k, tag=t, size=[round(v, 1) for v in (bb.size.X, bb.size.Y, bb.size.Z)], volume_cm3=round(s.volume / 1000, 1), fits256=bool(sz[0] <= 250)))
    json.dump(rows, open(os.path.join(OUT, '부품표.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    HS = [P.H_LOW + P.TRAVEL * i / 6 for i in range(7)]
    rep = {'고정 부품끼리': overlaps(fx, fx, True), '이동 부품끼리': overlaps(lo, lo, True), '충전대와 로봇(맨 아래)': overlaps(dock_parts(), fx + lo),
           '고정 전선과 고정 부품': overlaps(wf, fx), '고정 전선끼리': overlaps(wf, wf, True), '이동부 전선과 이동 부품': overlaps(wires_carriage(P.H_LOW), lo)}
    gaps = []
    for h in HS:
        ca = carriage_parts(h); fl = flex_parts(h); wc = wires_carriage(h)
        rep[f'높이 {h:.0f}: 이동 부품과 고정 부품'] = overlaps(ca, fx)
        rep[f'높이 {h:.0f}: 체인과 고정·이동 부품'] = overlaps(fl[:1], fx + ca)
        rep[f'높이 {h:.0f}: 이동 부품·이동부 전선과 고정 전선'] = overlaps(ca + wc, wf)
        rep[f'높이 {h:.0f}: 이동부 전선과 고정 부품'] = overlaps(wc, fx)
        key = [p for p in fx + ca if any(w in p[0] for w in ('구동 바퀴', '사다리꼴 나사', '레일 MGN12', '레일 블록'))]
        g = min((w[3].distance(p[3]), w[0], p[0]) for w in fl + wc + wf for p in key)
        mv = [p for p in fx if any(w in p[0] for w in ('기둥 덮개', '기둥 4080', '모터 받침', '승강 모터', '기둥 머리', '몸통 뚜껑', '체인 고정'))]
        g2 = min((w[3].distance(p[3]), w[0], p[0]) for w in wc for p in mv)
        gaps.append((round(h), round(g[0], 1), g[1], g[2], round(chain_path(h)[1]), round(g2[0], 1), g2[1], g2[2]))
    json.dump(rep, open(os.path.join(OUT, '겹침검사_우리부품.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('겹침 건수:', sum(len(v) for v in rep.values())); [print('  ', k, v) for k, vs in rep.items() for v in vs[:12]]
    with open(os.path.join(OUT, '검사_전선.txt'), 'w', encoding='utf-8') as f:
        f.write('전선 검사 (모델의 전선 관을 다른 부품과 겹쳐 봄. 겹침 건수는 겹침검사_우리부품.json)\n')
        f.write('높이마다 (가) 모든 전선·체인에서 바퀴·나사 축·레일·블록까지 가장 가까운 틈, (나) 함께 오르내리는 전선에서 서 있는 부품(기둥·기둥 덮개·모터·뚜껑)까지 가장 가까운 틈\n')
        for g in gaps: f.write(f'  팔 바닥판 높이 {g[0]}: (가) {g[1]} mm ({g[2]} <-> {g[3]}), (나) {g[5]} mm ({g[6]} <-> {g[7]}), 체인 맨 아래 z {g[4]}\n')
        f.write(f'체인 길이 {CH_LEN:.0f} mm, 굽힘 반지름 {CH_R:.0f} mm, 고정 끝 높이 {CH_ZA:.0f} (오르내림 한가운데). 필요한 길이 = 오르내림 절반 {P.TRAVEL/2:.0f} + 반원 {math.pi*CH_R:.0f} + 양 끝 곧은 부분 {2*CH_R:.0f} = {P.TRAVEL/2+math.pi*CH_R+2*CH_R:.0f} mm\n')
        f.write('체인 속 선은 길이가 변하지 않는다(체인이 굽는 자리만 옮겨 감). 체인 밖의 선은 모두 한 덩어리(고정부 또는 이동부) 안에서만 지나가 당겨지지 않는다.\n')
    print(open(os.path.join(OUT, '검사_전선.txt'), encoding='utf-8').read())
    names = {}
    def dump(grp, items, pre):
        for i, (n, k, c, s, t) in enumerate(items):
            fn = f'{pre}_{i:03d}.stl'; save_via_temp(export_stl, s, os.path.join(OUT, 'stl', fn), tolerance=0.05, angular_tolerance=0.3)
            names[fn] = dict(name=n, kind=k, color=[round(v, 3) for v in tuple(c)[:3]], group=grp, tag=t)
    dump('fixed', fx + wf, 'fixed'); dump('carriage', carriage_parts(0.0) + wires_carriage(0.0), 'carriage'); dump('dock', dock_parts(), 'dock')
    json.dump(names, open(os.path.join(OUT, 'stl', 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    flex = {}
    for h in sorted(set([P.H_LOW, P.H_HIGH - 80, 450.0])):
        for i, (n, k, c, s, t) in enumerate(flex_parts(h)):
            fn = f'flex_{h:.0f}_{i}.stl'; save_via_temp(export_stl, s, os.path.join(OUT, 'stl', fn), tolerance=0.05, angular_tolerance=0.3)
            flex[fn] = dict(name=n, color=[round(v, 3) for v in tuple(c)[:3]], h=h, tag=t)
    json.dump(flex, open(os.path.join(OUT, 'stl', 'flex.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('STL', len(names) + len(flex), '개')
    if 'step' in sys.argv:
        L4 = lambda items: labeled([(n, k, c, s) for n, k, c, s, t in items])
        hi = P.H_HIGH - 80
        save_via_temp(export_step, Compound(label='home_robot_v3_table', children=L4(fx + wf + carriage_parts(hi) + wires_carriage(hi) + flex_parts(hi)) + labeled(arm_step(hi))), os.path.join(OUT, '조립_올림_식탁.step'))
        save_via_temp(export_step, Compound(label='home_robot_v3_floor', children=L4(fx + wf + lo + wires_carriage(P.H_LOW) + flex_parts(P.H_LOW) + dock_parts()) + labeled(arm_step(P.H_LOW))), os.path.join(OUT, '조립_내림_충전대포함.step'))
        print('STEP 저장')
