"""기둥·승강 조립. 원점 = 기둥 뒷면, 가운데, 뼈대 밑."""
from swlib import *
close_all()
def P(n, sub='기둥'): return os.path.join(HERE, sub, n + '.SLDPRT')
def Q(n): return P(n, '구매품')
A = Asm('기둥', '조립'); L = G['기둥_길이']; SX = 22
for s, nm in ((1, '왼'), (-1, '오른')):
    Y = s * G['기둥_좌우']
    c = A.add(Q('프로파일_2040_기둥_820'), f'기둥_{nm}'); A.place(c, 0, Y, 0, link={'y': '"기둥_좌우"'})
    c = A.add(P('기둥_발판'), f'기둥발판_{nm}'); A.place(c, 0, Y + 10 if s > 0 else Y - 16, 0)
    c = A.add(P('레일_MGN12_800'), f'레일_{nm}'); A.place(c, 40, Y, 2, link={'y': '"기둥_좌우"'})
c = A.add(P('기둥_뒤판'), '기둥뒤판'); A.place(c, -2, 0, 0)
c = A.add(P('기둥_머리판'), '기둥머리판'); A.place(c, 0, 0, L, link={'z': '"기둥_길이"'})
mp = A.add(P('승강_모터판'), '승강모터판'); A.place(mp, 0, 0, 84)
bp = A.add(P('나사_받침판'), '나사받침판'); A.place(bp, 0, 0, 126)
for b, nm in ((mp, '모터판'), (bp, '받침판')):
    c = A.add(P('이음쇠_ㄴ자_20'), f'이음쇠_{nm}_왼'); A.place(c, 1, 55, 0, base=b)
    c = A.add(P('이음쇠_ㄴ자_20_R'), f'이음쇠_{nm}_오른'); A.place(c, 19, -55, 0, base=b)
mo = A.add(P('승강모터_MKS_SERVO42D'), '승강모터'); A.place(mo, SX, 0, 0, base=mp)
c = A.add(P('커플러_5x10'), '커플러'); A.place(c, SX, 0, 12, base=mp)
c = A.add(P('베어링_KFL000'), '베어링_아래'); A.place(c, SX, 0, 4, base=bp)
c = A.add(P('축칼라_10'), '축칼라'); A.place(c, SX, 0, 20, base=bp)
sc = A.add(P('사다리꼴나사_T10_리드2'), '승강나사', at=(SX, 0, 110))
A.mate_axes(sc, '축_나사', mo, '축_나사', '승강나사_축'); A.mate_axis(sc, 'z', 110, '승강나사_높이')
c = A.add(P('베어링_KFL000'), '베어링_위'); A.place(c, SX, 0, L + 4, link={'z': '"기둥_길이" + "판두께_기둥머리"'})
A.save(export=[os.path.join(HERE, '내보냄', '기둥.STEP')])
open(os.path.join(HERE, '_b2_asm.log'), 'w', encoding='utf-8').write('\n'.join(LOG))
