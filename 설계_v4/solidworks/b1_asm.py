"""하체 조립. 실행: python -X utf8 b1_asm.py   (b1_parts.py 를 먼저)"""
from swlib import *
close_all()
def P(n, sub='하체'): return os.path.join(HERE, sub, n + '.SLDPRT')
def Q(n): return P(n, '구매품')
A = Asm('하체', '조립')
Z0 = G['뼈대_밑높이']; ZA = G['구동축_높이']
# 1. 뼈대
c0 = A.add(Q('프로파일_2040_가로_300'), '가로대_뒤'); A.place(c0, -100, 0, Z0, link={'z': '"뼈대_밑높이"'})
c = A.add(Q('프로파일_2040_가로_300'), '가로대_가운데'); A.place(c, 50, 0, Z0, link={'z': '"뼈대_밑높이"'})
c = A.add(Q('프로파일_2040_가로_150'), '가로대_기둥뒤'); A.place(c, 186, 0, Z0, link={'z': '"뼈대_밑높이"'})
cf = A.add(Q('프로파일_2040_가로_202'), '가로대_앞'); A.place(cf, 308, 0, Z0, link={'z': '"뼈대_밑높이"'})
for s, nm in ((1, '왼'), (-1, '오른')):
    c = A.add(Q('프로파일_2040_세로_130'), f'세로대_옆_{nm}'); A.place(c, -90, s * 140, Z0, link={'z': '"뼈대_밑높이"'})
    c = A.add(Q('프로파일_2040_세로_238'), f'세로대_앞_{nm}'); A.place(c, 60, s * 91, Z0, link={'z': '"뼈대_밑높이"'})
for x, z, nm in ((-36, 104, '배터리받침_뒤'), (36, 104, '배터리받침_앞'), (-84, 185, '상판받침_뒤'), (84, 185, '상판받침_앞')):
    c = A.add(Q('프로파일_2020_가로_300'), nm); A.place(c, x, 0, z)
c = A.add(P('바닥판'), '바닥판'); A.place(c, 0, 0, Z0 - G['판두께_바닥'], link={'z': '"뼈대_밑높이" - "판두께_바닥"'})
c = A.add(P('배터리_25V6_10Ah'), '배터리'); A.place(c, 0, 0, 124)
# 2. 구동부(좌우 같은 부품을 180도 돌려 씀)
for s, nm in ((1, '왼'), (-1, '오른')):
    R = '_R' if s < 0 else ''; W = G['뼈대_폭'] / 2
    pi = A.add(P('바퀴_안쪽판' + R), f'바퀴안쪽판_{nm}'); A.place(pi, 0, s * W, ZA, link={'y': '"뼈대_폭" / 2', 'z': '"구동축_높이"'})
    mo = A.add(P('구동모터_42GP775' + R), f'구동모터_{nm}'); A.place(mo, 0, 0, 0, base=pi)
    po = A.add(P('바퀴_바깥판' + R), f'바퀴바깥판_{nm}'); A.place(po, 0, s * 52, 0, base=pi)
    for i, (x, z) in enumerate(((109, -20), (-109, -20), (88, 76), (-88, 76))):
        c = A.add(P('버팀기둥_10x47' + R), f'버팀기둥_{nm}{i + 1}'); A.place(c, x, s * 5, z, base=pi)
    c = A.add(P('베어링_6900ZZ' + R), f'베어링6900_{nm}'); A.place(c, 0, 0, 0, base=po)
    wh = A.add(P('구동바퀴_200'), f'구동바퀴_{nm}', at=(0, s * 178, ZA))
    A.mate_axes(wh, '축_바퀴', mo, '축_출력', f'구동바퀴_{nm}_축'); A.mate_axis(wh, 'y', s * 28, f'구동바퀴_{nm}_좌우', base=pi)
    c = A.add(P('허브_안_8' + R), f'허브안_{nm}'); A.place(c, 0, -s * 22, 0, base=wh)
    c = A.add(P('허브_밖_10' + R), f'허브밖_{nm}'); A.place(c, 0, s * 10, 0, base=wh)
# 3. 앞바퀴 시소
XS = 318
sp = A.add(P('시소_축판'), '시소축판'); A.place(sp, XS, 0, Z0 + 20)
bar = A.add(P('시소_막대'), '시소막대', at=(XS + 21, 0, Z0 + 20))
A.mate_axes(bar, '축_시소', sp, '축_시소', '시소_회전축'); A.mate_axis(bar, 'x', 21, '시소_앞뒤', base=sp)
A.mate_angle('윗면', f'윗면@{bar.Name2}', '시소_멈춤각(±2도)', 0, -G['시소_멈춤각'], G['시소_멈춤각'])
c = A.add(P('부싱_10x12x10_플랜지'), '부싱_뒤'); A.place(c, -11, 0, 0, base=bar)
c = A.add(P('부싱_10x12x10_플랜지_R'), '부싱_앞'); A.place(c, 11, 0, 0, base=bar)
c = A.add(P('시소축_어깨볼트_10x22_M8'), '시소축볼트'); A.place(c, 10, 0, 0, base=sp)
for s, nm in ((1, '왼'), (-1, '오른')):
    c = A.add(P('멈춤볼트_M6x25'), f'멈춤볼트_{nm}'); A.place(c, 10, s * 100, 26.5, base=sp)
    R = '_R' if s < 0 else ''
    ab = A.add(P('앞바퀴축_어깨볼트_12x50_M10' + R), f'앞바퀴축_{nm}'); A.place(ab, 0, s * 140, -4, base=bar)
    c = A.add(P('끼움고리_12x18x9.5' + R), f'끼움고리_{nm}'); A.place(c, 0, 0, 0, base=ab)
    ow = A.add(P('옴니휠_100'), f'옴니휠_{nm}', at=(339, s * 169.2, 50))
    A.mate_axes(ow, '축_바퀴', ab, '축_앞바퀴', f'옴니휠_{nm}_축'); A.mate_axis(ow, 'y', s * G['앞바퀴_좌우'], f'옴니휠_{nm}_좌우', base=bar)
A.save(export=[os.path.join(HERE, '내보냄', '하체.STEP')])
os.makedirs(os.path.join(HERE, '그림'), exist_ok=True)
open(os.path.join(HERE, '_b1_asm.log'), 'w', encoding='utf-8').write('\n'.join(LOG))
