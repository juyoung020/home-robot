# 솔리드웍스(켜져 있어야 함)를 조작하는 바탕 함수. 치수는 모두 로봇 좌표(mm): x 앞, y 왼쪽, z 위.
# 솔리드웍스 좌표로는 X = 로봇 y, Y = 로봇 z, Z = 로봇 x (정면에서 보면 로봇 앞이 보인다).
# 실행: C:\tools\solidworks-mcp\.venv\Scripts\python.exe -X utf8 <스크립트>
import os, math, pythoncom, win32com.client, win32com.client.dynamic
from win32com.client import VARIANT

MM = 0.001
NIL = VARIANT(pythoncom.VT_DISPATCH, None)
BASE = {'x': '정면', 'y': '우측면', 'z': '윗면'}      # 로봇 축에 수직인 기준면
SWI = {'x': 2, 'y': 0, 'z': 1}                        # 로봇 축 -> 솔리드웍스 좌표 번호
UV = {'x': ('y', 'z'), 'y': ('x', 'z'), 'z': ('x', 'y')}   # 그 면 위에서 쓰는 두 좌표
_sw = None


def app():
    """이 작업 전용 솔리드웍스 인스턴스에 붙는다(_sw_pid.txt 의 프로세스 번호). 같은 PC 의 다른 작업이 쓰는 솔리드웍스를 건드리지 않는다."""
    global _sw
    if _sw is None:
        pid = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_sw_pid.txt')).read().strip()
        rot = pythoncom.GetRunningObjectTable(); ctx = pythoncom.CreateBindCtx(0)
        for mk in rot:
            if mk.GetDisplayName(ctx, None) == 'SolidWorks_PID_' + pid:
                _sw = win32com.client.dynamic.Dispatch(rot.GetObject(mk).QueryInterface(pythoncom.IID_IDispatch)); break
        else:
            raise RuntimeError('전용 솔리드웍스 인스턴스(PID ' + pid + ')가 없다. 솔리드웍스를 하나 더 켜고 그 번호를 _sw_pid.txt 에 적는다.')
        _sw.SetUserPreferenceToggle(10, False)        # 치수 입력 창 띄우지 않기
    return _sw


def set_color(m, color):
    """문서 색(불투명). 실수 배열로 넘겨야 한다: 파이썬 리스트를 그대로 주면 자리가 어긋나 반투명이 된다"""
    v = (float(color[0]), float(color[1]), float(color[2]), 1.0, 1.0, 0.3, 0.3, 0.0, 0.0)
    m.MaterialPropertyValues = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, v)
    for b in (m.GetBodies2(0, False) or []):                  # 화면에는 바디에 준 색이 나온다
        b.MaterialPropertyValues2 = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, v)


def shade_without_edges(asm, comps):
    """조립품 안의 부품들을 모서리 없는 음영으로 보이게 한다(부품을 고르고 '부품 표시: 음영' 명령 2566). 조립품이 활성 문서여야 한다"""
    asm.ClearSelection2(True)
    for i, c in enumerate(comps): c.Select4(i > 0, NIL, False)
    ok = app().RunCommand(2566, ''); asm.ClearSelection2(True)
    return ok

def call(o, name, *a):
    v = getattr(o, name)
    if isinstance(v, win32com.client.dynamic.CDispatch): return v
    return v(*a) if callable(v) else v


def r2s(p):
    """로봇 좌표 (x, y, z) mm -> 솔리드웍스 좌표 m"""
    return (p[1] * MM, p[2] * MM, p[0] * MM)


def s2r(p):
    return (p[2] * 1e3, p[0] * 1e3, p[1] * 1e3)


def p3(axis, n, u, v):
    """기준 축 값 n 과 면 위 좌표 (u, v) -> 로봇 좌표"""
    d = {axis: n, UV[axis][0]: u, UV[axis][1]: v}
    return (d['x'], d['y'], d['z'])


class Part:
    last = None            # 가장 최근에 만든 문서(실패했을 때 이 문서만 닫는다)
    def __init__(self, name, folder, define=True):
        s = app()
        self.m = s.NewDocument(s.GetUserPreferenceStringValue(8), 0, 0, 0)
        if self.m is None: raise RuntimeError('새 파트 문서를 만들지 못함')
        self.title = call(self.m, 'GetTitle'); Part.last = self
        self.ext, self.sm, self.fm = self.m.Extension, self.m.SketchManager, self.m.FeatureManager
        self.name, self.folder, self.define = name, folder, define
        self.planes, self.log = {}, []

    # ---- 고르기 ----
    def sel(self, name, typ, append=False, mark=0):
        ok = self.ext.SelectByID2(name, typ, 0, 0, 0, append, mark, NIL, 0)
        if not ok: self.note('선택 실패 ' + name)
        return ok

    def note(self, *a):
        t = ' '.join(str(x) for x in a); self.log.append(t); print('  [' + self.name + ']', t, flush=True)

    # ---- 기준면 ----
    def plane(self, axis, v):
        if abs(v) < 1e-9: return BASE[axis]
        key = (axis, round(v, 4))
        if key in self.planes: return self.planes[key]
        nm = f'면_{axis}{v:g}'
        for flip in (0, 256):
            self.m.ClearSelection2(True); self.sel(BASE[axis], 'PLANE')
            f = self.fm.InsertRefPlane(8 + flip, abs(v) * MM, 0, 0, 0, 0)
            if f is None: continue
            t = call(f, 'GetSpecificFeature2').Transform.ArrayData
            if abs(t[9 + SWI[axis]] - v * MM) < 1e-7:
                f.Name = nm; self.planes[key] = nm; return nm
            self.m.ClearSelection2(True); f.Select2(False, 0); self.ext.DeleteSelection2(0)
        raise RuntimeError(f'{self.name}: 기준면 {nm} 실패')

    # ---- 스케치 ----
    def _sketch(self, name, axis, n, shapes, define=None):
        m, sm = self.m, self.sm
        m.ClearSelection2(True); self.sel(self.plane(axis, n), 'PLANE')
        sm.InsertSketch(True)
        sk = sm.ActiveSketch; a = sk.ModelToSketchTransform.ArrayData
        def uv(p):
            q = r2s(p)
            return (q[0] * a[0] + q[1] * a[3] + q[2] * a[6] + a[9], q[0] * a[1] + q[1] * a[4] + q[2] * a[7] + a[10])
        sm.AddToDB = True; sm.DisplayWhenAdded = False
        for s in shapes:
            k = s[0]
            if k == 'rect':
                u0, u1, v0, v1 = s[1:5]; pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            elif k == 'poly': pts = list(s[1])
            elif k == 'circle':
                c = uv(p3(axis, n, s[1], s[2])); sm.CreateCircleByRadius(c[0], c[1], 0, s[3] / 2 * MM); continue
            elif k == 'slot':                      # 긴 구멍: (u0, v0, u1, v1, 폭). 양 끝 반원은 12 각으로 그린다
                u0, v0, u1, v1, w = s[1:6]; ang = math.atan2(v1 - v0, u1 - u0); r = w / 2; pts = []
                for i in range(13): t = ang - math.pi / 2 + math.pi * i / 12; pts.append((u1 + r * math.cos(t), v1 + r * math.sin(t)))
                for i in range(13): t = ang + math.pi / 2 + math.pi * i / 12; pts.append((u0 + r * math.cos(t), v0 + r * math.sin(t)))
            else: raise ValueError(k)
            q = [uv(p3(axis, n, u, v)) for u, v in pts]
            for i in range(len(q)):
                (x0, y0), (x1, y1) = q[i], q[(i + 1) % len(q)]
                sm.CreateLine(x0, y0, 0, x1, y1, 0)
        sm.AddToDB = False; sm.DisplayWhenAdded = True
        cs = '-'
        if (self.define if define is None else define):
            try:
                m.ClearSelection2(True)
                self.ext.SelectByID2('Point1@원점', 'EXTSKETCHPOINT', 0, 0, 0, False, 6, NIL, 0)
                pt = m.SelectionManager.GetSelectedObject6(1, -1)
                sm.FullyDefineSketch(True, True, 1023, True, 1, pt, 1, pt, -1, -1)
                cs = call(sk, 'GetConstrainedStatus')
            except Exception as e: cs = 'x'
        sm.InsertSketch(True)
        f = call(m, 'FeatureByPositionReverse', 0); f.Name = name
        return name, cs

    # ---- 피처 ----
    def add(self, name, axis, a, b, shapes, define=None):
        """axis 방향으로 a ~ b 구간에 살을 붙인다"""
        sk, cs = self._sketch('스케치_' + name, axis, (a + b) / 2, shapes, define)
        self.m.ClearSelection2(True); self.sel(sk, 'SKETCH')
        f = self.fm.FeatureExtrusion3(True, False, False, 6, 0, abs(b - a) * MM, 0, False, False, False, False, 0, 0,
                                      False, False, False, False, True, False, True, 0, 0, False)
        if f is None: raise RuntimeError(f'{self.name}: 돌출 {name} 실패')
        f.Name = name; self._v(name, cs); return f

    def sub(self, name, axis, a, b, shapes, define=None):
        """axis 방향으로 a ~ b 구간을 파낸다. a 가 None 이면 양쪽으로 끝까지"""
        through = a is None
        sk, cs = self._sketch('스케치_' + name, axis, 0 if through else (a + b) / 2, shapes, define)
        self.m.ClearSelection2(True); self.sel(sk, 'SKETCH')
        if through:
            f = self.fm.FeatureCut4(False, False, False, 1, 1, 0.01, 0.01, False, False, False, False, 0, 0, False, False, False, False, False,
                                    True, True, False, False, False, 0, 0, False, False)
        else:
            f = self.fm.FeatureCut4(True, False, False, 6, 0, abs(b - a) * MM, 0, False, False, False, False, 0, 0, False, False, False, False, False,
                                    True, True, False, False, False, 0, 0, False, False)
        if f is None: raise RuntimeError(f'{self.name}: 컷 {name} 실패')
        f.Name = name; self._v(name, cs); return f

    def box(self, name, x0, x1, y0, y1, z0, z1, axis='z'):
        r = {'x': (x0, x1), 'y': (y0, y1), 'z': (z0, z1)}; u, v = UV[axis]
        return self.add(name, axis, r[axis][0], r[axis][1], [('rect', r[u][0], r[u][1], r[v][0], r[v][1])])

    def cutbox(self, name, x0, x1, y0, y1, z0, z1, axis='z'):
        r = {'x': (x0, x1), 'y': (y0, y1), 'z': (z0, z1)}; u, v = UV[axis]
        return self.sub(name, axis, r[axis][0], r[axis][1], [('rect', r[u][0], r[u][1], r[v][0], r[v][1])])

    def _v(self, name, cs):
        v = self.volume()
        self.log.append(f'{name}: 부피 {v / 1000:.2f} cm3, 스케치 구속 {cs}')

    # ---- 모서리 ----
    def body(self): return self.m.GetBodies2(0, True)[0]

    def edges(self):
        out = []
        for b in self.m.GetBodies2(0, True):
            for e in call(b, 'GetEdges'):
                v0, v1 = call(e, 'GetStartVertex'), call(e, 'GetEndVertex')
                if v0 is None or v1 is None: continue
                out.append((e, s2r(call(v0, 'GetPoint')), s2r(call(v1, 'GetPoint'))))
        return out

    def fillet(self, name, r, pred):
        """pred(p0, p1) 가 참인 곧은 모서리를 반지름 r 로 둥글린다 (p 는 로봇 좌표 mm)"""
        self.m.ClearSelection2(True); n = 0
        for e, p0, p1 in self.edges():
            if pred(p0, p1):
                d = call(self.m.SelectionManager, 'CreateSelectData'); d.Mark = 1
                e.Select4(True, d); n += 1
        if n == 0: self.note(f'{name}: 고른 모서리 없음'); return None
        f = self.fm.FeatureFillet(195, r * MM, 0, 0)
        if f is None: self.note(f'{name}: 둥글림 실패(모서리 {n})'); self.m.ClearSelection2(True); return None
        f.Name = name; self.log.append(f'{name}: 모서리 {n} 개 R{r}'); return f

    def chamfer(self, name, d, pred):
        self.m.ClearSelection2(True); n = 0
        for e, p0, p1 in self.edges():
            if pred(p0, p1):
                sd = call(self.m.SelectionManager, 'CreateSelectData'); sd.Mark = 0
                e.Select4(True, sd); n += 1
        if n == 0: self.note(f'{name}: 고른 모서리 없음'); return None
        f = self.fm.InsertFeatureChamfer(4, 1, d * MM, math.radians(45), 0, 0, 0, 0)
        if f is None: self.note(f'{name}: 모따기 실패(모서리 {n})'); self.m.ClearSelection2(True); return None
        f.Name = name; return f

    def chamfer_circle(self, name, d, pred):
        """pred(중심(로봇 좌표 mm), 반지름 mm) 가 참인 둥근 모서리(닫힌 원)를 45 도, 거리 d 로 깎는다"""
        self.m.ClearSelection2(True); n = 0
        for b in self.m.GetBodies2(0, True):
            for e in call(b, 'GetEdges'):
                if call(e, 'GetStartVertex') is not None: continue
                c = call(e, 'GetCurve')
                if c is None or not call(c, 'IsCircle'): continue
                cp = call(c, 'CircleParams')
                if pred(s2r(cp[0:3]), cp[6] * 1e3):
                    sd = call(self.m.SelectionManager, 'CreateSelectData'); sd.Mark = 0
                    e.Select4(True, sd); n += 1
        if n == 0: self.note(f'{name}: 고른 모서리 없음'); return None
        f = self.fm.InsertFeatureChamfer(4, 1, d * MM, math.radians(45), 0, 0, 0, 0)
        if f is None: self.note(f'{name}: 모따기 실패(모서리 {n})'); self.m.ClearSelection2(True); return None
        f.Name = name; self.log.append(f'{name}: 둥근 모서리 {n} 개 C{d}'); return f

    # ---- 물성·저장 ----
    def volume(self):
        st = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        try: return self.ext.GetMassProperties2(1, st, True)[3] * 1e9
        except Exception: return 0.0

    def bbox(self):
        b = call(self.m, 'GetPartBox', True)
        lo, hi = s2r(b[0:3]), s2r(b[3:6])
        return [round(v, 3) for v in lo + hi]

    def finish(self, color=(0.13, 0.13, 0.14), mass=None, density=None, props=None, expect=None):
        """color RGB 0~1. mass(kg) 를 주면 부피에 맞춰 밀도를 정한다. expect = (x0,x1,y0,y1,z0,z1) 바깥 치수 확인"""
        m = self.m
        m.ClearSelection2(True); m.ForceRebuild3(False)
        nb = len(m.GetBodies2(0, True)); v = self.volume()
        if mass is not None: density = mass / (v * 1e-9)
        if density is not None: m.SetUserPreferenceDoubleValue(7, float(density))
        set_color(m, color)
        for nm in self.planes.values():                      # 스케치용 기준면은 화면에서 숨긴다
            m.ClearSelection2(True)
            if self.sel(nm, 'PLANE'): m.BlankRefGeom()
        m.ClearSelection2(True)
        if props:
            cp = self.ext.CustomPropertyManager('')
            for k, val in props.items(): cp.Add3(k, 30, str(val), 2)
        bb = self.bbox(); ok = True
        if expect is not None:
            e = [expect[0], expect[2], expect[4], expect[1], expect[3], expect[5]]
            ok = all(abs(a - b) < 0.05 for a, b in zip(bb, e))
        try: m.ActiveView.EnableGraphicsUpdate = True
        except Exception: pass
        m.ShowNamedView2('*Isometric', 7); m.ViewZoomtofit2()
        e = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0); w = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        path = os.path.join(self.folder, self.name + '.SLDPRT')
        saved = self.ext.SaveAs(path, 0, 1, NIL, e, w)
        info = dict(name=self.name, bodies=nb, volume_cm3=round(v / 1000, 2), density=round(density or 1000, 1),
                    mass_kg=round((density or 1000) * v * 1e-9, 4), bbox=bb, bbox_ok=ok, saved=bool(saved), err=e.value)
        print(('OK ' if (ok and nb == 1 and saved) else '!! ') + f"{self.name}: 덩어리 {nb}, {info['volume_cm3']} cm3, {info['mass_kg']} kg, 상자 {bb}" + ('' if ok else f' (기대 {expect})'), flush=True)
        self.info = info
        return info

    def close(self):
        app().CloseDoc(call(self.m, 'GetTitle'))


def hole_edges_vertical(axis, tol=1e-3):
    """axis 와 나란한 곧은 모서리"""
    i = 'xyz'.index(axis)
    def pred(p0, p1):
        return all(abs(p0[j] - p1[j]) < tol for j in range(3) if j != i) and abs(p0[i] - p1[i]) > tol
    return pred
