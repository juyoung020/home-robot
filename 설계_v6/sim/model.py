# 가상 로봇(MuJoCo): 설계 치수(cad/dims.py)와 조립 기록(out/조립_기록.json, out/부품_기록.json)에서 물리 모델을 만든다.
# 부품 하나가 상자 하나(바깥 크기와 무게 그대로)이고, 바퀴·캐스터·굴림 바퀴·승강·팔 2개만 움직이는 관절로 따로 만든다.
# 좌표는 설계와 같다: x 앞, y 왼쪽, z 위, 원점은 구동 축 가운데 밑 바닥. 단위는 m, kg.
import os, sys, json, numpy as np, mujoco
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'cad'))
from dims import *
ARM_XML = os.path.join(HERE, 'arm', 'so101', 'so101_new_calib.xml')          # 팔 모델(집게 포함). 바꾸는 법은 arm/출처.md
MM = 0.001
EXTRA_KG, EXTRA_POS = 1.0, (139.0, 0.0, 250.0)          # 모델에 없는 나사·홈 너트·전선 (cad/check_asm.py 와 같은 값)
BRAKE_C = 0.45                                           # 모터 전원이 끊겨 제동 릴레이가 모터 세 선을 이었을 때 바퀴 하나의 제동 N*m/(rad/s). 토크 상수 0.6 N*m/A, 선 사이 저항 0.7 옴으로 어림
WHEEL_TORQUE = 6.0                                       # 바퀴 하나의 최대 토크 N*m (전류 제한 10 A)
LIFT_FORCE = 380.0                                       # 승강 나사가 미는 힘 N (스테퍼 0.4 N*m, 리드 2 mm, 효율 30 %)
ARM_JOINTS = ('shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll', 'gripper')
FOLD = {'shoulder_pan': 0.0, 'shoulder_lift': -1.66, 'elbow_flex': 1.0, 'wrist_flex': -1.65, 'wrist_roll': 0.0, 'gripper': 0.0}

def _records():
    rec = json.load(open(os.path.join(ROOT, 'out', '부품_기록.json'), encoding='utf-8'))
    asm = json.load(open(os.path.join(ROOT, 'out', '조립_기록.json'), encoding='utf-8'))
    rec['팔받침'] = {'mass_kg': 0.0, 'bbox': [-27.5, -62, -30, 73, 62, 0]}          # 따로 만든 부품(cad_solidworks/팔받침)이라 기록에 없다
    tot = json.load(open(os.path.join(ROOT, 'out', '질량.json'), encoding='utf-8'))['carriage'][0]          # 솔리드웍스가 잰 이동부 무게에서 나머지를 빼 팔 받침 무게를 얻는다
    rec['팔받침']['mass_kg'] = (tot - sum(rec[i['part']]['mass_kg'] for i in asm['이동부']['items'])) / 2
    return rec, asm

def _box(r, it):
    """부품의 바깥 상자를 배치(R, t)대로 옮긴 뒤 축에 나란한 상자의 (가운데, 반 크기) m"""
    b = r['bbox']; R = np.array(it['R'], float); t = np.array(it['t'], float)
    c = np.array([[b[i], b[j], b[k]] for i in (0, 3) for j in (1, 4) for k in (2, 5)], float) @ R + t      # 조립 기록의 R 은 행 벡터에 곱하는 꼴
    lo, hi = c.min(0), c.max(0)
    return (lo + hi) / 2 * MM, np.maximum((hi - lo) / 2, 0.5) * MM

def build(h=H_LOW, mu=0.7, hand_kg=0.0, basket_kg=0.0, world=None, mass=None, timestep=0.002):
    """h: 처음 승강 높이 mm, mu: 바퀴와 바닥의 마찰, hand_kg: 손마다 든 무게, basket_kg: 뒤 바구니 짐, world(spec): 바닥 위에 문턱·벽 등을 더하는 함수,
    mass: 무게를 바꿔 볼 부품 {부품 이름: kg} (예: {'허브모터바퀴_8인치': 4.1, '배터리_12V20Ah': 2.05, '팔_SO101': 0.8})"""
    rec, asm = _records()
    for k, v in (mass or {}).items(): rec[k] = dict(rec[k], mass_kg=v)
    s = mujoco.MjSpec(); s.option.timestep = timestep; s.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    s.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC; s.option.impratio = 10
    s.visual.global_.offwidth, s.visual.global_.offheight = 1280, 960
    s.add_texture(name='grid', type=mujoco.mjtTexture.mjTEXTURE_2D, builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER, rgb1=[.82, .82, .80], rgb2=[.74, .74, .72], width=256, height=256)
    mat = s.add_material(name='grid', texrepeat=[4, 4], texuniform=True); mat.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = 'grid'
    w = s.worldbody
    w.add_light(pos=[0.5, -1, 3], dir=[0, 0.3, -1], type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL, diffuse=[.8, .8, .8]); w.add_light(pos=[-1, 2, 3], dir=[0.3, -0.5, -1], diffuse=[.4, .4, .4])
    w.add_geom(name='floor', type=mujoco.mjtGeom.mjGEOM_PLANE, size=[0, 0, 0.05], material='grid', friction=[mu, 0.005, 0.0001])
    if world: world(s)
    base = w.add_body(name='base'); base.add_freejoint(name='base')
    C_BLACK, C_ALU, C_STEEL = [.08, .08, .08, 1], [.62, .64, .66, 1], [.45, .45, .47, 1]
    def color(r):
        k = r.get('kind'); return C_BLACK if k == '출력' else C_ALU
    def add_boxes(body, items, skip):
        for it in items:
            if any(it['comp'].startswith(p) for p in skip): continue
            r = rec.get(it['part'])
            if r is None: raise KeyError('부품 기록에 없음: ' + it['part'])
            c, hs = _box(r, it)
            body.add_geom(name=body.name + '/' + it['comp'], type=mujoco.mjtGeom.mjGEOM_BOX, pos=c, size=hs, mass=r['mass_kg'], rgba=color(r), friction=[0.4, 0.005, 0.0001])
    add_boxes(base, asm['로봇']['items'], ('허브모터바퀴', '캐스터_100', '이동부', '뒤롤러'))
    base.add_geom(name='base/나사·전선', type=mujoco.mjtGeom.mjGEOM_SPHERE, pos=np.array(EXTRA_POS) * MM, size=[0.01, 0, 0], mass=EXTRA_KG, contype=0, conaffinity=0, rgba=[0, 0, 0, 0])
    if basket_kg: base.add_geom(name='base/바구니 짐', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[(CV_X[0] + 105) * MM, 0, (CV_Z1 + 60) * MM], size=[0.10, 0.07, 0.05], mass=basket_kg, contype=0, conaffinity=0, rgba=[.7, .5, .2, 1])
    # 구동 바퀴: 축 y, 토크 한계 = 전류 제한
    for nm, sy in (('L', 1), ('R', -1)):
        b = base.add_body(name='wheel_' + nm, pos=[0, sy * WY * MM, RW * MM])
        b.add_joint(name='wheel_' + nm, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 1, 0], damping=0.02, armature=0.01)
        b.add_geom(name='tire_' + nm, type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[RW * MM, TIRE_W / 2 * MM, 0], quat=[0.7071068, 0.7071068, 0, 0], mass=rec['허브모터바퀴_8인치']['mass_kg'], rgba=[.05, .05, .05, 1], friction=[mu, 0.005, 0.0001])
        a = s.add_actuator(name='wheel_' + nm, target='wheel_' + nm, trntype=mujoco.mjtTrn.mjTRN_JOINT); a.set_to_motor(); a.ctrlrange = [-WHEEL_TORQUE, WHEEL_TORQUE]; a.ctrllimited = True          # 토크를 직접 준다(속도 제어는 simlib 에서)
        # 앞 캐스터: 세로 회전축 + 뒤로 끌리는 바퀴
        f = base.add_body(name='caster_' + nm, pos=[CAS_X * MM, sy * CAS_Y * MM, (CAS_D / 2 + 30) * MM])
        f.add_joint(name='caster_swivel_' + nm, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], damping=0.002, frictionloss=0.01)
        f.add_geom(name='caster_fork_' + nm, type=mujoco.mjtGeom.mjGEOM_BOX, pos=[-CAS_OFF / 2 * MM, 0, 0.012], size=[0.03, 0.022, 0.012], mass=rec['캐스터_100']['mass_kg'] * 0.6, rgba=C_STEEL, contype=0, conaffinity=0)
        cw = f.add_body(name='caster_wheel_' + nm, pos=[-CAS_OFF * MM, 0, -30 * MM])
        cw.add_joint(name='caster_roll_' + nm, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 1, 0], damping=0.001)
        cw.add_geom(name='caster_tire_' + nm, type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[CAS_D / 2 * MM, CAS_W / 2 * MM, 0], quat=[0.7071068, 0.7071068, 0, 0], mass=rec['캐스터_100']['mass_kg'] * 0.4, rgba=[.2, .2, .2, 1], friction=[mu, 0.005, 0.0001])
        # 넘어짐 막이 굴림 바퀴
        rb = base.add_body(name='antitip_' + nm, pos=[TIP_X * MM, sy * SR_Y * MM, (TIP_GAP + TIP_D / 2) * MM])
        rb.add_joint(name='antitip_' + nm, type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 1, 0], damping=0.0005)
        rb.add_geom(name='antitip_' + nm, type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[TIP_D / 2 * MM, TIP_W / 2 * MM, 0], quat=[0.7071068, 0.7071068, 0, 0], mass=rec['뒤롤러']['mass_kg'], rgba=[.9, .5, .1, 1], friction=[0.6, 0.005, 0.0001])
    # 이동부: 세로 미끄럼 관절(값 = 팔 바닥판 높이 m). 나사는 스스로 안 내려가므로 위치 제어로 붙든다
    car = base.add_body(name='carriage')
    car.add_joint(name='lift', type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], range=[(H_LOW - 12) * MM, (H_HIGH + 18) * MM], limited=True, damping=200.0, armature=2.0)
    add_boxes(car, asm['이동부']['items'], ('팔_SO101',))
    a = s.add_actuator(name='lift', target='lift', trntype=mujoco.mjtTrn.mjTRN_JOINT); a.set_to_position(kp=40000.0, kv=600.0); a.forcerange = [-LIFT_FORCE, LIFT_FORCE]; a.forcelimited = True
    car.add_camera(name='d435', pos=[(CAM_X + 20) * MM, 0, CAM_Z * MM], xyaxes=[0, -1, 0, 0.4226, 0, 0.9063], fovy=42)      # 25 도 숙인 카메라
    for nm, sy in (('L', 1), ('R', -1)):
        arm = mujoco.MjSpec.from_file(ARM_XML); k = rec['팔_SO101']['mass_kg'] / sum(b.mass for b in arm.bodies)      # 공개 모델의 링크 무게를 우리 팔 무게에 맞춰 늘린다
        for b in arm.bodies: b.mass *= k; b.inertia = [v * k for v in b.inertia]
        if hand_kg:          # 손에 든 짐: 집게에 붙은 따로 된 몸체(집게 몸체는 무게가 적혀 있어 도형 무게가 더해지지 않는다)
            arm.body('gripper').add_body(name='hand_load', pos=[0, 0, -0.08]).add_geom(name='hand_load', type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[0.02, 0, 0], mass=hand_kg, rgba=[.8, .2, .2, 1], contype=0, conaffinity=0)
        fr = car.add_frame(pos=[ARM_X * MM, sy * ARM_Y * MM, 2.4 * MM]); s.attach(arm, prefix=nm + '_', frame=fr)
    m = s.compile(); d = mujoco.MjData(m)
    reset(m, d, h)
    return m, d

def reset(m, d, h=H_LOW, q=None):
    """승강 높이 h mm, 양팔 관절 q(없으면 접은 자세)로 놓는다. 제어 목표도 같은 값"""
    mujoco.mj_resetData(m, d); q = dict(FOLD, **(q or {}))
    d.qpos[m.joint('lift').qposadr[0]] = h * MM; d.ctrl[m.actuator('lift').id] = h * MM
    for p in ('L_', 'R_'):
        for j in ARM_JOINTS:
            d.qpos[m.joint(p + j).qposadr[0]] = q[j]; d.ctrl[m.actuator(p + j).id] = q[j]
    mujoco.mj_forward(m, d)

def mass_cog(m, d):
    tot = float(m.body_mass.sum()); return tot, (d.xipos * m.body_mass[:, None]).sum(0) / tot

if __name__ == '__main__':
    m, d = build()
    tot, c = mass_cog(m, d); cm, cc = float(m.body_mass[m.body('carriage').id:].sum()), None
    print(f'전체 {tot:.2f} kg, 무게중심 x {c[0] * 1000:.0f} y {c[1] * 1000:.0f} z {c[2] * 1000:.0f} mm | 몸체 {m.nbody}, 관절 {m.njnt}, 구동기 {m.nu}, 도형 {m.ngeom}')
    ids = [i for i in range(m.nbody) if m.body(i).name == 'carriage' or m.body(i).name[:2] in ('L_', 'R_')]
    print(f'이동부(팔 포함) {m.body_mass[ids].sum():.2f} kg')
