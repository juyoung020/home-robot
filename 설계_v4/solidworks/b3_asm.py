"""이동부 조립. 원점 = 기둥 뒷면(x), 가운데(y), 팔 바닥판 밑면(z)."""
from swlib import *
close_all()
def P(n, sub='이동부'): return os.path.join(HERE, sub, n + '.SLDPRT')
def Q(n): return P(n, '구매품')
A = Asm('이동부', '조립'); U = G['카메라_높이']; AY = G['팔_좌우']
pl = A.add(P('이동판'), '이동판'); A.place(pl, 53, 0, 0)
for s, nm in ((1, '왼'), (-1, '오른')):
    for z, k in ((-140, '아래'), (-60, '위')):
        c = A.add(P('레일블록_MGN12H'), f'레일블록_{nm}_{k}'); A.place(c, 0, s * G['기둥_좌우'], z, base=pl, link={'y': '"기둥_좌우"'})
nb = A.add(P('너트받침'), '너트받침'); A.place(nb, 0, 0, -4, base=pl)
c = A.add(P('나사너트_T10'), '나사너트'); A.place(c, -31, 0, 20, base=nb)
bar = A.add(Q('프로파일_2040_눕힘_420'), '어깨막대'); A.place(bar, 25, 0, -30, base=pl)
nk = A.add(Q('프로파일_2020_목_228'), '목기둥'); A.place(nk, 5, 0, -10, base=pl)
for s, nm in ((1, '왼'), (-1, '오른')):
    c = A.add(P('팔받침'), f'팔받침_{nm}', at=(91.86, s * AY, 0))
    A.place_turned(c, 91.86, s * AY, 0, ((0, 0, -1), (0, 1, 0), (1, 0, 0)), f'팔받침_{nm}')
hd = A.add(P('머리받침'), '머리받침'); A.place(hd, 58, 0, U - 25, link={'z': '"카메라_높이" - 25'})
sv = A.add(P('서보_STS3215'), '끄덕임서보'); A.place(sv, 62, 56, 25, base=hd)
cr = A.add(P('카메라요람'), '카메라요람', at=(120, 0, U))
A.mate_axes(cr, '축_끄덕임', sv, '축_출력', '끄덕임_축'); A.mate_axis(cr, 'y', 0, '끄덕임_좌우')
A.mate_angle('윗면', f'윗면@{cr.Name2}', '끄덕임_각도(위 20 ~ 아래 75도)', 0, -20, 75)
c = A.add(P('카메라_D435'), '카메라'); A.place(c, -12.5, 0, 0, base=cr)
c = A.add(P('끄덕임_핀_4x36'), '끄덕임핀'); A.place(c, 0, 0, 0, base=cr)
if os.path.exists(os.path.join(HERE, '조립', '가슴.SLDASM')):
    c = A.add(os.path.join(HERE, '조립', '가슴.SLDASM'), '가슴'); A.place(c, 0, 0, 0)
A.save(export=[os.path.join(HERE, '내보냄', '이동부.STEP')])
open(os.path.join(HERE, '_b3_asm.log'), 'w', encoding='utf-8').write('\n'.join(LOG))
