# 조립품 검사: 간섭(맨 아래·맨 위), 솔리드웍스 질량 특성으로 무게·무게중심·넘어짐 각, 화면 그림, STEP·STL 내보내기.
# 실행: C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 check_asm.py [간섭] [질량] [그림] [내보내기] [검토]   (없으면 검토를 뺀 전부)
# 결과: ../out/검사_조립.txt, ../out/그림_*.bmp, ../export/*.STEP, ../export/stl/*.STL
import sys, os, json, math, glob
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

def closeup(m, name, keys, hide=(), view=7, turn=0.0, out=0.8):
    """이름에 keys 의 글자가 든 부품에 화면을 맞춰 가까이 찍는다. hide 의 글자가 든 부품은 찍는 동안만 숨긴다"""
    comps = list(m.GetComponents(False) or []); hid = [c for c in comps if any(k in c.Name2 for k in hide)]
    for c in hid: c.Visible = 0
    m.ShowNamedView2('', view); v = m.ActiveView; v.DisplayMode = 5
    if turn: v.RotateAboutAxis(turn, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
    m.ClearSelection2(True); sel = [c for c in comps if any(k in c.Name2 for k in keys)]
    for i, c in enumerate(sel): c.Select4(i > 0, NIL, False)
    m.ViewZoomToSelection(); m.ClearSelection2(True); v.ZoomByFactor(out); call(m, 'GraphicsRedraw2')
    ok = m.SaveBMP(os.path.join(OUT, f'그림_연결_{name}.bmp'), 1600, 1300); print('  그림 연결', name, ok, '맞춘 부품', len(sel), '숨긴 부품', len(hid), flush=True)
    for c in hid: c.Visible = 1

def main():
    todo = sys.argv[1:] or ['간섭', '질량', '그림', '내보내기']
    s = app(); os.makedirs(EXP, exist_ok=True); os.makedirs(os.path.join(EXP, 'stl'), exist_ok=True)
    car = opendoc(os.path.join(ASM, '이동부.SLDASM')); mc, cc = massprop(car)
    rob = opendoc(os.path.join(ASM, '로봇_v6.SLDASM')); set_h(rob, H_LOW); mr, cr = massprop(rob)
    if '질량' in todo:
        P('== 무게와 넘어짐 (솔리드웍스 질량 특성) ==')
        P(f'이동부(팔 2개 포함) {mc:.2f} kg, 무게중심 x {cc[0]:.0f} y {cc[1]:.0f} z(h 기준) {cc[2]:.0f}')
        P(f'로봇 전체(맨 아래 h {H_LOW:g}) {mr:.2f} kg, 무게중심 x {cr[0]:.0f} y {cr[1]:.0f} z {cr[2]:.0f}  <- 모델에 넣은 것만. 나사·홈 너트·전선 1.0 kg 은 아래 계산에서 더한다')
        extra = 1.0; ex = (cr[0], 0.0, 250.0)
        def total(h, hand=0.0, stretch=False, basket=0.0):
            m = mr + extra; c = [(mr * cr[i] + extra * ex[i]) / m for i in range(3)]
            c[2] += mc * (h - H_LOW) / m
            if stretch:      # 팔 2개의 움직이는 부분(0.45 kg 씩)이 접은 자리에서 앞으로 145, 위로 20 옮겨 감
                c[0] += 2 * 0.45 * 145 / m; c[2] += 2 * 0.45 * 20 / m
            if hand:
                m2 = m + 2 * hand; c = [(m * c[0] + 2 * hand * (ARM_X + 391)) / m2, c[1], (m * c[2] + 2 * hand * (h + 229)) / m2]; m = m2
            if basket:       # 뒤 바구니 한가운데, 바닥에서 60 위에 짐
                m2 = m + basket; c = [(m * c[0] + basket * (CV_X[0] + 105)) / m2, c[1], (m * c[2] + basket * (CV_Z1 + 60)) / m2]; m = m2
            return m, c
        rows = (('주행(맨 아래·접음)', H_LOW, 0, False, 0), ('맨 위·접음', H_HIGH, 0, False, 0), ('맨 위·양팔 앞으로 뻗음·손마다 0.5 kg', H_HIGH, 0.5, True, 0),
                ('주행·바구니에 3 kg', H_LOW, 0, False, 3.0), ('맨 위·접음·바구니에 3 kg', H_HIGH, 0, False, 3.0), ('맨 위·접음·바구니에 5 kg', H_HIGH, 0, False, 5.0))
        zr = TIP_GAP; catch = math.degrees(math.atan2(TIP_GAP, -TIP_X))
        for nm, h, hand, st, bk in rows:
            m, c = total(h, hand, st, bk); f, r, s1, s2 = est.tip(c); ff = c[0] / (CAS_X - CAS_OFF); r2 = math.degrees(math.atan2(c[0] - TIP_X, c[2] - zr))
            P(f'[{nm}] {m:.1f} kg, 무게중심 x {c[0]:.0f} y {c[1]:.0f} z {c[2]:.0f} | 앞 {f:.1f}도, 뒤 {r:.1f}도(넘어짐 막이가 받친 뒤 {r2:.1f}도), 옆 {s1:.1f}도(캐스터가 안쪽으로 돌았을 때 {s2:.1f}도) | 앞 캐스터 짐 {ff * 100:.0f} %')
        P(f'  넘어짐 막이: 굴림 바퀴 x {TIP_X:g}, 바닥 틈 {TIP_GAP:g} mm -> 뒤로 {catch:.1f}도 기울면 닿는다. 그 뒤로는 막이가 받침점이 되어 위 괄호의 각까지 버틴다')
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
        for h in (H_LOW - 3, H_LOW - 5, H_LOW - 7, H_LOW - 12, H_HIGH + 5, H_HIGH + 15, H_HIGH + 18):
            set_h(rob, h); interference(rob, f'h {h:g}')
        set_h(rob, H_LOW)
    if '그림' in todo:
        shot(rob, '전체_앞왼쪽', 7); shot(rob, '전체_앞', 1); shot(rob, '전체_옆', 3); shot(rob, '전체_위', 5); shot(rob, '전체_밑', 6)
        shot(rob, '전체_뒤오른쪽', 7, math.pi)
        set_h(rob, H_HIGH); shot(rob, '전체_맨위_앞왼쪽', 7); shot(rob, '전체_맨위_옆', 3); set_h(rob, H_LOW)
        a = byref(); s.ActivateDoc3('이동부.SLDASM', False, 0, a); shot(car, '이동부', 7); shot(car, '이동부_뒤', 7, math.pi)
        s.ActivateDoc3('로봇_v6.SLDASM', False, 0, a)
    if '연결부' in todo:                    # 이음 자리를 가까이서 찍는다. 가리는 부품은 찍는 동안만 숨긴다
        a = byref(); s.ActivateDoc3('이동부.SLDASM', False, 0, a); head = ('카메라머리받침', '서보_STS3215', '카메라요람', '카메라_D435')
        closeup(car, '카메라대_밑동', ('브래킷_2020-7', '브래킷_2020-8', '팔받침'), hide=('팔_SO101',))
        closeup(car, '카메라머리', head); closeup(car, '카메라머리_뒤', head, turn=math.pi)
        closeup(car, '살과_막대', ('이동부살', '어깨막대'), hide=('팔_SO101', '카메라대', '브래킷_2020-7', '브래킷_2020-8') + head)
        closeup(car, '이동판_뒤', ('이동판', '블록_MGN12H', '너트받침'), turn=math.pi)
        s.ActivateDoc3('로봇_v6.SLDASM', False, 0, a)
        closeup(rob, '기둥과_이동부_옆', ('이동부-1/',), hide=('이동부-1/팔_SO101-2', '이동부-1/팔받침-2'), view=3)
    if '장면' in todo:                      # 동작 장면: 모델의 접은 팔을 숨기고, 장면마다 그 자세의 두 팔 메시(make_arm_mesh.py 장면)를 잠깐 넣어 같은 화면으로 찍는다
        D = os.path.join(OUT, '장면'); sc = json.load(open(os.path.join(D, '장면.json'), encoding='utf-8'))
        arms = [c for c in rob.GetComponents(False) if '팔_SO101' in c.Name2]; n0 = len(rob.GetComponents(False))
        for c in arms: c.Visible = 0
        mu = call(s, 'GetMathUtility')
        try: mu._FlagAsMethod('CreateTransform')
        except Exception: pass
        for i, x in enumerate(sc):
            old = (s.GetUserPreferenceIntegerValue(208), s.GetUserPreferenceIntegerValue(210)); s.SetUserPreferenceIntegerValue(208, 0); s.SetUserPreferenceIntegerValue(210, 0); e, w = byref(), byref()
            try: d = s.LoadFile4(os.path.join(D, x['file']), 'r', VARIANT(pythoncom.VT_DISPATCH, None), e)
            finally: s.SetUserPreferenceIntegerValue(208, old[0]); s.SetUserPreferenceIntegerValue(210, old[1])
            if d is None: raise RuntimeError(f"장면 메시 불러오기 실패 {x['file']} ({e.value})")
            set_color(d, (0.82, 0.80, 0.74)); pp = os.path.join(D, f"장면_{x['name']}.SLDPRT"); d.Extension.SaveAs(pp, 0, 1, NIL, e, w)
            a = byref(); s.ActivateDoc3('로봇_v6.SLDASM', False, 0, a); set_h(rob, x['h'])
            c = rob.AddComponent5(pp, 0, '', False, '', 0, 0, 0)
            if c is None: raise RuntimeError('장면 메시 넣기 실패 ' + x['name'])
            rob.ClearSelection2(True); c.Select4(False, NIL, False); rob.UnfixComponent()          # AddComponent5 는 부품 상자 가운데를 준 점에 놓는다: 원점끼리 맞게 변환을 직접 준다
            c.Transform2 = mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)))
            rob.ClearSelection2(True); c.Select4(False, NIL, False); rob.FixComponent(); rob.ClearSelection2(True)
            shade_without_edges(rob, [c])
            if i == 0:                      # 첫 장면(가장 큰 자세)에 화면을 맞추고 그 뒤로는 화면을 건드리지 않는다
                rob.ShowNamedView2('', 7); v = rob.ActiveView; v.DisplayMode = 5; rob.ViewZoomtofit2()
            call(rob, 'GraphicsRedraw2'); print('  그림 장면', x['name'], rob.SaveBMP(os.path.join(OUT, f"그림_장면_{i}_{x['name']}.bmp"), 3200, 3200), flush=True)
            rob.ClearSelection2(True); c.Select4(False, NIL, False); rob.Extension.DeleteSelection2(0); s.CloseDoc(os.path.basename(pp))
        for c in arms: c.Visible = 1
        set_h(rob, H_LOW)
        if len(rob.GetComponents(False)) != n0: raise RuntimeError('장면 메시가 조립품에 남았다: 저장하지 않고 멈춘다')
        for f in glob.glob(os.path.join(D, '*.SLDPRT')):          # 잠깐 만든 장면 부품 지우기(솔리드웍스가 아직 잡고 있으면 다음 실행 때 지워진다)
            try: os.remove(f)
            except OSError: pass
    if '내보내기' in todo:
        e, w = byref(), byref()
        P('STEP 로봇', rob.Extension.SaveAs(os.path.join(EXP, '로봇_v6.STEP'), 0, 1, NIL, e, w), e.value)
        rec = json.load(open(os.path.join(OUT, '부품_기록.json'), encoding='utf-8'))
        for n, r in rec.items():
            if r.get('kind') != '출력': continue
            d = opendoc(os.path.join(PARTS, n + '.SLDPRT')); e, w = byref(), byref()
            ok1 = d.Extension.SaveAs(os.path.join(EXP, 'stl', n + '.STL'), 0, 1, NIL, e, w) if r['kind'] == '출력' else '-'
            ok2 = d.Extension.SaveAs(os.path.join(EXP, n + '.STEP'), 0, 1, NIL, e, w)
            print('  내보냄', n, ok1, ok2, flush=True); s.CloseDoc(call(d, 'GetTitle'))
            a = byref(); s.ActivateDoc3('로봇_v6.SLDASM', False, 0, a)
    if '검토' in todo:                      # 출력 부품을 밝은 색으로 잠깐 바꿔 두 방향에서 찍는다(검은 부품은 그림에서 모양이 안 보여서). 저장하지 않고 닫는다
        os.makedirs(os.path.join(OUT, '검토'), exist_ok=True)
        rec = json.load(open(os.path.join(OUT, '부품_기록.json'), encoding='utf-8'))
        for n, r in rec.items():
            if r.get('kind') != '출력': continue
            d = opendoc(os.path.join(PARTS, n + '.SLDPRT'))
            set_color(d, (0.85, 0.80, 0.60)); d.GraphicsRedraw2()
            for tag, turn in (('a', 0.0), ('b', math.pi)):
                d.ShowNamedView2('', 7); v = d.ActiveView; v.DisplayMode = 5
                if turn: v.RotateAboutAxis(turn, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
                d.ViewZoomtofit2(); d.SaveBMP(os.path.join(OUT, '검토', f'{n}_{tag}.bmp'), 1200, 900)
            s.CloseDoc(call(d, 'GetTitle')); print('  검토 그림', n, flush=True)
        a = byref(); s.ActivateDoc3('로봇_v6.SLDASM', False, 0, a)
    dock = opendoc(os.path.join(ASM, '충전대_조립.SLDASM')); call(dock, 'EditRebuild3')
    if '내보내기' in todo:
        e, w = byref(), byref(); P('STEP 충전대', dock.Extension.SaveAs(os.path.join(EXP, '충전대_조립.STEP'), 0, 1, NIL, e, w), e.value)
    if '그림' in todo: shot(dock, '충전대', 7, math.pi)
    for d, fn in ((car, '이동부'), (dock, '충전대_조립'), (rob, '로봇_v6')):      # 부품이 바뀐 뒤에도 조립품 파일이 최신이도록 다시 저장
        a = byref(); s.ActivateDoc3(fn + '.SLDASM', False, 0, a); call(d, 'EditRebuild3'); d.ShowNamedView2('', 7); d.ViewZoomtofit2()
        e, w = byref(), byref(); print('  저장', fn, d.Extension.SaveAs(os.path.join(ASM, fn + '.SLDASM'), 0, 1, NIL, e, w), flush=True)
    open(os.path.join(OUT, '검사_조립.txt'), 'a' if sys.argv[1:] else 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')   # 전부 돌리면 새로 쓰고, 골라 돌리면 덧붙인다

if __name__ == '__main__':
    main()
