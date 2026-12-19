"""솔리드웍스(켜져 있어야 함)를 COM 으로 조작하는 작은 도구.
좌표는 로봇 기준(x 앞, y 왼쪽, z 위, mm)으로 받고 솔리드웍스 좌표(X = x, Y = z, Z = -y)로 바꿔 그린다.
 - 기준면: 'xy'(수평) = 윗면, 'xz'(옆에서 본 면) = 정면, 'yz'(앞에서 본 면) = 우측면
 - 모든 부품은 로봇에 놓인 방향 그대로 그린다. 그래서 조립 메이트는 같은 이름의 기준면끼리 건다.
 - 주요 치수는 전역변수.txt 에 있고, 부품·조립이 이 파일을 연결해 읽는다.
실행 파이썬: C:\\tools\\solidworks-mcp\\.venv\\Scripts\\python.exe -X utf8
"""
import os, sys, re, math, pythoncom, win32com.client, win32com.client.dynamic
from win32com.client import VARIANT

HERE = os.path.dirname(os.path.abspath(__file__))
GV_FILE = os.path.join(HERE, '전역변수.txt')
MM = 0.001
NIL = VARIANT(pythoncom.VT_DISPATCH, None)
PLANE = {'xy': '윗면', 'xz': '정면', 'yz': '우측면'}
LOG = []
R180 = [False]


def I(): return VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)


def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s, flush=True)


def call(o, name, *a):
    v = getattr(o, name)
    if isinstance(v, win32com.client.dynamic.CDispatch): return v
    return v(*a) if callable(v) else v


def connect():
    """이 작업 전용 솔리드웍스 인스턴스에 붙는다(_sw_pid.txt 의 프로세스 번호). 같은 PC 에서 다른 작업이 쓰는 솔리드웍스를 건드리지 않기 위함."""
    pid = open(os.path.join(HERE, '_sw_pid.txt')).read().strip()
    rot = pythoncom.GetRunningObjectTable(); ctx = pythoncom.CreateBindCtx(0)
    for mk in rot:
        if mk.GetDisplayName(ctx, None) == 'SolidWorks_PID_' + pid:
            return win32com.client.dynamic.Dispatch(rot.GetObject(mk).QueryInterface(pythoncom.IID_IDispatch))
    raise RuntimeError('전용 솔리드웍스 인스턴스(PID ' + pid + ')가 없다. 솔리드웍스를 하나 더 켜고 그 번호를 _sw_pid.txt 에 적는다.')


sw = connect()
sw.SetUserPreferenceToggle(10, False)        # 치수 넣을 때 값 묻는 창 끔


def gv_load():
    d = {}
    for ln in open(GV_FILE, encoding='utf-8-sig'):
        m = re.match(r'\s*"([^"]+)"\s*=\s*([^\'\n]+)', ln)
        if m: d[m.group(1)] = float(eval(re.sub(r'"([^"]+)"', lambda k: repr(d[k.group(1)]), m.group(2))))
    return d


G = gv_load() if os.path.exists(GV_FILE) else {}


def close_all():
    """이 작업 전용 인스턴스의 문서를 모두 닫는다(부품을 다시 저장하려면 그 부품을 쓰는 조립이 닫혀 있어야 한다)"""
    assert str(sw.GetProcessID) == open(os.path.join(HERE, '_sw_pid.txt')).read().strip()
    for _ in range(4):          # 조립을 닫아야 그 안의 부품이 닫히므로 몇 번 돈다. 이 폴더(설계_v4\\solidworks) 문서만 닫는다
        d = sw.GetFirstDocument; names = []
        while d is not None:
            pth = call(d, 'GetPathName') or ''
            if pth.lower().startswith(HERE.lower()): names.append((pth.upper().endswith('SLDPRT'), os.path.basename(pth)))
            d = call(d, 'GetNext')
        if not names: break
        for _, t in sorted(names): sw.CloseDoc(t)


def close_mine(path):
    """같은 이름으로 열려 있는 내 문서만 닫는다(이 폴더 것일 때만)."""
    t = os.path.basename(path)
    d = sw.GetOpenDocumentByName(path)
    if d is not None: sw.CloseDoc(t)


def to_sw(x, y, z): return (x * MM, z * MM, -y * MM)


def p3(plane, a, b, n=0.0):
    """기준면 위의 2D 점 (a, b) -> 로봇 좌표 3D"""
    return {'xy': (a, b, n), 'xz': (a, n, b), 'yz': (n, a, b)}[plane]


class Sk:
    def __init__(self, doc, plane, name):
        self.d, self.plane, self.name = doc, plane, name
        m = doc.m; m.ClearSelection2(True)
        assert doc.ext.SelectByID2(PLANE[plane], 'PLANE', 0, 0, 0, False, 0, NIL, 0), '기준면 선택 실패 ' + PLANE[plane]
        doc.sm.InsertSketch(True); self.sk = doc.sm.ActiveSketch
        self.a = self.sk.ModelToSketchTransform.ArrayData
        doc.sm.AddToDB = True; doc.sm.DisplayWhenAdded = False
        self.named = []; self.circles = []

    def uv(self, a, b):
        x, y, z = p3(self.plane, a, b)
        if self.d.r: x, y = -x, -y
        X, Y, Z = to_sw(x, y, z); t = self.a
        return (X * t[0] + Y * t[3] + Z * t[6] + t[9], X * t[1] + Y * t[4] + Z * t[7] + t[10])

    def line(self, a0, b0, a1, b1):
        (u0, v0), (u1, v1) = self.uv(a0, b0), self.uv(a1, b1)
        return self.d.sm.CreateLine(u0, v0, 0, u1, v1, 0)

    def poly(self, pts):
        return [self.line(*pts[i], *pts[(i + 1) % len(pts)]) for i in range(len(pts))]

    def rect(self, a0, b0, a1, b1, la=None, lb=None):
        """la, lb = (치수 이름, 전역 변수 이름 또는 None): 가로·세로 변에 이름 붙은 치수를 단다"""
        s = self.poly([(a0, b0), (a1, b0), (a1, b1), (a0, b1)])
        if la: self.dim(s[0], la, ((a0 + a1) / 2, b0 - 8))
        if lb: self.dim(s[1], lb, (a1 + 8, (b0 + b1) / 2))
        return s

    def rrect(self, a0, b0, a1, b1, r):
        """모서리를 둥글린 사각형(선 4 + 호 4)"""
        sm = self.d.sm
        for (p, q) in (((a0 + r, b0), (a1 - r, b0)), ((a1, b0 + r), (a1, b1 - r)), ((a1 - r, b1), (a0 + r, b1)), ((a0, b1 - r), (a0, b0 + r))): self.line(*p, *q)
        for (c, p, q) in (((a1 - r, b0 + r), (a1 - r, b0), (a1, b0 + r)), ((a1 - r, b1 - r), (a1, b1 - r), (a1 - r, b1)),
                          ((a0 + r, b1 - r), (a0 + r, b1), (a0, b1 - r)), ((a0 + r, b0 + r), (a0, b0 + r), (a0 + r, b0))):
            self.arc(c, p, q)

    def arc(self, c, p, q):
        """c 를 중심으로 p 에서 q 까지 짧은 쪽 호"""
        (uc, vc), (u0, v0), (u1, v1) = self.uv(*c), self.uv(*p), self.uv(*q)
        cr = (u0 - uc) * (v1 - vc) - (v0 - vc) * (u1 - uc)
        return self.d.sm.CreateArc(uc, vc, 0, u0, v0, 0, u1, v1, 0, 1 if cr > 0 else -1)

    def circle(self, a, b, dia, name=None, var=None):
        u, v = self.uv(a, b); c = self.d.sm.CreateCircleByRadius(u, v, 0, dia / 2 * MM); self.circles.append(c)
        if name: self.dim(c, (name, var), (a + dia, b + dia))
        return c

    def dim(self, seg, nv, at):
        m = self.d.m; m.ClearSelection2(True); seg.Select4(False, NIL)
        X, Y, Z = to_sw(*p3(self.plane, at[0], at[1]))
        dd = m.AddDimension2(X, Y, Z)
        if dd is None: log('   치수 실패', self.name, nv); return
        dim = dd.GetDimension2(0); dim.Name = nv[0]; self.named.append(nv)

    def close(self):
        d = self.d; sm = d.sm; m = d.m
        sm.AddToDB = False; sm.DisplayWhenAdded = True; m.ClearSelection2(True)
        try:
            d.ext.SelectByID2('Point1@원점', 'EXTSKETCHPOINT', 0, 0, 0, False, 6, NIL, 0)
            pt = m.SelectionManager.GetSelectedObject6(1, -1)
            sm.FullyDefineSketch(True, True, 1023, True, 1, pt, 1, pt, -1, -1)
        except Exception as e:
            log('   완전 정의 예외', self.name, repr(e)[:60])
        cs = call(self.sk, 'GetConstrainedStatus')
        sm.InsertSketch(True)
        f = call(m, 'FeatureByPositionReverse', 0); f.Name = self.name
        for nm, var in self.named:
            if var: d.eq.Add2(-1, f'"{nm}@{self.name}" = "{var}"' if not var.startswith('=') else f'"{nm}@{self.name}" {var}', True)
        if cs != 3: d.notfull.append(self.name)
        return self.name


class Part:
    """부품 하나. kind: '가공'(알루미늄 판·각재), '출력'(검은 PLA), '구매'(사다 쓰는 것, 치수만 본뜬 단순 모양)"""
    def __init__(self, name, kind, sub, material=None, color=None, props=None):
        self.r = R180[0]            # True 면 세로축으로 180도 돌린 꼴로 그린다(오른쪽에 놓는 같은 부품). 파일 이름 끝에 _R
        if self.r: name += '_R'
        self.name, self.kind = name, kind
        self.path = os.path.join(HERE, sub, name + '.SLDPRT'); os.makedirs(os.path.dirname(self.path), exist_ok=True)
        close_mine(self.path)
        self.m = sw.NewDocument(sw.GetUserPreferenceStringValue(8), 0, 0, 0)
        self.ext, self.sm, self.fm = self.m.Extension, self.m.SketchManager, self.m.FeatureManager
        self.eq = call(self.m, 'GetEquationMgr'); self.eq.FilePath = GV_FILE; self.eq.LinkToFile = True
        self.notfull = []; self.nfeat = 0; self.material = material; self.color = color
        self.props = dict(props or {}); self.props.setdefault('구분', kind)

    def _sel_sketch(self, s):
        self.m.ClearSelection2(True); assert self.ext.SelectByID2(s, 'SKETCH', 0, 0, 0, False, 0, NIL, 0), s

    def _n(self, plane, n0, n1):
        """로봇 좌표의 법선 방향 범위 -> 솔리드웍스 시작 오프셋과 깊이"""
        if self.r and plane in ('xz', 'yz'): n0, n1 = -n1, -n0
        if plane == 'xz': n0, n1 = -n1, -n0
        return n0 * MM, (n1 - n0) * MM

    def boss(self, name, plane, n0, n1, draw, depth=None, mid=False):
        """draw(스케치) 로 그린 닫힌 모양을 법선 방향 n0~n1 로 돌출. depth = (치수 이름, 전역 변수) 면 두께를 변수에 묶는다"""
        s = Sk(self, plane, '스케치_' + name); draw(s); s.close(); self._sel_sketch(s.name)
        st, dp = self._n(plane, n0, n1)
        if mid: f = self.fm.FeatureExtrusion3(True, False, False, 6, 0, dp, 0, False, False, False, False, 0, 0, False, False, False, False, True, False, True, 0, 0, False)
        else: f = self.fm.FeatureExtrusion3(True, False, False, 0, 0, dp, 0, False, False, False, False, 0, 0, False, False, False, False,
                                      True, False, True, 3 if abs(st) > 1e-9 else 0, st, False)
        if f is None: raise RuntimeError(f'{self.name}: 돌출 실패 {name}')
        f.Name = name; self.nfeat += 1
        if depth: self._name_depth(f, name, depth)
        return f

    def _name_depth(self, f, name, depth):
        dd = call(f, 'GetFirstDisplayDimension')
        while dd is not None:
            dim = dd.GetDimension2(0)
            if abs(dim.SystemValue - abs(G.get(depth[1], -1)) * MM) < 1e-7 or depth[1] is None:
                dim.Name = depth[0]
                if depth[1]: self.eq.Add2(-1, f'"{depth[0]}@{name}" = "{depth[1]}"', True)
                return
            dd = f.GetNextDisplayDimension(dd)
        log('   두께 치수 못 찾음', self.name, name)

    def cut(self, name, plane, draw, n0=None, n1=None):
        """n0, n1 을 안 주면 양쪽으로 모두 뚫는다"""
        s = Sk(self, plane, '스케치_' + name); draw(s); s.close(); self._sel_sketch(s.name)
        if n0 is None:
            f = self.fm.FeatureCut4(False, False, False, 1, 1, 0.01, 0.01, False, False, False, False, 0, 0, False, False, False, False,
                                    False, True, True, False, False, False, 0, 0, False, False)
        else:
            st, dp = self._n(plane, n0, n1)
            f = self.fm.FeatureCut4(True, False, True, 0, 0, dp, 0, False, False, False, False, 0, 0, False, False, False, False,
                                    False, True, True, False, False, False, 3 if abs(st) > 1e-9 else 0, st, False, False)
        if f is None: raise RuntimeError(f'{self.name}: 컷 실패 {name}')
        f.Name = name; self.nfeat += 1
        return f

    def holes(self, name, plane, pts, dia, n0=None, n1=None, var=None):
        def draw(s):
            for i, (a, b) in enumerate(pts): s.circle(a, b, dia, '지름' if i == 0 else None, var)
            if len(pts) > 1:
                self.m.ClearSelection2(True)
                for c in s.circles: c.Select4(True, NIL)
                self.m.SketchAddConstraints('sgSAMELENGTH')
        return self.cut(name, plane, draw, n0, n1)

    def axis(self, name, pa, pb):
        """두 기준면이 만나는 선을 기준축으로"""
        m = self.m; m.ClearSelection2(True)
        self.ext.SelectByID2(PLANE[pa], 'PLANE', 0, 0, 0, False, 0, NIL, 0); self.ext.SelectByID2(PLANE[pb], 'PLANE', 0, 0, 0, True, 0, NIL, 0)
        m.InsertAxis2(True); f = call(m, 'FeatureByPositionReverse', 0); f.Name = name

    def mass_props(self):
        r = self.ext.GetMassProperties2(1, I(), True)
        return r[5], r[3] * 1e9, (r[0] * 1e3, -r[2] * 1e3, r[1] * 1e3)     # kg, mm3, 무게중심(로봇 좌표)

    def save(self, mass=None):
        """mass(kg)를 주면 사다 쓰는 부품의 실제 무게가 되도록 밀도를 맞춘다"""
        m = self.m
        if self.material:
            if not mass: m.SetMaterialPropertyName2('', '', self.material)
            self.props['재질'] = self.material
        if self.kind == '출력': m.Extension.SetUserPreferenceDouble(7, 0, 1240.0); self.props.setdefault('재질', 'PLA(검정)')
        if mass:
            v = self.ext.GetMassProperties2(1, I(), True)[3]
            m.Extension.SetUserPreferenceDouble(7, 0, mass / v)
        if self.color: m.MaterialPropertyValues = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in self.color] + [1.0, 1.0, 0.5, 0.4, 0.0, 0.0])
        cp = self.ext.CustomPropertyManager('')
        self.props.setdefault('품명', self.name[:-2] if self.r else self.name)
        for k, v in self.props.items(): cp.Add3(k, 30, str(v), 2)
        call(m, 'EditRebuild3'); m.ShowNamedView2('*등각 보기', 7); call(m, 'ViewZoomtofit2')
        e, w = I(), I(); ok = self.ext.SaveAs3(self.path, 0, 1, NIL, NIL, e, w)
        kg, vol, com = self.mass_props(); box = [round(x * 1000, 1) for x in call(m, 'GetPartBox', True)]
        rb = [box[0], -box[5], box[1], box[3], -box[2], box[4]]
        log(f'[{self.kind}] {self.name}: 저장 {ok} 오류 {e.value}, 피처 {self.nfeat}, 무게 {kg * 1000:.0f} g, 상자 x{rb[0]:g}..{rb[3]:g} y{rb[1]:g}..{rb[4]:g} z{rb[2]:g}..{rb[5]:g}' +
            (f', 완전 정의 안 된 스케치 {self.notfull}' if self.notfull else ''))
        sw.CloseDoc(os.path.basename(self.path))
        return self.path


AX = {'x': ('우측면', 0, 1.0), 'z': ('윗면', 1, 1.0), 'y': ('정면', 2, -1.0)}     # 로봇 축 -> (기준면, 변환 행렬 칸, 부호)


class Asm:
    def __init__(self, name, sub=''):
        self.name = name; self.path = os.path.join(HERE, sub, name + '.SLDASM'); os.makedirs(os.path.dirname(self.path), exist_ok=True)
        close_mine(self.path)
        self.m = sw.NewDocument(sw.GetUserPreferenceStringValue(9), 0, 0, 0); self.ext = self.m.Extension
        self.eq = call(self.m, 'GetEquationMgr'); self.eq.FilePath = GV_FILE; self.eq.LinkToFile = True
        self.ext.SaveAs3(self.path, 0, 1, NIL, NIL, I(), I()); self.t = name
        self.n = 0; self.bad = []; self.tag = {}; self.loaded = []

    def add(self, path, label=None, at=(0, 0, 0)):
        X, Y, Z = to_sw(*at)
        if sw.GetOpenDocumentByName(path) is None:
            sw.OpenDoc6(path, 2 if path.upper().endswith('SLDASM') else 1, 1, '', I(), I())
            self.act(); self.loaded.append(os.path.basename(path))
        c = self.m.AddComponent5(path, 0, '', False, '', X, Y, Z)
        if c is None: raise RuntimeError('부품 넣기 실패 ' + path)
        if call(c, 'IsFixed'):
            self.m.ClearSelection2(True); c.Select4(False, NIL, False); call(self.m, 'UnfixComponent')
        self.n += 1; self.tag[c.Name2] = label or c.Name2
        return c

    def act(self):
        sw.ActivateDoc3(os.path.basename(self.path), False, 0, I())

    def unload(self):
        for t in self.loaded: sw.CloseDoc(t)        # 따로 열린 부품 창만 닫음(조립 안에서는 그대로 쓰임)
        self.loaded = []; self.act()

    def mass(self):
        self.act(); mp = call(self.ext, 'CreateMassProperty')
        c = mp.CenterOfMass
        return mp.Mass, (c[0] * 1e3, -c[2] * 1e3, c[1] * 1e3)

    def pos(self, c):
        a = c.Transform2.ArrayData
        return (a[9] * 1000, -a[11] * 1000, a[10] * 1000)

    def _selp(self, name, append):
        return self.ext.SelectByID2(name, 'PLANE', 0, 0, 0, append, 1, NIL, 0)

    def mate_axis(self, c, ax, v, name, link=None, base=None, lim=None, sign=None):
        """부품 c 의 기준면을 조립(또는 base 부품)의 같은 기준면에서 로봇 좌표로 v 만큼 떨어뜨린다. lim = (최소, 최대) 면 그 사이에서 움직인다.
        sign = +1(같은 방향) / -1(뒤집힌 방향) 을 주면 놓인 방향까지 확인한다(180도 돌려 쓰는 좌우 부품용)."""
        pl, k, sg = AX[ax]; m = self.m; i = 'xyz'.index(ax); ri = {'x': 0, 'z': 4, 'y': 8}[ax]
        b0 = self.pos(base)[i] if base is not None else 0.0
        pa = f'{pl}@{base.Name2}@{self.t}' if base is not None else pl
        pb = f'{pl}@{c.Name2}@{self.t}'
        als = (0, 1) if sign is None else ((1, 0) if (sign < 0) != (base is not None and base.Transform2.ArrayData[ri] < 0) else (0, 1))
        for al in als:
            for flip in ((False,) if (abs(v) < 1e-9 and not lim) else (False, True)):
                m.ClearSelection2(True)
                if not (self._selp(pa, False) and self._selp(pb, True)): raise RuntimeError(f'기준면 선택 실패 {pa} {pb}')
                e = I()
                if lim: f = m.AddMate5(5, al, flip, abs(v) * MM, max(abs(lim[0]), abs(lim[1])) * MM, min(abs(lim[0]), abs(lim[1])) * MM, 0, 0, 0, 0, 0, False, False, 0, e)
                elif abs(v) < 1e-9: f = m.AddMate5(0, al, False, 0, 0, 0, 0, 0, 0, 0, 0, False, False, 0, e)
                else: f = m.AddMate5(5, al, flip, abs(v) * MM, abs(v) * MM, abs(v) * MM, 0, 0, 0, 0, 0, False, False, 0, e)
                if f is None: continue
                def good():
                    return abs(self.pos(c)[i] - b0 - v) < 0.01 and (sign is None or c.Transform2.ArrayData[ri] * sign > 0.99)
                ok = good()
                if not ok: call(m, 'EditRebuild3'); ok = good()
                if ok:
                    f.Name = name
                    if link and abs(v) > 1e-9:
                        dd = call(f, 'GetFirstDisplayDimension')
                        if dd is not None:
                            dim = dd.GetDimension2(0); dim.Name = '거리'
                            self.eq.Add2(-1, f'"거리@{name}" = {link}', True)
                    return f
                m.ClearSelection2(True); f.Select2(False, 0); self.ext.DeleteSelection2(0)
        self.bad.append(name); log('   메이트 위치·방향 안 맞음', name, v)

    def place(self, c, x, y, z, free='', link=None, base=None, tag=None, rot=False):
        """세 기준면 메이트로 자리를 잡는다. free 에 적은 축('x','y','z')은 걸지 않는다. link = {'x': '"변수"+10'}. rot = 세로축으로 180도 돌려 놓기"""
        tag = tag or self.tag[c.Name2]; link = link or {}
        for ax, v in (('x', x), ('y', y), ('z', z)):
            if ax in free: continue
            self.mate_axis(c, ax, v, f'{tag}_{ {"x": "앞뒤", "y": "좌우", "z": "높이"}[ax]}', link.get(ax), base, sign=(-1 if rot and ax in 'xy' else 1))

    def place_turned(self, c, x, y, z, rows, tag, base=None):
        """부품 좌표가 로봇 방향과 다른 부품(받아 온 STEP, 먼저 만든 팔 받침)을 놓는다.
        rows = 부품의 (우측면, 윗면, 정면) 법선이 조립에서 향해야 하는 솔리드웍스 방향 3개, 예: ((0,0,-1),(0,1,0),(1,0,0))"""
        m = self.m; X, Y, Z = to_sw(x, y, z); T = (X, Y, Z)
        b = base.Transform2.ArrayData if base is not None else None
        if b is not None: T = (X + b[9], Y + b[10], Z + b[11])
        for i, pc in enumerate(('우측면', '윗면', '정면')):
            n = rows[i]; k = [abs(v) for v in n].index(1); pa = ('우측면', '윗면', '정면')[k]
            want = sum(T[j] * (1 if j == k else 0) for j in range(3))
            ok = False
            for al in (0, 1):
                for flip in (False, True):
                    m.ClearSelection2(True)
                    if not (self._selp(pa, False) and self._selp(f'{pc}@{c.Name2}@{self.t}', True)): raise RuntimeError('기준면 선택 실패 ' + pc)
                    e = I(); d = abs(want)
                    f = m.AddMate5(0 if d < 1e-9 else 5, al, flip, d, d, d, 0, 0, 0, 0, 0, False, False, 0, e)
                    if f is None: continue
                    call(m, 'EditRebuild3'); a = c.Transform2.ArrayData
                    if abs(a[9 + k] - want) < 1e-5 and all(abs(a[3 * i + j] - n[j]) < 1e-3 for j in range(3)):
                        f.Name = f'{tag}_{i + 1}'; ok = True; break
                    m.ClearSelection2(True); f.Select2(False, 0); self.ext.DeleteSelection2(0)
                    if d < 1e-9: break
                if ok: break
            if not ok: self.bad.append(f'{tag}_{i + 1}'); log('   돌려 놓기 실패', tag, pc)

    def fix(self, c):
        self.m.ClearSelection2(True); c.Select4(False, NIL, False); call(self.m, 'FixComponent')

    def mate_axes(self, ca, an_a, cb, an_b, name):
        """두 부품의 기준축을 한 줄로(회전은 자유)"""
        m = self.m; m.ClearSelection2(True)
        ok = self.ext.SelectByID2(f'{an_a}@{ca.Name2}@{self.t}', 'AXIS', 0, 0, 0, False, 1, NIL, 0) and \
            self.ext.SelectByID2(f'{an_b}@{cb.Name2}@{self.t}', 'AXIS', 0, 0, 0, True, 1, NIL, 0)
        e = I(); f = m.AddMate5(0, 2, False, 0, 0, 0, 0, 0, 0, 0, 0, False, False, 0, e) if ok else None
        if f is None: self.bad.append(name); log('   축 메이트 실패', name, ok, e.value); return
        f.Name = name; return f

    def mate_angle(self, pa, pb, name, ang, lo, hi):
        """두 기준면 사이 각도를 lo~hi 도로 묶는다(pa, pb = '기준면@부품' 꼴)"""
        m = self.m; m.ClearSelection2(True)
        ok = self._selp(f'{pa}@{self.t}' if '@' in pa else pa, False) and self._selp(f'{pb}@{self.t}' if '@' in pb else pb, True)
        e = I(); r = math.radians
        f = m.AddMate5(6, 2, False, 0, 0, 0, 0, 0, r(ang), r(hi), r(lo), False, False, 0, e) if ok else None
        if f is None: self.bad.append(name); log('   각도 메이트 실패', name, ok, e.value); return
        f.Name = name; return f

    def interference(self):
        self.act(); im = call(self.m, 'InterferenceDetectionManager'); im.TreatCoincidenceAsInterference = False
        im.NonInterferingComponentDisplay = 3; im.TreatSubAssembliesAsComponents = False; im.IncludeMultibodyPartInterferences = False
        r = call(im, 'GetInterferences'); out = []
        for it in (r or []):
            cs = it.Components; out.append((round(it.Volume * 1e9, 1), [c.Name2 for c in cs]))
        call(im, 'Done')
        return sorted(out, reverse=True)

    def image(self, path, view='*등각 보기', vid=7):
        self.act(); self.m.ShowNamedView2(view, vid); call(self.m, 'ViewZoomtofit2')
        return self.ext.SaveAs3(path, 0, 1, NIL, NIL, I(), I())

    def save(self, export=None):
        self.unload(); call(self.m, 'EditRebuild3'); e, w = I(), I(); ok = self.m.Save3(1 | 4, e, w)
        try: kg, com = self.mass()
        except Exception as ex: kg, com = 0, (0, 0, 0); log('   무게 읽기 실패', repr(ex)[:80])
        log(f'[조립] {self.name}: 저장 {ok} 오류 {e.value}, 부품 {self.n}, 무게 {kg:.2f} kg, 무게중심 x {com[0]:.0f} y {com[1]:.0f} z {com[2]:.0f}, 위치가 안 맞은 메이트 {self.bad}')
        for p in (export or []): log('   내보냄', os.path.basename(p), self.ext.SaveAs3(p, 0, 1, NIL, NIL, I(), I()))
        return ok


def open_asm(name, sub='조립'):
    """이미 만든 조립을 다시 열어(재생성 포함) 검사할 때 쓴다"""
    a = Asm.__new__(Asm); a.name = a.t = name; a.path = os.path.join(HERE, sub, name + '.SLDASM')
    e, w = I(), I(); a.m = sw.GetOpenDocumentByName(a.path) or sw.OpenDoc6(a.path, 2, 1, '', e, w)
    a.ext = a.m.Extension; a.eq = call(a.m, 'GetEquationMgr'); a.n = 0; a.bad = []; a.tag = {}; a.loaded = []; a.act()
    return a, e.value, w.value
