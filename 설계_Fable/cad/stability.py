"""넘어짐·문턱·승강 계산. 실행: python -I stability.py"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P
from so101 import SO101
from poses import POSES
g = 9.81; arm = SO101()
def case(name, h, q, payload=0.0, batt=None, quiet=False):
    L = [list(m) for m in P.MASS_FIXED]
    if batt is not None:
        for m in L:
            if m[0] == '배터리': m[1] = batt
    L.append(['이동판', P.M_CARRIAGE, P.COL_X + 70, 0, h + 40])
    c, _ = arm.com_of(q); tip = arm.tip(q)[:3, 3] * 1000
    for s in (1, -1):
        L.append(['팔', P.M_ARM, P.ARM_X + c[0] * 1000, s * P.ARM_Y, h + c[2] * 1000])
        if payload: L.append(['든 물건', payload, P.ARM_X + tip[0], s * P.ARM_Y, h + tip[2]])
    m = sum(a[1] for a in L); X = sum(a[1] * a[2] for a in L) / m; Z = sum(a[1] * a[4] for a in L) / m
    fwd = -X                       # 앞 넘어짐 선 = 구동 바퀴 축
    back = X - P.CASTER_X
    e = np.array([-P.CASTER_X, P.TRACK / 2]); side = back * e[1] / np.hypot(*e)   # 세모꼴 옆 변까지
    share = -X / -P.CASTER_X
    if not quiet:
        print(f'{name}: 총 {m:.1f} kg, 무게중심 축 뒤 {fwd:.0f} mm·높이 {Z:.0f} mm | 기울기 한계 앞 {np.degrees(np.arctan(fwd/Z)):.0f}° 옆 {np.degrees(np.arctan(side/Z)):.0f}° 뒤 {np.degrees(np.arctan(back/Z)):.0f}° | 급정거 한계 {g*fwd/Z:.1f} m/s² | 뒤 바퀴가 받는 몫 {share*100:.0f}%')
    return m, X, Z, share
if __name__ == '__main__':
    print('--- 넘어짐 (배터리 1.0 kg, 호버보드 배터리 기준)')
    for n, (h, q, pay) in POSES.items(): case(n, h, q, pay)
    print('--- 배터리를 리튬인산철 2.8 kg 으로 바꾸면')
    for n, (h, q, pay) in POSES.items(): case(n, h, q, pay, batt=2.8)
    m, X, Z, share = case('주행', *POSES['주행(내림·접음)'][:2], quiet=True)
    W = m * g
    print(f'--- 문턱 (주행 자세, 총 {m:.1f} kg)')
    for hh in (10, 15, 20, 25, 30, 40):
        R = P.WHEEL_D / 2; tq = (1 - share) * W * np.sqrt(R * R - (R - hh) ** 2) / 1000 / 2 if hh < R else float('nan')
        row = f'문턱 {hh} mm: 구동 바퀴 1개 토크 {tq:.1f} N·m'
        for cd in (75, 100, 125, 150):
            r = cd / 2
            if hh >= r: row += f' | 뒤 {cd}: 못 넘음'; continue
            th = np.arccos((r - hh) / r); need = np.tan(th) * share   # 끌어야 하는 힘 / 전체 무게
            for mu in (0.5, 0.8):
                have = mu * (1 - share)
                row += f' | 뒤 {cd} μ{mu}: {"됨" if have > need else "안 됨"}({need:.2f}/{have:.2f})'
        print(row)
    v = 0.5; print(f'달려서 넘기: 속도 {v} m/s 운동에너지 {0.5*m*v*v:.1f} J, 뒤 바퀴를 30 mm 올리는 일 {share*W*0.03:.1f} J')
    F = (P.M_CARRIAGE + 2 * P.M_ARM + 0.5) * g
    for d, lead in ((8, 2), (10, 2), (8, 8)):
        dm = d - 1; la = np.degrees(np.arctan(lead / (np.pi * dm)))
        print(f'승강 T{d} 리드 {lead}: 올리는 무게 {F:.0f} N, 리드각 {la:.1f}° (마찰각 5.7~8.5° 보다 작아야 스스로 잠김), μ0.15 일 때 올리는 토크 {F*dm/2000*np.tan(np.radians(la)+np.arctan(0.15)):.3f} N·m, 마찰 없을 때 되돌리는 토크 {F*lead/1000/(2*np.pi):.4f} N·m')
    for rpm in (600, 900): print(f'  {rpm} rpm: {rpm/60*2:.0f} mm/s, {P.TRAVEL:.0f} mm 에 {P.TRAVEL/(rpm/60*2):.0f} 초')
    # 나사 떨림 한계 회전수(양끝 지지), 골지름 = d - 2.5
    for d in (8, 10):
        dr = (d - 2.5) / 1000; Ls = P.SCREW_LEN / 1000
        n = 60 * np.pi ** 2 / (2 * np.pi * Ls ** 2) * np.sqrt(200e9 / 7850) * dr / 4
        print(f'  T{d} 길이 {P.SCREW_LEN:.0f} mm 떨림 한계 약 {n:.0f} rpm (양끝 단순 지지)')
    # 레일 블록 힘
    M = 2 * (P.M_ARM * g * 0.25 + 0.5 * g * 0.45) + P.M_CARRIAGE * g * 0.06
    print(f'이동판을 꺾는 힘(양팔 뻗고 0.5 kg 씩): {M:.1f} N·m, 블록 1개 힘 {M/(P.BLK_GAP/1000):.0f} N (MGN12H 정격 정하중 5.88 kN [확인: HIWIN])')
    EI = 70e9 * 9e-8; Lc = (P.H_HIGH - P.COL_Z0) / 1000
    print(f'기둥 4040 위쪽 처짐(버팀대 없이): {M*Lc**2/(2*EI)*1000:.2f} mm, 기울기 {np.degrees(M*Lc/EI):.2f}°')
