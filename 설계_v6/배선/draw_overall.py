# 전체 배선도 한 장. 부품을 한 번씩만 놓고(모든 핀을 판 위 실제 자리대로), draw_wiring.py 의 선 정의를 그대로 읽어
# 격자 길찾기(A*)로 선을 겹치지 않게 잇는다. 선 번호 "3-8" = 배선 3 의 선 8(단계별 그림과 같은 번호).
# 돌리기: python draw_overall.py  -> img/w_all.png  (matplotlib 필요, 약 1분)
import ast, heapq, os, textwrap
from matplotlib.patches import Circle, Rectangle
from matplotlib.lines import Line2D
from wiring_parts import D, OUT, COL

HERE = os.path.dirname(os.path.abspath(__file__))
XW, YH = 430, 262
R12, B12, R16, B16, R20, B20 = '12 AWG 빨강', '12 AWG 검정', '16 AWG 빨강', '16 AWG 검정', '20 AWG 빨강', '20 AWG 검정'


class O(D):
    def __init__(s):
        super().__init__('전체 배선도: 배터리 · 전원 · 구동 · 승강 · 컴퓨터 · 충전',
                         '부품마다 모든 핀을 실제 자리대로 그렸다. 회색 핀 = 쓰지 않음. 선 번호 "3-8" = 배선 설명서의 배선 3, 선 8. 노란 막대 "줄" = 선 여러 가닥을 한 점에 납땜한 갈래점.',
                         size=(43, 37), lim=(XW, YH), rect=(0.005, 0.25, 0.99, 0.70), ty=(0.975, 0.962))
        s.rects, s.soft, s.bars = [], [], {}

    def box(s, x, y, w, h, fc, title=None, tc='white', ts=10, r=0.6):
        super().box(x, y, w, h, fc, title, tc, ts, r); s.rects.append((x - r, y - r, x + w + r, y + h + r))

    def lead(s, key, x, y, x2, y2, col, lab, d):
        super().lead(key, x, y, x2, y2, col, lab, d)
        s.rects.append((min(x, x2) - .3, min(y, y2) - .3, max(x, x2) + .3 - (1.2 if d == 'R' else 0) + (1.2 if d == 'L' else 0), max(y, y2) + .3))
        w = len(lab) * 0.95
        if d == 'R': s.soft.append((x2 + 1.2, y2 + .8, x2 + 1.6 + w, y2 + 2))
        elif d == 'L': s.soft.append((x2 - 1.6 - w, y2 + .8, x2 - 1.2, y2 + 2))

    def note(s, x, y, t, **kw):
        super().note(x, y, t, **kw)
        fs = kw.get('fontsize', 8.5); ls = t.split('\n'); w = max(len(l) for l in ls) * fs / 8.5 * 1.05; h = len(ls) * fs / 8.5 * 1.6
        ha, va = kw.get('ha', 'left'), kw.get('va', 'baseline')
        x0 = x - w / 2 if ha == 'center' else x - w if ha == 'right' else x
        y0 = y - h / 2 if va == 'center' else y - h if va == 'top' else y - .3
        s.rects.append((x0, y0, x0 + w, y0 + h))

    def bar(s, key, x1, y1, x2, y2, lab):
        s.ax.plot([x1, x2], [y1, y2], color='#e0a800', lw=9, solid_capstyle='round', zorder=3)
        s.ax.plot([x1, x2], [y1, y2], color='#000', lw=0.8, zorder=3)
        s.P[key] = (x1, y1, 'BAR'); s.L[key] = lab; s.bars[key] = (x1, y1, x2, y2)
        tx, ty = (x1 + x2) / 2, max(y1, y2) + 2
        s.ax.text(tx, ty, lab, ha='center', va='bottom', fontsize=10, weight='bold', zorder=5)
        s.rects.append((tx - len(lab) * .6, ty, tx + len(lab) * .6, ty + 2.2))


d = O()
# ---------------- 부품 놓기 ----------------
# 배터리와 주 전원(왼쪽 위)
d.names.update({'BAT': '배터리', 'J1': 'XT90 J1(암)', 'F0': '주 퓨즈 홀더(AGU)', 'F1': '날 퓨즈 홀더 5 A', 'SW': '전원 스위치 KCD1'})
d.box(4, 186, 30, 36, '#2f6fbf', None); d.note(19, 206, '배터리 12.8 V\n20 Ah', ha='center', color='white', fontsize=11, weight='bold', va='center')
d.lead('BAT.A+', 34, 216, 46, 216, '+', '선 A + (XT90 수)', 'R'); d.lead('BAT.A-', 34, 211, 46, 211, '-', '선 A -', 'R')
d.lead('BAT.B+', 34, 196, 46, 196, '+', '선 B + (XT90 암)', 'R'); d.lead('BAT.B-', 34, 191, 46, 191, '-', '선 B -', 'R')
d.box(70, 207, 10, 12, '#f2c200', None); d.note(75, 221, 'XT90 J1(암)', ha='center', fontsize=8.5, weight='bold')
d.pin('J1.+i', 70, 216, '+', 'L', shape='o', size=2, lab_kw={'color': '#000'}); d.pin('J1.-i', 70, 211, '-', 'L', shape='o', size=2, lab_kw={'color': '#000'})
d.pin('J1.+o', 80, 216, '+', 'R', shape='o', size=2, lab_kw={'color': '#000'}); d.pin('J1.-o', 80, 211, '-', 'R', shape='o', size=2, lab_kw={'color': '#000'})
d.two('F0', 96, 236, '주 퓨즈 AGU 40 A', '1', '2', fc='#fff4cc', w=22)
d.jd1912('K1', 136, 224, '주 릴레이 JD1912')
d.two('F1', 100, 200, '날 퓨즈 5 A', '1', '2', fc='#fff4cc')
d.two('SW', 128, 196, '전원 스위치(조작판)', '단자 1', '단자 2', fc='#d9f2d0', w=24)
d.bar('BP', 176, 196, 176, 250, '+ 줄')
d.bar('BN', 60, 172, 250, 172, '- 줄')
# 갈래(가운데 위)
d.two('F2', 192, 244, '날 퓨즈 25 A', '1', '2', fc='#fff4cc'); d.potted('V12', 232, 232, '12 V 정전압기', '입력 8~40 V, 20 A', side='L')
d.two('F3', 192, 222, '날 퓨즈 7.5 A', '1', '2', fc='#fff4cc'); d.potted('V5', 232, 202, '5 V 강압기', '입력 12/24 V, 10 A', side='L')
d.names['ES'] = '비상 정지 LA36M'
d.box(190, 186, 20, 12, '#c62828', None); d.note(200, 194, '비상 정지 LA36M', ha='center', color='white', fontsize=8, weight='bold'); d.note(200, 190, '1NC(뒤 나사 2개)', ha='center', color='white', fontsize=7)
d.pin('ES.1', 190, 189, 'NC', 'L', shape='o', size=2); d.pin('ES.2', 210, 189, 'NC', 'R', shape='o', size=2)
d.jd1912('K2', 276, 214, '모터 릴레이 JD1912')
d.bar('MP', 316, 190, 316, 250, '모터 + 줄')
d.two('F4', 334, 240, '날 퓨즈 7.5 A', '1', '2', fc='#fff4cc')
d.potted('UP', 334, 206, '24 V 승압기', '입력 12 V, 5 A')
# 구동(가운데)
for k, yy, nm in (('ML', 150, '왼쪽 허브 모터'), ('MR', 112, '오른쪽 허브 모터')):
    d.names[k] = nm
    d.ax.add_patch(Circle((16, yy), 9, fc='#333', ec='#000', zorder=1)); d.ax.add_patch(Circle((16, yy), 5.5, fc='#c8c8c8', ec='#000', zorder=1))
    d.rects.append((6, yy - 10, 26, yy + 10)); d.note(16, yy - 13, nm, ha='center', fontsize=9, weight='bold')
    for i, (t, c, lab) in enumerate([('U', 'y', '노랑 U'), ('V', 'g', '초록 V'), ('W', 'b', '파랑 W')]):
        d.lead(f'{k}.{t}', 22, yy + 4 - i * 4, 34, yy + 4 - i * 4, c, lab, 'R')
d.ly4('K3', 70, 112)
d.odesc('OD', 140, 104)
d.two('RB', 186, 152, '제동 저항 2 옴 50 W', '선 1', '선 2', fc='#e0c060', w=24, h=6)
for k, yy, nm in (('HL', 70, '왼쪽 모터 홀 5핀'), ('HR', 36, '오른쪽 모터 홀 5핀')):
    d.names[k] = nm
    d.box(4, yy - 10, 18, 22, '#eee', None); d.note(13, yy + 13, nm, ha='center', fontsize=9, weight='bold')
    for i, (t, c, lab) in enumerate([('5V', '+', '빨강(5 V?)'), ('GND', '-', '검정(GND?)'), ('HA', 'y', '노랑 홀'), ('HB', 'g', '초록 홀'), ('HC', 'b', '파랑 홀')]):
        d.lead(f'{k}.{t}', 22, yy + 9 - i * 4.5, 32, yy + 9 - i * 4.5, c, lab, 'R')
# 승강(오른쪽 가운데)
d.servo42d('MK', 300, 120)
d.names.update({'ST': '스테퍼 NEMA17', 'LS': '아래 끝 스위치', 'US': '위 끝 스위치', 'RS': 'USB-RS485'})
d.box(372, 150, 22, 22, '#555', None); d.note(383, 161, '스테퍼\nNEMA17', ha='center', color='white', fontsize=9, weight='bold', va='center')
for i, (t, c, lab) in enumerate([('A+', '+', '빨강 A+'), ('A-', '-', '검정 A-'), ('B+', 'b', '파랑 B+'), ('B-', 'g', '초록 B-')]):
    d.lead(f'ST.{t}', 372, 168 - i * 4.5, 362, 168 - i * 4.5, c, lab, 'L')
for k, x, y, nm, dd in (('LS', 256, 136, '아래 끝 스위치', 'B'), ('US', 396, 96, '위 끝 스위치', 'B')):
    d.box(x, y, 20, 10, '#2d2d2d', None); d.note(x + 10, y + 7, nm, ha='center', color='white', fontsize=8, weight='bold')
    d.note(x + 10, y + 3.2, '앞면 글자 1·3·2 = C·NO·NC', ha='center', color='#ffd84d', fontsize=6.5)
    for i, t in enumerate(['C', 'NO', 'NC']): d.pin(f'{k}.{t}', x + 4 + i * 6, y, t, dd, size=1.8)
d.box(354, 108, 24, 9, '#1a1a1a', None); d.note(366, 112.5, 'USB-RS485 (CH340)', ha='center', color='white', fontsize=8, weight='bold', va='center')
d.pin('RS.A', 354, 114.5, 'A+', 'L', shape='o', size=2); d.pin('RS.B', 354, 110.5, 'B-', 'L', shape='o', size=2); d.pin('RS.U', 378, 112.5, 'USB-A', 'R', size=2)
# 컴퓨터·서보(아래 오른쪽)
d.pi5('PI', 318, 4)
d.servo_adapter('SL', 188, 50, '서보 보드 왼팔'); d.servo_adapter('SR', 188, 6, '서보 보드 오른팔')
d.names.update({'NOD': '끄덕임 서보', 'ARML': '왼팔 첫 서보', 'ARMR': '오른팔 첫 서보', 'HUB': 'USB 허브', 'CAM': 'D435', 'IMU': 'ICM-42688-P'})
for k, x, y, nm in (('ARML', 170, 90, '왼팔 1번 서보'), ('NOD', 156, 90, '끄덕임 서보'), ('ARMR', 170, 46, '오른팔 1번 서보')):
    d.box(x, y, 10, 3.5, '#333', None); d.note(x + 5, y + 5.5, nm, ha='center', fontsize=7.5)
    d.pin(f'{k}.S', x + 5, y, '3핀', 'B', size=1.6)
d.box(256, 60, 22, 20, '#222', None); d.note(267, 72, 'USB 3 허브\nNEXT 704U3', ha='center', color='white', fontsize=8.5, weight='bold', va='center')
for i in range(4): d.pin(f'HUB.{i + 1}', 256, 77 - i * 4.5, f'{i + 1}번', 'L', size=1.8)
d.pin('HUB.UP', 278, 72, '허브 선', 'R', size=1.8); d.pin('HUB.DC', 278, 66, 'DC 잭(비움)', 'R', size=1.8)
d.box(256, 92, 18, 7, '#555', None); d.note(267, 95.5, 'D435', ha='center', color='white', fontsize=9, weight='bold', va='center'); d.pin('CAM.U', 256, 95.5, 'USB-C', 'L', size=1.8)
d.box(266, 20, 18, 16, '#4b2a6b', None); d.note(275, 31, 'ICM-42688-P', ha='center', color='white', fontsize=7.5, weight='bold')
d.note(275, 26, '나머지 핀은\n실크 확인', ha='center', color='#ffd84d', fontsize=6.5, va='center')
for i, t in enumerate(['VCC', 'GND', 'SCL', 'SDA']): d.pin(f'IMU.{t}', 269 + i * 3.8, 36, t, 'T', size=1.5, fs=6)
# 충전(왼쪽 아래)
d.names.update({'CH': '충전기 14.6 V', 'MS': '마이크로 스위치 V-156', 'DL': '충전대 왼쪽 볼트', 'DR': '충전대 오른쪽 볼트', 'RL': '범퍼 왼쪽 볼트', 'RR': '범퍼 오른쪽 볼트', 'ID': '이상 다이오드 XL74610', 'J2': 'XT90 J2(수)', 'F5': '날 퓨즈 홀더 10 A'})
d.ax.add_patch(Rectangle((44, 2), 52, 92, fc='#f6f3ea', ec='#bbb', ls=':', zorder=0)); d.note(46, 90, '충전대(벽)', fontsize=11, weight='bold')
d.box(48, 66, 20, 14, '#333', None); d.note(58, 73, '충전기\n14.6 V 5 A', ha='center', color='white', fontsize=8.5, weight='bold', va='center')
d.lead('CH.+', 68, 77, 76, 77, '+', '+', 'R'); d.lead('CH.-', 68, 69, 76, 69, '-', '-', 'R')
d.box(72, 52, 20, 10, '#2d2d2d', None); d.note(82, 59, 'V-156 마이크로 스위치', ha='center', color='white', fontsize=7.5, weight='bold'); d.note(82, 55.2, '롤러 쪽 끝부터 COM·NO·NC', ha='center', color='#ffd84d', fontsize=6.5)
for i, t in enumerate(['C', 'NO', 'NC']): d.pin(f'MS.{t}', 76 + i * 6, 52, t, 'B', size=1.8)
for k, x, y, nm in (('DL', 66, 30, '왼쪽 볼트'), ('DR', 66, 8, '오른쪽 볼트'), ('RL', 104, 30, '범퍼 왼쪽 볼트'), ('RR', 104, 8, '범퍼 오른쪽 볼트')):
    d.box(x, y, 14, 8, '#c9a227', None); d.note(x + 7, y + 10, nm, ha='center', fontsize=8, weight='bold')
    if k[0] == 'D': d.pin(f'{k}.T', x, y + 4, '꼬리', 'L', shape='o', size=2, lab_kw={'color': '#000'}); d.pin(f'{k}.H', x + 14, y + 4, '머리', 'R', shape='o', size=2, lab_kw={'color': '#000'})
    else: d.pin(f'{k}.H', x, y + 4, '머리', 'L', shape='o', size=2, lab_kw={'color': '#000'}); d.pin(f'{k}.T', x + 14, y + 4, '꼬리', 'R', shape='o', size=2, lab_kw={'color': '#000'})
d.box(134, 34, 16, 8, '#151515', None); d.note(142, 44, '이상 다이오드 XL74610', ha='center', fontsize=8, weight='bold'); d.note(142, 37.5, '▶ 화살표 방향', ha='center', color='white', fontsize=7.5)
d.pin('ID.IN', 134, 38, '들어옴', 'L', size=2, lab_kw={'color': '#000'}); d.pin('ID.OUT', 150, 38, '나감', 'R', size=2, lab_kw={'color': '#000'})
d.two('F5', 134, 14, '날 퓨즈 10 A', '1', '2', fc='#fff4cc')
d.box(64, 187, 10, 12, '#f2c200', None); d.note(69, 201, 'XT90 J2(수)', ha='center', fontsize=8.5, weight='bold')
d.pin('J2.+', 74, 196, '+', 'R', shape='o', size=2, lab_kw={'color': '#000'}); d.pin('J2.-', 74, 191, '-', 'R', shape='o', size=2, lab_kw={'color': '#000'})
d.pin('J2.+o', 64, 196, '', 'L', shape='o', size=2); d.pin('J2.-o', 64, 191, '', 'L', shape='o', size=2)

# ---------------- 선: draw_wiring.py 에서 읽기 ----------------
src = open(os.path.join(HERE, 'draw_wiring.py'), encoding='utf-8').read()
tree = ast.parse(src)
ends = sorted((n.lineno, int(ast.get_source_segment(src, n.targets[0].slice)[-3:-1]))
              for n in ast.walk(tree) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript) and ast.get_source_segment(src, n.targets[0]).startswith("ALL["))
env = dict(R12=R12, B12=B12, R16=R16, B16=B16, R20=R20, B20=B20)
REMAP = {'BAT.+': 'BAT.B+', 'BAT.-': 'BAT.B-'}
WIRES, cnt = [], {}
for n in sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'wire'), key=lambda n: (n.lineno, n.col_offset)):
    st = next(k for ln, k in ends if ln > n.lineno)
    a, b, col, spec = (eval(ast.get_source_segment(src, x), env) for x in n.args[:4])
    dash = any(k.arg == 'dash' and eval(ast.get_source_segment(src, k.value)) for k in n.keywords)
    cnt[st] = cnt.get(st, 0) + 1
    WIRES.append(dict(st=st, n=cnt[st], a=REMAP.get(a, a), b=REMAP.get(b, b), col=col, spec=spec, dash=dash))

# ---------------- 격자 길찾기 ----------------
par = {}
def find(k):
    while par.setdefault(k, k) != k: k = par[k]
    return k
for w in WIRES: par[find(w['a'])] = find(w['b'])
net = {k: find(k) for k in d.P}

blk = [[False] * (XW + 1) for _ in range(YH + 1)]
own = [[None] * (XW + 1) for _ in range(YH + 1)]
import math
for x0, y0, x1, y1, m in [r + (.5,) for r in d.rects] + [r + (-.01,) for r in d.soft]:
    for y in range(max(0, math.ceil(y0 - m)), min(YH, math.floor(y1 + m)) + 1):
        for x in range(max(0, math.ceil(x0 - m)), min(XW, math.floor(x1 + m)) + 1): blk[y][x] = True
DV = {'L': (-1, 0), 'R': (1, 0), 'T': (0, 1), 'B': (0, -1)}
START = {}
def inside(x, y): return any(r[0] - .5 <= x <= r[2] + .5 and r[1] - .5 <= y <= r[3] + .5 for r in d.rects)
for k, (x, y, dd) in d.P.items():
    if dd == 'BAR':
        x1, y1, x2, y2 = d.bars[k]
        cells = [(round(x1), yy) for yy in range(round(y1), round(y2) + 1)] if x1 == x2 else [(xx, round(y1)) for xx in range(round(x1), round(x2) + 1)]
        for cx, cy in cells: blk[cy][cx] = False; own[cy][cx] = net[k]
        START[k] = (cells, None, None); continue
    dx, dy = DV[dd]; t = 2.0
    while inside(x + dx * t, y + dy * t) and t < 60: t += 1
    t += 1.2
    ex, ey = (round(x + dx * t), y) if dx else (x, round(y + dy * t))
    gx, gy = round(ex), round(ey)
    # 핀에서 끝점까지의 짧은 길은 그 핀 것
    for i in range(0, int(t) + 1):
        cx, cy = round(x + dx * i), round(y + dy * i)
        if 0 <= cx <= XW and 0 <= cy <= YH: blk[cy][cx] = True
    blk[gy][gx] = False; own[gy][gx] = net.get(k, k)
    START[k] = ([(gx, gy)], (x, y, ex, ey), dd)

H = [[None] * (XW + 1) for _ in range(YH + 1)]; V = [[None] * (XW + 1) for _ in range(YH + 1)]
BEND, CROSS = 6, 3
def route(src_cells, dst_cells, nid, relax=False):
    dst = set(dst_cells); xs = [c[0] for c in dst_cells]; ys = [c[1] for c in dst_cells]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    def hfun(x, y): return max(bx0 - x, 0, x - bx1) + max(by0 - y, 0, y - by1)
    pq, g, prev = [], {}, {}
    for (x, y) in src_cells:
        for di in range(4):
            s = (x, y, di); g[s] = 0; heapq.heappush(pq, (hfun(x, y), 0, s))
    D4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    while pq:
        f, gc, s = heapq.heappop(pq)
        if gc > g.get(s, 1e9): continue
        x, y, di = s
        if (x, y) in dst:
            path = [(x, y)]
            while s in prev: s = prev[s]; path.append(s[:2])
            return path[::-1]
        for nd, (dx, dy) in enumerate(D4):
            if (nd ^ 1) == di and gc > 0: continue
            nx, ny = x + dx, y + dy
            if not (0 <= nx <= XW and 0 <= ny <= YH) or blk[ny][nx]: continue
            o = own[ny][nx]
            if o is not None and o != nid: continue
            c = 1
            if nd != di and gc > 0:
                if (H[y][x] not in (None, nid)) or (V[y][x] not in (None, nid)): continue
                c += BEND
            same, other = (H, V) if dx else (V, H)
            if same[ny][nx] not in (None, nid):
                if not relax: continue
                c += 40
            if other[ny][nx] not in (None, nid): c += CROSS
            if same[ny][nx] == nid: c -= 0.6
            ns = (nx, ny, nd); ng = gc + c
            if ng < g.get(ns, 1e9):
                g[ns] = ng; prev[ns] = s; heapq.heappush(pq, (ng + hfun(nx, ny), ng, ns))
    return None

def mark(path, nid):
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        if y0 == y1:
            for x in range(min(x0, x1), max(x0, x1) + 1): H[y0][x] = nid
        else:
            for y in range(min(y0, y1), max(y0, y1) + 1): V[y][x0] = nid
    for (x0, y0), (x1, y1), (x2, y2) in zip(path, path[1:], path[2:]):
        if (x0 == x1) != (x1 == x2): H[y1][x1] = V[y1][x1] = nid

def simplify(pts):
    out = [pts[0]]
    for p, q in zip(pts[1:], pts[2:]):
        a = out[-1]
        if not ((a[0] == p[0] == q[0]) or (a[1] == p[1] == q[1])): out.append(p)
    out.append(pts[-1]); return out

fail = 0
order = sorted(range(len(WIRES)), key=lambda i: abs(START[WIRES[i]['a']][0][0][0] - START[WIRES[i]['b']][0][0][0]) + abs(START[WIRES[i]['a']][0][0][1] - START[WIRES[i]['b']][0][0][1]))
badges = []
for i in order:
    w = WIRES[i]; a, b = w['a'], w['b']
    if START[a][2] is None: a, b = b, a          # 막대는 도착 쪽
    nid = net[a]
    p = route(START[a][0], START[b][0], nid) or route(START[a][0], START[b][0], nid, relax=True)
    if p is None: fail += 1; print('못 이음', w); continue
    mark(p, nid)
    pts = [tuple(map(float, c)) for c in p]
    for k, rev in ((a, False), (b, True)):
        _, stub, _ = START[k]
        if stub:
            x, y, ex, ey = stub; extra = [(x, y), (ex, ey)]
            pts = (pts + extra[::-1]) if rev else (extra + pts)
    pts = simplify(pts); xs, ys = zip(*pts)
    d.ax.plot(xs, ys, color=COL[w['col']], lw=2.2, ls='--' if w['dash'] else '-', zorder=2, solid_capstyle='round', solid_joinstyle='round')
    if not START[b][2] and START[b][1] is None:
        d.ax.add_patch(Circle(pts[-1], 0.9, fc=COL[w['col']], ec='#000', lw=.6, zorder=4))
    d.used.update([w['a'], w['b']])
    segs = sorted(zip(pts[:-1], pts[1:]), key=lambda q: -(abs(q[0][0] - q[1][0]) + abs(q[0][1] - q[1][1])))
    for (x0, y0), (x1, y1) in segs:
        L = abs(x0 - x1) + abs(y0 - y1)
        for frac in (0.5, 0.3, 0.7, 0.15, 0.85):
            tx, ty = x0 + (x1 - x0) * frac, y0 + (y1 - y0) * frac
            if all(abs(tx - bx) + abs(ty - by) > 4.5 for bx, by in badges): break
        else: continue
        break
    badges.append((tx, ty))
    d.ax.text(tx, ty, f"{w['st']}-{w['n']}", ha='center', va='center', fontsize=7, color='white', weight='bold', zorder=6,
              bbox=dict(boxstyle='round,pad=0.18', fc=COL[w['col']] if w['col'] != 'y' else '#b38f00', ec='none'))

for k, p in d.pin_patch.items():
    if k not in d.used: p.set_facecolor('#bdbdbd'); p.set_edgecolor('#777')
rows = [[f"{w['st']}-{w['n']}", d.lab(w['a']), d.lab(w['b']), w['spec']] for w in WIRES]
per = (len(rows) + 2) // 3
for c in range(3):
    part = rows[c * per:(c + 1) * per]
    if not part: continue
    tb = d.fig.add_axes([0.01 + c * 0.33, 0.005, 0.32, 0.235]); tb.axis('off')
    t = tb.table(cellText=part, colLabels=['선', '출발', '도착', '선 굵기·색'], loc='upper left', colWidths=[0.07, 0.36, 0.36, 0.21], cellLoc='left')
    t.auto_set_font_size(False); t.set_fontsize(8.2); t.scale(1, 1.18)
    for (r, cc), cell in t.get_celld().items():
        cell.set_edgecolor('#bbb')
        if r == 0: cell.set_facecolor('#eee'); cell.set_text_props(weight='bold')
leg = [('+', '+ 전원'), ('-', 'GND, -'), ('y', '변환기 출력+ · 노랑'), ('g', '초록'), ('b', '신호 · 파랑'), ('p', '신호 둘째'), ('o', '제동 저항'), ('w', 'USB · 볼트 맞닿음(점선)')]
for i, (c, t) in enumerate(leg):
    x = 0.015 + i * 0.075
    d.fig.add_artist(Line2D([x, x + 0.02], [0.951, 0.951], color=COL[c], lw=3))
    d.fig.text(x + 0.023, 0.951, t, va='center', fontsize=11)
d.fig.savefig(os.path.join(OUT, 'w_all.png'), dpi=100, facecolor='white')
print('선', len(WIRES), '못 이음', fail)
