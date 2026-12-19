# 가상 로봇을 움직이고 재는 도구. 시험(run.py)과 직접 몰아 보기(drive.py)가 같이 쓴다.
import os, math, numpy as np, mujoco
import model as M
from dims import *
MM = 0.001
LIFT_SPEED = 0.025          # 승강 속도 m/s (24 V 에서 리드 2 mm 나사 750 rpm)
KP, KI = 3.0, 40.0          # 바퀴 속도 제어 이득: N*m/(rad/s), N*m/rad

class Sim:
    def __init__(self, video=None, cam=(135, -18, 2.2), size=(640, 480), fps=30, **kw):
        """kw 는 model.build 로 간다. video: mp4 경로를 주면 step 하는 동안 찍는다. cam: (방위각, 올려본각, 거리 m)"""
        self.m, self.d = M.build(**kw); m = self.m
        self.base = m.body('base').id; self.t_lift = self.d.ctrl[m.actuator('lift').id]
        self.aw = [m.actuator('wheel_L').id, m.actuator('wheel_R').id]; self.al = m.actuator('lift').id
        self.jw = [m.joint('wheel_L').dofadr[0], m.joint('wheel_R').dofadr[0]]; self.wt = [0.0, 0.0]; self.wi = [0.0, 0.0]; self.power = True; self.brake = True          # 바퀴 속도 목표 rad/s, 적분값, 모터 전원, 제동 릴레이가 있는가
        self.floor = m.geom('floor').id
        self.tires = {m.geom(n).id: n for n in ('tire_L', 'tire_R', 'caster_tire_L', 'caster_tire_R', 'antitip_L', 'antitip_R')}
        self.arm_speed = None; self.arm_goal = {}          # arm_speed(rad/s)를 주면 팔 목표를 그 속도로 따라간다(없으면 한 번에 바꾼다)
        self.video = None
        if video:
            import imageio
            os.makedirs(os.path.dirname(video), exist_ok=True)
            self.video = imageio.get_writer(video, fps=fps, codec='libx264', quality=6, macro_block_size=8); self.r = mujoco.Renderer(m, size[1], size[0])
            self.cam = mujoco.MjvCamera(); self.cam.azimuth, self.cam.elevation, self.cam.distance = cam; self.fps = fps; self.next_frame = 0.0
    # ---- 재기 ----
    def pose(self):
        """(x, y, 방향 도, 앞이 들린 각 도(+ 는 뒤로 넘어가는 쪽), 왼쪽이 들린 각 도)"""
        R = self.d.xmat[self.base].reshape(3, 3); p = self.d.xpos[self.base]
        return p[0], p[1], math.degrees(math.atan2(R[1, 0], R[0, 0])), math.degrees(math.asin(max(-1, min(1, R[2, 0])))), math.degrees(math.asin(max(-1, min(1, R[2, 1]))))
    def speed(self):
        R = self.d.xmat[self.base].reshape(3, 3); return float(self.d.qvel[0:3] @ R[:, 0])
    def loads(self):
        """바퀴마다 바닥이 받치는 힘 N {이름: 힘}. 바닥 말고 다른 것(문턱)에 닿은 힘도 더한다"""
        out = {n: 0.0 for n in self.tires.values()}; f = np.zeros(6)
        for i in range(self.d.ncon):
            c = self.d.contact[i]
            for g in (c.geom1, c.geom2):
                if g in self.tires:
                    mujoco.mj_contactForce(self.m, self.d, i, f); out[self.tires[g]] += f[0]
        return out
    def touches(self):
        """바퀴와 바닥 사이가 아닌 닿음 [(도형 이름, 도형 이름)]. 로봇이 제 몸이나 벽·문턱에 닿은 곳을 본다"""
        out = set()
        for i in range(self.d.ncon):
            c = self.d.contact[i]
            if c.dist > 0: continue
            if (c.geom1 in self.tires or c.geom2 in self.tires) and self.floor in (c.geom1, c.geom2): continue
            if self.m.geom_bodyid[c.geom1] < self.base and self.m.geom_bodyid[c.geom2] < self.base: continue          # 로봇이 끼지 않은 닿음(바닥에 놓인 물건 등)
            out.add(tuple(sorted((self.m.geom(c.geom1).name or f'#{c.geom1}', self.m.geom(c.geom2).name or f'#{c.geom2}'))))
        return sorted(out)
    def servo_load(self):
        """팔 관절마다 지금 내는 토크 N*m {이름: 토크}"""
        return {self.m.actuator(i).name: float(self.d.actuator_force[i]) for i in range(self.m.nu) if self.m.actuator(i).name[:2] in ('L_', 'R_')}
    # ---- 움직이기 ----
    def drive(self, v, w=0.0):
        """앞으로 v m/s, 왼쪽으로 도는 속도 w rad/s 를 바퀴 속도 목표로 준다"""
        self.wt = [(v - w * WY * MM) / (RW * MM), (v + w * WY * MM) / (RW * MM)]
    def go(self, v, w=0.0, seconds=1.0, accel=None, watch=None):
        """v, w 로 seconds 동안 달린다. accel(m/s2)을 주면 속도 목표를 그 기울기로 올리고 내린다(없으면 한 번에 바꾼다)"""
        v0 = getattr(self, '_v', 0.0); w0 = getattr(self, '_w', 0.0); t = 0.0; dt = 0.02
        while t < seconds - 1e-9:
            if accel is None: v0, w0 = v, w
            else:
                v0 += max(-accel * dt, min(accel * dt, v - v0)); w0 += max(-accel * dt / (WY * MM), min(accel * dt / (WY * MM), w - w0))
            self.drive(v0, w0); self.step(dt, watch); t += dt
        self._v, self._w = v0, w0
    def coast(self):
        """모터 전원이 끊긴 상태(비상 정지): 바퀴가 힘 없이 구른다"""
        self.power = False
    def lift(self, h_mm): self.t_lift = h_mm * MM
    def arms(self, q, side='LR'):
        """q 는 왼팔 기준. 오른팔은 좌우가 바뀌는 두 관절(어깨 돌림, 손목 돌림)의 부호를 뒤집어 거울 자세로 놓는다"""
        for p in side:
            for j, v in q.items():
                if p == 'R' and j in ('shoulder_pan', 'wrist_roll'): v = -v
                a = self.m.actuator(p + '_' + j).id
                if self.arm_speed: self.arm_goal[a] = v
                else: self.d.ctrl[a] = v
    def step(self, seconds, watch=None):
        """seconds 만큼 돌린다. watch(sim) 가 있으면 스텝마다 부른다"""
        n = int(round(seconds / self.m.opt.timestep)); dt = self.m.opt.timestep
        for _ in range(n):
            cur = self.d.ctrl[self.al]; self.d.ctrl[self.al] = cur + max(-LIFT_SPEED * dt, min(LIFT_SPEED * dt, self.t_lift - cur))
            for a, g in self.arm_goal.items(): self.d.ctrl[a] += max(-self.arm_speed * dt, min(self.arm_speed * dt, g - self.d.ctrl[a]))
            for i in (0, 1):          # 구동 보드의 속도 제어(비례·적분). 토크는 전류 제한에서 잘린다
                e = self.wt[i] - self.d.qvel[self.jw[i]]; self.wi[i] = max(-M.WHEEL_TORQUE, min(M.WHEEL_TORQUE, self.wi[i] + KI * e * dt))
                self.d.ctrl[self.aw[i]] = max(-M.WHEEL_TORQUE, min(M.WHEEL_TORQUE, KP * e + self.wi[i])) if self.power else (-M.BRAKE_C * self.d.qvel[self.jw[i]] if self.brake else 0.0)
            mujoco.mj_step(self.m, self.d)
            if watch: watch(self)
            if self.video and self.d.time >= self.next_frame:
                self.cam.lookat[:] = self.d.xpos[self.base] + (0.15, 0, 0.45); self.r.update_scene(self.d, self.cam); self.video.append_data(self.r.render()); self.next_frame += 1 / self.fps
    def close(self):
        if self.video: self.video.close(); self.r.close()
    def picture(self, path, cam=(135, -18, 2.2), size=(960, 720)):
        from PIL import Image
        r = mujoco.Renderer(self.m, size[1], size[0]); c = mujoco.MjvCamera(); c.azimuth, c.elevation, c.distance = cam; c.lookat[:] = self.d.xpos[self.base] + (0.15, 0, 0.45)
        r.update_scene(self.d, c); Image.fromarray(r.render()).save(path); r.close()

def box(spec, name, x0, x1, y0, y1, z0, z1, rgba=(.55, .45, .35, 1), mu=0.7):
    """바닥에 고정된 상자(문턱·벽·가구). 치수 mm"""
    spec.worldbody.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_BOX, pos=[(x0 + x1) / 2 * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM], size=[(x1 - x0) / 2 * MM, (y1 - y0) / 2 * MM, (z1 - z0) / 2 * MM], rgba=list(rgba), friction=[mu, 0.005, 0.0001])
