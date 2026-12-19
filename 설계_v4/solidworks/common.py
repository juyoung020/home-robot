"""여러 묶음이 같이 쓰는 것: 재질 이름, 색, 프로파일 만들기."""
from swlib import *
AL, STEEL, BRASS = '6061 합금', '일반 탄소강', '황동'
C_AL, C_PROF, C_PLA, C_ST, C_RUB, C_BR, C_PCB, C_BLUE = (0.78, 0.80, 0.83), (0.70, 0.72, 0.75), (0.07, 0.07, 0.08), (0.45, 0.46, 0.48), (0.13, 0.13, 0.13), (0.80, 0.62, 0.25), (0.10, 0.35, 0.18), (0.15, 0.3, 0.6)
PLA_RHO = 1240.0


def profile(name, a, b, L, axis, kg_m, lvar=None, sub='구매품'):
    """알루미늄 프로파일(20 시리즈). 단면은 a x b. axis 'y': 가로(x)·세로(z), 길이 가운데가 원점 / 'x': 가로(y)·세로(z), 뒤 끝이 원점 / 'z': 가로(x, 0..a)·세로(y), 밑이 원점
    홈은 6.2 x 6 으로 단순하게 그렸다(실제 T 홈 속 모양은 생략)."""
    p = Part(name, '구매', sub, AL, C_PROF, {'규격': f'DF{a:g}{b:g} 프로파일, 길이 {L:g} mm 재단', '가공': '양 끝 직각 재단, 끝 구멍 M5 탭'})
    if axis == 'z': a0, a1, b0, b1, pl = 0, a, -b / 2, b / 2, 'xy'
    else: a0, a1, b0, b1, pl = -a / 2, a / 2, 0, b, 'xz' if axis == 'y' else 'yz'
    dep = ('길이', lvar) if lvar else None
    if axis == 'y': p.boss('몸통', pl, -L / 2, L / 2, lambda s: s.rect(a0, b0, a1, b1, ('가로', None), ('세로', None)), dep, mid=True)
    else: p.boss('몸통', pl, 0, L, lambda s: s.rect(a0, b0, a1, b1, ('가로', None), ('세로', None)), dep)
    ca = [a0 + 10 + 20 * i for i in range(int(round((a1 - a0) / 20)))]; cb = [b0 + 10 + 20 * i for i in range(int(round((b1 - b0) / 20)))]
    def slots(s):
        for c in ca: s.rect(c - 3.1, b0, c + 3.1, b0 + 6); s.rect(c - 3.1, b1 - 6, c + 3.1, b1)
        for c in cb: s.rect(a0, c - 3.1, a0 + 6, c + 3.1); s.rect(a1 - 6, c - 3.1, a1, c + 3.1)
    p.cut('홈', pl, slots)
    p.holes('끝 구멍(M5 탭 밑구멍)', pl, [(x, y) for x in ca for y in cb], 4.2)
    if axis == 'y': p.axis('축_길이', 'xy', 'yz')
    return p.save(mass=kg_m * L / 1000)


def cyl_part(name, kind, sub, segs, axis='y', material=None, color=C_ST, mass=None, props=None, bore=None, axis_name=None):
    """축 방향으로 지름이 바뀌는 둥근 부품. segs = [(n0, n1, 지름), ...]"""
    p = Part(name, kind, sub, material, color, props); pl = {'y': 'xz', 'x': 'yz', 'z': 'xy'}[axis]
    for i, (n0, n1, d) in enumerate(segs):
        p.boss(f'원통{i + 1}', pl, n0, n1, lambda s, d=d: s.circle(0, 0, d, '지름', None))
    if bore: p.holes('가운데 구멍', pl, [(0, 0)], bore)
    if axis_name: p.axis(axis_name, *{'y': ('xy', 'yz'), 'x': ('xy', 'xz'), 'z': ('xz', 'yz')}[axis])
    return p.save(mass=mass)


def box_part(name, kind, sub, x0, x1, y0, y1, z0, z1, material=None, color=C_PCB, mass=None, props=None):
    p = Part(name, kind, sub, material, color, props)
    p.boss('몸통', 'xy', z0, z1, lambda s: s.rect(x0, y0, x1, y1, ('가로', None), ('세로', None)))
    return p, (lambda: p.save(mass=mass))
