# 배터리 연결 그림을 그린다: python draw_battery.py  ->  같은 폴더에 배터리_연결.png
# matplotlib 이 있는 파이썬으로 돌린다(cad 가상환경에는 없다). 글자는 맑은 고딕.
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False
RED, BLK, ORG, BLU, GRY = '#d62828', '#222222', '#e07a00', '#1d5fa8', '#888888'
fig, ax = plt.subplots(figsize=(20.4, 12.8)); ax.set_xlim(0, 204); ax.set_ylim(-4, 124); ax.axis('off')


def box(x, y, w, h, title, sub='', fc='#f4f4f4'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3', fc=fc, ec='#333333', lw=1.4))
    ax.text(x + w / 2, y + h - 2.2, title, ha='center', va='top', fontsize=11.5, weight='bold')
    if sub: ax.text(x + w / 2, y + h - 6.0, sub, ha='center', va='top', fontsize=8.6, color='#333333')


def pin(x, y, num, name, side='r', col='#ffffff'):
    ax.add_patch(Circle((x, y), 1.9, fc=col, ec='#111111', lw=1.3, zorder=5))
    ax.text(x, y, str(num), ha='center', va='center', fontsize=8.8, weight='bold', zorder=6)
    dx, ha = (3.0, 'left') if side == 'r' else (-3.0, 'right')
    if side == 'u': ax.text(x, y + 3.0, name, ha='center', va='bottom', fontsize=8.6)
    elif side == 'd': ax.text(x, y - 3.0, name, ha='center', va='top', fontsize=8.6)
    else: ax.text(x + dx, y, name, ha=ha, va='center', fontsize=8.6)


def wire(pts, col, n, lw=2.6, ls='-', at=None, dy=1.6):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle='round', zorder=3)
    i = len(pts) // 2 - 1 if at is None else at
    mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
    ax.text(mx, my + dy, f'선 {n}', ha='center', va='bottom', fontsize=8.4, color=col, weight='bold',
            bbox=dict(fc='white', ec='none', pad=0.6), zorder=7)


ax.text(102, 122, '배터리 연결 (가정일 로봇 v6)', ha='center', va='top', fontsize=17, weight='bold')
ax.text(102, 117.2, '배터리: 12.8 V 20 Ah 리튬인산철, 32700 셀 12개(4직렬 3병렬), 보호 회로 내장, 선 두 가닥(XT90 수 1 + XT90 암 1)',
        ha='center', va='top', fontsize=10)

# ---- 배터리 ----
box(4, 60, 32, 48, '배터리', '뼈대 밑 가운데에 매닮', fc='#dce9f7')
ax.text(20, 93, '선 A (굵은 쪽)\n로봇 전원', ha='center', va='center', fontsize=9)
ax.text(20, 71, '선 B\n충전', ha='center', va='center', fontsize=9)


def xt90(x, y, title, sub):
    box(x, y, 18, 22, title, sub, fc='#ffe9a8'); pin(x + 11, y + 10, 1, '+', 'l'); pin(x + 11, y + 4, 2, '-', 'l')


xt90(40, 84, 'XT90', '배터리 선 A 끝'); xt90(40, 62, 'XT90', '배터리 선 B 끝')
xt90(62, 84, 'J1  XT90', '로봇 전원 선 끝'); xt90(62, 62, 'J2  XT90', '충전 선 끝')
for y in (94, 88, 72, 66):
    ax.plot([52.9, 71.1], [y, y], color=RED if y in (94, 72) else BLK, lw=2.0, ls=(0, (1, 1.2)), zorder=2)
ax.text(60, 107.2, '꽂음', ha='center', fontsize=8.6, color=GRY); ax.text(60, 59.2, '꽂음', ha='center', fontsize=8.6, color=GRY)

# ---- 주 퓨즈, 주 릴레이, 전원 스위치 ----
box(86, 90, 20, 16, 'F1  주 퓨즈', '40 A', fc='#fde2e2')
pin(90, 94, 1, '', 'd'); pin(102, 94, 2, '', 'd')
box(114, 82, 34, 26, 'K1  주 릴레이', '40 A, 코일 12 V', fc='#e6f4e1')
pin(119, 94, 30, '접점 입력', 'r'); pin(143, 94, 87, '접점 출력', 'l'); pin(119, 87, 86, '코일 +', 'r'); pin(143, 87, 85, '코일 -', 'l')
box(86, 64, 20, 17, 'S1  전원 스위치', '조작판, 지름 20 mm', fc='#eeeeee')
pin(90, 68, 1, '', 'd'); pin(102, 68, 2, '', 'd')

# ---- 전원 줄(버스) ----
ax.plot([156, 156], [66, 108], color=RED, lw=5, zorder=2); ax.text(150, 110, '+ 줄 (12.8 V)', ha='center', fontsize=9.6, color=RED, weight='bold')
ax.plot([164, 164], [66, 108], color=BLK, lw=5, zorder=2); ax.text(176, 113, '- 줄 (GND 공통)', ha='center', fontsize=9.6, color=BLK, weight='bold')
for y, t in ((94, '5 V 10 A 강압 -> 컴퓨터, USB 허브'), (86, '12 V 20 A 정전압 -> 서보 보드'), (78, '모터 릴레이 -> 구동 보드, 24 V 승압'), (71, '(비상 정지는 모터 릴레이만 끊음)')):
    if not t.startswith('('):
        ax.annotate('', xy=(171, y), xytext=(164.6, y), arrowprops=dict(arrowstyle='->', color=GRY, lw=1.4))
    ax.text(172, y, t, ha='left', va='center', fontsize=8.2, color='#333333')

# ---- 충전 쪽 ----
box(86, 42, 20, 16, 'F2  충전 퓨즈', '10 A', fc='#fde2e2')
pin(90, 46, 1, '', 'd'); pin(102, 46, 2, '', 'd')
box(114, 40, 28, 18, 'D1  이상 다이오드', '15 A, 역류 막음', fc='#efe4f7')
pin(119, 45, 'O', '출력 +', 'r'); pin(137, 45, 'I', '입력 +', 'l')
box(150, 36, 22, 22, 'J3  범퍼 접점', '황동 볼트 2개', fc='#ffe9a8')
pin(163, 46, 1, '왼 +', 'l'); pin(163, 40, 2, '오른 -', 'l')
box(180, 36, 18, 22, '충전대', '충전기 14.6 V 5 A\n(리튬인산철용, KC)\n접점 볼트 2개', fc='#dddddd')

# ---- 선 ----
wire([(74.9, 94), (88.1, 94)], RED, 1)
wire([(103.9, 94), (117.1, 94)], RED, 2)
wire([(144.9, 94), (156, 94)], RED, 3)
wire([(74.9, 88), (82, 88), (82, 112), (164, 112), (164, 108)], BLK, 4, at=2)
wire([(110, 94), (110, 85), (83, 85), (83, 68), (88.1, 68)], ORG, 5, lw=1.6, at=1, dy=-4.4)
wire([(103.9, 68), (110, 68), (110, 79), (119, 79), (119, 85.1)], ORG, 6, lw=1.6, at=1)
wire([(143, 85.1), (143, 79), (150, 79), (150, 62), (164, 62), (164, 66)], BLK, 7, lw=1.6, at=2)
wire([(74.9, 72), (80, 72), (80, 46), (88.1, 46)], RED, 8, at=1)
wire([(103.9, 46), (110, 46), (110, 45), (117.1, 45)], RED, 9, at=0)
wire([(138.9, 45), (146, 45), (146, 46), (161.1, 46)], RED, 10, at=0)
wire([(74.9, 66), (77, 66), (77, 32.5), (163, 32.5), (163, 38.1)], BLK, 11, at=2)
ax.plot([110], [94], 'o', color=RED, ms=6, zorder=6)
ax.plot([164.9, 180], [46, 46], color=RED, lw=2.2, ls=(0, (1, 1.2))); ax.plot([164.9, 180], [40, 40], color=BLK, lw=2.2, ls=(0, (1, 1.2)))

# ---- 선 표 ----
rows = [
    ('1', 'J1 1번(+)', 'F1 1번', '12 AWG 빨강'), ('2', 'F1 2번', 'K1 30번', '12 AWG 빨강'), ('3', 'K1 87번', '+ 줄', '12 AWG 빨강'),
    ('4', 'J1 2번(-)', '- 줄', '12 AWG 검정'), ('5', 'F1 2번 뒤(선 2 에서 갈라냄)', 'S1 1번', '가는 선, 코일 전류 0.2 A 안팎'),
    ('6', 'S1 2번', 'K1 86번(코일 +)', '가는 선'), ('7', 'K1 85번(코일 -)', '- 줄', '가는 선'),
    ('8', 'J2 1번(+)', 'F2 1번', '16 AWG 빨강'), ('9', 'F2 2번', 'D1 출력 +', '16 AWG 빨강'),
    ('10', 'D1 입력 +', 'J3 1번(왼쪽 볼트 +)', '16 AWG 빨강'), ('11', 'J2 2번(-)', 'J3 2번(오른쪽 볼트 -)', '16 AWG 검정'),
]
tb = ax.table(cellText=rows, colLabels=['선', '출발', '도착', '굵기·색'], cellLoc='left', colWidths=[0.035, 0.15, 0.115, 0.16], bbox=[0.005, 0.035, 0.47, 0.215])
tb.auto_set_font_size(False); tb.set_fontsize(8.6)
for (r, c), cell in tb.get_celld().items():
    cell.set_edgecolor('#999999')
    if r == 0: cell.set_facecolor('#e8e8e8'); cell.set_text_props(weight='bold')

ax.text(104, 28.5, '연결 순서', fontsize=11, weight='bold', va='top')
ax.text(104, 24.8, '1. 전원 스위치 S1 을 끈 채로 J1, J2 를 뺀 상태에서 선 1~11 을 다 잇는다.\n'
        '2. 멀티미터로 J1 의 + 와 - 사이가 끊겨 있는지(합선 없음) 본다.\n'
        '3. 배터리 선 A 를 J1 에 꽂는다. 이때 로봇은 꺼져 있어야 한다(릴레이가 떨어져 있음).\n'
        '4. S1 을 켠다. 릴레이가 붙고, + 줄과 - 줄 사이를 멀티미터로 재면 12.8~13.4 V 가 나온다.\n'
        '5. 충전할 때만 배터리 선 B 를 J2 에 꽂아 둔다(늘 꽂아 둬도 된다).', fontsize=8.9, va='top', linespacing=1.5)
ax.text(104, 8.6, '주의', fontsize=11, weight='bold', va='top', color=RED)
ax.text(104, 5.0, '- XT90 은 + 와 - 가 몸통에 찍혀 있다. 색만 믿지 말고 꽂기 전에 멀티미터로 극을 잰다.\n'
        '- 배터리의 두 선 가운데 어느 쪽이 수·암인지, 두 선이 안에서 같은 단자에 물렸는지는 판매 글에 없다. 받아서 잰다.\n'
        '- 릴레이 번호(30·87·85·86)는 자동차용 4핀 릴레이의 표준 번호이고,\n'
        '  산 부품의 몸통 글자로 다시 확인한다.\n'
        '- 충전대는 왼쪽 볼트(로봇이 볼 때 왼쪽)에 충전기 + 를, 오른쪽 볼트에 - 를 잇는다.', fontsize=8.6, va='top', color='#8a1010', linespacing=1.5)
ax.text(0.5, -3.6, '출처: 설계_v6/README.md 전원 절, 배터리 판매 글의 옵션 그림(XT90 M+F)과 설명 그림(셀 12개). 그린 날 2026-12-20', fontsize=7.6, color=GRY, va='bottom')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '배터리_연결.png')
fig.savefig(out, dpi=110, bbox_inches='tight', facecolor='white'); print(out)
