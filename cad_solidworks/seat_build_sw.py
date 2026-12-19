# 솔리드웍스(켜져 있어야 함)에 팔 받침을 스케치·피처로 만든다. 단계마다 부피·무게중심을 쌍둥이 값과 대조한다.
# 실행: C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 seat_build_sw.py
import json, math, os, sys
import pythoncom, win32com.client, win32com.client.dynamic
from win32com.client import VARIANT
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import seat_params as P

MM = 0.001
NIL = VARIANT(pythoncom.VT_DISPATCH, None)
STAGES = {s['name']: s for s in json.load(open(os.path.join(HERE, 'seat_twin_stages.json')))}
LOG = []


def log(*a):
    LOG.append(' '.join(str(x) for x in a)); print(*a, flush=True)


def call(o, name, *a):
    v = getattr(o, name)
    if isinstance(v, win32com.client.dynamic.CDispatch): return v      # 인자 없는 호출은 이미 실행돼 돌아온다
    return v(*a) if callable(v) else v


sw = win32com.client.GetActiveObject('SldWorks.Application')
tpl = sw.GetUserPreferenceStringValue(8)            # swDefaultTemplatePart
old_dim_input = sw.GetUserPreferenceToggle(10)      # swInputDimValOnCreate
sw.SetUserPreferenceToggle(10, False)
for _t in sys.argv[1:]: sw.CloseDoc(_t)      # 실패한 앞 시도 문서 닫기(저장 안 함)
model = sw.NewDocument(tpl, 0, 0, 0)
ext, sm, fm = model.Extension, model.SketchManager, model.FeatureManager
log('새 문서', call(model, 'GetTitle'))


def sel(name, typ, x=0, y=0, z=0, append=False, mark=0):
    ok = ext.SelectByID2(name, typ, x * MM, y * MM, z * MM, append, mark, NIL, 0)
    if not ok: log('  선택 실패', name, typ, x, y, z)
    return ok


def massprop():
    st = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    r = ext.GetMassProperties2(1, st, True)
    return r[3] * 1e9, [r[0] * 1e3, r[1] * 1e3, r[2] * 1e3]


def matches(stage, tol_v=1.0, tol_c=0.02):
    try: v, c = massprop()
    except Exception as e: return False, repr(e)
    s = STAGES[stage]
    ok = abs(v - s['vol']) < tol_v and all(abs(a - b) < tol_c for a, b in zip(c, s['com']))
    return ok, f"부피 {v:.1f} (기대 {s['vol']:.1f}) 중심 {[round(x, 3) for x in c]} (기대 {[round(x, 3) for x in s['com']]})"


class Sk:
    """기준면에 스케치를 열고, 모델 좌표(mm)로 그린다."""
    def __init__(self, plane):
        model.ClearSelection2(True)
        sel(plane, 'PLANE')
        sm.InsertSketch(True)
        self.sk = sm.ActiveSketch
        a = self.sk.ModelToSketchTransform.ArrayData
        self.a = a
        sm.AddToDB = True
        sm.DisplayWhenAdded = False

    def uv(self, X, Y, Z):
        a = self.a
        p = (X * MM, Y * MM, Z * MM)
        u = p[0] * a[0] + p[1] * a[3] + p[2] * a[6] + a[9]
        v = p[0] * a[1] + p[1] * a[4] + p[2] * a[7] + a[10]
        return u, v

    def poly(self, pts):
        q = [self.uv(*p) for p in pts]
        for i in range(len(q)):
            (u0, v0), (u1, v1) = q[i], q[(i + 1) % len(q)]
            sm.CreateLine(u0, v0, 0, u1, v1, 0)

    def circle(self, X, Y, Z, d):
        u, v = self.uv(X, Y, Z)
        sm.CreateCircleByRadius(u, v, 0, d / 2 * MM)

    def close(self, name):
        sm.AddToDB = False
        sm.DisplayWhenAdded = True
        model.ClearSelection2(True)
        try:
            # 원점을 기준으로 관계·치수를 자동으로 채워 완전 정의한다
            ext.SelectByID2('Point1@원점', 'EXTSKETCHPOINT', 0, 0, 0, False, 6, NIL, 0)
            pt = model.SelectionManager.GetSelectedObject6(1, -1)
            st = sm.FullyDefineSketch(True, True, 1023, True, 1, pt, 1, pt, -1, -1)
        except Exception as e:
            st = 'FullyDefineSketch 예외 ' + repr(e)[:80]
        cs = call(self.sk, 'GetConstrainedStatus')
        sm.InsertSketch(True)
        f = call(model, 'FeatureByPositionReverse', 0)
        f.Name = name
        log(f'  스케치 {name}: 완전정의 호출={st} 구속상태={cs} (3=완전 정의)')
        return name


def undo_last(names):
    model.ClearSelection2(True)
    for n in names: sel(n, 'BODYFEATURE', append=True)
    model.EditDelete()


def boss(sketch, name, stage, depth=None, mid=False, start=0.0):
    """돌출. 방향 조합을 바꿔 가며 쌍둥이 값과 맞는 것을 남긴다."""
    for d in (False, True):
        for fs in ((False, True) if start else (False,)):
            model.ClearSelection2(True); sel(sketch, 'SKETCH')
            f = fm.FeatureExtrusion3(True, False, d, 6 if mid else 0, 0, depth * MM, 0, False, False, False, False, 0, 0,
                                     False, False, False, False, True, False, True, 3 if start else 0, start * MM, fs)
            if f is None: continue
            ok, msg = matches(stage)
            if ok:
                f.Name = name; log(f'{name}: 방향={d} 시작뒤집기={fs} | {msg}'); return f
            model.ClearSelection2(True); f.Select2(False, 0); ext.DeleteSelection2(0)   # 피처만 지우고 스케치는 남김
            if mid: break
    raise RuntimeError(f'{name}: 맞는 방향을 찾지 못함')


def cut(sketch, name, stage, depth=None, start=0.0):
    for d in (False, True):
        for fs in ((False, True) if start else (False,)):
            model.ClearSelection2(True); sel(sketch, 'SKETCH')
            through = depth is None
            f = fm.FeatureCut4(True, False, d, 1 if through else 0, 0, (0.01 if through else depth * MM), 0,
                               False, False, False, False, 0, 0, False, False, False, False, False,
                               True, True, False, False, False, 3 if start else 0, start * MM, fs, False)
            if f is None: continue
            ok, msg = matches(stage)
            if ok:
                f.Name = name; log(f'{name}: 방향={d} 시작뒤집기={fs} | {msg}'); return f
            model.ClearSelection2(True); f.Select2(False, 0); ext.DeleteSelection2(0)
    raise RuntimeError(f'{name}: 맞는 방향을 찾지 못함')


try:
    T, W = P.T, P.HALF_W
    # 1. 받침판
    s = Sk('윗면'); s.poly([(-W, 0, P.Z_REAR), (W, 0, P.Z_REAR), (W, 0, P.Z_FRONT), (-W, 0, P.Z_FRONT)]); n = s.close('스케치_받침판')
    boss(n, '받침판', 'plate', depth=T)
    # 2. 앞턱: 프로파일 앞면에 닿는 턱
    zf = P.BAR_FRONT
    s = Sk('우측면'); s.poly([(0, -T, zf), (0, -T - P.BAR_H, zf), (0, -T - P.BAR_H, zf + P.LIP_T), (0, -T, zf + P.LIP_T)]); n = s.close('스케치_앞턱')
    boss(n, '앞턱', 'lip', depth=2 * W, mid=True)
    # 3·4. 보강 리브 (오른쪽 두 개, 나중에 대칭)
    tri = [(0, -T, zf + P.LIP_T), (0, -T - P.BAR_H, zf + P.LIP_T), (0, -T, P.Z_FRONT)]
    for x0, nm, stg in ((P.RIB_X[0], '리브_안쪽', 'rib_in'), (P.RIB_X[1], '리브_바깥쪽', 'rib_out')):
        s = Sk('우측면'); s.poly(tri); n = s.close('스케치_' + nm)
        boss(n, nm, stg, depth=P.RIB_T, start=x0)
    # 5. 팔 볼트 구멍 (M4 통과)
    s = Sk('윗면')
    for x, z in P.ARM_HOLES: s.circle(x, 0, z, P.ARM_HOLE_D)
    n = s.close('스케치_팔볼트구멍'); cut(n, '팔볼트구멍_M4', 'arm_holes')
    # 6. 너트 자리 (밑면에서 NUT_DEPTH)
    R = P.NUT_AF / 2 / math.cos(math.pi / 6)
    s = Sk('윗면')
    for x, z in P.ARM_HOLES:
        s.poly([(x + R * math.cos(math.radians(60 * i)), 0, z + R * math.sin(math.radians(60 * i))) for i in range(6)])
    n = s.close('스케치_너트자리'); cut(n, '너트자리_M4', 'nuts', depth=P.NUT_DEPTH, start=T - P.NUT_DEPTH)
    # 7. 프로파일 볼트 구멍 (M5 통과)
    s = Sk('윗면')
    for z in P.SLOT_Z: s.circle(P.BAR_HOLE_X, 0, z, P.BAR_HOLE_D)
    n = s.close('스케치_프로파일볼트구멍'); cut(n, '프로파일볼트구멍_M5', 'bar_holes')
    # 8. 좌우 대칭
    done = False
    for mf, mp in ((1, 2), (4, 1)):
        model.ClearSelection2(True)
        for nm in ('리브_안쪽', '리브_바깥쪽', '팔볼트구멍_M4', '너트자리_M4', '프로파일볼트구멍_M5'): sel(nm, 'BODYFEATURE', append=True, mark=mf)
        sel('우측면', 'PLANE', append=True, mark=mp)
        f = fm.InsertMirrorFeature2(False, False, False, False, 0)
        if f is None: continue
        ok, msg = matches('mirror')
        if ok: f.Name = '좌우대칭'; log(f'좌우대칭: 표시 {mf},{mp} | {msg}'); done = True; break
        model.ClearSelection2(True); f.Select2(False, 0); ext.DeleteSelection2(0)
    if not done: raise RuntimeError('좌우대칭 실패')
    # 9. 판 모서리 둥글림: 모서리는 좌표로 찾아 직접 고른다(화면 방향에 따라 달라지는 점 선택을 쓰지 않는다)
    def seldata(mark):
        d = call(model.SelectionManager, 'CreateSelectData'); d.Mark = mark; return d
    def body(): return model.GetBodies2(0, True)[0]
    def near(a, b): return abs(a - b) < 1e-4
    model.ClearSelection2(True)
    n_e = 0
    for e in call(body(), 'GetEdges'):
        v0, v1 = call(e, 'GetStartVertex'), call(e, 'GetEndVertex')
        if v0 is None or v1 is None: continue
        p0, p1 = [c * 1e3 for c in call(v0, 'GetPoint')], [c * 1e3 for c in call(v1, 'GetPoint')]
        if near(p0[0], p1[0]) and near(p0[2], p1[2]) and near(abs(p0[0]), W) and (near(p0[2], P.Z_REAR) or near(p0[2], P.Z_FRONT)) \
                and near(max(p0[1], p1[1]), 0) and near(min(p0[1], p1[1]), -T):
            e.Select4(True, seldata(1)); n_e += 1
    f = fm.FeatureFillet(195, P.CORNER_R * MM, 0, 0)
    ok, msg = matches('fillet'); log('모서리둥글림: 고른 모서리', n_e, f is not None, ok, msg)
    if f is not None: f.Name = '모서리둥글림'
    if not ok: raise RuntimeError('모서리둥글림 불일치')
    # 10. 윗면 모따기(출력할 때 판에 닿는 면의 가장자리)
    model.ClearSelection2(True)
    top = None
    for fc in call(body(), 'GetFaces'):
        nrm = call(fc, 'Normal'); bx = call(fc, 'GetBox')
        if nrm[1] > 0.99 and near(bx[1] * 1e3, 0) and near(bx[4] * 1e3, 0) and (top is None or call(fc, 'GetArea') > call(top, 'GetArea')): top = fc
    top.Select4(False, seldata(0))
    f = fm.InsertFeatureChamfer(4, 1, P.TOP_CHAMFER * MM, math.radians(45), 0, 0, 0, 0)
    ok, msg = matches('chamfer', tol_v=3.0, tol_c=0.03); log('윗면모따기:', f is not None, ok, msg)
    if f is not None: f.Name = '윗면모따기'
    if not ok: raise RuntimeError('윗면모따기 불일치')
    model.ClearSelection2(True)
    model.ForceRebuild3(False)
    box = call(model, 'GetPartBox', True)
    log('상자(mm)', [round(v * 1e3, 3) for v in box])
    model.ShowNamedView2('*Isometric', 7); model.ViewZoomtofit2()
    try:
        cp = ext.CustomPropertyManager('')
        for k, v in (('설명', 'SO-101 팔 받침 (2040 어깨 막대용)'), ('재질', 'PLA'), ('볼트', 'M4x25 접시머리 4 + M4 너트 4, M5x16 4 + 와셔 + 20 계열 홈 너트 4')): cp.Add3(k, 30, v, 2)
    except Exception as ex: log('사용자 속성 실패', repr(ex)[:80])
    e = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0); w = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    p = os.path.join(HERE, '팔받침.SLDPRT')
    log('저장 팔받침.SLDPRT', ext.SaveAs(p, 0, 1, NIL, e, w), '오류', e.value, '경고', w.value, os.path.getsize(p))
    names = []; f = call(model, 'FirstFeature')
    while f is not None:
        names.append(f.Name); f = call(f, 'GetNextFeature')
    log('피처 나무:', ' > '.join(names[names.index('원점') + 1:]))
    try:
        bmp = os.path.join(HERE, '_render', 'sw_view.bmp'); os.makedirs(os.path.dirname(bmp), exist_ok=True)
        log('화면 그림', model.SaveBMP(bmp, 1600, 1200))
    except Exception as ex: log('화면 그림 실패', repr(ex)[:80])
finally:
    sw.SetUserPreferenceToggle(10, old_dim_input)
    open(os.path.join(HERE, 'seat_build_log.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))
