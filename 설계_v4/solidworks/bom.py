"""부품표: 전체 조립(로봇)과 충전대를 훑어 부품별 수량·구분·규격·무게를 모은다. 실행: python -X utf8 bom.py -> 검사/부품표.json"""
from swlib import *
import json, collections
def prop(m, k):
    try:
        r = m.Extension.CustomPropertyManager('').Get6(k, False, '', '', False, False)
        return (r[2] or r[1]) if isinstance(r, tuple) else ''
    except Exception: return ''
rows = collections.OrderedDict()
for an in ('로봇', '충전대'):
    A, e, w = open_asm(an)
    for c in (A.m.GetComponents(False) or []):
        pth = c.GetPathName
        if not pth.upper().endswith('SLDPRT'): continue
        md = c.GetModelDoc2
        if md is None: continue
        nm = prop(md, '품명') or os.path.basename(pth)[:-7]
        r = rows.setdefault(nm, dict(name=nm, n=0, kind=prop(md, '구분'), spec=prop(md, '규격'), mat=prop(md, '재질'), proc=prop(md, '가공'), length=prop(md, '길이'), where=an))
        r['n'] += 1
        if 'kg' not in r:
            try: r['kg'] = md.Extension.GetMassProperties2(1, I(), True)[5]
            except Exception: r['kg'] = 0
json.dump(list(rows.values()), open(os.path.join(HERE, '검사', '부품표.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('부품 종류', len(rows), '개수', sum(r['n'] for r in rows.values()))
