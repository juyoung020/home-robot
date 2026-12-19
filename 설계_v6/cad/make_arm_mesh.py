# SO-101 팔의 실제 형상(공개 URDF 메시)을 접는 자세로 놓아 STL 로 쓴다. 실행: (계산용 파이썬) python make_arm_mesh.py  -> ../parts/팔_SO101_접음.STL
# python make_arm_mesh.py 장면 -> ../out/장면/*.STL, 장면.json: 동작 장면마다 두 팔을 로봇 좌표의 그 자리·자세로 놓은 메시(check_asm.py 장면 이 불러와 찍는다). 자세는 check_arm.py 가 쓴 ../out/팔_자세.json
# 좌표: 왼팔 설치 자리(로봇 좌표, 높이는 h 기준)를 솔리드웍스 축(X = 로봇 y, Y = 로봇 z, Z = 로봇 x)으로 쓴다. 단위 mm. build_parts.py 의 팔_SO101 이 이 파일을 불러온다
import os, sys, json, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', '설계_v4', 'cad'))
from dims import ARM_X, ARM_Y, M_ARM
from so101 import SO101
import poses as PV
ARM_Z0 = 2.4                                           # 팔 바닥판 밑면이 받침 윗면(h 기준 0)에 닿게: URDF 원점은 밑면보다 2.4 위
arm = SO101(); T = np.eye(4); T[:3, 3] = (ARM_X, ARM_Y, ARM_Z0)
parts = arm.posed_mesh(PV.FOLD, base_T=T, per_link=True); m = trimesh.util.concatenate(list(parts.values()))
b = m.bounds; print('면', len(m.faces), '링크별', {k: len(v.faces) for k, v in parts.items()}); print('상자(로봇 좌표)', b.round(2).tolist())
m.vertices = m.vertices[:, [1, 2, 0]]                  # 로봇 (x, y, z) -> 솔리드웍스 (y, z, x)
out = os.path.join(HERE, '..', 'parts', '팔_SO101_접음.STL'); m.export(out)
c, mass = arm.com_of(PV.FOLD); mass = M_ARM; com = c * 1000 + (ARM_X, ARM_Y, ARM_Z0)          # URDF 링크 무게로 잰 무게중심(로봇 좌표, mm). 무게는 나사·전선을 넣은 M_ARM
json.dump({'bbox': [round(float(v), 3) for v in (*b[0], *b[1])], 'faces': int(len(m.faces)), 'com': [round(float(v), 2) for v in com], 'mass': round(float(mass), 4)}, open(os.path.join(HERE, '..', 'out', '팔_메시.json'), 'w'))
print('무게', round(float(mass), 3), 'kg, 무게중심', com.round(1).tolist())
print('씀', os.path.getsize(out) // 1024, 'KB')

if '장면' in sys.argv[1:]:
    from dims import H_LOW, H_HIGH
    K = json.load(open(os.path.join(HERE, '..', 'out', '팔_자세.json'), encoding='utf-8')); D = os.path.join(HERE, '..', 'out', '장면'); os.makedirs(D, exist_ok=True)
    def both(k): return (K[k]['h'], K[k]['q'], K[k]['q'])
    def one(k): return (K[k]['h'], K[k]['q'], PV.FOLD)                 # 왼팔만 움직이고 오른팔은 접어 둔다
    scenes = [('맨위_뻗음', (H_HIGH, PV.STRETCH, PV.STRETCH)), ('주행', (H_LOW, PV.FOLD, PV.FOLD)), ('바닥_줍기', one('바닥 줍기')), ('바구니에_넣기', one('바구니에 넣기')),
              ('식탁', both('식탁')), ('싱크대', both('싱크대'))]            # 맨 앞이 가장 큰 자세: 화면 크기를 여기에 맞춘다
    rec = []
    for i, (nm, (h, ql, qr)) in enumerate(scenes):
        ms = []
        for q, sy in ((ql, 1), (qr, -1)):
            T = np.eye(4); T[:3, 3] = (ARM_X, sy * ARM_Y, h + ARM_Z0); ms.append(arm.posed_mesh(q, base_T=T))
        m = trimesh.util.concatenate(ms); m.vertices = m.vertices[:, [1, 2, 0]]; fn = f'{i}_{nm}.STL'; m.export(os.path.join(D, fn)); rec.append({'name': nm, 'h': h, 'file': fn})
        print('장면', nm, 'h', h, '면', len(m.faces))
    json.dump(rec, open(os.path.join(D, '장면.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
