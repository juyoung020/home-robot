"""전선·케이블: 3D 스케치 경로(꺾이는 곳은 굽힘 반지름으로 둥글림) + 둥근 단면 스윕. 좌표는 넣는 조립의 좌표 그대로."""
from common import *
WIRES = []          # 배선 표에 쓸 기록


def cable(name, sub, pts, dia, R, color, spec, a='', b='', conn_a='', conn_b='', awg=''):
    p = Part(name, '구매', sub, None, color, {'규격': spec, '구분': '케이블'})
    m, sm, fm = p.m, p.sm, p.fm
    sm.Insert3DSketch(True); sm.AddToDB = True
    for q0, q1 in zip(pts[:-1], pts[1:]):
        A, B = to_sw(*q0), to_sw(*q1); sm.CreateLine(A[0], A[1], A[2], B[0], B[1], B[2])
    sm.AddToDB = False; nf = 0
    for q in pts[1:-1]:
        m.ClearSelection2(True); X, Y, Z = to_sw(*q)
        if p.ext.SelectByID2('', 'SKETCHPOINT', X, Y, Z, False, 0, NIL, 0) and sm.CreateFillet(R * MM, 1) is not None: nf += 1
    sm.Insert3DSketch(True)
    f = call(m, 'FeatureByPositionReverse', 0); f.Name = '경로(3D 스케치)'
    d = fm.CreateDefinition(17); d.CircularProfile = True; d.CircularProfileDiameter = dia * MM
    m.ClearSelection2(True); p.ext.SelectByID2('경로(3D 스케치)', 'SKETCH', 0, 0, 0, False, 4, NIL, 0)
    f2 = fm.CreateFeature(d)
    if f2 is None: log('   스윕 실패', name)
    else: f2.Name = '케이블(둥근 단면 스윕)'
    vol = p.ext.GetMassProperties2(1, I(), True)[3] * 1e9; L = vol / (math.pi * dia * dia / 4)
    p.props['길이'] = f'{L:.0f} mm'
    seg = min(math.dist(q0, q1) for q0, q1 in zip(pts[:-1], pts[1:]))
    WIRES.append(dict(name=name, a=a, b=b, ca=conn_a, cb=conn_b, awg=awg, dia=dia, R=R, L=round(L), spec=spec, fillets=nf, bends=len(pts) - 2, shortest=round(seg, 1)))
    path = p.save(mass=L / 1000 * (dia * dia * 0.012))
    return path
