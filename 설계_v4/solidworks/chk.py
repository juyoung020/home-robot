"""조립을 다시 열어 재생성 오류·간섭·무게를 본다. 실행: python -X utf8 chk.py 하체 [그림 이름]"""
from swlib import *
name = sys.argv[1]
A, e, w = open_asm(name); log(f'[{name}] 열기 오류 {e} 경고 {w}')
log('재생성', A.m.ForceRebuild3(False))
# 피처·메이트 오류 세기
kg, com = A.mass(); log(f'무게 {kg:.3f} kg, 무게중심 x {com[0]:.1f} y {com[1]:.1f} z {com[2]:.1f}')
os.makedirs(os.path.join(HERE, '그림'), exist_ok=True)
log('그림', A.image(os.path.join(HERE, '그림', f'{name}_등각.png')))
it = A.interference(); log('간섭', len(it)); [log('  ', v, c) for v, c in it[:25]]
open(os.path.join(HERE, '검사', f'검사_{name}.txt') if os.makedirs(os.path.join(HERE, '검사'), exist_ok=True) is None else '', 'w', encoding='utf-8').write('\n'.join(LOG))
