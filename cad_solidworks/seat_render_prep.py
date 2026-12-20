# 그림 재료 만들기: 받침·막대·볼트·팔 메시를 Blender 좌표(mm, z 위)로 _render/ 에 내보낸다.
import os, sys, json, math
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '_render'); os.makedirs(R, exist_ok=True)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '설계_Fable', 'cad'))
import seat_params as P
from so101 import SO101
import poses
B = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])     # 받침 좌표(X,Y 위,Z 앞) -> Blender(x, y=-Z, z=Y)
BT = np.array([[0, 1, 0, 0], [0, 0, 1, 2.4], [1, 0, 0, 6.36], [0, 0, 0, 1.0]])
def save(m, name): m = m.copy(); m.apply_transform(B); m.export(os.path.join(R, name + '.stl'))
def cyl(x, z, d, y0, y1, n=40):
    c = trimesh.creation.cylinder(radius=d / 2, height=y1 - y0, sections=n)
    c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])); c.apply_translation([x, (y0 + y1) / 2, z]); return c
def cone(x, z, d0, d1, y0, y1):
    c = trimesh.creation.cone(radius=d1 / 2, height=(y1 - y0) * d1 / (d1 - d0), sections=40)   # 꼭짓점이 위
    c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))            # z -> -y : 꼭짓점 아래
    c.apply_translation([x, y1, z]); return trimesh.intersections.slice_mesh_plane(c, [0, 1, 0], [0, y0, 0], cap=True)
def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box([x1 - x0, y1 - y0, z1 - z0]); b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); return b
seat = trimesh.load(os.path.join(HERE, '팔받침.STL'), force='mesh'); save(seat, 'seat')
# 2040 막대(홈 모양만 흉내): 윗면·밑면 홈 2 줄씩, 앞·뒤 1 줄씩
yb, yt, zr, zf = -P.T - P.BAR_H, -P.T, P.Z_REAR - P.BAR_W, P.BAR_FRONT   # 2040 두 줄
bar = box(-150, 150, yb, yt, zr, zf)
cuts = [box(-151, 151, yt - 6, yt + 1, z - 3, z + 3) for z in P.SLOT_Z_ALL] + [box(-151, 151, yb - 1, yb + 6, z - 3, z + 3) for z in P.SLOT_Z_ALL]
cuts += [box(-151, 151, (yb + yt) / 2 - 3, (yb + yt) / 2 + 3, zf - 6, zf + 1), box(-151, 151, (yb + yt) / 2 - 3, (yb + yt) / 2 + 3, zr - 1, zr + 6)]
bar = trimesh.boolean.difference([bar] + cuts, engine='manifold'); save(bar, 'bar')
HEAD_Y = 16.5
ab, nuts, bb = [], [], []
for sg in (1, -1):
    for x, z in P.ARM_HOLES:
        ab += [cone(sg * x, z, 4.0, 8.0, HEAD_Y - 2.0, HEAD_Y), cyl(sg * x, z, 4.0, HEAD_Y - 25, HEAD_Y - 2.0)]
        n = trimesh.creation.cylinder(radius=7.0 / 2 / math.cos(math.pi / 6), height=3.2, sections=6)
        n.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])); n.apply_translation([sg * x, -P.T + P.NUT_DEPTH - 1.6, z]); nuts.append(n)
    for z in P.SLOT_Z_ALL:
        bb += [cyl(sg * P.BAR_HOLE_X, z, 10, 0, 1), cyl(sg * P.BAR_HOLE_X, z, 8.5, 1, 6), cyl(sg * P.BAR_HOLE_X, z, 5, -15, 1)]
save(trimesh.util.concatenate(ab), 'arm_bolts'); save(trimesh.util.concatenate(nuts), 'nuts'); save(trimesh.util.concatenate(bb), 'bar_bolts')
arm = SO101(); q = dict(poses.FOLD); q['shoulder_pan'] = 0.0
body, motor = [], []
fk = arm.fk(q); S = np.diag([1000, 1000, 1000, 1.0])
for n, items in arm.link_meshes().items():
    for path, Tv in items:
        m = trimesh.load(path, force='mesh'); m.apply_transform(BT @ S @ fk[n] @ Tv)
        (motor if 'sts3215' in os.path.basename(path).lower() else body).append(m)
save(trimesh.util.concatenate(body), 'arm_body'); save(trimesh.util.concatenate(motor), 'arm_motor')
print('ok', sorted(os.listdir(R)))
