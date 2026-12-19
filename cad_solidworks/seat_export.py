# 열려 있는 팔받침.SLDPRT 를 STEP·STL 로 다시 내보낸다. STL 은 모델 좌표 그대로(양수 공간으로 옮기지 않음), 고운 품질.
import os, sys, pythoncom, win32com.client
from win32com.client import VARIANT
HERE = os.path.dirname(os.path.abspath(__file__)); NIL = VARIANT(pythoncom.VT_DISPATCH, None)
sw = win32com.client.GetActiveObject('SldWorks.Application')
model = [d for d in sw.GetDocuments if d.GetTitle.startswith('팔받침')][0]
old_t, old_q = sw.GetUserPreferenceToggle(71), sw.GetUserPreferenceIntegerValue(78)   # swSTLDontTranslateToPositive, swSTLQuality
print('이전 설정: 양수공간 안 옮김', old_t, '품질', old_q)
try:
    sw.SetUserPreferenceToggle(71, True); sw.SetUserPreferenceIntegerValue(78, 2)     # 2 = 고움
    e = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0); w = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    for fn in sys.argv[1:] or ('팔받침.STEP', '팔받침.STL'):
        p = os.path.join(HERE, fn); print(fn, model.Extension.SaveAs(p, 0, 3, NIL, e, w), e.value, w.value, os.path.getsize(p))
finally:
    sw.SetUserPreferenceToggle(71, old_t); sw.SetUserPreferenceIntegerValue(78, old_q)
