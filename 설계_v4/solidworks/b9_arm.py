"""SO-101 팔: 공개 STEP(TheRobotStudio SO-ARM100 저장소의 'SO101 Assembly.step')을 그대로 불러와 솔리드웍스 파일로 저장한다.
직접 설계한 것이 아니라 받아 온 형상이다(피처 기록 없음). 실행: python -X utf8 b9_arm.py"""
from swlib import *
src = os.path.join(HERE, '구매품', 'SO101', 'SO101_Assembly.step')
e = I(); imp = sw.GetImportFileData(src)
m = sw.LoadFile4(src, 'r', imp, e)
print('불러오기', m is not None, '오류', e.value)
if m is not None:
    t = m.GetType; print('종류(1 부품, 2 조립)', t, call(m, 'GetTitle'))
    dst = os.path.join(HERE, '구매품', 'SO101', '팔_SO101' + ('.SLDASM' if t == 2 else '.SLDPRT'))
    e2, w2 = I(), I(); ok = m.Extension.SaveAs3(dst, 0, 1 | 2, NIL, NIL, e2, w2); print('저장', ok, e2.value, w2.value)
    if t == 2:
        cs = m.GetComponents(False) or []; print('부품 수', len(cs))
        for c in cs[:400]:
            p = c.GetPathName
            if not p.lower().startswith(HERE.lower()): print('  폴더 밖', p)
        box = m.GetBox(0) if hasattr(m, 'GetBox') else None; print('상자', [round(v * 1000, 1) for v in box] if box else None)
    else:
        print('상자', [round(v * 1000, 1) for v in call(m, 'GetPartBox', True)])
        bs = m.GetBodies2(0, False) or []; print('바디', len(bs))
