"""문턱을 천천히(달리지 않고) 넘는 조건. 실행: python -X utf8 threshold.py
구동 바퀴가 턱 모서리에 걸린 순간: 다른 바퀴가 밀어 주지 않으면 필요한 마찰계수 = tan(θ), cos(θ) = 1 - 턱높이/반지름 (무게와 무관).
끌려가는 뒤 바퀴: 구동 바퀴가 미는 힘 μ·(1-몫)·W 가 몫·W·tan(θ) 보다 커야 한다.
네 바퀴 구동: 평지에 남은 축이 밀어 준다 -> tan(θ - atan μ) <= μ·(미는 축 무게/오르는 축 무게)."""
import numpy as np
def th(h, d):
    r = d / 2
    return np.arccos(1 - h / r) if h < r else None
def need_drive(h, d):
    t = th(h, d); return np.tan(t) if t is not None else 9.9
def need_caster(h, d, share):
    t = th(h, d); return np.tan(t) * share / (1 - share) if t is not None else 9.9
def need_4wd(h, d, ratio=1.0):
    t = th(h, d)
    if t is None: return 9.9
    for mu in np.arange(0.05, 3.0, 0.01):
        if np.tan(t - np.arctan(mu)) <= mu * ratio: return mu
    return 9.9
H = (10, 15, 20, 25, 30, 40, 50)
rows = [('A. 6.5인치(165) 두 바퀴 구동', lambda h: need_drive(h, 165)),
        ('   뒤 회전 바퀴 125, 몫 36 %', lambda h: need_caster(h, 125, 0.36)),
        ('B. 10인치(254) 두 바퀴 구동', lambda h: need_drive(h, 254)),
        ('   뒤 회전 바퀴 150, 몫 36 %', lambda h: need_caster(h, 150, 0.36)),
        ('   뒤 회전 바퀴 200, 몫 36 %', lambda h: need_caster(h, 200, 0.36)),
        ('C. 6.5인치 네 바퀴 구동', lambda h: need_4wd(h, 165)),
        ('D. 10인치 네 바퀴 구동', lambda h: need_4wd(h, 254))]
print('필요한 마찰계수 (고무-장판·마루 약 0.6~0.8, 고무-젖은 타일 0.3~0.5). 0.8 이하면 천천히 넘는다고 봄')
print('턱 높이 mm'.ljust(30) + ''.join(f'{h:>7}' for h in H))
for n, f in rows: print(n.ljust(30) + ''.join(f'{f(h):7.2f}' for h in H))
for mu in (0.6, 0.8, 1.0):
    t = np.arctan(mu); print(f'μ {mu}: 두 바퀴 구동이 천천히 넘는 높이 = 6.5인치 {82.5*(1-np.cos(t)):.0f} mm, 8.5인치 {108*(1-np.cos(t)):.0f} mm, 10인치 {127*(1-np.cos(t)):.0f} mm')
m, v = 17.5, 0.5
print(f'달려서 넘기(참고): {m} kg 이 {v} m/s 면 운동에너지 {0.5*m*v*v:.1f} J, 앞 축(몫 64 %)을 30 mm 올리는 일 {0.64*m*9.81*0.03:.1f} J, 뒤 축 {0.36*m*9.81*0.03:.1f} J')
