# 조립품 검사: 간섭(맨 아래·맨 위), 솔리드웍스 질량 특성으로 무게·무게중심·넘어짐 각, 화면 그림, STEP·STL 내보내기.
# 실행: C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 check_asm.py [간섭] [질량] [그림] [내보내기] [검토]   (없으면 검토를 뺀 전부)
# 결과: ../out/검사_조립.txt, ../out/그림_*.bmp, ../export/*.STEP, ../export/stl/*.STL
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from swlib import *
from dims import *
import est

ROOT = os.path.normpath(os.path.join(HERE, '..')); PARTS = os.path.join(ROOT, 'parts'); ASM = os.path.join(ROOT, 'asm'); OUT = os.path.join(ROOT, 'out'); EXP = os.path.join(ROOT, 'export')
LOG = []
def P(*a):
    t = ' '.join(str(x) for x in a); print(t, flush=True); LOG.append(t)
def byref(): return VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
def opendoc(path):
    s = app(); e, w = byref(), byref()
    d = s.OpenDoc6(path, 2 if path.upper().endswith('.SLDASM') else 1, 1, '', e, w)
    if d is None: raise RuntimeError(f'열기 실패 {path} ({e.value})')
    a = byref(); s.ActivateDoc3(os.path.basename(path), False, 0, a)
    got = call(d, 'GetPathName')
    if os.path.normcase(got) != os.path.normcase(path): raise RuntimeError(f'다른 문서가 열림: 바란 것 {path}, 실제 {got}')
    return d
def massprop(m):
    call(m, 'EditRebuild3')
    try: m.ResolveAllLightWeightComponents(False)
    except Exception: pass
    mp = call(m.Extension, 'CreateMassProperty')
    try: mp.UseSystemUnits = True
    except Exception: pass
    c = call(mp, 'CenterOfMass'); mass = call(mp, 'Mass')
    return mass, (c[2] * 1e3, c[0] * 1e3, c[1] * 1e3)          # kg, 로봇 좌표 무게중심 mm
def set_h(m, h):
    m.Parameter('D1@승강높이_z').SystemValue = h * MM
    m.ClearSelection2(True); call(m, 'EditRebuild3')
    for c in m.GetComponents(True):
        if c.Name2.startswith('이동부'):
            got = c.Transform2.ArrayData[10] / MM
            if abs(got - h) > 0.01: raise RuntimeError(f'승강 높이가 안 바뀜: 바란 값 {h}, 실제 {got:.2f}')
            return
    raise RuntimeError('이동부를 못 찾음')
def interference(m, tag):
    mg = call(m, 'InterferenceDetectionManager')
    mg.TreatCoincidenceAsInterference = False; mg.TreatSubAssembliesAsComponents = False
    items = mg.GetInterferences; items = items() if callable(items) else items
    res = []
    for it in (items or []):
        comps = it.Components; comps = comps() if callable(comps) else comps
        res.append((it.Volume * 1e9, [c.Name2 for c in (comps or [])]))
    try: mg.Done()
    except Exception: pass
    res.sort(key=lambda x: -x[0])
    P(f'[간섭 {tag}] {len(res)} 곳')
    for v, names in res: P(f'   {v:9.2f} mm3  ' + ' / '.join(names))
    return res
def shot(m, name, view=7, turn=0.0):
    m.ShowNamedView2('', view); v = m.ActiveView
    try:
        before = v.DisplayMode; v.DisplayMode = 5            # 모서리 표시 음영(swViewDisplayMode_ShadedWithEdges)
        if name.endswith('앞왼쪽'): print('  표시 모드', before, '->', v.DisplayMode, flush=True)
    except Exception as e: print('  표시 모드 못 바꿈', repr(e)[:100], flush=True)
    if turn: v.RotateAboutAxis(turn, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)   # 세로축(솔리드웍스 Y)으로 돌림
    m.ViewZoomtofit2(); p = os.path.join(OUT, f'그림_{name}.bmp')
    ok = m.SaveBMP(p, 1800, 1400); print('  그림', name, ok, flush=True)

def main():
    todo = sys.argv[1:] or ['간섭', '질량', '그림', '내보내기']
    s = app(); os.makedirs(EXP, exist_ok=True); os.makedirs(os.path.join(EXP, 'stl'), exist_ok=True)
    car = opendoc(os.path.join(ASM, '이동부.SLDASM')); mc, cc = massprop(car)
    rob = opendoc(os.path.join(ASM, '로봇_v5.SLDASM')); set_h(rob, H_LOW); mr, cr = massprop(rob)
    if '질량' in todo:
        P('== 무게와 넘어짐 (솔리드웍스 질량 특성) ==')
        P(f'이동부(팔 2개 포함) {mc:.2f} kg, 무게중심 x {cc[0]:.0f} y {cc[1]:.0f} z(h 기준) {cc[2]:.0f}')
        P(f'로봇 전체(맨 아래 h {H_LOW:g}) {mr:.2f} kg, 무게중심 x {cr[0]:.0f} y {cr[1]:.0f} z {cr[2]:.0f}  <- 모델에 넣은 것만. 나사·홈 너트·전선 0.8 kg 은 아래 계산에서 더한다')
        extra = 0.8; ex = (cr[0], 0.0, 250.0)
        def total(h, hand=0.0, stretch=False):
            m = mr + extra; c = [(mr * cr[i] + extra * ex[i]) / m for i in range(3)]
            c[2] += mc * (h - H_LOW) / m
            if stretch:      # 팔 2개의 움직이는 부분(0.45 kg 씩)이 접은 자리에서 앞으로 145, 위로 20 옮겨 감
                c[0] += 2 * 0.45 * 145 / m; c[2] += 2 * 0.45 * 20 / m
            if hand:
                m2 = m + 2 * hand; c = [(m * c[0] + 2 * hand * (ARM_X + 391)) / m2, c[1], (m * c[2] + 2 * hand * (h + 229)) / m2]; m = m2
            return m, c
        rows = (('주행(맨 아래·접음)', H_LOW, 0, False), ('맨 위·접음', H_HIGH, 0, False), ('맨 위·양팔 앞으로 뻗음·손마다 0.5 kg', H_HIGH, 0.5, True))
        for nm, h, hand, st in rows:
            m, c = total(h, hand, st); f, r, s1, s2 = est.tip(c); ff = c[0] / (CAS_X - CAS_OFF)
            P(f'[{nm}] {m:.1f} kg, 무게중심 x {c[0]:.0f} y {c[1]:.0f} z {c[2]:.0f} | 앞 {f:.1f}도, 뒤 {r:.1f}도, 옆 {s1:.1f}도(캐스터가 안쪽으로 돌았을 때 {s2:.1f}도) | 앞 캐스터 짐 {ff * 100:.0f} %')
        m, c = total(H_LOW); ff = c[0] / (CAS_X - CAS_OFF)
        P('== 문턱 (서 있다가 넘는 높이) ==')
        for mu in (0.6, 0.7, 0.8):
            P(f'  마찰 {mu}: 앞 캐스터(지름 {CAS_D:g}, 뒤에서 밀어 줌) {est.step(ff, mu, CAS_D / 2):.1f} mm / 구동 바퀴(지름 {2 * RW:g}, 제 힘) {RW * (1 - 1 / math.sqrt(1 + mu * mu)):.1f} mm')
        json.dump({'carriage': [mc, cc], 'robot_low': [mr, cr]}, open(os.path.join(OUT, '질량.json'), 'w'), indent=1)
    if '간섭' in todo:
        P('== 간섭 검사 (솔리드웍스 간섭 탐지, 맞닿은 면은 간섭으로 치지 않음) ==')
        set_h(rob, 150.0); t = interference(rob, '자체 시험 h 150 (이동판이 기둥 받침대에 박히는 높이라 간섭이 나와야 함)')
        if not t: raise RuntimeError('간섭 탐지 자체 시험 실패: 박히는 높이에서도 0 곳')
        set_h(rob, H_LOW); interference(rob, f'맨 아래 h {H_LOW:g}')
        set_h(rob, H_HIGH); interference(rob, f'맨 위 h {H_HIGH:g}')
        set_h(rob, 500.0); interference(rob, '가운데 h 500')
        P('== 기계 끝까지의 여유 ==')                         # 쓰는 범위 밖으로 조금씩 더 보내 어디서 처음 닿는지 본다
        for h in (H_LOW - 2, H_LOW - 4, H_LOW - 4.5, H_LOW - 6, H_HIGH + 2, H_HIGH + 6):
            set_h(rob, h); interference(rob, f'h {h:g}')
        set_h(rob, H_LOW)
    if '그림' in todo:
        shot(rob, '전체_앞왼쪽', 7); shot(rob, '전체_앞', 1); shot(rob, '전체_옆', 3); shot(rob, '전체_위', 5); shot(rob, '전체_밑', 6)
        shot(rob, '전체_뒤오른쪽', 7, math.pi)
        set_h(rob, H_HIGH); shot(rob, '전체_맨위_앞왼쪽', 7); shot(rob, '전체_맨위_옆', 3); set_h(rob, H_LOW)
        a = byref(); s.ActivateDoc3('이동부.SLDASM', False, 0, a); shot(car, '이동부', 7); shot(car, '이동부_뒤', 7, math.pi)
        s.ActivateDoc3('로봇_v5.SLDASM', False, 0, a)
    if '내보내기' in todo:
        e, w = byref(), byref()
        P('STEP 로봇', rob.Extension.SaveAs(os.path.join(EXP, '로봇_v5.STEP'), 0, 1, NIL, e, w), e.value)
        rec = json.load(open(os.path.join(OUT, '부품_기록.json'), encoding='utf-8'))
        for n, r in rec.items():
            if r.get('kind') != '출력': continue
            d = opendoc(os.path.join(PARTS, n + '.SLDPRT')); e, w = byref(), byref()
            ok1 = d.Extension.SaveAs(os.path.join(EXP, 'stl', n + '.STL'), 0, 1, NIL, e, w)
            ok2 = d.Extension.SaveAs(os.path.join(EXP, n + '.STEP'), 0, 1, NIL, e, w)
            print('  내보냄', n, ok1, ok2, flush=True); s.CloseDoc(call(d, 'GetTitle'))
            a = byref(); s.ActivateDoc3('로봇_v5.SLDASM', False, 0, a)
    if '검토' in todo:                      # 출력 부품을 밝은 색으로 잠깐 바꿔 두 방향에서 찍는다(검은 부품은 그림에서 모양이 안 보여서). 저장하지 않고 닫는다
        os.makedirs(os.path.join(OUT, '검토'), exist_ok=True)
        rec = json.load(open(os.path.join(OUT, '부품_기록.json'), encoding='utf-8'))
        for n, r in rec.items():
            if r.get('kind') != '출력': continue
            d = opendoc(os.path.join(PARTS, n + '.SLDPRT'))
            d.MaterialPropertyValues = [0.85, 0.80, 0.60, 1.0, 1.0, 0.3, 0.3, 0.0, 0.0]; d.GraphicsRedraw2()
            for tag, turn in (('a', 0.0), ('b', math.pi)):
                d.ShowNamedView2('', 7); v = d.ActiveView; v.DisplayMode = 5
                if turn: v.RotateAboutAxis(turn, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
                d.ViewZoomtofit2(); d.SaveBMP(os.path.join(OUT, '검토', f'{n}_{tag}.bmp'), 1200, 900)
            s.CloseDoc(call(d, 'GetTitle')); print('  검토 그림', n, flush=True)
        a = byref(); s.ActivateDoc3('로봇_v5.SLDASM', False, 0, a)
    dock = opendoc(os.path.join(ASM, '충전대_조립.SLDASM')); call(dock, 'EditRebuild3')
    if '내보내기' in todo:
        e, w = byref(), byref(); P('STEP 충전대', dock.Extension.SaveAs(os.path.join(EXP, '충전대_조립.STEP'), 0, 1, NIL, e, w), e.value)
    if '그림' in todo: shot(dock, '충전대', 7)
    for d, fn in ((car, '이동부'), (dock, '충전대_조립'), (rob, '로봇_v5')):      # 부품이 바뀐 뒤에도 조립품 파일이 최신이도록 다시 저장
        a = byref(); s.ActivateDoc3(fn + '.SLDASM', False, 0, a); call(d, 'EditRebuild3'); d.ShowNamedView2('', 7); d.ViewZoomtofit2()
        e, w = byref(), byref(); print('  저장', fn, d.Extension.SaveAs(os.path.join(ASM, fn + '.SLDASM'), 0, 1, NIL, e, w), flush=True)
    open(os.path.join(OUT, '검사_조립.txt'), 'a', encoding='utf-8').write('\n'.join(LOG) + '\n')

if __name__ == '__main__':
    main()
