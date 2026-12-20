# 배선 설명서 그림. 부품마다 판매 그림·데이터시트에 있는 모든 핀을 판 위 실제 자리 그대로 그리고,
# 선은 가닥마다 따로 잇는다. 쓰지 않는 핀은 회색. 자료에서 자리를 못 읽은 것은 그림에 "확인" 이라고 적는다.
# 돌리기: python draw_wiring.py  -> img/w_01.png ... w_08.png, img/wires.json  (matplotlib 필요, 약 10초)
import os, json, textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'img'); os.makedirs(OUT, exist_ok=True)
COL = {'+': '#d62728', '-': '#222222', 'y': '#e6b800', 'g': '#2ca02c', 'b': '#1f5fbf', 'p': '#8e44ad', 'o': '#ff7f0e', 'w': '#9a9a9a'}
PCB = '#2b3a2f'; PCBB = '#263a5a'


class D:
    def __init__(s, title, sub):
        s.fig = plt.figure(figsize=(20, 15), dpi=100)
        s.ax = s.fig.add_axes([0.01, 0.33, 0.98, 0.6]); s.ax.set_xlim(0, 200); s.ax.set_ylim(0, 100); s.ax.axis('off'); s.ax.set_aspect('equal')
        s.fig.text(0.015, 0.968, title, fontsize=22, weight='bold')
        s.fig.text(0.015, 0.945, sub, fontsize=12, color='#444')
        s.P, s.L, s.pin_patch, s.used, s.rows, s.n, s.names = {}, {}, {}, set(), [], 0, {}

    # ---------- 그리기 기본 ----------
    def box(s, x, y, w, h, fc, title=None, tc='white', ts=10, r=0.6):
        s.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad={r}', fc=fc, ec='#111', lw=1.3, zorder=1))
        if title: s.ax.text(x + w / 2, y + h / 2, title, ha='center', va='center', color=tc, fontsize=ts, weight='bold', zorder=3)

    def pin(s, key, x, y, lab, d, shape='sq', size=1.5, lab_kw=None, fs=7.2):
        """d: 선이 나가는 쪽 L/R/T/B. 글자는 그 반대쪽(판 안)에."""
        if shape == 'sq':
            p = Rectangle((x - size / 2, y - size / 2), size, size, fc='white', ec='#000', lw=1, zorder=4)
        else:
            p = Circle((x, y), size * 0.6, fc='white', ec='#000', lw=1, zorder=4)
        s.ax.add_patch(p); s.pin_patch[key] = p; s.P[key] = (x, y, d); s.L[key] = lab
        o = 1.4
        kw = dict(fontsize=fs, zorder=5, color='white' if lab_kw is None else lab_kw.get('color', 'white'))
        if d == 'B': s.ax.text(x, y + o, lab, ha='center', va='bottom', rotation=90, **kw)
        elif d == 'T': s.ax.text(x, y - o, lab, ha='center', va='top', rotation=90, **kw)
        elif d == 'L': s.ax.text(x + o, y, lab, ha='left', va='center', **kw)
        else: s.ax.text(x - o, y, lab, ha='right', va='center', **kw)

    def row(s, key, x0, y, names, d, step=2.54, nums=True, **kw):
        for i, nm in enumerate(names):
            s.pin(f'{key}.{nm}' if not nums else f'{key}.{i + 1}', x0 + i * step, y, nm if not nums else nm, d, **kw)

    def lead(s, key, x, y, x2, y2, col, lab, d):
        """부품에서 나온 선(리드). 끝이 핀."""
        s.ax.plot([x, x2], [y, y2], color=COL[col], lw=3, zorder=2, solid_capstyle='round')
        s.pin(key, x2, y2, '', d, shape='o', size=1.4)
        s.L[key] = lab
        s.ax.text(x2 + (1.4 if d == 'R' else -1.4 if d == 'L' else 0), y2 + (1.4 if d == 'T' else -1.4 if d == 'B' else 1.2), lab,
                  ha='left' if d == 'R' else 'right' if d == 'L' else 'center', va='center', fontsize=7.5, zorder=5)

    def join(s, key, x, y, lab, d='R'):
        """납땜 갈래점(선 여러 가닥을 한 점에)."""
        s.ax.add_patch(Circle((x, y), 1.1, fc='#ffd27f', ec='#000', lw=1, zorder=4))
        s.P[key] = (x, y, d); s.L[key] = lab
        s.ax.text(x, y + 2, lab, ha='center', va='bottom', fontsize=8, weight='bold', zorder=5)

    def wire(s, a, b, col, spec, via=None, dash=False, lab_at=None):
        s.n += 1; n = s.n; s.used.update([a, b])
        (x1, y1, sa), (x2, y2, sb) = s.P[a], s.P[b]
        def out(x, y, sd, dd=2.2):
            return {'L': (x - dd, y), 'R': (x + dd, y), 'T': (x, y + dd), 'B': (x, y - dd)}[sd]
        p1, p2 = out(x1, y1, sa), out(x2, y2, sb)
        if isinstance(via, tuple) and via[0] == 'pts':
            pts = [(x1, y1), p1] + list(via[1]) + [p2, (x2, y2)]
        elif isinstance(via, tuple) and via[0] == 'y':
            pts = [(x1, y1), p1, (p1[0], via[1]), (p2[0], via[1]), p2, (x2, y2)]
        elif isinstance(via, tuple) and via[0] == 'xy':
            pts = [(x1, y1), p1, (via[1], p1[1]), (via[1], via[2]), (p2[0], via[2]), p2, (x2, y2)]
        else:
            mx = via if via is not None else (p1[0] + p2[0]) / 2
            pts = [(x1, y1), p1, (mx, p1[1]), (mx, p2[1]), p2, (x2, y2)]
        xs, ys = zip(*pts)
        s.ax.plot(xs, ys, color=COL[col], lw=2.3, ls='--' if dash else '-', zorder=2, solid_capstyle='round', solid_joinstyle='round')
        segs = list(zip(pts[:-1], pts[1:]))
        (ax_, ay_), (bx_, by_) = max(segs, key=lambda q: abs(q[0][0] - q[1][0]) + abs(q[0][1] - q[1][1]))
        tx, ty = ((ax_ + bx_) / 2, (ay_ + by_) / 2) if lab_at is None else lab_at
        s.ax.text(tx, ty, str(n), ha='center', va='center', fontsize=8, color='white', weight='bold', zorder=6,
                  bbox=dict(boxstyle='circle,pad=0.22', fc=COL[col] if col != 'y' else '#b38f00', ec='none'))
        s.rows.append((n, s.lab(a), s.lab(b), spec))

    def lab(s, k):
        if '.' not in k: return s.L.get(k, k)
        c, p = k.split('.', 1)
        return f'{s.names.get(c, c)} {s.L.get(k) or p}'.strip()

    def note(s, x, y, t, **kw):
        s.ax.text(x, y, t, **{'fontsize': 8.5, 'color': '#333', 'zorder': 5, **kw})

    # ---------- 부품 그림(판 위 실제 배치) ----------
    def odesc(s, k, x, y):
        """Flipsky ODESC 3.6 Dual. 판매 그림의 단자 배치 그대로(위: M1 3 · 제동 저항 2 · M0 3, 왼쪽: 배터리 2·USB, 아래: 20핀·SWD 6핀·엔코더 12핀)."""
        w, h = 120, 34; s.names[k] = 'ODESC'
        s.box(x, y, w, h, '#151515'); s.note(x + w / 2, y + h / 2 + 3, 'ODESC 3.6 Dual Drive', ha='center', color='white', fontsize=11, weight='bold')
        for i, nm in enumerate('ABC'): s.pin(f'{k}.M1{nm}', x + 14 + i * 7, y + h, f'M1 {nm}', 'T', shape='o', size=2.6)
        for i, nm in enumerate(('R1', 'R2')): s.pin(f'{k}.{nm}', x + 52 + i * 8, y + h, 'AUX', 'T', shape='o', size=2.6)
        for i, nm in enumerate('ABC'): s.pin(f'{k}.M0{nm}', x + 90 + i * 7, y + h, f'M0 {nm}', 'T', shape='o', size=2.6)
        s.pin(f'{k}.V+', x, y + h - 9, 'DC +', 'L', shape='o', size=2.6)
        s.pin(f'{k}.V-', x, y + h - 16, 'DC -', 'L', shape='o', size=2.6)
        s.pin(f'{k}.USB', x, y + 9, 'USB', 'L')
        left = ['3.3V', 'GND', 'CANH', 'CANL', 'GND', 'AVCC', 'AGND', 'SCK', 'MISO', 'MOSI', 'GPIO1', 'GPIO2', 'GPIO3', 'GPIO4', 'GPIO5', 'GPIO6', 'GPIO7', 'GPIO8', 'GND', 'GND']
        for i, nm in enumerate(left): s.pin(f'{k}.L{i + 1}', x + 6 + i * 2.54, y, nm, 'B', size=1.3, fs=6.2)
        for i, nm in enumerate(['5V', '3.3V', 'SWCLK', 'GND', 'SWDIO', 'RESET']): s.pin(f'{k}.S{i + 1}', x + 62 + i * 2.54, y + 9, nm, 'B', size=1.3, fs=6.2)
        enc = ['3.3V', '5V', 'M1_A', 'M1_B', 'M1_Z', 'GND', '3.3V', '5V', 'M0_A', 'M0_B', 'M0_Z', 'GND']
        for i, nm in enumerate(enc): s.pin(f'{k}.E{i + 1}', x + 84 + i * 2.54, y, nm, 'B', size=1.3, fs=6.2)

    def pi5(s, k, x, y):
        """라즈베리파이 5. 40핀 머리핀을 핀맵 모양으로: 홀수 왼쪽 줄, 짝수 오른쪽 줄, 1번 맨 위(보드에서 USB 반대쪽 끝).
        선은 핀 번호·이름 옆의 동그라미에 잇는다. USB 4구·랜은 오른쪽 아래."""
        names = {1: '3V3', 2: '5V', 3: 'GPIO2 SDA', 4: '5V', 5: 'GPIO3 SCL', 6: 'GND', 7: 'GPIO4', 8: 'GPIO14 TXD', 9: 'GND', 10: 'GPIO15 RXD',
                 11: 'GPIO17', 12: 'GPIO18', 13: 'GPIO27', 14: 'GND', 15: 'GPIO22', 16: 'GPIO23', 17: '3V3', 18: 'GPIO24', 19: 'GPIO10 MOSI', 20: 'GND',
                 21: 'GPIO9 MISO', 22: 'GPIO25', 23: 'GPIO11 SCLK', 24: 'GPIO8 CE0', 25: 'GND', 26: 'GPIO7 CE1', 27: 'ID_SD', 28: 'ID_SC', 29: 'GPIO5', 30: 'GND',
                 31: 'GPIO6', 32: 'GPIO12', 33: 'GPIO13', 34: 'GND', 35: 'GPIO19', 36: 'GPIO16', 37: 'GPIO26', 38: 'GPIO20', 39: 'GND', 40: 'GPIO21'}
        w, h = 72, 56; s.names[k] = '라즈베리파이 5'
        s.box(x, y, w, h, '#1f6b3a'); s.note(x + 56, y + 50, '라즈베리파이 5', ha='center', color='white', fontsize=11, weight='bold')
        cx = x + 24
        s.ax.add_patch(Rectangle((cx - 2.6, y + 3.2), 5.2, 50.6, fc='#111', ec='none', zorder=2))
        s.note(cx, y + 54.3, '40핀(1번 위)', ha='center', color='#ffe680', fontsize=7)
        for i in range(20):
            o, e = 2 * i + 1, 2 * i + 2; yy = y + 52 - i * 2.5
            for n, sx, ex, d, ha in ((o, cx - 1.3, cx - 20, 'L', 'left'), (e, cx + 1.3, cx + 20, 'R', 'right')):
                sq = Rectangle((sx - 0.75, yy - 0.75), 1.5, 1.5, fc='#d4af37', ec='#000', lw=0.6, zorder=4); s.ax.add_patch(sq)
                dot = Circle((ex, yy), 0.75, fc='white', ec='#000', lw=0.8, zorder=4); s.ax.add_patch(dot)
                key = f'{k}.{n}'; s.pin_patch[key] = dot; s.P[key] = (ex, yy, d); s.L[key] = f'{n}번 {names[n]}'
                t = f'{n} {names[n]}'
                s.ax.text(ex + (1.2 if d == 'L' else -1.2), yy, t, ha=ha, va='center', fontsize=5.6, color='white', zorder=5)
        for i, nm in enumerate(['USB3 위', 'USB3 아래', 'USB2 위', 'USB2 아래']):
            s.pin(f'{k}.U{i + 1}', x + w, y + 34 - i * 7, nm, 'R', size=2.2)
        s.pin(f'{k}.LAN', x + w, y + 6, '랜', 'R', size=2.2)
        s.pin(f'{k}.PWR', x + 56, y, 'USB-C 전원(비움)', 'B', size=2.2)

    def servo_adapter(s, k, x, y, nm):
        """Waveshare Bus Servo Adapter (A) V1.1. 위: 서보 단자 2개(D V G)·UART(TX RX GND), 오른쪽: 점퍼 A/B, 아래: DC 잭·DC+ DC- 나사·USB-C."""
        w, h = 44, 30; s.names[k] = nm
        s.box(x, y, w, h, '#151515'); s.note(x + 14, y + h / 2, nm, ha='center', color='white', fontsize=9.5, weight='bold')
        for j in range(2):
            for i, t in enumerate('DVG'): s.pin(f'{k}.S{j + 1}{t}', x + 4 + j * 12 + i * 2.6, y + h, t, 'T', size=1.4)
            s.note(x + 6.6 + j * 12, y + h + 5, f'서보 {j + 1}', ha='center', fontsize=7)
        for i, t in enumerate(['TX', 'RX', 'GND']): s.pin(f'{k}.U{t}', x + 31 + i * 2.6, y + h, t, 'T', size=1.3)
        s.note(x + 36, y + h - 7, '점퍼 B\n(USB-서보)', color='#ffd84d', fontsize=7, ha='center')
        s.pin(f'{k}.JACK', x + 5, y, 'DC 잭(비움)', 'B', size=2.2)
        s.pin(f'{k}.DC+', x + 17, y, 'DC+', 'B', shape='o', size=2.2)
        s.pin(f'{k}.DC-', x + 22, y, 'DC-', 'B', shape='o', size=2.2)
        s.pin(f'{k}.USB', x + 34, y, 'USB-C', 'B', size=2.2)

    def servo42d(s, k, x, y):
        """MKS SERVO42D RS485. 위: 모터 B- B+ A- A+, 왼쪽: 5V GND IN, 오른쪽: V+ GND COM STP DIR. 485 단자는 판 아래 왼쪽(판 글자 확인)."""
        w = h = 36; s.names[k] = 'SERVO42D'
        s.box(x, y, w, h, '#151515'); s.note(x + w / 2, y + h / 2, 'MKS SERVO42D\nRS485', ha='center', va='center', color='white', fontsize=9.5, weight='bold')
        for i, t in enumerate(['B-', 'B+', 'A-', 'A+']): s.pin(f'{k}.{t}', x + 11 + i * 4.5, y + h, t, 'T', shape='o', size=2)
        for i, t in enumerate(['5V', 'GND', 'IN']): s.pin(f'{k}.{t}', x, y + 27 - i * 4.5, t, 'L', shape='o', size=2)
        for i, t in enumerate(['V+', 'GND2', 'COM', 'STP', 'DIR']): s.pin(f'{k}.{t}', x + w, y + 29 - i * 4.5, t.replace('2', ''), 'R', shape='o', size=2)
        for i, t in enumerate(['485A', '485B']): s.pin(f'{k}.{t}', x + 6 + i * 4, y, t.replace('485', '485 '), 'B', size=1.6)
        s.note(x + 8, y - 9, '485 자리: 판 글자 확인', fontsize=7, ha='center', color='#c00')
        s.note(x + w / 2, y + 4, 'Menu  Enter  Next', ha='center', color='#ccc', fontsize=7)

    def jd1912(s, k, x, y, nm):
        """자동차 릴레이 JD1912 4핀(ISO 미니). 밑면: 87 위, 30 아래, 85 왼쪽, 86 오른쪽. 소켓 선에 번호표가 붙어 온다."""
        s.names[k] = nm
        s.box(x, y, 20, 20, '#111', None)
        s.note(x + 10, y + 13, nm, ha='center', color='white', fontsize=8.5, weight='bold')
        s.note(x + 10, y + 8.5, '밑면에서 본 단자', ha='center', color='#bbb', fontsize=6.5)
        s.pin(f'{k}.87', x + 10, y + 20, '87', 'T', size=1.8)
        s.pin(f'{k}.30', x + 10, y, '30', 'B', size=1.8)
        s.pin(f'{k}.85', x, y + 6, '85', 'L', size=1.8)
        s.pin(f'{k}.86', x + 20, y + 6, '86', 'R', size=1.8)

    def ly4(s, k, x, y):
        """LY4NJ 소켓(HH64P/PYF14A형) 14단자: 13·14 코일, 9~12 COM, 5~8 NO, 1~4 NC. 줄 배치는 소켓 글자와 대조."""
        s.names[k] = 'LY4NJ 소켓'; w, h = 30, 46
        s.box(x, y, w, h, '#111')
        s.note(x + w / 2, y + h - 3, 'LY4NJ 소켓(위에서 봄)', ha='center', color='white', fontsize=8.5, weight='bold')
        rows = [('코일', [('13', 'L'), ('14', 'R')], 38), ('NO', [(str(n), None) for n in (5, 6, 7, 8)], 28), ('COM', [(str(n), None) for n in (9, 10, 11, 12)], 18), ('NC', [(str(n), None) for n in (1, 2, 3, 4)], 8)]
        for title, pins, yy in rows:
            s.note(x - 0.5, y + yy + 3, title, color='#ffd84d', fontsize=7)
            if title == '코일':
                s.pin(f'{k}.13', x, y + yy, '13 +', 'L', shape='o', size=2.2); s.pin(f'{k}.14', x + w, y + yy, '14 -', 'R', shape='o', size=2.2)
            else:
                for i, (n, _) in enumerate(pins):
                    xx = x + 4.5 + i * 7
                    s.pin(f'{k}.{n}', xx, y + yy, n, 'B' if title == 'NC' else 'T', shape='o', size=2.2)
        s.note(x + w / 2, y + 1, '세로 한 줄 = 접점 하나(1·5·9 / 2·6·10 …)', ha='center', color='#bbb', fontsize=6.5)

    def potted(s, k, x, y, nm, sub, side='R'):
        """RCNUN 밀봉 변환기: 한쪽으로 선 4가닥(빨강 입력+, 검정 입력-, 검정 출력-, 노랑 출력+). 출력 전압은 고정(돌리는 나사 없음)."""
        s.names[k] = nm
        s.box(x, y, 22, 20, '#b9c0c8', None)
        s.note(x + 11, y + 13, nm, ha='center', fontsize=8.5, weight='bold'); s.note(x + 11, y + 8, sub, ha='center', fontsize=7)
        for i, (t, c, lab) in enumerate([('IN+', '+', '빨강 입력+'), ('IN-', '-', '검정 입력-'), ('OUT-', '-', '검정 출력-'), ('OUT+', 'y', '노랑 출력+')]):
            yy = y + 17 - i * 4.6
            if side == 'R': s.lead(f'{k}.{t}', x + 22, yy, x + 30, yy, c, lab, 'R')
            else: s.lead(f'{k}.{t}', x, yy, x - 8, yy, c, lab, 'L')

    def two(s, k, x, y, nm, a, b, d='R', fc='#e8e8e8', w=16, h=8, shape='o'):
        """단자 둘짜리(퓨즈 홀더, 스위치, 저항 등). a 는 왼쪽, b 는 오른쪽."""
        s.names[k] = nm
        s.box(x, y, w, h, fc, None); s.note(x + w / 2, y + h / 2, nm, ha='center', va='center', fontsize=8, weight='bold')
        s.pin(f'{k}.1', x, y + h / 2, a, 'L', shape=shape, size=2, lab_kw={'color': '#000'})
        s.pin(f'{k}.2', x + w, y + h / 2, b, 'R', shape=shape, size=2, lab_kw={'color': '#000'})

    def save(s, fn, steps, warn=None, parts=None):
        for k, p in s.pin_patch.items():
            if k not in s.used: p.set_facecolor('#bdbdbd'); p.set_edgecolor('#777')
        tb = s.fig.add_axes([0.015, 0.015, 0.6, 0.3]); tb.axis('off')
        cells = [[str(n), a, b, sp] for n, a, b, sp in s.rows]
        t = tb.table(cellText=cells, colLabels=['선', '출발(부품 핀)', '도착(부품 핀)', '선 굵기·색'], loc='upper left', colWidths=[0.05, 0.37, 0.37, 0.21], cellLoc='left')
        t.auto_set_font_size(False); t.set_fontsize(8.8 if len(cells) < 18 else 7.6); t.scale(1, 1.3 if len(cells) < 18 else 1.08)
        for (r, c), cell in t.get_celld().items():
            cell.set_edgecolor('#bbb')
            if r == 0: cell.set_facecolor('#eee'); cell.set_text_props(weight='bold')
        y = 0.31
        s.fig.text(0.635, y, '순서', fontsize=12, weight='bold'); y -= 0.022
        for i, st in enumerate(steps, 1):
            ls = textwrap.wrap(f'{i}. {st}', 52)
            s.fig.text(0.635, y, '\n'.join(ls), fontsize=9.5, va='top', linespacing=1.35); y -= 0.0155 * len(ls) + 0.007
        if warn:
            ls = textwrap.wrap('주의: ' + warn, 52)
            s.fig.text(0.635, y - 0.004, '\n'.join(ls), fontsize=9.5, va='top', color='#c00', weight='bold', linespacing=1.35)
        s.fig.text(0.985, 0.335, '회색 핀 = 이 단계에서 쓰지 않음', ha='right', fontsize=8.5, color='#666')
        s.fig.savefig(os.path.join(OUT, fn), dpi=100, facecolor='white')
        plt.close(s.fig)
        return {'rows': [{'n': n, 'from': a, 'to': b, 'spec': sp} for n, a, b, sp in s.rows], 'steps': steps, 'warn': warn, 'parts': parts or []}


ALL = {}
R12, B12, R16, B16, R20, B20 = '12 AWG 빨강', '12 AWG 검정', '16 AWG 빨강', '16 AWG 검정', '20 AWG 빨강', '20 AWG 검정'

# ================= 1. 주 전원 =================
d = D('배선 1. 배터리 → 주 퓨즈 40 A → 주 릴레이 → + 줄 · - 줄', '전원 스위치는 큰 전류를 끊지 않고 주 릴레이의 코일만 켠다. "줄" 은 선 여러 가닥을 한 점에 납땜해 열수축으로 싼 갈래점이다.')
d.names.update({'BAT': '배터리', 'J1': 'XT90 J1', 'F0': '주 퓨즈 홀더(AGU)', 'F1': '날 퓨즈 홀더 5 A', 'SW': '전원 스위치 KCD1', 'BP': '+ 줄', 'BN': '- 줄'})
d.box(4, 30, 30, 34, '#2f6fbf', None); d.note(19, 52, '배터리 12.8 V\n20 Ah', ha='center', color='white', fontsize=11, weight='bold')
d.lead('BAT.A+', 34, 58, 44, 58, '+', '선 A + (XT90 수)', 'R'); d.lead('BAT.A-', 34, 54, 44, 54, '-', '선 A -', 'R')
d.lead('BAT.B+', 34, 40, 44, 40, '+', '선 B + (XT90 암, 배선 8)', 'R'); d.lead('BAT.B-', 34, 36, 44, 36, '-', '선 B -', 'R')
d.names['J1'] = 'XT90 J1(암)'
d.box(56, 50, 10, 12, '#f2c200', None); d.note(61, 64, 'XT90 J1(암)', ha='center', fontsize=8.5, weight='bold')
d.pin('J1.+i', 56, 58, '+', 'L', shape='o', size=2, lab_kw={'color': '#000'}); d.pin('J1.-i', 56, 54, '-', 'L', shape='o', size=2, lab_kw={'color': '#000'})
d.pin('J1.+o', 66, 58, '+ 납땜컵', 'R', shape='o', size=2, lab_kw={'color': '#000'}); d.pin('J1.-o', 66, 54, '- 납땜컵', 'R', shape='o', size=2, lab_kw={'color': '#000'})
d.two('F0', 80, 70, '주 퓨즈 AGU 40 A', '1', '2', fc='#fff4cc', w=22)
d.jd1912('K1', 120, 62, '주 릴레이 JD1912')
d.two('F1', 110, 40, '날 퓨즈 5 A', '1', '2', fc='#fff4cc')
d.two('SW', 136, 34, '전원 스위치(조작판)', '단자 1', '단자 2', fc='#d9f2d0', w=22)
d.join('BP', 170, 72, '+ 줄 → 배선 2'); d.join('BN', 170, 20, '- 줄 → 배선 2')
d.wire('BAT.A+', 'J1.+i', '+', '배터리 선(꽂음)'); d.wire('BAT.A-', 'J1.-i', '-', '배터리 선(꽂음)')
d.wire('J1.+o', 'F0.1', '+', R12, via=72)
d.wire('F0.2', 'K1.30', '+', R12, via=('y', 58))
d.wire('K1.87', 'BP', '+', R12 + ' (소켓 선 87)', via=('y', 86))
d.wire('J1.-o', 'BN', '-', B12, via=74)
d.wire('F0.2', 'F1.1', '+', R20, via=('pts', [(104.2, 44)]))
d.wire('F1.2', 'SW.1', '+', R20)
d.wire('SW.2', 'K1.85', '+', R20 + ' (소켓 선 85)', via=('pts', [(162, 38), (162, 54), (114, 54), (114, 68)]))
d.wire('K1.86', 'BN', '-', B20 + ' (소켓 선 86)', via=166)
ALL['w_01'] = d.save('w_01.png', [
    '배터리 선은 맨 마지막에 꽂는다. 납땜하는 동안 XT90 은 빼 둔다.',
    'XT90 암(J1)의 + 납땜컵에 12 AWG 빨강, - 에 12 AWG 검정을 납땜하고 열수축을 씌운다(선 3·6). XT90 의 + 는 모서리가 깎인 쪽이다.',
    '빨강을 AGU 주 퓨즈 홀더 1 에, 홀더 2 에서 주 릴레이 소켓의 30 번 선으로(선 3·4). 87 번 선은 + 줄로(선 5).',
    '홀더 2 에서 20 AWG 를 갈라 날 퓨즈 5 A → 전원 스위치 단자 1 → 단자 2 → 릴레이 85 번 선(선 7~9). 86 번 선은 - 줄(선 10).',
    '릴레이 소켓 선의 색과 번호는 선에 붙은 번호표로 확인한다.',
    '확인: 퓨즈를 뺀 채 J1 을 꽂아 홀더 1 이 12.8~13.4 V 인지 잰다. 퓨즈를 넣고 스위치를 켜면 딸깍 소리와 함께 87 번도 같은 전압.'],
    '배터리를 꽂은 채로 납땜하지 않는다. + 와 - 를 바꿔 꽂으면 모든 보드가 탄다.',
    [('배터리', 1), ('XT90 암', 1), ('AGU 퓨즈 홀더 + 40 A', 1), ('JD1912 릴레이 + 소켓', 1), ('날 퓨즈 홀더 + 5 A', 1), ('전원 스위치', 1), ('12 AWG 빨강·검정', '약 0.6 m씩'), ('20 AWG 빨강·검정', '약 0.8 m씩'), ('열수축 튜브', '납땜 자리마다')])

# ================= 2. 갈래 셋 =================
d = D('배선 2. + 줄 → 12 V 정전압기 · 5 V 강압기 · 모터 릴레이(비상 정지)', '갈래마다 날 퓨즈 하나. RCNUN 변환기는 선 4가닥이 나와 있고 출력 전압이 고정이다(돌리는 나사 없음).')
d.join('BP', 8, 60, '+ 줄'); d.join('BN', 8, 14, '- 줄')
d.two('F2', 30, 76, '날 퓨즈 25 A', '1', '2', fc='#fff4cc'); d.potted('V12', 72, 66, '12 V 정전압기', '입력 8~40 V, 20 A', side='L')
d.two('F3', 30, 50, '날 퓨즈 7.5 A', '1', '2', fc='#fff4cc'); d.potted('V5', 72, 40, '5 V 강압기', '입력 12/24 V, 10 A', side='L')
d.jd1912('K2', 66, 8, '모터 릴레이 JD1912')
d.names['ES'] = '비상 정지 LA36M'
d.box(30, 22, 20, 12, '#c62828', None); d.note(40, 30, '비상 정지 LA36M', ha='center', color='white', fontsize=8, weight='bold'); d.note(40, 26, '1NC(뒤 나사 2개)', ha='center', color='white', fontsize=7)
d.pin('ES.1', 30, 25, 'NC', 'L', shape='o', size=2); d.pin('ES.2', 50, 25, 'NC', 'R', shape='o', size=2)
d.join('MP', 120, 14, '모터 + 줄 → 배선 3')
d.note(96, 72, '노랑·검정 출력 → 배선 7', fontsize=9); d.note(96, 46, '노랑·검정 출력 → 배선 7', fontsize=9)
d.wire('BP', 'F2.1', '+', R16, via=20); d.wire('F2.2', 'V12.IN+', '+', R16, via=52)
d.wire('BN', 'V12.IN-', '-', B16, via=('pts', [(12, 14), (12, 36), (56, 36), (56, 78.4)]))
d.wire('BP', 'F3.1', '+', R16, via=22); d.wire('F3.2', 'V5.IN+', '+', R16, via=52)
d.wire('BN', 'V5.IN-', '-', B16, via=('pts', [(12, 14), (12, 36), (56, 36), (56, 52.4)]))
d.wire('BP', 'K2.30', '+', R12, via=('xy', 16, 4))
d.wire('BP', 'ES.1', '+', R20 + ' (체인으로 기둥 머리)', via=24)
d.wire('ES.2', 'K2.85', '+', R20 + ' (소켓 선 85)', via=58)
d.wire('K2.86', 'BN', '-', B20 + ' (소켓 선 86)', via=('y', 2))
d.wire('K2.87', 'MP', '+', R12 + ' (소켓 선 87)', via=('y', 34))
ALL['w_02'] = d.save('w_02.png', [
    '12 V 정전압기와 5 V 강압기를 전장판에 M3 x 8 로 단다. 몸통 귀의 구멍을 쓴다.',
    '+ 줄 → 날 퓨즈 25 A → 12 V 정전압기 빨강(입력+), - 줄 → 검정(입력-)(선 1~3). 입력 검정과 출력 검정은 속에서 이어져 있으니 둘 중 아무거나 입력에 쓰고 하나는 출력에 쓴다.',
    '+ 줄 → 날 퓨즈 7.5 A → 5 V 강압기 빨강, - 줄 → 검정(선 4~6).',
    '+ 줄 → 모터 릴레이 30 번 선(선 7). 87 번 선이 모터 + 줄이다(선 11).',
    '20 AWG 두 가닥을 케이블 체인 옆으로 기둥 머리까지 올려 비상 정지 버튼 뒤의 NC 나사 둘에 묶는다. 하나는 + 줄, 하나는 릴레이 85 번(선 8·9). 86 번은 - 줄(선 10).',
    '확인: 노랑 선(출력+)을 아무 데도 잇지 않은 채 전원을 켜고 12 V 정전압기 노랑-검정이 11.8~12.3 V, 5 V 강압기가 5.0~5.3 V 인지 잰다. 비상 정지를 누르면 모터 릴레이가 떨어진다.'],
    '12 V 정전압기 출력이 12.6 V 를 넘으면 서보가 상한다. 출력 선을 잇기 전에 반드시 잰다(조정 나사가 없으니 넘으면 다른 변환기로 바꾼다).',
    [('12 V 20 A 정전압기', 1), ('5 V 10 A 강압기', 1), ('JD1912 릴레이 + 소켓', 1), ('비상 정지 버튼 LA36M', 1), ('날 퓨즈 홀더 + 25 A·7.5 A', '각 1'), ('16 AWG 빨강·검정', '약 0.6 m씩'), ('12 AWG 빨강', '약 0.3 m'), ('20 AWG 빨강·검정', '약 1.6 m씩(기둥 머리까지)')])

# ================= 3. 모터 전원 =================
d = D('배선 3. 모터 + 줄 → ODESC 전원 · 제동 저항 · 24 V 승압기 → SERVO42D · 제동 릴레이 코일', '비상 정지를 누르면 이 그림의 부품이 모두 전원을 잃고, 제동 릴레이가 떨어져 바퀴를 세운다(배선 4).')
d.join('MP', 6, 56, '모터 + 줄'); d.join('BN', 6, 14, '- 줄')
d.odesc('OD', 30, 46)
d.two('RB', 82, 90, '제동 저항 2 옴 50 W', '선 1', '선 2', fc='#e0c060', w=22, h=6)
d.two('F4', 20, 26, '날 퓨즈 7.5 A', '1', '2', fc='#fff4cc')
d.potted('UP', 50, 8, '24 V 승압기', '입력 12 V, 5 A')
d.servo42d('MK', 120, 2)
d.ly4('K3', 166, 46)
d.wire('MP', 'OD.V+', '+', R12 + ' (상자의 토막)', via=20)
d.wire('BN', 'OD.V-', '-', B12 + ' (상자의 토막)', via=22)
d.wire('OD.R1', 'RB.1', 'o', '저항에 달린 선', via=('y', 93))
d.wire('OD.R2', 'RB.2', 'o', '저항에 달린 선', via=('pts', [(90, 88.5), (108, 88.5), (108, 93)]))
d.wire('MP', 'F4.1', '+', R16, via=14)
d.wire('F4.2', 'UP.IN+', '+', R16, via=('pts', [(44, 30), (44, 4), (86, 4), (86, 25)]))
d.wire('BN', 'UP.IN-', '-', B16, via=('pts', [(10, 14), (10, 2), (88, 2), (88, 20.4)]))
d.wire('UP.OUT+', 'MK.V+', 'y', R16 + ' (체인으로)', via=('pts', [(96, 11.2), (96, 42), (160, 42), (160, 31)]))
d.wire('UP.OUT-', 'MK.GND2', '-', B16 + ' (체인으로)', via=('pts', [(92, 15.8), (92, 43.5), (162, 43.5), (162, 26.5)]))
d.wire('MP', 'K3.13', '+', R20, via=('pts', [(8, 98), (163.8, 98)]))
d.wire('BN', 'K3.14', '-', B20, via=('pts', [(4, 14), (4, 0.5), (199, 0.5), (199, 84)]))
ALL['w_03'] = d.save('w_03.png', [
    'ODESC 의 DC + 와 DC - 에 상자에 든 12 AWG 토막을 물리고 모터 + 줄, - 줄에 납땜한다(선 1·2).',
    '제동 저항을 ODESC 위 가운데의 AUX 나사 둘에 물린다(선 3·4). 저항은 뜨거워지므로 전장판에서 띄워 다른 선에 닿지 않게 단다.',
    '모터 + 줄 → 날 퓨즈 7.5 A → 24 V 승압기 빨강, - 줄 → 검정(선 5~7).',
    '승압기 노랑(출력+)을 SERVO42D 오른쪽 V+, 검정(출력-)을 그 밑 GND 에 16 AWG 로(선 8·9). 케이블 체인을 지난다.',
    'LY4NJ 소켓 13 번에 모터 + 줄, 14 번에 - 줄(선 10·11).',
    '확인: 전원을 켜면 LY4NJ 가 딸깍 붙고, 비상 정지를 누르면 떨어진다. SERVO42D 화면이 켜진다.'],
    'ODESC 는 + 와 - 를 바꾸면 바로 탄다. 처음 켤 때는 전원 장치(30 V 5 A)를 13 V, 전류 제한 1 A 로 두고 먼저 켜 본다.',
    [('ODESC 3.6', 1), ('제동 저항(ODESC 상자)', 1), ('24 V 5 A 승압기', 1), ('SERVO42D', 1), ('LY4NJ 릴레이 + 소켓', 1), ('날 퓨즈 홀더 + 7.5 A', 1), ('16 AWG 빨강·검정', '약 1.2 m씩'), ('20 AWG 빨강·검정', '약 0.4 m씩')])

# ================= 4. 모터 굵은 선 + 제동 릴레이 =================
d = D('배선 4. 허브 모터 굵은 선 3가닥 ↔ 제동 릴레이 LY4NJ ↔ ODESC 모터 단자', '전원이 있으면 모터 선 셋이 ODESC 에 이어진다. 전원이 없으면 접점이 떨어져 U·V 가 W 에 붙고, 세 선이 모두 이어져 바퀴가 무겁게 선다.')
for k, yy, nm in (('ML', 72, '왼쪽 허브 모터'), ('MR', 36, '오른쪽 허브 모터')):
    d.names[k] = nm
    d.ax.add_patch(Circle((14, yy), 9, fc='#333', ec='#000', zorder=1)); d.ax.add_patch(Circle((14, yy), 5.5, fc='#c8c8c8', ec='#000', zorder=1))
    d.note(14, yy - 12, nm, ha='center', fontsize=9, weight='bold')
    for i, (t, c, lab) in enumerate([('U', 'y', '노랑 U'), ('V', 'g', '초록 V'), ('W', 'b', '파랑 W')]):
        d.lead(f'{k}.{t}', 20, yy + 4 - i * 4, 30, yy + 4 - i * 4, c, lab, 'R')
d.ly4('K3', 58, 42)
d.odesc('OD', 76, 0)
# K3 핀 x: 1·5·9 = 62.5, 2·6·10 = 69.5, 3·7·11 = 76.5, 4·8·12 = 83.5 / 줄 y: NC 50, COM 60, NO 70
cx = {1: 62.5, 2: 69.5, 3: 76.5, 4: 83.5}
d.wire('ML.U', 'K3.9', 'y', '12 AWG(ODESC 상자 토막)', via=('pts', [(38, 76), (38, 62.6), (cx[1], 62.6)]))
d.wire('ML.V', 'K3.10', 'g', '12 AWG', via=('pts', [(40, 72), (40, 64), (cx[2], 64)]))
d.wire('ML.W', 'K3.1', 'b', '12 AWG', via=('pts', [(46, 68), (46, 40.5), (cx[1], 40.5)]))
d.wire('ML.W', 'K3.2', 'b', '12 AWG', via=('pts', [(46, 68), (46, 39), (cx[2], 39)]))
d.wire('ML.W', 'OD.M0C', 'b', '12 AWG', via=('pts', [(46, 68), (46, 98.5), (180, 98.5)]))
d.wire('K3.5', 'OD.M0A', 'y', '12 AWG', via=('pts', [(cx[1], 90.5), (166, 90.5)]))
d.wire('K3.6', 'OD.M0B', 'g', '12 AWG', via=('pts', [(cx[2], 92), (173, 92)]))
d.wire('MR.U', 'K3.11', 'y', '12 AWG', via=('pts', [(42, 40), (42, 65.4), (cx[3], 65.4)]))
d.wire('MR.V', 'K3.12', 'g', '12 AWG', via=('pts', [(44, 36), (44, 66.8), (cx[4], 66.8)]))
d.wire('MR.W', 'K3.3', 'b', '12 AWG', via=('pts', [(50, 32), (50, 37.5), (cx[3], 37.5)]))
d.wire('MR.W', 'K3.4', 'b', '12 AWG', via=('pts', [(50, 32), (50, 36.6), (cx[4], 36.6)]))
d.wire('MR.W', 'OD.M1C', 'b', '12 AWG', via=('pts', [(50, 32), (50, 97), (104, 97)]))
d.wire('K3.7', 'OD.M1A', 'y', '12 AWG', via=('pts', [(cx[3], 93.5), (90, 93.5)]))
d.wire('K3.8', 'OD.M1B', 'g', '12 AWG', via=('pts', [(cx[4], 95), (97, 95)]))
ALL['w_04'] = d.save('w_04.png', [
    '모터 굵은 선 셋의 총알 단자를 잘라 낸다. 사진 기준 노랑 = U, 초록 = V, 파랑 = W 로 두 모터를 같게 한다.',
    'U 는 COM(왼쪽 9, 오른쪽 11), V 는 다음 COM(10, 12)에 물린다(선 1·2, 8·9).',
    'W 는 셋으로 갈라 같은 쪽 NC 두 곳(1·2 / 3·4)과 ODESC 의 C 단자로(선 3~5, 10~12).',
    'NO(5·6 / 7·8)에서 ODESC 의 A·B 로(선 6·7, 13·14). 왼쪽 모터 = M0, 오른쪽 = M1.',
    '확인(전원 없음): 멀티미터 저항 칸으로 왼쪽 모터 U-W, V-W 가 0 옴 가까이. 바퀴를 손으로 돌리면 무겁다.',
    '확인(전원 켬): 릴레이가 붙은 뒤 U-W 가 끊기고 ODESC M0 A - 모터 U 가 0 옴.'],
    '세 선의 순서가 바뀌어도 타지는 않는다. 그 대신 첫 전원 넣기의 ODESC 보정을 꼭 다시 한다.',
    [('허브 모터', 2), ('LY4NJ 소켓(배선 3에서 단 것)', 1), ('ODESC 상자의 12 AWG 토막', '9가닥 + 12 AWG 전선'), ('열수축 튜브', '자른 자리마다')])

# ================= 5. 홀 센서 =================
d = D('배선 5. 허브 모터 홀 센서 5핀 → ODESC 엔코더 머리핀(12핀)', '가는 선 5가닥: 5 V, GND, 홀 신호 셋. 색별 역할은 판매 글에 없다. 순서 1 로 확인한 뒤 잇는다.')
for k, yy, nm in (('HL', 70, '왼쪽 모터 홀 5핀'), ('HR', 30, '오른쪽 모터 홀 5핀')):
    d.names[k] = nm
    d.box(6, yy - 10, 18, 22, '#eee', None); d.note(15, yy + 13, nm, ha='center', fontsize=9, weight='bold')
    for i, (t, c, lab) in enumerate([('5V', '+', '빨강(5 V?)'), ('GND', '-', '검정(GND?)'), ('HA', 'y', '노랑 홀'), ('HB', 'g', '초록 홀'), ('HC', 'b', '파랑 홀')]):
        d.lead(f'{k}.{t}', 24, yy + 9 - i * 4.5, 34, yy + 9 - i * 4.5, c, lab, 'R')
d.odesc('OD', 70, 46)
# 엔코더 머리핀: E1 3.3V, E2 5V, E3 M1_A, E4 M1_B, E5 M1_Z, E6 GND, E7 3.3V, E8 5V, E9 M0_A, E10 M0_B, E11 M0_Z, E12 GND
d.wire('HL.5V', 'OD.E8', '+', '모터 선 + 20 AWG', via=('pts', [(36.0, 79.0), (36.0, 99.0), (198.0, 99.0), (198.0, 36.0), (d.P['OD.E8'][0], 36.0)]))
d.wire('HL.GND', 'OD.E12', '-', '모터 선 + 20 AWG', via=('pts', [(37.5, 74.5), (37.5, 93.0), (192.0, 93.0), (192.0, 42.0), (d.P['OD.E12'][0], 42.0)]))
d.wire('HL.HA', 'OD.E9', 'y', '모터 선 + 20 AWG', via=('pts', [(39.0, 70.0), (39.0, 97.5), (196.5, 97.5), (196.5, 37.5), (d.P['OD.E9'][0], 37.5)]))
d.wire('HL.HB', 'OD.E10', 'g', '모터 선 + 20 AWG', via=('pts', [(40.5, 65.5), (40.5, 96.0), (195.0, 96.0), (195.0, 39.0), (d.P['OD.E10'][0], 39.0)]))
d.wire('HL.HC', 'OD.E11', 'b', '모터 선 + 20 AWG', via=('pts', [(42.0, 61.0), (42.0, 94.5), (193.5, 94.5), (193.5, 40.5), (d.P['OD.E11'][0], 40.5)]))
d.wire('HR.5V', 'OD.E2', '+', '모터 선 + 20 AWG', via=('pts', [(44.0, 39.0), (44.0, 26.0), (d.P['OD.E2'][0], 26.0)]))
d.wire('HR.GND', 'OD.E6', '-', '모터 선 + 20 AWG', via=('pts', [(45.5, 34.5), (45.5, 20.0), (d.P['OD.E6'][0], 20.0)]))
d.wire('HR.HA', 'OD.E3', 'y', '모터 선 + 20 AWG', via=('pts', [(47.0, 30.0), (47.0, 24.5), (d.P['OD.E3'][0], 24.5)]))
d.wire('HR.HB', 'OD.E4', 'g', '모터 선 + 20 AWG', via=('pts', [(48.5, 25.5), (48.5, 23.0), (d.P['OD.E4'][0], 23.0)]))
d.wire('HR.HC', 'OD.E5', 'b', '모터 선 + 20 AWG', via=('pts', [(50.0, 21.0), (50.0, 21.5), (d.P['OD.E5'][0], 21.5)]))
ALL['w_05'] = d.save('w_05.png', [
    '역할 확인: 5핀 커넥터를 자르기 전에 전원 장치를 5 V, 전류 제한 0.1 A 로 두고 빨강(+)·검정(-)에 넣는다. 바퀴를 천천히 돌리며 나머지 셋을 재서 0 V 와 5 V 를 오가면 홀 선이 맞다. 전류가 제한에 걸리면 바로 끄고 빨강·검정을 바꿔 본다.',
    '커넥터를 잘라 20 AWG 로 늘이고 ODESC 엔코더 머리핀(오른쪽 아래 12핀)에 암 점퍼로 꽂는다. 왼쪽 모터 = M0 쪽 6핀(선 1~5), 오른쪽 = M1 쪽 6핀(선 6~10).',
    '홀 셋의 순서는 아무렇게나 꽂아도 첫 보정에서 ODESC 가 찾는다.',
    '확인: odrivetool 에서 바퀴를 손으로 돌리면 axis0.encoder.shadow_count 가 바뀐다.'],
    '5 V 와 GND 를 바꾸면 홀 센서가 탄다. 3.3V 핀에 물리지 않는다. ODrive 안내는 홀 신호마다 GND 사이에 22 nF 콘덴서를 권하지만 사지 않았다. 보정이 튀면 그때 단다.',
    [('허브 모터 홀 선', '2 묶음'), ('20 AWG 전선', '약 0.5 m x 10'), ('암 점퍼 끝(가진 것)', 10)])

# ================= 6. 승강 =================
d = D('배선 6. SERVO42D: 스테퍼 4선 · 아래 끝 스위치 · RS485 / 위 끝 스위치 → 라즈베리파이', 'SERVO42D 의 끝 스위치 입력(IN)은 하나라 아래 끝 스위치(원점)를 물린다. 위 끝 스위치는 라즈베리파이 GPIO17 로 읽어 멈춘다.')
d.names.update({'ST': '스테퍼 NEMA17', 'LS': '아래 끝 스위치', 'US': '위 끝 스위치', 'RS': 'USB-RS485'})
d.box(4, 54, 22, 22, '#555', None); d.note(15, 65, '스테퍼\nNEMA17', ha='center', color='white', fontsize=9, weight='bold')
for i, (t, c, lab) in enumerate([('A+', '+', '빨강 A+'), ('A-', '-', '검정 A-'), ('B+', 'b', '파랑 B+'), ('B-', 'g', '초록 B-')]):
    d.lead(f'ST.{t}', 26, 72 - i * 4.5, 34, 72 - i * 4.5, c, lab, 'R')
d.servo42d('MK', 56, 40)
for k, x, y, nm, dd in (('LS', 4, 20, '아래 끝 스위치', 'B'), ('US', 96, 6, '위 끝 스위치', 'T')):
    d.box(x, y, 20, 10, '#2d2d2d', None); d.note(x + 10, y + (7 if dd == 'B' else 3), nm, ha='center', color='white', fontsize=8, weight='bold')
    d.note(x + 10, y + (3.2 if dd == 'B' else 6.6), '몸통 글자 C·NO·NC 확인', ha='center', color='#ffd84d', fontsize=6.5)
    for i, t in enumerate(['C', 'NO', 'NC']): d.pin(f'{k}.{t}', x + 4 + i * 6, y + (0 if dd == 'B' else 10), t, dd, size=1.8)
d.box(104, 66, 24, 9, '#1a1a1a', None); d.note(116, 70.5, 'USB-RS485 (CH340)', ha='center', color='white', fontsize=8, weight='bold')
d.pin('RS.A', 104, 72.5, 'A+', 'L', shape='o', size=2); d.pin('RS.B', 104, 68.5, 'B-', 'L', shape='o', size=2); d.pin('RS.U', 128, 70.5, 'USB-A', 'R', size=2)
d.pi5('PI', 124, 2)
d.wire('ST.A+', 'MK.A+', '+', '모터 선(꽂음/물림)', via=('y', 84))
d.wire('ST.A-', 'MK.A-', '-', '모터 선', via=('y', 82))
d.wire('ST.B+', 'MK.B+', 'b', '모터 선', via=('y', 80))
d.wire('ST.B-', 'MK.B-', 'g', '모터 선', via=('y', 78))
d.wire('LS.C', 'MK.GND', '-', B20, via=('pts', [(8, 14), (46, 14), (46, 62.5)]))
d.wire('LS.NO', 'MK.IN', 'b', '20 AWG', via=('pts', [(14, 12), (48, 12), (48, 58)]))
d.wire('MK.485A', 'RS.A', 'b', '20 AWG 두 가닥 꼬아서(체인으로)', via=('pts', [(62, 35), (99, 35), (99, 72.5)]))
d.wire('MK.485B', 'RS.B', 'p', '20 AWG 두 가닥 꼬아서(체인으로)', via=('pts', [(66, 33), (97, 33), (97, 68.5)]))
d.wire('RS.U', 'PI.U3', 'w', '꽂음(USB2 위)', via=('pts', [(199, 70.5), (199, 22)]))
d.wire('US.C', 'PI.9', '-', B20 + ' + 암 점퍼', via=('pts', [(100, 42)]))
d.wire('US.NO', 'PI.11', 'b', '20 AWG + 암 점퍼', via=('pts', [(106, 39.5)]))
ALL['w_06'] = d.save('w_06.png', [
    '스테퍼 4선을 SERVO42D 위 단자에: 빨강 A+, 검정 A-, 파랑 B+, 초록 B-(판매 그림)(선 1~4).',
    '아래 끝 스위치 C 를 SERVO42D 왼쪽 GND, NO 를 IN 에(선 5·6). 보드 메뉴에서 원점 잡기 입력을 켠다.',
    'SERVO42D 의 485 A·B 를 꼬은 20 AWG 두 가닥으로 변환기 A+·B- 에(선 7·8). 판의 글자를 보고 꽂는다.',
    '변환기를 라즈베리파이 USB2 위 구멍에 꽂는다(선 9).',
    '위 끝 스위치 C 를 파이 9번 핀(GND), NO 를 11번 핀(GPIO17)에(선 10·11). 프로그램에서 내부 풀업을 켜고, 0 이 되면 멈춘다.',
    '확인: 스위치를 손으로 누를 때 SERVO42D 화면과 파이(gpioget gpiochip0 17)에서 값이 바뀐다.'],
    'SERVO42D 의 485 단자 자리는 판매 그림에서 읽지 못했다(CAN 판 그림 기준 자리). 꽂기 전에 판 글자를 확인한다.',
    [('SERVO42D(배선 3)', 1), ('끝 스위치', 2), ('USB-RS485 변환기', 1), ('20 AWG 전선', '약 1 m x 2 + 0.6 m x 2'), ('암 점퍼 끝(가진 것)', 2)])

# ================= 7. 서보·컴퓨터 =================
d = D('배선 7. 12 V → 서보 보드 2장 · 5 V → 라즈베리파이 · USB · 관성 센서', '서보 보드 = Waveshare Bus Servo Adapter (A). 점퍼는 둘 다 B(USB-서보). 끄덕임 서보는 왼팔 보드의 서보 2 단자에 잇는다.')
d.potted('V12', 2, 66, '12 V 정전압기', '(배선 2)')
d.potted('V5', 2, 2, '5 V 강압기', '(배선 2)')
d.servo_adapter('SL', 46, 56, '서보 보드 왼팔'); d.servo_adapter('SR', 46, 8, '서보 보드 오른팔')
d.names.update({'NOD': '끄덕임 서보', 'ARML': '왼팔 첫 서보', 'ARMR': '오른팔 첫 서보', 'HUB': 'USB 허브', 'CAM': 'D435', 'IMU': 'ICM-42688-P'})
for k, x, y, nm in (('ARML', 45, 92, '왼팔 1번 서보'), ('NOD', 58, 92, '끄덕임 서보'), ('ARMR', 45, 44, '오른팔 1번 서보')):
    d.box(x, y, 10, 3.5, '#333', None); d.note(x + 5, y + 5.5, nm, ha='center', fontsize=7.5)
    d.pin(f'{k}.S', x + 5, y, '3핀', 'B', size=1.6)
d.box(100, 62, 22, 20, '#222', None); d.note(111, 74, 'USB 3 허브\nNEXT 704U3', ha='center', color='white', fontsize=8.5, weight='bold')
for i in range(4): d.pin(f'HUB.{i + 1}', 100, 79 - i * 4.5, f'{i + 1}번', 'L', size=1.8)
d.pin('HUB.UP', 122, 70, '허브 선', 'R', size=1.8); d.pin('HUB.DC', 122, 65, 'DC 잭(비움)', 'R', size=1.8)
d.box(100, 88, 18, 7, '#555', None); d.note(110, 91.5, 'D435', ha='center', color='white', fontsize=9, weight='bold'); d.pin('CAM.U', 100, 91.5, 'USB-C', 'L', size=1.8)
d.pi5('PI', 126, 2)
d.box(130, 76, 18, 16, '#4b2a6b', None); d.note(139, 87, 'ICM-42688-P', ha='center', color='white', fontsize=7.5, weight='bold')
d.note(139, 83, '나머지 핀은\n실크 확인', ha='center', color='#ffd84d', fontsize=6.5, va='center')
for i, t in enumerate(['VCC', 'GND', 'SCL', 'SDA']): d.pin(f'IMU.{t}', 133 + i * 3.8, 76, t, 'B', size=1.5, fs=6)
d.wire('V12.OUT+', 'SL.DC+', 'y', R16, via=('pts', [(38, 69.2), (38, 52), (63, 52)]))
d.wire('V12.OUT-', 'SL.DC-', '-', B16, via=('pts', [(40, 73.8), (40, 50.5), (68, 50.5)]))
d.wire('V12.OUT+', 'SR.DC+', 'y', R16, via=('pts', [(38, 69.2), (38, 4), (63, 4)]))
d.wire('V12.OUT-', 'SR.DC-', '-', B16, via=('pts', [(40, 73.8), (40, 2.6), (68, 2.6)]))
d.wire('SL.S1D', 'ARML.S', 'b', '서보 3핀 선(SO-101 그대로)', via=('pts', [(50, 89)]))
d.wire('SL.S2D', 'NOD.S', 'b', '서보 3핀 선(서보에 든 것)', via=('pts', [(62, 89)]))
d.wire('SR.S1D', 'ARMR.S', 'b', '서보 3핀 선(SO-101 그대로)', via=('pts', [(50, 41)]))
d.wire('SL.USB', 'HUB.1', 'w', 'USB-C 선(보드에 든 것)', via=('pts', [(90, 53.8), (90, 79)]))
d.wire('SR.USB', 'HUB.2', 'w', 'USB-C 선(보드에 든 것)', via=('pts', [(86, 5.8), (86, 74.5)]))
d.wire('CAM.U', 'HUB.3', 'w', 'D435 USB 선', via=('pts', [(94, 91.5), (94, 70)]))
d.wire('HUB.UP', 'PI.U1', 'w', '허브 선 + USB 연장 1 m(체인으로)', via=('pts', [(124.2, 70), (124.2, 60), (200, 60), (200, 36)]))
d.wire('V5.OUT+', 'PI.2', 'y', R20 + ' + 암 점퍼', via=('pts', [(34.2, 0.6), (176, 0.6), (176, 54)]))
d.wire('V5.OUT+', 'PI.4', 'y', R20 + ' + 암 점퍼', via=('pts', [(34.2, 0.6), (176, 0.6), (176, 51.5)]))
d.wire('V5.OUT-', 'PI.6', '-', B20 + ' + 암 점퍼', via=('pts', [(35.8, 9.8), (35.8, 1.8), (178, 1.8), (178, 49)]))
d.wire('V5.OUT-', 'PI.14', '-', B20 + ' + 암 점퍼', via=('pts', [(35.8, 9.8), (35.8, 1.8), (178, 1.8), (178, 39)]))
d.wire('PI.1', 'IMU.VCC', '+', '암-암 점퍼', via=('pts', [(129, 54), (129, 70), (133, 70)]))
d.wire('PI.3', 'IMU.SDA', 'b', '암-암 점퍼', via=('pts', [(128, 51.5), (128, 72.5), (144.4, 72.5)]))
d.wire('PI.5', 'IMU.SCL', 'p', '암-암 점퍼', via=('pts', [(127, 49), (127, 71.3), (140.6, 71.3)]))
d.wire('PI.39', 'IMU.GND', '-', '암-암 점퍼', via=('pts', [(130.5, 6.5), (130.5, 69), (136.8, 69)]))
ALL['w_07'] = d.save('w_07.png', [
    '12 V 정전압기 노랑(출력+)과 검정(출력-)에서 16 AWG 를 두 쌍으로 갈라 서보 보드 두 장 아래의 DC+·DC- 나사에(선 1~4). 이동부까지는 케이블 체인을 지난다. DC 잭은 쓰지 않는다.',
    '두 보드의 노란 점퍼를 B 로. 팔 서보는 SO-101 처럼 1번 서보부터 이어 간다. 끄덕임 서보는 왼팔 보드의 둘째 서보 단자에(선 5~7).',
    '두 보드의 USB-C 와 D435 를 USB 허브에, 허브 선은 연장 선에 이어 체인을 지나 파이 USB3 위 구멍에(선 8~11).',
    '5 V 강압기 노랑을 둘로 갈라 파이 2번·4번(5V), 검정을 6번·14번(GND)에 암 점퍼로(선 12~15). /boot/firmware/config.txt 에 usb_max_current_enable=1.',
    '관성 센서: 파이 1번(3V3) → VCC, 39번(GND) → GND, 5번(SCL) → SCL, 3번(SDA) → SDA(선 16~19). sudo dtparam i2c_arm=on.',
    '확인: lsusb 에 D435·서보 보드 2장(CH343)·RS485(CH340) 가 보이고, i2cdetect -y 1 에 0x68 또는 0x69.'],
    '파이 5V 핀에는 5.3 V 넘게 넣지 않는다. 강압기 출력을 먼저 잰다. 관성 센서는 3.3 V(1번 핀)에, 5 V 에 물리지 않는다.',
    [('서보 보드', 2), ('USB 3 허브', 1), ('USB 연장 선 1 m', 1), ('D435', 1), ('관성 센서', 1), ('16 AWG 빨강·검정', '약 1.5 m씩'), ('20 AWG 빨강·검정', '약 0.4 m씩'), ('암 점퍼(가진 것)', 8)])

# ================= 8. 충전 =================
d = D('배선 8. 충전대 → 범퍼 접점 볼트 → 이상 다이오드 → 퓨즈 10 A → 배터리 선 B', '충전대 볼트는 로봇이 밀어 넣어 마이크로 스위치가 눌려야 전기가 들어온다. 이상 다이오드(XL74610, 단자 둘)는 배터리 전기가 범퍼 볼트로 거꾸로 나오는 것을 막는다.')
d.note(4, 88, '충전대(벽)', fontsize=13, weight='bold'); d.note(92, 88, '로봇', fontsize=13, weight='bold')
d.ax.plot([84, 84], [0, 90], color='#999', ls=':', lw=1.5)
d.names.update({'CH': '충전기 14.6 V', 'MS': '마이크로 스위치 V-156', 'DL': '충전대 왼쪽 볼트', 'DR': '충전대 오른쪽 볼트', 'RL': '범퍼 왼쪽 볼트', 'RR': '범퍼 오른쪽 볼트', 'ID': '이상 다이오드 XL74610', 'J2': 'XT90 J2(수)', 'BAT': '배터리 선 B'})
d.box(4, 54, 22, 16, '#333', None); d.note(15, 64, '충전기\n14.6 V 5 A', ha='center', color='white', fontsize=9, weight='bold')
d.lead('CH.+', 26, 66, 34, 66, '+', '+ (플러그 잘라 냄)', 'R'); d.lead('CH.-', 26, 58, 34, 58, '-', '-', 'R')
d.box(40, 70, 20, 10, '#2d2d2d', None); d.note(50, 77, 'V-156 마이크로 스위치', ha='center', color='white', fontsize=7.5, weight='bold'); d.note(50, 73, '몸통 글자 C·NO·NC 확인', ha='center', color='#ffd84d', fontsize=6.5)
for i, t in enumerate(['C', 'NO', 'NC']): d.pin(f'MS.{t}', 44 + i * 6, 70, t, 'B', size=1.8)
for k, x, y, nm in (('DL', 66, 40, '왼쪽 볼트'), ('DR', 66, 16, '오른쪽 볼트'), ('RL', 92, 40, '범퍼 왼쪽 볼트'), ('RR', 92, 16, '범퍼 오른쪽 볼트')):
    d.box(x, y, 14, 8, '#c9a227', None); d.note(x + 7, y + 10, nm, ha='center', fontsize=8, weight='bold')
    if k[0] == 'D': d.pin(f'{k}.T', x, y + 4, '꼬리', 'L', shape='o', size=2, lab_kw={'color': '#000'}); d.pin(f'{k}.H', x + 14, y + 4, '머리', 'R', shape='o', size=2, lab_kw={'color': '#000'})
    else: d.pin(f'{k}.H', x, y + 4, '머리', 'L', shape='o', size=2, lab_kw={'color': '#000'}); d.pin(f'{k}.T', x + 14, y + 4, '꼬리(고리 단자)', 'R', shape='o', size=2, lab_kw={'color': '#000'})
d.box(118, 50, 16, 8, '#151515', None); d.note(126, 60, '이상 다이오드 XL74610', ha='center', fontsize=8, weight='bold'); d.note(126, 54, '▶ 화살표 방향', ha='center', color='white', fontsize=7.5)
d.pin('ID.IN', 118, 54, '들어옴(화살표 꼬리)', 'L', size=2, lab_kw={'color': '#000'}); d.pin('ID.OUT', 134, 54, '나감(화살표 머리)', 'R', size=2, lab_kw={'color': '#000'})
d.two('F5', 146, 50, '날 퓨즈 10 A', '1', '2', fc='#fff4cc')
d.box(170, 30, 10, 12, '#f2c200', None); d.note(175, 44, 'XT90 J2(수)', ha='center', fontsize=8.5, weight='bold')
d.pin('J2.+', 170, 38, '+', 'L', shape='o', size=2, lab_kw={'color': '#000'}); d.pin('J2.-', 170, 34, '-', 'L', shape='o', size=2, lab_kw={'color': '#000'})
d.pin('J2.+o', 180, 38, '', 'R', shape='o', size=2); d.pin('J2.-o', 180, 34, '', 'R', shape='o', size=2)
d.box(188, 30, 10, 12, '#2f6fbf', None); d.note(193, 44, '배터리 선 B', ha='center', fontsize=8.5, weight='bold')
d.pin('BAT.+', 188, 38, '+', 'L', shape='o', size=2); d.pin('BAT.-', 188, 34, '-', 'L', shape='o', size=2)
d.wire('CH.+', 'MS.C', '+', R16, via=38)
d.wire('MS.NO', 'DL.T', '+', R16, via=('y', 50))
d.wire('CH.-', 'DR.T', '-', B16, via=40)
d.wire('DL.H', 'RL.H', 'w', '볼트 머리끼리 닿음', dash=True)
d.wire('DR.H', 'RR.H', 'w', '볼트 머리끼리 닿음', dash=True)
d.wire('RL.T', 'ID.IN', '+', R16 + ' + 고리 단자', via=112)
d.wire('ID.OUT', 'F5.1', '+', R16)
d.wire('F5.2', 'J2.+', '+', R16, via=165)
d.wire('RR.T', 'J2.-', '-', B16 + ' + 고리 단자', via=('y', 34))
d.wire('J2.+o', 'BAT.+', '+', '꽂음'); d.wire('J2.-o', 'BAT.-', '-', '꽂음')
ALL['w_08'] = d.save('w_08.png', [
    '충전대: 충전기 플러그를 잘라 + 를 마이크로 스위치 C 에, NO 에서 왼쪽 볼트 꼬리로(선 1·2). - 는 오른쪽 볼트 꼬리로(선 3). 꼬리에는 고리 단자를 끼우고 M5 너트로 조인다.',
    '로봇: 범퍼 왼쪽 볼트 꼬리 → 이상 다이오드 들어옴(화살표 꼬리 쪽 판) → 나감 → 날 퓨즈 10 A → XT90 수(J2) +(선 6~8).',
    '범퍼 오른쪽 볼트 꼬리 → XT90 J2 -(선 9). J2 는 배터리 선 B 에 꽂는다(선 10·11).',
    '확인: 충전대 볼트를 누르지 않으면 볼트 사이 0 V, 누르면 14.6 V. 로봇은 배터리를 꽂아도 범퍼 볼트 사이가 0 V 다(이상 다이오드가 막음).'],
    '배터리 선 B 의 + 와 - 를 먼저 멀티미터로 확인한다. 바꿔 꽂으면 이상 다이오드와 퓨즈가 탄다.',
    [('충전기', 1), ('마이크로 스위치', 1), ('황동 볼트 M5 x 50 + 너트', '4 + 4'), ('이상 다이오드', 1), ('날 퓨즈 홀더 + 10 A', 1), ('XT90 수', 1), ('16 AWG 빨강·검정', '약 0.8 m씩')])

json.dump(ALL, open(os.path.join(OUT, 'wires.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('그림', len(ALL))
