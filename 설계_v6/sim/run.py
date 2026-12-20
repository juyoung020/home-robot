# 가상 로봇으로 움직이는 상황을 시험한다. 결과는 out/결과.json, out/결과.md, out/*.mp4
# 실행: python run.py [문턱] [가감속] [돌기] [팔] [충전] [경사] [요철] [무게]   (이름을 안 주면 전부. 영상은 --영상 을 붙일 때만 찍는다)
import os, sys, json, math, itertools, numpy as np, mujoco
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import simlib as S, model as M
from dims import *
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
VIDEO = '--영상' in sys.argv; MM = 0.001
STRETCH = {'shoulder_pan': 0.0, 'shoulder_lift': 0.0, 'elbow_flex': 0.0, 'wrist_flex': 0.0, 'wrist_roll': 0.0, 'gripper': 0.6}
POSES = json.load(open(os.path.join(HERE, '..', 'out', '팔_자세.json'), encoding='utf-8'))
def vid(name): return os.path.join(OUT, name + '.mp4') if VIDEO else None

class Watch:
    """달리는 동안 가장 크게 기운 각, 바퀴가 뜬 시간, 넘어짐 막이가 닿았는지, 바퀴 말고 닿은 곳을 모은다"""
    def __init__(self): self.up = self.down = self.side = 0.0; self.anti = 0.0; self.cas_min = 1e9; self.drv_min = 1e9; self.touch = set(); self.n = 0; self.fell = False
    def __call__(self, s):
        self.n += 1
        if self.n % 5: return
        x, y, yaw, p, r = s.pose(); self.up = max(self.up, p); self.down = max(self.down, -p); self.side = max(self.side, abs(r))
        if abs(p) > 60 or abs(r) > 60: self.fell = True
        L = s.loads(); self.anti = max(self.anti, L['antitip_L'] + L['antitip_R']); self.cas_min = min(self.cas_min, L['caster_tire_L'] + L['caster_tire_R']); self.drv_min = min(self.drv_min, L['tire_L'], L['tire_R'])
        self.touch.update(s.touches())
    def row(self): return {'앞들림_도': round(self.up, 1), '앞숙임_도': round(self.down, 1), '옆기움_도': round(self.side, 1), '넘어짐막이_N': round(self.anti), '캐스터최소짐_N': round(self.cas_min), '구동바퀴최소짐_N': round(self.drv_min), '넘어짐': self.fell}

# ---- 1. 문턱 ----
def threshold():
    rows = []
    def one(hmm, v, mu, back=False, angle=0.0, record=None, **kw):
        x_t = (-0.75 if back else 1.05) if v else (-0.16 if back else 0.445)          # 문턱 가까운 면 x. 서서 넘기는 바퀴가 문턱에 닿은 채 시작
        def world(sp):
            c, sn = math.cos(math.radians(angle)), math.sin(math.radians(angle)); x0 = x_t - (0.04 if back else 0)
            sp.worldbody.add_geom(name='문턱', type=mujoco.mjtGeom.mjGEOM_BOX, pos=[x0 + 0.02, 0, hmm * MM / 2], size=[0.02, 1.5, hmm * MM / 2], euler=[0, 0, math.radians(angle)], rgba=[.55, .4, .3, 1], friction=[mu, 0.005, 0.0001])
        s = S.Sim(video=record, mu=mu, world=world, **kw); s.step(0.5); w = Watch(); sg = -1 if back else 1
        vv = v or 0.3; s.go(sg * vv, 0, 7.0, accel=1.0, watch=w); x = s.pose()[0]
        ok = (x < x_t - 0.55) if back else (x > x_t + 0.15)          # 뒤 구동 바퀴(앞으로) 또는 앞 캐스터(뒤로)까지 넘었나
        s.close(); return dict(높이_mm=hmm, 속도=v, 마찰=mu, 방향='뒤로' if back else '앞으로', 비스듬_도=angle, 넘음=bool(ok and not w.fell), 간곳_m=round(x, 2), **w.row(), 닿은곳=[t for t in sorted(w.touch) if '문턱' in t[0] + t[1] and 'tire' not in t[0] + t[1] and 'antitip' not in t[0] + t[1]][:4])
    for hmm, v, mu in itertools.product((10, 15, 20, 25, 30), (0, 0.3, 0.5), (0.6, 0.8)): rows.append(one(hmm, v, mu))
    for hmm, v in itertools.product((10, 15, 20, 25), (0, 0.3)): rows.append(one(hmm, v, 0.7, back=True))
    for hmm in (15, 20): rows.append(one(hmm, 0.3, 0.7, angle=30.0))
    if VIDEO: one(20, 0.3, 0.7, record=vid('문턱_20mm_앞으로')); one(20, 0.3, 0.7, back=True, record=vid('문턱_20mm_뒤로'))
    return rows

# ---- 2. 급출발·급정지 ----
def accel(mass=None, tag=''):
    rows = []
    cases = (('주행 자세', dict(h=H_LOW), None), ('맨 위·접음', dict(h=H_HIGH), None), ('맨 위·양팔 뻗음·0.5 kg 씩', dict(h=H_HIGH, hand_kg=0.5), STRETCH), ('맨 위·접음·바구니 5 kg', dict(h=H_HIGH, basket_kg=5.0), None))
    for (nm, kw, q), v, a in itertools.product(cases, (0.5, 1.0), (None, 2.0, 1.0)):
        for act in ('앞으로 출발', '앞으로 가다 멈춤', '뒤로 출발', '뒤로 가다 멈춤'):
            s = S.Sim(mass=mass, **kw)
            if q: s.arms(q)
            s.step(1.5); w = Watch(); sg = -1 if '뒤로' in act else 1
            if '출발' in act: s.go(sg * v, 0, 2.0, accel=a, watch=w)
            else: s.go(sg * v, 0, 3.0, accel=0.5); s.go(0, 0, 2.5, accel=a, watch=w)
            rows.append(dict(자세=nm, 동작=act, 속도=v, 가감속='한 번에' if a is None else a, 무게=tag or '기준', **w.row()))
    if VIDEO and not tag:
        s = S.Sim(video=vid('급출발_맨위_뻗음'), h=H_HIGH, hand_kg=0.5); s.arms(STRETCH); s.step(1.5); s.go(1.0, 0, 2.0); s.go(0, 0, 2.5); s.go(-1.0, 0, 2.0); s.go(0, 0, 2.5); s.close()
    return rows

# ---- 3. 제자리 돌기, 복도에서 문으로 꺾기 ----
def turn():
    rows = []
    s = S.Sim(); s.step(0.5); c0 = np.array(s.pose()[:2]); w = Watch()
    geoms = [g for g in range(s.m.ngeom) if s.m.geom_bodyid[g] >= s.base and s.m.geom_contype[g]]
    t = 0.0; s.go(0, 1.0, 0.1, accel=2.0)
    while abs(s.pose()[2]) < 170 and t < 12: s.go(0, 1.0, 0.05, watch=w); t += 0.05
    x, y = s.pose()[:2]
    # 쓸고 지나는 원: 도는 가운데에서 가장 먼 상자 꼭짓점까지
    R = 0.0
    for g in geoms:
        if s.m.geom_type[g] != mujoco.mjtGeom.mjGEOM_BOX: continue
        sz = s.m.geom_size[g]; X = s.d.geom_xmat[g].reshape(3, 3)
        for sx, sy in itertools.product((-1, 1), (-1, 1)): R = max(R, np.linalg.norm((s.d.geom_xpos[g] + X @ (sx * sz[0], sy * sz[1], 0))[:2] - np.array([x, y])))
    rows.append(dict(시험='제자리 반 바퀴', 걸린시간_s=round(t + 0.1, 1), 축가운데가_밀린거리_mm=round(1000 * math.hypot(x - c0[0], y - c0[1])), 쓸고지나는_반지름_mm=round(1000 * R), 필요한_폭_mm=round(2000 * R), **w.row()))
    # 복도(폭 W)를 가다 옆 문(폭 D)으로 꺾기: 복도 안 치우침과 도는 반지름을 바꿔 가며 벽에 안 닿는 길이 있는지 찾는다
    for W, D in ((800, 800), (900, 800), (1200, 800), (900, 700), (800, 700)):
        best = None
        for off, rad in itertools.product((-150, -100, -50, 0, 50, 100, 150), (0.0, 0.15, 0.3, 0.45)):
            if abs(off) + 221 + 20 > W / 2: continue
            xd = 2.0          # 문 가운데의 x. 문은 +y 쪽 벽에 있다
            def world(sp, W=W, D=D):
                S.box(sp, '벽_오른', -1000, 4000, -W / 2 - 100, -W / 2, 0, 1500); S.box(sp, '벽_왼1', -1000, xd * 1000 - D / 2, W / 2, W / 2 + 100, 0, 1500); S.box(sp, '벽_왼2', xd * 1000 + D / 2, 4000, W / 2, W / 2 + 100, 0, 1500)
                S.box(sp, '문틀1', xd * 1000 - D / 2 - 100, xd * 1000 - D / 2, W / 2 + 100, W / 2 + 1500, 0, 1500); S.box(sp, '문틀2', xd * 1000 + D / 2, xd * 1000 + D / 2 + 100, W / 2 + 100, W / 2 + 1500, 0, 1500)
            s = S.Sim(world=world); s.d.qpos[1] = off * MM; mujoco.mj_forward(s.m, s.d); s.step(0.3); w = Watch()
            # 구동 축 가운데가 반지름 rad 의 호를 돌아 문 가운데 선(x = xd)에 올라서게 한다
            x_start = xd - rad; t = 0
            while s.pose()[0] < x_start and t < 20: s.go(0.3, 0, 0.05, accel=1.0, watch=w); t += 0.05
            while s.pose()[2] < 89 and t < 40: s.go(0.3 * (1 if rad else 0), (0.3 / rad) if rad else 0.8, 0.05, accel=1.0, watch=w); t += 0.05
            while s.pose()[1] < W / 2000 + 0.9 and t < 60: s.go(0.3, 0, 0.05, accel=1.0, watch=w); t += 0.05
            hit = [tt for tt in w.touch if '벽' in tt[0] + tt[1] or '문틀' in tt[0] + tt[1]]; ok = not hit and s.pose()[1] >= W / 2000 + 0.9
            if ok and (best is None or abs(off) < abs(best[0])): best = (off, rad)
        rows.append(dict(시험=f'복도 {W} 에서 옆 문 {D} 으로 꺾기', 됨=best is not None, 복도안_치우침_mm=best[0] if best else None, 도는_반지름_m=best[1] if best else None))
    if VIDEO:
        s = S.Sim(video=vid('제자리_돌기'), cam=(90, -60, 2.6)); s.step(0.3); s.go(0, 1.0, 7.0, accel=2.0); s.close()
    return rows

# ---- 4. 팔 작업 ----
def arm_work():
    rows = []
    cases = [(nm, p['h'], dict(M.FOLD, **p['q'])) for nm, p in POSES.items()]
    for (nm, h, q), kg in itertools.product(cases, (0.0, 0.15, 0.3, 0.5)):
        s = S.Sim(h=h, hand_kg=kg); s.step(0.5); w = Watch()
        s.arms({k: q[k] for k in ('shoulder_pan', 'wrist_roll', 'gripper')}); s.step(0.5, w)
        q0 = dict(M.FOLD)
        for i in range(1, 41):          # 2 초에 걸쳐 편다
            s.arms({k: q0[k] + (q[k] - q0[k]) * i / 40 for k in ('shoulder_lift', 'elbow_flex', 'wrist_flex')}); s.step(0.05, w)
        s.step(2.5, w)
        m, d = s.m, s.d; tip = d.site_xpos[m.site('L_gripperframe').id].copy()
        d2 = mujoco.MjData(m); d2.qpos[:] = d.qpos          # 같은 차체 자세에서 관절만 목표값으로 놓은 손끝 자리
        for p_ in 'LR':
            for j in M.ARM_JOINTS: d2.qpos[m.joint(p_ + '_' + j).qposadr[0]] = -q[j] if p_ == 'R' and j in ('shoulder_pan', 'wrist_roll') else q[j]
        d2.qpos[m.joint('lift').qposadr[0]] = h * MM; mujoco.mj_forward(m, d2); want = d2.site_xpos[m.site('L_gripperframe').id]
        T = s.servo_load(); worst = max(T, key=lambda k: abs(T[k])); err = {j: math.degrees(d.qpos[m.joint('L_' + j).qposadr[0]] - q[j]) for j in ('shoulder_lift', 'elbow_flex', 'wrist_flex')}
        rows.append(dict(자세=nm, 승강_mm=h, 손짐_kg=kg, 손끝_처짐_mm=round(1000 * (want[2] - tip[2])), 손끝_높이_mm=round(1000 * tip[2]), 손끝_범퍼앞_mm=round(1000 * (tip[0] - s.pose()[0]) - BUMP[1]), 가장_힘든_관절=worst[2:], 토크_Nm=round(abs(T[worst]), 2), 한계대비=round(abs(T[worst]) / 2.94, 2),
                         어깨_밀린각_도=round(err['shoulder_lift'], 1), 차체_앞숙임_도=round(-s.pose()[3], 2), 닿은곳=[t for t in s.touches() if 'hand_load' not in t[0] + t[1]][:4]))
    # 승강 시간
    s = S.Sim(video=vid('승강_바닥에서_싱크대'), h=H_LOW); s.step(0.3); s.lift(H_HIGH); t = 0.0
    while s.d.qpos[s.m.joint('lift').qposadr[0]] < (H_HIGH - 2) * MM and t < 40: s.step(0.1); t += 0.1
    s.arms(dict(M.FOLD, **POSES['싱크대']['q'])); s.step(2.0); s.close()
    rows.append(dict(자세='승강 맨 아래 → 맨 위', 걸린시간_s=round(t, 1)))
    return rows

# ---- 5. 충전대 들어가기 ----
def dock():
    rows = []; xf = 1.2          # 충전대 앞면(범퍼가 닿는 면) x
    def one(dy, yaw, record=None):
        def world(sp):
            zg = DOCK_STEP_Z - (DOCK_NOSE_Y - DOCK_LOW_Y); S.box(sp, '충전대', xf * 1000, xf * 1000 + (DOCK_X[1] - DOCK_X[0]) - 8, -DOCK_LOW_Y, DOCK_LOW_Y, 0, zg, rgba=(.1, .1, .1, 1)); S.box(sp, '충전대_위', xf * 1000, xf * 1000 + (DOCK_X[1] - DOCK_X[0]) - 8, -DOCK_NOSE_Y, DOCK_NOSE_Y, zg, 180, rgba=(.1, .1, .1, 1)); S.box(sp, '벽', xf * 1000 + (DOCK_X[1] - DOCK_X[0]), xf * 1000 + 300, -1500, 1500, 0, 1200, rgba=(.85, .85, .8, 1))
        s = S.Sim(video=record, world=world); x0 = xf - BUMP[1] * MM - (0.06 if yaw else 0.5)          # 비뚤어짐은 닿기 직전의 자세로 본다(멀리서부터 비뚤면 옆으로도 흘러간다)
        s.d.qpos[0:2] = (x0, dy * MM); s.d.qpos[3:7] = (math.cos(math.radians(yaw) / 2), 0, 0, math.sin(math.radians(yaw) / 2)); mujoco.mj_forward(s.m, s.d); s.step(0.3); w = Watch(); t = 0.0
        while t < 15:
            s.go(0.1, 0, 0.05, accel=0.5, watch=w); t += 0.05
            if any('충전대' in a + b for a, b in s.touches()) and abs(s.speed()) < 0.01: break
        s.go(0.02, 0, 1.0); x, y, th, p, r = s.pose(); R = s.d.xmat[s.base].reshape(3, 3); o = s.d.xpos[s.base]; ok = True; gaps = []
        for sy in (1, -1):          # 충전대의 접점 볼트(벽에 고정)를 로봇 좌표로 옮겨, 범퍼에 가로로 누운 접점 볼트의 드러난 길이 안에 드는지 본다
            pin = R.T @ (np.array([xf, sy * PIN_Y * MM, PIN_Z * MM]) - o); gaps.append(1000 * (pin[0] - BUMP[1] * MM))
            if abs(pin[1] - sy * (BUMP[3] + ROD_NUT_Y[1]) / 2 * MM) > ((BUMP[3] - ROD_NUT_Y[1]) / 2 - 5) * MM or abs(pin[2] - PIN_Z * MM) > (ROD_D / 2 + 2) * MM: ok = False
        if max(gaps) > CPIN_FREE + ROD_PROUD - 3: ok = False          # 스프링이 미는 볼트 머리는 충전대 앞면에서 15 까지 나온다. 3 mm 넘게 눌려야 닿은 것으로 친다
        s.close(); return dict(옆으로_빗나감_mm=dy, 비뚤어짐_도=yaw, 접점_맞음=ok, 왼핀_틈_mm=round(gaps[0], 1), 오른핀_틈_mm=round(gaps[1], 1), 멈춘_방향_도=round(th, 1), 닿은곳=[t_ for t_ in s.touches() if '충전대' in t_[0] + t_[1] or '벽' in t_[0] + t_[1]][:3])
    for dy in (0, 5, 10, 15, 20, 30, 50): rows.append(one(dy, 0))
    for yaw in (1, 2, 3, 4, 6, 10): rows.append(one(0, yaw))
    for dy, yaw in ((10, 2), (10, 3), (15, 2)): rows.append(one(dy, yaw))
    if VIDEO: one(10, 3, record=vid('충전대_들어가기'))
    return rows

# ---- 6. 경사 ----
def slope():
    rows = []
    for deg, (nm, kw) in itertools.product((5, 10, 15), (('주행 자세', dict(h=H_LOW)), ('맨 위·접음', dict(h=H_HIGH)))):
        for d_nm, yaw in (('오르막을 보고', 0), ('내리막을 보고', 180), ('옆으로', 90)):
            s = S.Sim(**kw); g = 9.81; a = math.radians(deg); y = math.radians(yaw)
            s.m.opt.gravity[:] = (-g * math.sin(a) * math.cos(y), g * math.sin(a) * math.sin(y), -g * math.cos(a))          # 바닥을 기울이는 대신 중력을 기울인다
            s.step(1.0); w = Watch(); s.go(0.3, 0, 2.0, accel=1.0, watch=w); s.go(0, 0, 2.0, accel=1.0, watch=w); x0 = s.pose()[0]; s.step(2.0, w)
            rows.append(dict(경사_도=deg, 자세=nm, 방향=d_nm, 서_있는_동안_밀림_mm=round(1000 * abs(s.pose()[0] - x0)), **w.row()))
    return rows

# ---- 7. 고르지 않은 바닥: 바퀴 하나만 얇은 판(장판 턱, 타일 턱)을 밟는다 ----
def bump():
    rows = []
    for which, hmm in itertools.product(('왼쪽 구동 바퀴', '왼쪽 앞바퀴'), (2, 3, 5, 8)):
        y0 = (WY - 60) if '구동' in which else (CAS_Y - 60)
        def world(sp): S.box(sp, '판', 700, 1300, y0, y0 + 120, 0, hmm)
        s = S.Sim(world=world); s.step(0.5); x_on = 1.0 if '구동' in which else 1.0 - (CAS_X - CAS_OFF) * MM; lo = dict(tire_L=1e9, tire_R=1e9, caster_tire_L=1e9, caster_tire_R=1e9); yaw = 0.0
        def w(sim):
            nonlocal yaw
            x = sim.pose()[0]
            if x_on - 0.12 < x < x_on + 0.12:          # 그 바퀴가 판 한가운데에 올라 있는 동안
                L = sim.loads(); yaw = max(yaw, abs(sim.pose()[2]))
                for k in lo: lo[k] = min(lo[k], L[k])
        s.go(0.2, 0, 8.0, accel=1.0, watch=w)
        rows.append(dict(밟은_바퀴=which, 판_두께_mm=hmm, 왼구동_N=round(lo['tire_L']), 오른구동_N=round(lo['tire_R']), 왼앞_N=round(lo['caster_tire_L']), 오른앞_N=round(lo['caster_tire_R']), 뜬_바퀴=[k for k, v in lo.items() if v < 2], 틀어진_방향_도=round(yaw, 1), 끝난_뒤_방향_도=round(s.pose()[2], 1)))
    return rows

# ---- 8. 무게가 다를 때 ----
def weights():
    rows = []
    for tag, ms in (('가벼움(모터 2.5, 배터리 2.05, 팔 0.63)', {'허브모터바퀴_8인치': 2.5, '배터리_12V20Ah': 2.05, '팔_SO101': 0.632}), ('무거움(모터 4.1, 배터리 3.2, 팔 0.8)', {'허브모터바퀴_8인치': 4.1, '배터리_12V20Ah': 3.2, '팔_SO101': 0.8})):
        m, d = M.build(mass=ms); tot, c = M.mass_cog(m, d); m2, d2 = M.build(mass=ms, h=H_HIGH); _, c2 = M.mass_cog(m2, d2)
        rows.append(dict(무게=tag, 전체_kg=round(tot, 1), 무게중심_x=round(c[0] * 1000), 무게중심_z_맨아래=round(c[2] * 1000), 무게중심_z_맨위=round(c2[2] * 1000)))
        rows += [r for r in accel(ms, tag) if r['가감속'] == '한 번에' and r['속도'] == 1.0]
    return rows

ALL = {'문턱': threshold, '가감속': accel, '돌기': turn, '팔': arm_work, '충전': dock, '경사': slope, '요철': bump, '무게': weights}
if __name__ == '__main__':
    todo = [a for a in sys.argv[1:] if a in ALL] or list(ALL)
    fn = os.path.join(OUT, '결과.json'); res = json.load(open(fn, encoding='utf-8')) if os.path.exists(fn) else {}
    for n in todo:
        res[n] = ALL[n](); print(n, len(res[n]), '줄', flush=True)
        json.dump(res, open(fn, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L = ['# 시뮬레이션 결과', '', '`run.py` 가 만든 표다. 뜻과 풀이는 `../시뮬레이션.md`.', '']
    for n, rows in res.items():
        keys = []
        for r in rows:
            for k in r:
                if k not in keys: keys.append(k)
        L += ['## ' + n, '', '| ' + ' | '.join(keys) + ' |', '|' + '---|' * len(keys)]
        for r in rows: L.append('| ' + ' | '.join('' if r.get(k) is None else ('예' if r[k] is True else '아니오' if r[k] is False else ', '.join(' / '.join(t) for t in r[k]) if isinstance(r[k], list) else str(r[k])) for k in keys) + ' |')
        L.append('')
    open(os.path.join(OUT, '결과.md'), 'w', encoding='utf-8').write('\n'.join(L))
