"""전체 조립: 하체(고정) + 기둥 + 이동부(승강). 실행: python -X utf8 b4_asm.py"""
from swlib import *
close_all()
def S(n): return os.path.join(HERE, '조립', n + '.SLDASM')
A = Asm('로봇', '조립'); H0 = G['승강_아래높이']; H1 = H0 + G['승강_행정']
lo = A.add(S('하체'), '하체'); A.place(lo, 0, 0, 0)
ms = A.add(S('기둥'), '기둥'); A.place(ms, G['기둥_앞뒤'], 0, G['뼈대_밑높이'], link={'x': '"기둥_앞뒤"', 'z': '"뼈대_밑높이"'})
ca = A.add(S('이동부'), '이동부', at=(G['기둥_앞뒤'], 0, H0))
A.mate_axis(ca, 'x', G['기둥_앞뒤'], '이동부_앞뒤', link='"기둥_앞뒤"'); A.mate_axis(ca, 'y', 0, '이동부_좌우')
lift = A.mate_axis(ca, 'z', H0, '승강(팔 바닥판 높이 200 ~ 820)', lim=(H0, H1))
for nm in ('하체전장', '덮개', '충전접점'):
    if os.path.exists(S(nm)):
        c = A.add(S(nm), nm); A.place(c, 0, 0, 0)
for c in (lo, ca):
    try: c.Solving = 1          # 유연(안의 바퀴·시소·끄덕임이 전체 조립에서도 움직인다)
    except Exception as e: log('   유연 설정 실패', repr(e)[:60])
A.save()
os.makedirs(os.path.join(HERE, '검사'), exist_ok=True)
A.image(os.path.join(HERE, '그림', '로봇_내림_등각.png'))
# 승강 전 범위 간섭: 한계 메이트를 잠깐 끄고 높이를 고정해 본다
res = []; MASS = {}
for h in (H0, (H0 + H1) / 2, H1):
    lift.SetSuppression2(0, 2, None)
    f = A.mate_axis(ca, 'z', h, f'_검사_{h:g}')
    kg, com = A.mass(); MASS[str(int(h))] = dict(kg=kg, com=com)
    it = A.interference(); res.append((h, it)); log(f'높이 {h:g}: 간섭 {len(it)}'); [log('    ', v, c) for v, c in it[:10]]
    if h == H1: A.image(os.path.join(HERE, '그림', '로봇_올림_등각.png'))
    A.m.ClearSelection2(True); f.Select2(False, 0); A.ext.DeleteSelection2(0); lift.SetSuppression2(1, 2, None)
call(A.m, 'EditRebuild3'); kg, com = A.mass(); log(f'전체(팔·전장·덮개 빼고) 무게 {kg:.2f} kg, 무게중심 x {com[0]:.0f} y {com[1]:.0f} z {com[2]:.0f}')
A.m.Save3(1 | 4, I(), I()); A.ext.SaveAs3(os.path.join(HERE, '내보냄', '로봇.STEP'), 0, 1, NIL, NIL, I(), I())
import json; json.dump(MASS, open(os.path.join(HERE, '검사', '무게_로봇.json'), 'w'))
open(os.path.join(HERE, '검사', '검사_로봇_승강.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
