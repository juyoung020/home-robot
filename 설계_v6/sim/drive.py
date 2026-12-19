# 가상 로봇을 창에 띄우고 키보드로 직접 몰아 본다.
# 실행: python drive.py [집|문턱|빈바닥] [--초 N]     (--초 N: N 초 뒤 스스로 닫는다. 시험용)
# 키: ↑↓ 앞뒤 속도 0.1 m/s 씩, ←→ 도는 속도, 스페이스 멈춤, E 비상 정지(모터 전원 끊음, 다시 누르면 풀림)
#     PgUp/PgDn 승강 50 mm 씩, 1 접기, 2 바닥 줍기, 3 식탁, 4 싱크대, 5 뻗기, 6 뒤 바구니에 넣기, G 집게 여닫기, R 처음으로
import os, sys, json, time, mujoco, mujoco.viewer
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import simlib as S, model as M
from dims import *
POSES = json.load(open(os.path.join(HERE, '..', 'out', '팔_자세.json'), encoding='utf-8'))
STRETCH = {'shoulder_pan': 0.0, 'shoulder_lift': 0.0, 'elbow_flex': 0.0, 'wrist_flex': 0.0, 'wrist_roll': 0.0, 'gripper': 0.6}
def home(sp):
    """집 한 칸: 문턱 15 mm 가 있는 문(폭 800), 식탁(높이 740), 싱크대(높이 900), 충전대, 바닥의 물건"""
    S.box(sp, '벽_앞', 3000, 3100, -2000, 2000, 0, 1200, rgba=(.85, .85, .8, .3)); S.box(sp, '벽_왼1', -1500, 1000, 1500, 1600, 0, 1200, rgba=(.85, .85, .8, .3)); S.box(sp, '벽_왼2', 1800, 3000, 1500, 1600, 0, 1200, rgba=(.85, .85, .8, .3))
    S.box(sp, '문턱', 1000, 1800, 1520, 1560, 0, 15); S.box(sp, '식탁', 1800, 2600, -1600, -900, 700, 740, rgba=(.6, .45, .3, 1)); S.box(sp, '싱크대', 2400, 3000, 200, 1400, 0, 900, rgba=(.75, .75, .78, 1))
    for i, (x, y) in enumerate(((1850, -1550), (2550, -1550), (1850, -950), (2550, -950))): S.box(sp, f'식탁다리{i}', x - 20, x + 20, y - 20, y + 20, 0, 700, rgba=(.6, .45, .3, 1))
    S.box(sp, '충전대', -1452, -1400, -48 - 1000, 48 - 1000, 0, 180, rgba=(.1, .1, .1, 1)); S.box(sp, '벽_뒤', -1600, -1460, -2000, 1500, 0, 1200, rgba=(.85, .85, .8, .3))
    b = sp.worldbody.add_body(name='물건', pos=[0.9, 0.15, 0.03]); b.add_freejoint(); b.add_geom(name='물건', type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.02, 0.02, 0.03], mass=0.1, rgba=[.9, .3, .2, 1], friction=[1.0, 0.01, 0.001])
def sill(sp):
    for i, hmm in enumerate((10, 15, 20, 25)): S.box(sp, f'문턱{hmm}', 1000 + 900 * i, 1040 + 900 * i, -1000, 1000, 0, hmm)
WORLDS = {'집': home, '문턱': sill, '빈바닥': None}
if __name__ == '__main__':
    a = sys.argv[1:]; world = WORLDS[next((x for x in a if x in WORLDS), '집')]; limit = float(a[a.index('--초') + 1]) if '--초' in a else None
    s = S.Sim(world=world); s.arm_speed = 1.5; st = dict(v=0.0, w=0.0, h=H_LOW, grip=0.0, stop=False)
    UP, DOWN, LEFT, RIGHT, PGUP, PGDN = 265, 264, 263, 262, 266, 267
    def pose(q, h=None):
        s.arms(dict(M.FOLD, **q))
        if h is not None: st['h'] = h; s.lift(h)
    def key(k):
        if k == UP: st['v'] = min(1.0, st['v'] + 0.1)
        elif k == DOWN: st['v'] = max(-0.5, st['v'] - 0.1)
        elif k == LEFT: st['w'] = min(1.5, st['w'] + 0.2)
        elif k == RIGHT: st['w'] = max(-1.5, st['w'] - 0.2)
        elif k == 32: st['v'] = st['w'] = 0.0
        elif k == ord('E'): st['stop'] = not st['stop']; s.power = not st['stop']; st['v'] = st['w'] = 0.0
        elif k == PGUP: st['h'] = min(H_HIGH, st['h'] + 50); s.lift(st['h'])
        elif k == PGDN: st['h'] = max(H_LOW, st['h'] - 50); s.lift(st['h'])
        elif k == ord('1'): pose({})
        elif k == ord('2'): pose(POSES['바닥 줍기']['q'], POSES['바닥 줍기']['h'])
        elif k == ord('3'): pose(POSES['식탁']['q'], POSES['식탁']['h'])
        elif k == ord('4'): pose(POSES['싱크대']['q'], POSES['싱크대']['h'])
        elif k == ord('5'): pose(STRETCH)
        elif k == ord('6'): pose(POSES['바구니에 넣기']['q'], POSES['바구니에 넣기']['h'])
        elif k == ord('G'): st['grip'] = 0.0 if st['grip'] else 1.4; s.arms({'gripper': st['grip']})
        elif k == ord('R'): M.reset(s.m, s.d); st.update(v=0.0, w=0.0, h=H_LOW); s.lift(H_LOW); s.wi = [0.0, 0.0]; s.arm_goal = {}; s._v = s._w = 0.0
    with mujoco.viewer.launch_passive(s.m, s.d, key_callback=key) as v:
        v.cam.azimuth, v.cam.elevation, v.cam.distance = 135, -20, 3.0; t0 = time.time(); shown = 0.0
        while v.is_running() and (limit is None or time.time() - t0 < limit):
            t = time.time(); s.go(st['v'], st['w'], 0.02, accel=1.0); v.cam.lookat[:] = s.d.xpos[s.base] + (0.15, 0, 0.45); v.sync()
            if time.time() - shown > 1.0:
                x, y, yaw, p, r = s.pose(); L = s.loads(); shown = time.time()
                print(f'속도 {s.speed():+.2f} m/s 목표 {st["v"]:+.1f} 돌기 {st["w"]:+.1f} | 승강 {1000 * s.d.qpos[s.m.joint("lift").qposadr[0]]:.0f} mm | 기움 앞뒤 {p:+.1f} 옆 {r:+.1f} 도 | 앞바퀴 짐 {L["caster_tire_L"] + L["caster_tire_R"]:.0f} N 넘어짐 막이 {L["antitip_L"] + L["antitip_R"]:.0f} N{" | 비상 정지" if st["stop"] else ""}', flush=True)
            time.sleep(max(0.0, 0.02 - (time.time() - t)))
