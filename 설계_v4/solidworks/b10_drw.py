"""도면(SLDDRW + PDF)과 부품표. 가공 부품마다 3면도 + 모델 치수, 전체 조립도 1장. 실행: python -X utf8 b10_drw.py"""
from swlib import *
import glob, json, collections
close_all()
D = os.path.join(HERE, '도면'); os.makedirs(D, exist_ok=True)
tpl = sw.GetUserPreferenceStringValue(10) or sw.GetUserPreferenceStringValue(8).replace('파트.prtdot', '도면.drwdot')
NOTE = '일반 공차 KS B ISO 2768-m, 모서리 C0.3, 재질·가공은 표제 아래 주기 참조'
def prop(m, k):
    try:
        r = m.Extension.CustomPropertyManager('').Get6(k, False, '', '', False, False)
        return r[2] if isinstance(r, tuple) and len(r) > 2 and r[2] else (r[1] if isinstance(r, tuple) else '')
    except Exception: return ''
def drawing(path, name, extra=''):
    m = sw.OpenDoc6(path, 2 if path.upper().endswith('SLDASM') else 1, 1, '', I(), I())
    info = ' / '.join(x for x in (prop(m, '규격'), prop(m, '가공')) if x)
    d = sw.NewDocument(tpl, 8, 0.42, 0.297)
    if d is None: log('도면 새 문서 실패', name); return
    ok = d.Create3rdAngleViews2(path)
    try: n = d.InsertModelAnnotations3(0, 32768 | 8, True, True, False, False)
    except Exception as e: n = None; log('  치수 넣기 예외', repr(e)[:60])
    try:
        nt = d.InsertNote(f'{name}\n{info}\n{NOTE}{extra}')
        if nt is not None: nt.SetTextPoint(0.02, 0.285, 0)
    except Exception as e: log('  주기 예외', repr(e)[:60])
    call(d, 'EditRebuild3')
    p1 = os.path.join(D, name + '.SLDDRW'); e, w = I(), I()
    a = d.Extension.SaveAs3(p1, 0, 1, NIL, NIL, e, w); b = d.Extension.SaveAs3(os.path.join(D, name + '.PDF'), 0, 1, NIL, NIL, I(), I())
    log(f'도면 {name}: 3면도 {ok}, 치수 {len(n) if n else 0} 개, SLDDRW {a}, PDF {b}')
    sw.CloseDoc(name + '.SLDDRW'); sw.CloseDoc(os.path.basename(path))
made = []
for sub in ('하체', '기둥', '이동부', '충전대'):
    for f in sorted(glob.glob(os.path.join(HERE, sub, '*.SLDPRT'))):
        nm = os.path.basename(f)[:-7]
        if nm.endswith('_R') or nm.startswith('~') or nm == '팔받침': continue
        m = sw.OpenDoc6(f, 1, 1, '', I(), I()); k = prop(m, '구분'); sw.CloseDoc(os.path.basename(f))
        if k == '가공': drawing(f, nm); made.append(nm)
log('가공 부품 도면', len(made), made)
open(os.path.join(HERE, '검사', '도면_기록.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
