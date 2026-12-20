# build123d 로 같은 모양을 따로 만들어 단계별 부피·무게중심을 낸다(솔리드웍스 결과 대조용).
import json, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_params as P
from build123d import *
def box(x0, x1, y0, y1, z0, z1): return Pos((x0+x1)/2, (y0+y1)/2, (z0+z1)/2) * Box(x1-x0, y1-y0, z1-z0)
def vcyl(x, z, d): return Pos(x, -P.T/2, z) * Rot(90, 0, 0) * Cylinder(d/2, P.T + 2)
def hexprism(x, z):
    R = P.NUT_AF / 2 / math.cos(math.pi/6)
    pts = [(x + R*math.cos(math.radians(60*i)), z + R*math.sin(math.radians(60*i))) for i in range(6)]
    f = Plane.XZ * Polygon(*[(px, pz) for px, pz in pts], align=None)   # Plane.XZ: 법선 -Y
    return Pos(0, -P.T, 0) * extrude(f, -P.NUT_DEPTH)                    # Y -T ~ -T+깊이
def rib(x0):
    f = Plane.YZ * Polygon((-P.T, P.BAR_FRONT + P.LIP_T), (-P.T - P.BAR_H, P.BAR_FRONT + P.LIP_T), (-P.T, P.Z_FRONT), align=None)
    return Pos(x0, 0, 0) * extrude(f, P.RIB_T)
st = []
def rec(name, s): st.append({'name': name, 'vol': s.volume, 'com': list(tuple(s.center(CenterOf.MASS)))}); return s
s = rec('plate', box(-P.HALF_W, P.HALF_W, -P.T, 0, P.PLATE_REAR, P.Z_FRONT))
s = rec('lip', s + box(-P.HALF_W, P.HALF_W, -P.T - P.BAR_H, -P.T, P.BAR_FRONT, P.BAR_FRONT + P.LIP_T))
s = rec('rib_in', s + rib(P.RIB_X[0]))
s = rec('rib_out', s + rib(P.RIB_X[1]))
h = s
for x, z in P.ARM_HOLES: h = h - vcyl(x, z, P.ARM_HOLE_D)
s = rec('arm_holes', h)
for x, z in P.ARM_HOLES: h = h - hexprism(x, z)
s = rec('nuts', h)
for z in P.SLOT_Z_ALL: h = h - vcyl(P.BAR_HOLE_X, z, P.BAR_HOLE_D)
s = rec('bar_holes', h)
# 대칭
m = box(-P.HALF_W, P.HALF_W, -P.T, 0, P.PLATE_REAR, P.Z_FRONT) + box(-P.HALF_W, P.HALF_W, -P.T - P.BAR_H, -P.T, P.BAR_FRONT, P.BAR_FRONT + P.LIP_T)
for sg in (1, -1):
    for x0 in P.RIB_X: m = m + (rib(x0) if sg > 0 else mirror(rib(x0), Plane.YZ))
    for x, z in P.ARM_HOLES: m = m - vcyl(sg*x, z, P.ARM_HOLE_D) - (hexprism(x, z) if sg > 0 else mirror(hexprism(x, z), Plane.YZ))
    for z in P.SLOT_Z_ALL: m = m - vcyl(sg*P.BAR_HOLE_X, z, P.BAR_HOLE_D)
s = rec('mirror', m)
ve = [e for e in m.edges().filter_by(Axis.Y) if abs(abs(e.center().X) - P.HALF_W) < 1e-6 and (abs(e.center().Z - P.PLATE_REAR) < 1e-6 or abs(e.center().Z - P.Z_FRONT) < 1e-6) and e.length > P.T - 0.1 and e.center().Y > -P.T]
print('corner edges', len(ve))
m = fillet(ve, P.CORNER_R); s = rec('fillet', m)
top = [f for f in m.faces() if abs(f.center().Y) < 1e-6 and f.area > 1000][0]
m = chamfer(top.edges(), P.TOP_CHAMFER); s = rec('chamfer', m)
out = os.path.dirname(os.path.abspath(__file__))
json.dump(st, open(os.path.join(out, 'seat_twin_stages.json'), 'w'), indent=1)
import tempfile, shutil
t = os.path.join(tempfile.gettempdir(), 'seat_twin.step'); export_step(m, t); shutil.move(t, os.path.join(out, 'seat_twin.step'))
for r in st: print(r['name'], round(r['vol'], 1), [round(c, 3) for c in r['com']])
bb = m.bounding_box(); print('bbox', [round(v, 2) for v in (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)])
