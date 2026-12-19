"""덮개(검은 PLA, 벽 2.4)와 비상 정지 버튼. 좌표 = 로봇 좌표. 모든 조각이 X2D(256 x 256 x 260)에 들어간다. 실행: python -X utf8 b7.py"""
from common import *
close_all()
S = '덮개'; T = 2.4; names = []
def P(n): return os.path.join(HERE, S, n + '.SLDPRT')
def mk(name, note):
    names.append(name); return Part(name, '출력', S, None, C_PLA, {'규격': '검은 PLA, 벽 2.4', '가공': note})
for s, nm in ((1, '왼'), (-1, '오른')):
    Y = lambda v: s * v
    # 몸통 뒤 조각: 바깥 모서리만 둥글림(R40)
    p = mk(f'몸통덮개_뒤_{nm}', '출력 방향: 윗면을 판에(뒤집어서). 194 x 212 x 182')
    def outer(k, r, x0, ye):
        k.poly([(64, 0), (64, Y(ye))][0:0]); k.line(64, 0, 64, Y(ye)); k.line(64, Y(ye), x0 + r, Y(ye)); k.arc((x0 + r, Y(ye - r)), (x0 + r, Y(ye)), (x0, Y(ye - r))); k.line(x0, Y(ye - r), x0, 0); k.line(x0, 0, 64, 0)
    p.boss('겉', 'xy', 28, 210, lambda k: outer(k, 40, -130, 212)); p.cut('속 비움', 'xy', lambda k: outer(k, 40 - T, -130 + T, 212 - T), 28, 210 - T); p.save()
    p = mk(f'몸통덮개_앞_{nm}', '출력 방향: 윗면을 판에. 176 x 212 x 182. 기둥 자리는 뚫림')
    p.boss('겉', 'xy', 28, 210, lambda k: k.poly([(64, 0), (240, 0), (240, Y(212)), (64, Y(212))]))
    p.cut('속 비움', 'xy', lambda k: k.poly([(64, 0), (240, 0), (240, Y(212 - T)), (64, Y(212 - T))]), 28, 210 - T)
    p.cut('기둥 자리', 'xy', lambda k: k.poly([(134, 0), (240, 0), (240, Y(112)), (134, Y(112))]), 210 - T, 210); p.save()
    # 앞코: 옆에서 본 모양을 좌우로 돌출. 이동판이 내려오는 가운데 뒤쪽은 비움
    pr = [(240, 28), (398, 28), (398, 70), (382, 100), (300, 124), (262, 150), (240, 200)]
    pi = [(240, 28), (398 - T, 28), (398 - T, 69), (381, 97.6), (299.5, 121.6), (260.5, 147.8), (240, 196.5)]
    p = mk(f'앞코덮개_{nm}', '출력 방향: 뒷면(몸통 쪽)을 판에. 158 x 212 x 172')
    p.boss('겉', 'xz', min(0, Y(212)), max(0, Y(212)), lambda k: k.poly(pr))
    p.cut('속 비움', 'xz', lambda k: k.poly(pi), min(0, Y(212 - T)), max(0, Y(212 - T)))
    p.cut('이동판 내려오는 자리', 'xy', lambda k: k.poly([(240, 0), (264, 0), (264, Y(114)), (240, Y(114))])); p.save()
    for i, (z0, z1) in enumerate(((208, 425), (425, 640), (640, 854))):
        p = mk(f'기둥옆덮개_{i + 1}_{nm}', f'출력 방향: 세워서. 116 x 31 x {z1 - z0}. 이음 선은 수평 홈으로 살림')
        p.boss('겉', 'xy', z0, z1, lambda k: k.poly([(134, Y(81)), (250, Y(81)), (250, Y(112)), (134, Y(112))]))
        p.cut('속 비움', 'xy', lambda k: k.poly([(134 + T, Y(81)), (250 - T, Y(81)), (250 - T, Y(112 - T)), (134 + T, Y(112 - T))])); p.save()
        p = mk(f'기둥앞가림판_{i + 1}_{nm}', '출력 방향: 눕혀서. 레일 사이로 손·물건이 승강 나사에 닿지 않게 막음. 가운데 틈(폭 10)은 솔 띠로 가림')
        p.boss('판', 'xy', z0, z1, lambda k: k.poly([(238, Y(5)), (240.4, Y(5)), (240.4, Y(50)), (238, Y(50))]))
        p.boss('기둥 홈에 무는 날개', 'xy', z0, z1, lambda k: k.poly([(222, Y(52.6)), (238, Y(52.6)), (238, Y(50)), (240.4, Y(50)), (240.4, Y(55)), (222, Y(55))])); p.save()
p = mk('기둥머리덮개', '출력 방향: 윗면을 판에. 116 x 224 x 36')
p.boss('겉', 'xy', 854, 890, lambda k: k.rrect(134, -112, 250, 112, 10)); p.cut('속 비움', 'xy', lambda k: k.rect(134 + T, -112 + T, 250 - T, 112 - T), 854, 890 - T)
p.holes('비상 정지 버튼 구멍 22', 'xy', [(165, 96.5)], 22.3); p.save()
p = Part('비상정지버튼_22', '구매', S, None, (0.8, 0.1, 0.1), {'규격': '비상 정지 버튼 XB2 계열, 패널 구멍 22, 머리 40, 패널 밑 깊이 약 45(접점 블록 1개)'})
p.boss('머리', 'xy', 0, 30, lambda k: k.circle(0, 0, 40)); p.boss('몸', 'xy', -45, 0, lambda k: k.circle(0, 0, 22)); p.save(mass=0.1)
A = Asm('덮개', '조립')
for n in names:
    c = A.add(P(n), n); A.place(c, 0, 0, 0)
c = A.add(P('비상정지버튼_22'), '비상정지버튼'); A.place(c, 165, 96.5, 890)
A.save(export=[os.path.join(HERE, '내보냄', '덮개.STEP')])
