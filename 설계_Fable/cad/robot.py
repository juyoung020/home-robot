"""집안일 로봇 개념 모델 (build123d). 치수는 params.py 에서만 고친다.
실행: python -I -X utf8 robot.py [step]     -> out/ 에 STL, 부품표, 겹침 검사, (step 을 붙이면) 조립 STEP
이름 앞 표시: [출력] 우리가 출력, [구매] 사는 부품, [보유] 가진 부품"""
import sys, os, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build123d import *
import params as P
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'))
C = dict(alu=Color(0.72, 0.74, 0.77), print=Color(0.95, 0.45, 0.10), black=Color(0.08, 0.08, 0.09), steel=Color(0.55, 0.57, 0.6),
         wood=Color(0.80, 0.66, 0.45), batt=Color(0.15, 0.45, 0.25), blue=Color(0.1, 0.3, 0.75), arm=Color(0.92, 0.92, 0.90), yellow=Color(0.95, 0.78, 0.15))

def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
def cyl(c, axis, r, L):
    rot = {'x': Rot(0, 90, 0), 'y': Rot(90, 0, 0), 'z': Rot(0, 0, 0)}[axis]
    return Pos(*c) * rot * Cylinder(r, L)
def profile(a, b, L, axis, c, slot=None):
    """알루미늄 프로파일 (홈 포함). axis='z': a=x, b=y / 'x': a=z, b=y / 'y': a=x, b=z"""
    u = min(a, b); slot = slot or (6.2 if u <= 20 else 8.2); d = 6.0 if u <= 20 else 9.0
    s = Box(a, b, L)
    for k in range(int(round(b / u))):
        yc = -b / 2 + u * (k + 0.5)
        for sx in (1, -1): s -= Pos(sx * (a / 2 - d / 2), yc, 0) * Box(d, slot, L)
    for k in range(int(round(a / u))):
        xc = -a / 2 + u * (k + 0.5)
        for sy in (1, -1): s -= Pos(xc, sy * (b / 2 - d / 2), 0) * Box(slot, d, L)
    rot = {'x': Rot(0, 90, 0), 'y': Rot(90, 0, 0), 'z': Rot(0, 0, 0)}[axis]
    return Pos(*c) * rot * s
def _ccw(pts):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else pts[::-1]
def wedge_yz(x0, x1, pts):       # pts: (y, z)
    pts = _ccw(list(pts))
    return Pos(x0, 0, 0) * extrude(Plane.YZ * Polygon(*pts, align=None), amount=x1 - x0)
def wedge_xz(y0, y1, pts):       # pts: (x, z)
    pts = _ccw(list(pts))
    return Pos(0, y1, 0) * extrude(Plane.XZ * Polygon(*pts, align=None), amount=y1 - y0)
def bar_between(p0, p1, w=20.0, plain=False):
    v = Vector(*p1) - Vector(*p0); mid = (Vector(*p0) + Vector(*p1)) / 2
    return Location(Plane(origin=mid, z_dir=v.normalized())) * (Box(w, w, v.length) if plain else profile(w, w, v.length, 'z', (0, 0, 0)))

def fixed_parts():
    """움직이지 않는 부품. 돌려주는 값: [(이름, 종류, 색, 모양)]"""
    R = P.WHEEL_D / 2; out = []; cx = P.COL_X
    for s, nm in ((1, '왼'), (-1, '오른')):
        yw = s * P.TRACK / 2; yin = yw - s * (P.WHEEL_W / 2 + 2)
        out.append((f'구동 바퀴 {nm}(호버보드 6.5인치)', '구매', C['black'], cyl((0, yw, R), 'y', R, P.WHEEL_W) + cyl((0, yw, R), 'y', R * 0.62, P.WHEEL_W + 4)))
        out.append((f'바퀴 축 {nm}', '구매', C['steel'], cyl((0, yin - s * P.AXLE_LEN / 2, R), 'y', P.AXLE_D / 2, P.AXLE_LEN)))
        y0, y1 = sorted((s * 153.0, s * 190.0)); hole = cyl((0, s * 175, R), 'y', P.AXLE_D / 2 + 0.2, 60)
        out.append((f'축 고정대 위 {nm}', '출력', C['print'], box(-30, 30, y0, y1, R, P.RAIL_Z - 15) - hole))
        out.append((f'축 고정대 아래 {nm}', '출력', C['print'], box(-30, 30, y0, y1, R - 27.5, R) - hole))
        out.append((f'옆 가로대 3030 {nm}', '구매', C['alu'], profile(30, 30, P.RAIL_X1 - P.RAIL_X0, 'x', ((P.RAIL_X0 + P.RAIL_X1) / 2, s * P.RAIL_Y, P.RAIL_Z))))
        out.append((f'기둥 발 {nm}', '출력', C['print'], wedge_yz(cx - 15, cx + 15, [(s * 20, 160), (s * 70, 160), (s * 70, 168), (s * 28, 210), (s * 20, 210)])))
        # 충전 접점: 옆 가로대 앞 끝의 출력 코 안에 3 mm 들어간 황동 판 (왼 +, 오른 -)
        x1 = P.RAIL_X1; xn = x1 + P.NOSE_LEN; ya, yb = sorted((s * (P.RAIL_Y - 15), s * (P.RAIL_Y + 15))); pa, pb = sorted((s * (P.RAIL_Y - 13), s * (P.RAIL_Y + 13)))
        out.append((f'충전 접점 코 {nm}', '출력', C['print'], box(x1, xn, ya, yb, P.RAIL_Z - 15, P.RAIL_Z + 15) - box(xn - 4.5, xn, pa, pb, P.RAIL_Z - 13, P.RAIL_Z + 13)))
        out.append((f'충전 접점 판 {nm}({"+" if s == 1 else "-"})', '구매', C['yellow'], box(xn - 4.5, xn - 3.0, pa, pb, P.RAIL_Z - 13, P.RAIL_Z + 13)))
    zt = P.RAIL_Z + 15
    out.append(('기둥 밑 가로대 3030', '구매', C['alu'], profile(30, 30, 2 * (P.RAIL_Y - 15), 'y', (cx, 0, P.RAIL_Z))))
    out.append(('뒤 가로대 3030(위에 얹음)', '구매', C['alu'], profile(30, 30, 2 * (P.RAIL_Y + 15), 'y', (P.CASTER_X, 0, zt + 15))))
    out.append(('기둥 4040', '구매', C['alu'], profile(40, 40, P.COL_LEN, 'z', (cx, 0, P.COL_Z0 + P.COL_LEN / 2))))
    out.append(('레일 MGN12', '구매', C['steel'], box(cx + 20, cx + 20 + P.MGN_RAIL_H, -6, 6, P.COL_Z0, P.COL_Z0 + P.RAIL_LEN)))
    sx, sy = cx + P.SCREW_DX, P.SCREW_Y; zm = 212.0
    out.append(('승강 모터 NEMA17', '구매', C['black'], box(sx - P.NEMA17 / 2, sx + P.NEMA17 / 2, sy - P.NEMA17 / 2, sy + P.NEMA17 / 2, zm, zm + P.NEMA17_LEN)))
    out.append(('축 이음(커플러 5-10)', '구매', C['steel'], cyl((sx, sy, zm + P.NEMA17_LEN + 14.5), 'z', 9.5, 25) - cyl((sx, sy, zm + P.NEMA17_LEN + 14.5), 'z', 5.0, 30)))
    z_s0 = zm + P.NEMA17_LEN + 21
    out.append(('사다리꼴 나사 T10 리드2', '구매', C['steel'], cyl((sx, sy, z_s0 + P.SCREW_LEN / 2), 'z', P.SCREW_D / 2, P.SCREW_LEN)))
    zb = zm + P.NEMA17_LEN
    out.append(('모터 받침', '출력', C['print'], box(cx - 14, cx + 30, 20.5, 70, zb, zb + 6) - cyl((sx, sy, zb + 3), 'z', 11.5, 10) + box(cx - 14, cx + 20, 20, 26, zb + 6, zb + 40)))
    ztop = P.COL_Z0 + P.COL_LEN
    out.append(('기둥 머리(나사 위 베어링 자리)', '출력', C['print'], box(cx - 20, cx + 28, -20, 70, ztop, ztop + 12) - cyl((sx, sy, ztop + 6), 'z', 6.0, 20)))
    # 버팀대
    for s, nm in ((1, '왼'), (-1, '오른')):
        p0 = (cx - 46, s * 12, 520.0); p1 = (P.CASTER_X, s * 150, zt + 30 + 12)
        st = bar_between(p0, p1)
        out.append((f'버팀대 2020 {nm}', '구매', C['alu'], st))
        y0, y1 = sorted((s * 1.0, s * 26.0))
        out.append((f'버팀대 윗발 {nm}', '출력', C['print'], box(cx - 62, cx - 20, y0, y1, 500, 545) - bar_between(p0, p1, 20.6, plain=True)))
        y0, y1 = sorted((s * 133.0, s * 168.0))
        out.append((f'버팀대 아랫발 {nm}', '출력', C['print'], box(P.CASTER_X - 15, P.CASTER_X + 15, y0, y1, zt + 30, zt + 58) - bar_between(p0, p1, 20.6, plain=True)))
    # 뒤 보조 바퀴
    ct = zt; x = P.CASTER_X
    out.append(('보조 바퀴 받침', '출력', C['print'], box(x - 45, x + 45, -55, 55, P.CASTER_H, ct)))
    r = P.CASTER_D / 2; wx = x - P.CASTER_OFFSET
    cas = box(x - 40, x + 40, -50, 50, P.CASTER_H - 4, P.CASTER_H) + cyl((x, 0, P.CASTER_H - 12), 'z', 25, 16) + cyl((wx, 0, r), 'y', r, 32)
    for s in (1, -1): cas += box(wx - 14, x + 14, s * 18, s * 21, r - 8, P.CASTER_H - 20)
    out.append((f'뒤 보조 바퀴 {P.CASTER_D:.0f} mm 회전 캐스터', '구매', C['black'], cas))
    # 짐칸
    out.append(('짐칸 판(합판 5T)', '구매', C['wood'], box(P.DECK_X[0], P.DECK_X[1] - 5, -(P.RAIL_Y + 15), P.RAIL_Y + 15, zt, zt + P.DECK_T)))
    zd = zt + P.DECK_T
    out.append(('배터리', '구매', C['batt'], box(-370, -370 + P.BATT[0], -P.BATT[1] / 2, P.BATT[1] / 2, zd, zd + P.BATT[2])))
    out.append(('구동 보드 상자(호버보드 보드)', '구매', C['blue'], box(-235, -165, -75, 75, zd, zd + 30)))
    return out

def dock_parts():
    """충전대(벽에 붙여 세움). 로봇이 앞으로 들어와 코의 접점 판이 스프링 접점에 닿은 자리 기준"""
    out = []; xn = P.RAIL_X1 + P.NOSE_LEN; xd = xn + 12.0
    out.append(('충전대 몸통', '출력', C['blue'], box(xd, xd + 40, -235, 235, 0, 260)))
    for s, nm in ((1, '왼 +'), (-1, '오른 -')):
        out.append((f'충전대 스프링 접점 {nm}', '구매', C['yellow'], cyl(((xn - 3.0 + xd) / 2, s * P.RAIL_Y, P.RAIL_Z), 'x', 6.0, xd - (xn - 3.0))))
    out.append(('충전대 위치 표지(카메라가 보는 무늬)', '출력', C['black'], box(xd - 2, xd, -60, 60, 120, 240)))
    return out

def carriage_parts(h):
    """기둥을 타고 오르내리는 부품. h = 팔 바닥판 밑면 높이"""
    out = []; cx = P.COL_X; xb = cx + 20 + P.MGN_TOTAL_H     # 블록 윗면
    for i, zc in enumerate((h - 1, h - 1 + P.BLK_GAP)):
        out.append((f'레일 블록 MGN12H {i + 1}', '구매', C['steel'], box(cx + 23, xb, -P.MGN_BLK_W / 2, P.MGN_BLK_W / 2, zc - P.MGN_BLK_L / 2, zc + P.MGN_BLK_L / 2) - box(cx + 19, cx + 20 + P.MGN_RAIL_H + 0.3, -6.3, 6.3, zc - 30, zc + 30)))
    z0, z1 = h - 31, h - 31 + P.PLATE_H; sx, sy = cx + P.SCREW_DX, P.SCREW_Y
    plate = box(xb, xb + P.PLATE_T, -P.PLATE_W / 2, P.PLATE_W / 2, z0, z1)
    lug = box(cx - 10, xb + P.PLATE_T, 26, 66, z1 - 10, z1) - cyl((sx, sy, z1 - 5), 'z', 7.7, 12)
    out.append(('이동판', '출력', C['print'], plate + lug))
    out.append(('나사 너트 T10', '구매', C['yellow'], cyl((sx, sy, z1 - 5), 'z', 7.5, 10) + cyl((sx, sy, z1 + 2), 'z', 14, 4) - cyl((sx, sy, z1), 'z', P.SCREW_D / 2, 30)))
    xf = xb + P.PLATE_T
    out.append(('어깨 막대 2040', '구매', C['alu'], profile(P.BAR_W, P.BAR_H, P.BAR_LEN, 'y', (xf + P.BAR_W / 2, 0, h - P.SEAT_T - P.BAR_H / 2))))
    out.append(('카메라 대 2020', '구매', C['alu'], profile(20, 20, 316, 'z', (xf + 10, 0, h - P.SEAT_T + 158))))
    zc = h + P.CAM_UP; xc = xf + 49
    out.append(('카메라 받침', '출력', C['print'], box(xf, xf + 26, -25, 25, zc - 30, zc + 14) - box(xf - 1, xf + 20.3, -10.3, 10.3, zc - 31, h - P.SEAT_T + 316.3)))
    out.append(('D435 카메라', '보유', C['black'], Pos(xc, 0, zc) * Rot(0, P.CAM_TILT, 0) * Box(25, 90, 25)))
    for s, nm in ((1, '왼'), (-1, '오른')):
        yc = s * P.ARM_Y
        seat = box(xf + 1, xf + 105, yc - 74, yc + 74, h - P.SEAT_T, h)
        for dy in (-40, 40):
            seat += wedge_xz(yc + dy - 3, yc + dy + 3, [(xf + P.BAR_W, h - P.SEAT_T), (xf + 105, h - P.SEAT_T), (xf + P.BAR_W, h - P.SEAT_T - P.BAR_H)])
        out.append((f'팔 받침 {nm}', '출력', C['print'], seat))
        for t, tn in ((1, '바깥'), (-1, '안')):
            ya, yb_ = sorted((yc + s * t * 56.5, yc + s * t * 72.0)); yl0, yl1 = sorted((yc + s * t * 47.0, yc + s * t * 56.5))
            claw = box(P.ARM_X + 2, P.ARM_X + 36, ya, yb_, h, h + 23) + box(P.ARM_X + 2, P.ARM_X + 36, yl0, yl1, h + 17.9, h + 23)
            out.append((f'팔 누름쇠 {nm} {tn}', '출력', C['print'], claw))
    # 컴퓨터 자리: 라즈베리파이 5 위에 DX-M1(M.2 확장 보드)을 겹친 것을 세워서 넣는다. 위아래가 뚫린 굴뚝 꼴
    x0 = cx + 28; y0 = P.PI_Y0; z0c = h + P.PI_Z0; bx, by, bz = P.PI_BOX
    out.append(('컴퓨터 집(위아래 뚫림)', '출력', C['print'], box(x0, x0 + bx, y0, y0 + by, z0c, z0c + bz) - box(x0 + 3, x0 + bx - 3, y0 + 3, y0 + by - 3, z0c - 1, z0c + bz + 1)))
    sx_, sy_, sz_ = P.PI_STACK
    out.append(('라즈베리파이 5 + DX-M1 겹침', '보유', C['batt'], box(x0 + (bx - sx_) / 2, x0 + (bx + sx_) / 2, y0 + 6, y0 + 6 + sy_, z0c + (bz - sz_) / 2, z0c + (bz + sz_) / 2)))
    bx0, bx1 = xf + P.BAR_W + 2, xf + P.BAR_W + 120
    out.append(('가슴 바구니', '출력', C['yellow'], box(bx0, bx1, -50, 50, h - 100, h - P.SEAT_T) - box(bx0 + 2, bx1 - 2, -48, 48, h - 98, h)))
    return out

def arm_step(h):
    """SO-101 원본 조립 STEP 에서 바닥판(Base_SO101)만 꺼내 양쪽 받침에 놓는다. 원본 축: 앞 = -Y.
    팔 전체를 넣으면 STEP 이 290 MB 가 되어 바닥판만 넣는다. 팔 전체는 원본 파일을 같은 자리(Location)에 넣으면 된다"""
    src = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ref', 'arm', 'SO-ARM100', 'STEP', 'SO101', 'SO101 Assembly.step'))
    a = import_step(src); base = next(c for c in a.children if (c.label or '').startswith('Base_SO101')); res = []
    for s, nm in ((1, '왼'), (-1, '오른')):
        res.append((f'SO-101 바닥판 {nm}(원본 STEP)', '보유' if s == 1 else '출력', C['arm'], Location((P.ARM_X + 23, s * P.ARM_Y, h), (0, 0, 90)) * Solid(base.wrapped)))
    return res

def save_via_temp(func, shape, path, **kw):
    """OCC 는 한글 경로에 못 쓴다. 영문 임시 폴더에 쓴 뒤 옮긴다"""
    import tempfile, shutil
    d = tempfile.mkdtemp(prefix='fable_'); t = os.path.join(d, 'x' + os.path.splitext(path)[1])
    func(shape, t, **kw); shutil.move(t, path); os.rmdir(d)

def labeled(items):
    out = []
    for n, k, c, s in items:
        s.label = f'[{k}] {n}'; s.color = c; out.append(s)
    return out

if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'stl'), exist_ok=True)
    fx = fixed_parts(); lo = carriage_parts(P.H_LOW)
    # 1) 출력 부품 크기표
    rows = []
    for n, k, c, s in fx + lo:
        bb = s.bounding_box(); sz = sorted([bb.size.X, bb.size.Y, bb.size.Z], reverse=True)
        rows.append(dict(name=n, kind=k, size=[round(v, 1) for v in (bb.size.X, bb.size.Y, bb.size.Z)], volume_cm3=round(s.volume / 1000, 1), fits256=bool(sz[0] <= 250)))
    json.dump(rows, open(os.path.join(OUT, '부품표.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 2) 우리 부품끼리 겹침 검사 (이동판은 여러 높이)
    def overlaps(A, B):
        bad = []
        for (n1, _, _, s1), (n2, _, _, s2) in itertools.product(A, B):
            if n1 >= n2 and A is B: continue
            b1, b2 = s1.bounding_box(), s2.bounding_box()
            if b1.max.X < b2.min.X or b2.max.X < b1.min.X or b1.max.Y < b2.min.Y or b2.max.Y < b1.min.Y or b1.max.Z < b2.min.Z or b2.max.Z < b1.min.Z: continue
            try: v = (s1 & s2).volume
            except Exception: v = 0.0
            if v > 0.5: bad.append((n1, n2, round(v, 1)))
        return bad
    rep = {'고정 부품끼리': overlaps(fx, fx), '이동 부품끼리': overlaps(lo, lo), '충전대와 로봇(맨 아래)': overlaps(dock_parts(), fx + lo)}
    for h in [P.H_LOW + P.TRAVEL * i / 6 for i in range(7)]:
        rep[f'이동판 높이 {h:.0f}'] = overlaps(carriage_parts(h), fx)
    json.dump(rep, open(os.path.join(OUT, '겹침검사_우리부품.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('겹침:', {k: len(v) for k, v in rep.items()}); [print('  ', k, v) for k, vs in rep.items() for v in vs[:6]]
    # 3) 그림·검사용 STL (고정, 이동판은 h=0 기준)
    c0 = carriage_parts(0.0); names = {}
    for grp, items in (('fixed', fx), ('carriage', c0), ('dock', dock_parts())):
        for i, (n, k, c, s) in enumerate(items):
            fn = f'{grp}_{i:02d}.stl'; save_via_temp(export_stl, s, os.path.join(OUT, 'stl', fn), tolerance=0.05, angular_tolerance=0.3)
            names[fn] = dict(name=n, kind=k, color=[round(v, 3) for v in tuple(c)[:3]], group=grp)
    json.dump(names, open(os.path.join(OUT, 'stl', 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('STL', len(names), '개')
    # 4) 조립 STEP
    if 'step' in sys.argv:
        hi = carriage_parts(P.H_HIGH)
        save_via_temp(export_step, Compound(label='home_robot_fable_up', children=labeled(fx + hi + arm_step(P.H_HIGH))), os.path.join(OUT, '조립_올림.step'))
        save_via_temp(export_step, Compound(label='home_robot_fable_down', children=labeled(fx + lo + arm_step(P.H_LOW) + dock_parts())), os.path.join(OUT, '조립_내림_충전대포함.step'))
        vol = lambda a, b: (lambda x: 0.0 if x is None else x.volume)(a & b)
        ov = [(n1, n2, round(vol(s1, s2), 1)) for (n1, _, _, s1) in arm_step(P.H_LOW) for (n2, _, _, s2) in lo if '받침' in n2 or '누름쇠' in n2]
        print('바닥판(원본 STEP)과 받침·누름쇠 겹침 mm3:', [o for o in ov if o[2] > 0.5] or '없음')
        print('STEP 저장')
