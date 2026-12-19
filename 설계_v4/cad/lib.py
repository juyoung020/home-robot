"""v4 공통 도우미 (build123d). 좌표: x 앞, y 왼쪽, z 위, mm. x=0 은 구동 바퀴 축."""
import os, sys, math, tempfile, shutil
import numpy as np
from build123d import *
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'out'))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
C = dict(alu=Color(0.74, 0.76, 0.79), pla=Color(0.035, 0.035, 0.04), bolt=Color(0.42, 0.42, 0.45), steel=Color(0.56, 0.58, 0.61), tire=Color(0.10, 0.10, 0.11),
         brass=Color(0.90, 0.72, 0.20), arm=Color(0.92, 0.92, 0.90), board=Color(0.10, 0.45, 0.25), batt=Color(0.15, 0.30, 0.65), red=Color(0.85, 0.08, 0.08),
         orange=Color(0.98, 0.42, 0.02), blue=Color(0.08, 0.35, 0.95), green=Color(0.08, 0.62, 0.25), yellow=Color(0.95, 0.80, 0.10), motor=Color(0.22, 0.22, 0.24),
         basket=Color(0.80, 0.78, 0.72))
RHO = dict(alu=2.70e-6, steel=7.85e-6, pla=1.24e-6, brass=8.5e-6)   # kg/mm3
KGM = {(20, 40): 0.84, (20, 20): 0.47}                                # 프로파일 kg/m (20 계열 표준형 카탈로그 값, 추정)

def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
def cyl(c, axis, r, L):
    rot = {'x': Rot(0, 90, 0), 'y': Rot(90, 0, 0), 'z': Rot(0, 0, 0)}[axis]
    return Pos(*c) * rot * Cylinder(r, L)
def rbox(x0, x1, y0, y1, z0, z1, rv=0.0):
    b = Box(x1 - x0, y1 - y0, z1 - z0)
    if rv > 0: b = fillet(b.edges().filter_by(Axis.Z), rv)
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * b
def profile(a, b, c0, c1, axis, p):
    """20 계열 프로파일. axis 방향으로 c0~c1. 나머지 두 축의 가운데 p=(u, v), 단면 a(u) x b(v).
    axis='x': u=y, v=z / 'y': u=x, v=z / 'z': u=x, v=y"""
    L = c1 - c0; s = Box(a, b, L)
    for k in range(int(round(b / 20))):
        vc = -b / 2 + 20 * (k + 0.5)
        for sg in (1, -1): s -= Pos(sg * (a / 2 - 3), vc, 0) * Box(6, 6.2, L)
    for k in range(int(round(a / 20))):
        uc = -a / 2 + 20 * (k + 0.5)
        for sg in (1, -1): s -= Pos(uc, sg * (b / 2 - 3), 0) * Box(6.2, 6, L)
    m = (c0 + c1) / 2
    if axis == 'z': return Pos(p[0], p[1], m) * s
    if axis == 'x': return Plane(origin=(m, p[0], p[1]), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location * s      # u=y, v=z
    return Plane(origin=(p[0], m, p[1]), x_dir=(1, 0, 0), z_dir=(0, 1, 0)).location * s                     # u=x, v=z (단면이 대칭이라 v 부호 무관)
def _ccw(pts):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else pts[::-1]
def poly_xz(y0, y1, pts):
    return Pos(0, y1, 0) * extrude(Plane.XZ * Polygon(*_ccw(list(pts)), align=None), amount=y1 - y0)
def poly_yz(x0, x1, pts):
    return Pos(x0, 0, 0) * extrude(Plane.YZ * Polygon(*_ccw(list(pts)), align=None), amount=x1 - x0)
def poly_xy(z0, z1, pts):
    return Pos(0, 0, z0) * extrude(Polygon(*_ccw(list(pts)), align=None), amount=z1 - z0)
def tube(pts, d=5.0):
    ps = []
    for a, b in zip(pts, pts[1:]):
        v = Vector(*b) - Vector(*a)
        if v.length < 0.5: continue
        ps.append(Location(Plane(origin=(Vector(*a) + Vector(*b)) / 2, z_dir=v.normalized())) * Cylinder(d / 2, v.length)); ps.append(Pos(*b) * Sphere(d / 2))
    s = ps[0]
    try:
        for q in ps[1:]: s = s + q
        assert s.volume > 0
        return s
    except Exception:
        return Compound(children=ps)
def save_via_temp(func, shape, path, **kw):
    """OCC 는 한글 경로에 못 쓴다. 영문 임시 폴더에 쓴 뒤 옮긴다"""
    d = tempfile.mkdtemp(prefix='fable_'); t = os.path.join(d, 'x' + os.path.splitext(path)[1])
    func(shape, t, **kw); shutil.move(t, path); os.rmdir(d)
_seat = []
def seat_solid():
    """솔리드웍스에서 만든 팔 받침(v2 부터 씀). 받침 좌표: X 좌우, Y 위, Z 앞"""
    if not _seat:
        t = os.path.join(tempfile.gettempdir(), 'seat_v4_in.step'); shutil.copyfile(os.path.join(ROOT, 'cad_solidworks', '팔받침.STEP'), t)
        _seat.append(import_step(t).solids()[0])
    return Solid(_seat[0].wrapped)
def arm_base_step(ax, ay, h):
    """SO-101 원본 조립 STEP 에서 바닥판만 꺼내 놓는다(팔 전체는 290 MB 라 STEP 에는 바닥판만)"""
    src = os.path.join(ROOT, 'ref', 'arm', 'SO-ARM100', 'STEP', 'SO101', 'SO101 Assembly.step')
    a = import_step(src); base = next(c for c in a.children if (c.label or '').startswith('Base_SO101'))
    return [Location((ax + 23, s * ay, h), (0, 0, 90)) * Solid(base.wrapped) for s in (1, -1)]

class Parts(list):
    gi = None
    g = 0      # 조립 순서 번호(작을수록 먼저). 공구 자리 검사는 이 번호까지의 부품만 본다
    """부품 목록. 한 줄 = dict(n 이름, k 종류, c 색, s 모양, t 꼬리표, m 무게 kg, 볼트면 p·d·L)"""
    def add(self, n, k, col, s, t='frame', mat=None, m=None, **kw):
        if m is None:
            m = s.volume * RHO[mat] if mat else 0.0
        kw.setdefault('g', self.g); kw.setdefault('gi', self.g if self.gi is None else self.gi); self.append(dict(n=n, k=k, c=C[col], s=s, t=t, m=float(m), **kw)); return s
    def prof(self, n, a, b, c0, c1, axis, p):
        return self.add(n, '구매', 'alu', profile(a, b, c0, c1, axis, p), 'frame', m=KGM[(min(a, b), max(a, b))] * (c1 - c0) / 1000, prof=1)
    def bolt(self, n, p, d, L, dia=5.0, flat=False):
        """p: 머리 밑면 자리, d: 조이는 방향(축 이름에 부호, 예 '-z'), L: 나사 길이"""
        ax = d[-1]; sg = -1 if d[0] == '-' else 1; i = 'xyz'.index(ax); u = np.zeros(3); u[i] = sg; p = np.array(p, float)
        hh = 0.0 if flat else dia * 0.6      # flat: 접시머리(판에 묻힘)
        s = cyl(tuple(p + u * L / 2), ax, dia / 2, L)
        if hh: s = s + cyl(tuple(p - u * hh / 2), ax, dia * 0.85, hh)
        self.append(dict(n=n, k='구매', c=C['bolt'], s=s, t='bolt', m=(L + 8) * dia * dia * 0.785 * 7.85e-6, p=p, u=u, L=L, dia=dia, hh=hh, g=self.g))
