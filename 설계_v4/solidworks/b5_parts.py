"""가슴 통과 그 안의 전장 부품(커넥터·플러그 포함). 좌표는 이동부와 같다. 실행: python -X utf8 b5_parts.py"""
from common import *
close_all()
S = '전장'; C_BK = (0.05, 0.05, 0.05); C_SIL = (0.8, 0.8, 0.82)
# 가슴 통: 원점 = 이동판 앞면(x' 58), 가운데, 팔 바닥판 밑면
p = Part('가슴통', '출력', S, None, C_PLA, {'규격': '검은 PLA, 벽 2.4', '가공': '출력 방향: 뒷면(이동판 쪽)을 판에. 82 x 132 x 160 이라 X2D 에 들어감'})
p.boss('몸', 'xy', -10, 150, lambda s: s.rrect(0, -66, 82, 66, 5))
p.cut('속 비움', 'xy', lambda s: s.rect(2.4, -63.6, 83, 63.6), -7.6, 147.6)
p.cut('목 기둥 자리', 'xy', lambda s: s.rect(-1, -10.3, 20.3, 10.3))
p.holes('이동판 볼트 구멍 M3', 'yz', [(60, 12), (-60, 12), (60, 138), (-60, 138)], 3.4, 0, 2.4)
p.cut('바닥 전선 구멍(체인에서 올라오는 선)', 'xy', lambda s: s.rrect(5, -61, 21, -45, 4), -10, -7.6)
p.cut('팔 서보 선 구멍', 'xz', lambda s: [s.rrect(24, 8, 40, 20, 4)])
p.cut('카메라 선 구멍', 'xy', lambda s: s.rrect(24, -26, 36, -14, 3), 147.6, 150)
p.cut('지붕 바람 구멍', 'xy', lambda s: [s.rect(40 + 6 * i, -12, 43 + 6 * i, 16) for i in range(6)], 147.6, 150)
p.save()
p = Part('가슴_앞뚜껑', '출력', S, None, C_PLA, {'규격': '검은 PLA 2.4', '가공': '출력 방향: 눕혀서. 위 걸림턱 + 아래 M3 2개'})
p.boss('판', 'yz', 0, 2.4, lambda s: s.rrect(-66, -10, 66, 150, 5)); p.holes('볼트 구멍 M3', 'yz', [(55, 0), (-55, 0)], 3.4); p.save()

# 라즈베리파이 5 + DX-M1(M.2 HAT): 원점 = 판 밑 모서리. 판은 xz 면(가로 56 = x, 세로 85 = z), 두께 쪽이 y
p = Part('라즈베리파이5_DXM1', '구매', S, None, C_PCB, {'규격': '라즈베리파이 5(85 x 56) + M.2 HAT + DX-M1. 겹친 두께 35 는 추정'})
p.boss('겹친 보드', 'xz', 0, 35, lambda s: s.rect(0, 0, 56, 85))
p.boss('USB-A 2.0 두 칸', 'xz', 2, 17.6, lambda s: s.rect(6, 71, 19.1, 88)); p.boss('USB-A 3.0 두 칸', 'xz', 2, 17.6, lambda s: s.rect(24, 71, 37.1, 88))
p.boss('전원 USB-C', 'xz', 2, 5.2, lambda s: s.rect(55, 7, 57.5, 16))
p.save(mass=0.2)
p, sv = box_part('강압_24_12V_20A', '구매', S, 0, 74, 0, 32, 0, 74, None, C_BK, 0.2, {'규격': 'DC-DC 강압 24→12 V 20 A, 74 x 74 x 32(추정), 단자대 입력 2·출력 2'})
p.boss('출력 단자대(12 V)', 'xy', 74, 84, lambda s: s.rect(4, 8, 24, 24)); p.boss('입력 단자대(24 V)', 'xy', 74, 84, lambda s: s.rect(50, 8, 70, 24)); sv()
p, sv = box_part('강압_24_5V_5A', '구매', S, 0, 46, 0, 14, 0, 28, None, C_BK, 0.03, {'규격': 'DC-DC 강압 24→5 V 5 A USB-C 출력선형, 46 x 28 x 14(추정)'}); sv()
# 서보 보드: 원점 = 판 밑 모서리. 판은 xz 면(33 x 42), 부품 쪽이 +y. 밑 가장자리에 DC 잭과 USB-C(자리는 추정)
for _r in (False, True):
    R180[0] = _r
    p = Part('서보보드_BusServoAdapterA', '구매', S, None, C_PCB, {'규격': 'Waveshare Bus Servo Adapter (A) 42 x 33, DC 잭 5.5 x 2.1(가운데 +), USB-C, 서보 3핀 2개. 커넥터 자리는 추정'})
    p.boss('기판', 'xz', 0, 1.6, lambda s: s.rect(0, 0, 33, 42))
    p.boss('DC 잭', 'xz', 1.6, 12.6, lambda s: s.rect(3, -1, 12, 13)); p.boss('USB-C 잭', 'xz', 1.6, 4.8, lambda s: s.rect(20, -0.5, 29, 7))
    p.boss('서보 3핀 2개', 'xz', 1.6, 7.6, lambda s: s.rect(6, 36, 27, 42))
    p.save(mass=0.015)
R180[0] = False
# 플러그: 원점 = 잭 입구 면의 가운데. 꽂는 방향 = +z(위로 꽂음). 몸통은 아래로 내려온다
p = Part('플러그_DC_5.5x2.1', '구매', S, None, C_BK, {'규격': 'DC 플러그 5.5 x 2.1 일자형, 몸통 지름 10 길이 28(추정)'})
p.boss('꽂는 통', 'xy', 0, 9.5, lambda s: s.circle(0, 0, 5.5)); p.boss('몸통', 'xy', -28, 0, lambda s: s.circle(0, 0, 10)); p.save(mass=0.006)
p = Part('플러그_USB_C', '구매', S, None, C_BK, {'규격': 'USB-C 플러그, 몸통 12 x 6.5 x 20(추정)'})
p.boss('꽂는 끝', 'xy', 0, 6.5, lambda s: s.rrect(-4.15, -1.25, 4.15, 1.25, 1.2)); p.boss('몸통', 'xy', -20, 0, lambda s: s.rrect(-6, -3.25, 6, 3.25, 2)); p.save(mass=0.004)
p = Part('플러그_USB_A', '구매', S, None, C_BK, {'규격': 'USB-A 플러그, 몸통 16 x 8 x 22(추정). 꽂는 방향 = -z(아래로 꽂음)'})
p.boss('꽂는 끝', 'xy', -12, 0, lambda s: s.rect(-6, -2.25, 6, 2.25)); p.boss('몸통', 'xy', 0, 22, lambda s: s.rrect(-8, -4, 8, 4, 2)); p.save(mass=0.006)
p, sv = box_part('팬_40', '구매', S, -20, 20, -20, 20, 0, 10, None, C_BK, 0.02, {'규격': '팬 40 x 40 x 10, 5 V'}); p.holes('날개 자리', 'xy', [(0, 0)], 36.0); sv()
open(os.path.join(HERE, '_b5_parts.log'), 'w', encoding='utf-8').write('\n'.join(LOG))
