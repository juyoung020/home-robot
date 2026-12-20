# 조립 설명서용 메시: 조립품에 쓰인 부품마다 STL 을 하나씩 쓴다(부품 자기 좌표, 솔리드웍스 축, mm).
# 실행(전용 솔리드웍스가 켜져 있어야 함): C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 mesh.py
# 결과: %LOCALAPPDATA%\home-robot\mesh\<부품>.STL (저장소에는 넣지 않는다. 그림을 다시 만들 때만 쓴다)
import os, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(ROOT, 'cad'))
from swlib import *

def byref(): return VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
def opendoc(path):
    e, w = byref(), byref(); d = app().OpenDoc6(path, 1, 1, '', e, w)
    if d is None: raise RuntimeError(f'열기 실패 {path} ({e.value})')
    return d

CACHE = os.path.join(os.environ['LOCALAPPDATA'], 'home-robot', 'mesh'); os.makedirs(CACHE, exist_ok=True)
asm = json.load(open(os.path.join(ROOT, 'out', '조립_기록.json'), encoding='utf-8'))
names = sorted({i['part'] for g in asm.values() for i in g['items']} - {'이동부'})
SRC = {'팔받침': os.path.join(ROOT, '..', 'cad_solidworks', '팔받침.SLDPRT')}
s = app()
for n in names:
    out = os.path.join(CACHE, n + '.STL')
    if os.path.exists(out): continue
    if n == '팔_SO101':                                  # 그래픽 바디라 솔리드웍스가 STL 로 못 쓴다: 만들 때 쓴 STL 그대로
        shutil.copy(os.path.join(ROOT, 'parts', '팔_SO101_접음.STL'), out); print('복사', n); continue
    d = opendoc(os.path.normpath(SRC.get(n, os.path.join(ROOT, 'parts', n + '.SLDPRT')))); e, w = byref(), byref()
    ok = d.Extension.SaveAs(out, 0, 1, NIL, e, w)
    print('내보냄', n, ok, e.value, flush=True); s.CloseDoc(call(d, 'GetTitle'))
print('끝', len(names))
