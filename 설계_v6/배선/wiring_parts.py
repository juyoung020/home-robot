# 배선 그림 공용 부품(draw_wiring.py, draw_overall.py 가 씀). 부품마다 판매 그림·데이터시트에 있는 모든 핀을 판 위 실제 자리 그대로 그리고,
# 선은 가닥마다 따로 잇는다. 쓰지 않는 핀은 회색. 자료에서 자리를 못 읽은 것은 그림에 "확인" 이라고 적는다.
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
    def __init__(s, title, sub, size=(20, 15), lim=(200, 100), rect=(0.01, 0.33, 0.98, 0.6), ty=(0.968, 0.945)):
        s.fig = plt.figure(figsize=size, dpi=100)
        s.ax = s.fig.add_axes(list(rect)); s.ax.set_xlim(0, lim[0]); s.ax.set_ylim(0, lim[1]); s.ax.axis('off'); s.ax.set_aspect('equal')
        s.fig.text(0.015, ty[0], title, fontsize=22, weight='bold')
        s.fig.text(0.015, ty[1], sub, fontsize=12, color='#444')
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
        s.box(x, y, w, h, '#1f6b3a'); s.note(x + 56, y + 54.6, '라즈베리파이 5', ha='center', va='center', color='white', fontsize=10, weight='bold')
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
        """MKS SERVO42D RS485 (공식 RS485 설명서 V1.0.9 1.4절). 위: 모터 B- B+ A- A+,
        왼쪽 5핀 나사 단자(위→아래): 5V GND IN A B, 그 밑 점퍼 = RS485 120 옴 종단(1대면 OFF),
        오른쪽 6핀(위→아래): V+ GND COM EN STP DIR."""
        w = h = 36; s.names[k] = 'SERVO42D'
        s.box(x, y, w, h, '#151515'); s.note(x + w / 2, y + h / 2, 'MKS SERVO42D\nRS485', ha='center', va='center', color='white', fontsize=9.5, weight='bold')
        for i, t in enumerate(['B-', 'B+', 'A-', 'A+']): s.pin(f'{k}.{t}', x + 11 + i * 4.5, y + h, t, 'T', shape='o', size=2)
        for i, (t, lab) in enumerate([('5V', '5V'), ('GND', 'GND'), ('IN', 'IN'), ('485A', '485 A'), ('485B', '485 B')]):
            s.pin(f'{k}.{t}', x, y + 29 - i * 4.5, lab, 'L', shape='o', size=2)
        for i, t in enumerate(['V+', 'GND2', 'COM', 'EN', 'STP', 'DIR']): s.pin(f'{k}.{t}', x + w, y + 30.5 - i * 4.5, t.replace('2', ''), 'R', shape='o', size=2)
        s.note(x + 6, y + 3.5, '점퍼 120Ω\nOFF(1대)', fontsize=6.5, ha='center', color='#ffd84d')
        s.note(x + w / 2 + 4, y + 4, 'Menu  Enter  Next', ha='center', color='#ccc', fontsize=7)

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


