from common import *
S = '기둥'
p = Part('커플러_5x10', '구매', S, AL, C_AL, {'규격': '축 이음 5-10(턱 물림형), 지름 19, 길이 25'})
p.boss('몸', 'xy', 0, 25, lambda s: s.circle(0, 0, 19)); p.holes('모터 축 구멍 5', 'xy', [(0, 0)], 5.0); p.holes('나사 축 구멍 10', 'xy', [(0, 0)], 10.0, 13, 25); p.save(mass=0.03)
