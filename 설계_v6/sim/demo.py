# 표지에 넣는 시연 그림: 바닥의 물건을 집어 낮은 탁자에 올려놓는 정해 둔 동작을 찍어 out/시연.gif 로 남긴다.
# 실행: python demo.py [--배속 4] [--폭 480]
# 사람이 몰거나 로봇이 스스로 판단하는 것이 아니다. 물건 자리와 멈출 자리를 미리 정해 둔 순서대로 움직인다.
import os, sys, numpy as np, mujoco
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import simlib as S, model as M, drive as D
from dims import *
OBJ = (0.03, 0.09, 0.05)          # 물건: 한 변 m, 높이 m, 무게 kg
OBJ_X, HAND_X = 1.0, 0.655        # 물건 자리 x, 바닥 줍기 자세에서 턱 사이가 차체 원점 앞으로 나온 거리
TABLE_Z, CARRY = 0.33, 1.0        # 탁자 윗면 높이 m, 집은 뒤 앞으로 가는 거리 m
def world(sp):
    S.box(sp, '벽', 3200, 3300, -1500, 1500, 0, 1200, rgba=(.85, .85, .8, .35))
    x0 = (OBJ_X - HAND_X + CARRY + 0.56) * 1000; S.box(sp, '탁자', x0, x0 + 600, -250, 550, 0, TABLE_Z * 1000, rgba=(.6, .45, .3, 1))
    b = sp.worldbody.add_body(name='물건', pos=[OBJ_X, 0.148, OBJ[1] / 2]); b.add_freejoint()
    b.add_geom(name='물건', type=mujoco.mjtGeom.mjGEOM_BOX, size=[OBJ[0] / 2, OBJ[0] / 2, OBJ[1] / 2], mass=OBJ[2], rgba=[.9, .3, .2, 1], friction=[2.0, 0.05, 0.001], condim=4)          # 비틀림 마찰까지 계산(턱 두 점에 물린 물건이 돌아 빠지지 않게)
if __name__ == '__main__':
    a = sys.argv[1:]; speed = float(a[a.index('--배속') + 1]) if '--배속' in a else 4.0; W = int(a[a.index('--폭') + 1]) if '--폭' in a else 480
    FPS = 15; every = speed / FPS; H = W * 3 // 4
    s = S.Sim(world=world); s.arm_speed = 1.5; m, d = s.m, s.d; ob = m.body('물건').id
    m.opt.noslip_iterations = 10          # 마찰 접촉의 미끄럼 보정. 끄면 집은 물건이 9 초에 60 mm 쯤 흘러내려 떨어진다(시험으로 확인)
    r = mujoco.Renderer(m, H, W); cam = mujoco.MjvCamera(); cam.elevation, cam.distance = -27, 2.0; frames = []; nxt = [0.0]
    def shoot(sim):
        if d.time < nxt[0]: return
        nxt[0] += every; cam.azimuth = 128 - 14 * min(1.0, d.time / 30.0); cam.lookat[:] = d.xpos[s.base] + (0.5, 0, 0.3)
        r.update_scene(d, cam); frames.append(r.render().copy())
    P = D.POSES['바닥 줍기']; q = dict(M.FOLD, **P['q']); q['gripper'] = 1.7
    s.step(0.6, shoot)
    s.arms(q); s.lift(P['h']); s.step(3.0, shoot)                                  # 팔을 바닥 줍기 자세로, 집게 벌림
    adv = OBJ_X - HAND_X; s.go(0.15, 0, adv / 0.15, accel=0.5, watch=shoot); s.go(0, 0, 1.0, accel=0.5, watch=shoot)   # 물건 앞까지
    s.arms({'gripper': -0.17}, side='L'); s.step(1.5, shoot)                         # 왼손 집게 닫기
    z0 = d.xpos[ob][2]; s.lift(P['h'] + 380); s.step(9.0, shoot)                   # 승강 올리기(25 mm/s)
    s.go(0.2, 0, CARRY / 0.2, accel=0.5, watch=shoot); s.go(0, 0, 2.0, accel=0.5, watch=shoot)                         # 올리면서 탁자 앞으로
    held = d.xpos[ob][2] - z0; over = d.xpos[ob].copy()
    s.arms({'gripper': 1.7}, side='L'); s.step(2.0, shoot)                           # 놓기
    s.go(-0.2, 0, 1.5, accel=0.5, watch=shoot); s.go(0, 0, 1.0, accel=0.5, watch=shoot)                               # 물러나기
    end = d.xpos[ob].copy(); r.close()
    print(f'집은 뒤 물건이 올라간 높이 {held * 1000:.0f} mm, 놓기 전 물건 자리 x {over[0]:.3f} z {over[2]:.3f}, 끝난 뒤 물건 자리 x {end[0]:.3f} z {end[2]:.3f} (탁자 윗면 {TABLE_Z}), 시뮬레이션 {d.time:.1f} 초, 그림 {len(frames)} 장')
    print('탁자 위에 놓임' if end[2] > TABLE_Z else '탁자 위에 놓이지 않음')
    from PIL import Image
    k = [frames[i] for i in (0, len(frames) // 3, 2 * len(frames) // 3, len(frames) - 1)]; pal = Image.fromarray(np.vstack(k)).quantize(colors=96, method=Image.Quantize.MEDIANCUT)          # 모든 장에 같은 색판을 써서 색이 깜빡이지 않게
    im = [Image.fromarray(f).quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    out = os.path.join(HERE, 'out', '시연.gif'); im[0].save(out, save_all=True, append_images=im[1:], duration=1000 // FPS, loop=0, optimize=True)
    print(out, f'{os.path.getsize(out) / 1e6:.1f} MB')
