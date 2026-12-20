# 솔리드웍스가 내보낸 STL(export/stl)을 출력 방향으로 돌려 export/print 에 쓰고, 화면 그림 BMP 를 PNG 로 바꾼다. 솔리드웍스 없이 돈다.
# 실행: "~\cad\.venv\Scripts\python.exe" -X utf8 export_print.py   -> ../export/print/*.stl, ../out/출력_부품.json, ../out/그림_*.png
import os, sys, json, glob, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
SRC = os.path.join(ROOT, 'export', 'stl'); DST = os.path.join(ROOT, 'export', 'print'); OUT = os.path.join(ROOT, 'out'); os.makedirs(DST, exist_ok=True)
# 부품 -> (바닥에 댈 면의 바깥 방향(로봇 좌표), 수량, 서포트)
PLAN = {'너트받침': ((0, -1, 0), 1, '없음'), '기둥머리': ((0, 0, 1), 1, '없음'), '나사덮개': ((0, 0, -1), 1, '없음'),
        '승강모터받침': ((-1, 0, 0), 1, '없음'), '기둥뒤판': ((-1, 0, 0), 4, '없음'), '배터리걸이_왼': ((1, 0, 0), 1, '없음'), '배터리걸이_오른': ((1, 0, 0), 1, '없음'),
        '전장판_왼': ((0, 0, 1), 1, '없음'), '전장판_오른': ((0, 0, 1), 1, '없음'), '뒤덮개_왼': ((0, 0, 1), 1, '없음'), '뒤덮개_오른': ((0, 0, 1), 1, '없음'),
        '앞범퍼': ((-1, 0, 0), 1, '없음'), '카메라머리받침': ((-1, 0, 0), 1, '없음'), '카메라요람': ((1, 0, 0), 1, '핀 밑에만'), '충전대': ((0, 0, -1), 1, '없음'),
        '넘어짐막이': ((0, 0, 1), 2, '없음'), '스위치캠': ((-1, 0, 0), 1, '없음'), '뒤롤러': ((0, 1, 0), 2, '없음'), '배터리막이': ((0, 1, 0), 1, '없음'), '조작판': ((0, 0, 1), 1, '없음'), '체인팔': ((0, 0, 1), 1, '없음'),
        '보드받침': ((0, -1, 0), 2, '없음'), '스위치받침': ((0, 0, -1), 1, '없음'), '스위치팔': ((0, 0, 1), 1, '없음'),
        '이동판': ((-1, 0, 0), 1, '없음'), '축누름틀': ((0, 0, -1), 2, '없음')}
rec = {}
for n, (d, qty, sup) in PLAN.items():
    p = os.path.join(SRC, n + '.STL')
    if not os.path.exists(p): print('없음', n); continue
    m = trimesh.load(p, force='mesh')
    # 솔리드웍스 STL 좌표(X, Y, Z) = 로봇 (y, z, x) -> 로봇 좌표로 바꾼 뒤 댈 면이 -z 를 보게 돌린다
    v = m.vertices.copy(); m.vertices = np.column_stack([v[:, 2], v[:, 0], v[:, 1]])
    m.apply_transform(trimesh.geometry.align_vectors(np.array(d, float), [0, 0, -1]))
    m.apply_translation([-m.bounds[:, 0].mean(), -m.bounds[:, 1].mean(), -m.bounds[0, 2]])
    m.export(os.path.join(DST, n + '.stl'))
    # 아래를 보는 면 가운데 바닥에 닿지 않고 45 도보다 누운 면적(서포트가 필요할 수 있는 넓이)
    nz = m.face_normals[:, 2]; zc = m.triangles_center[:, 2]; over = float(m.area_faces[(nz < -0.7072) & (zc > 0.3)].sum())
    ext = (m.bounds[1] - m.bounds[0]).round(1).tolist()
    rec[n] = {'수량': qty, '크기': ext, '부피_cm3': round(float(m.volume) / 1000, 1), '물샐틈없음': bool(m.is_watertight), '덩어리': len(m.split(only_watertight=False)), '아래보는면_cm2': round(over / 100, 1), '서포트': sup}
    print(n, rec[n])
json.dump(rec, open(os.path.join(OUT, '출력_부품.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
try:                                                        # 화면 그림: 여백을 잘라 PNG 로
    from PIL import Image
    sc = sorted(glob.glob(os.path.join(OUT, '그림_장면_*.bmp')))          # 동작 장면: 모두 같은 틀로 잘라야 넘겨 볼 때 로봇이 제자리에 있다
    if sc:
        ims = [Image.open(b).convert('RGB') for b in sc]; box = None
        for im in ims:
            g = np.asarray(im.convert('L')).astype(int); ys, xs = np.where(np.abs(g[:, 1:] - g[:, :-1]) > 14)      # 배경은 부드럽게 변하므로 옆 픽셀과 밝기가 확 다른 곳만 로봇으로 본다
            bb = (xs.min(), ys.min(), xs.max(), ys.max()); box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
        box = (max(box[0] - 20, 0), max(box[1] - 20, 0), min(box[2] + 20, ims[0].size[0]), min(box[3] + 20, ims[0].size[1])); fr = []
        for b, im in zip(sc, ims):
            im = im.crop(box); im.thumbnail((1300, 1300)); im.save(b[:-4] + '.png'); os.remove(b); fr.append(im)
        order = fr[1:] + fr[:1]                                             # 주행 -> ... -> 맨 위 뻗음 순서로 넘긴다
        order[0].save(os.path.join(OUT, '그림_장면.gif'), save_all=True, append_images=order[1:], duration=1300, loop=0)
        print('장면 그림', len(fr), '장과 그림_장면.gif')
    for b in glob.glob(os.path.join(OUT, '그림_*.bmp')):
        im = Image.open(b).convert('RGB'); a = np.asarray(im).astype(int)
        ys, xs = np.where(np.abs(a - a[:, :1, :]).sum(axis=2) > 40)          # 같은 줄 왼쪽 끝(배경)과 다른 픽셀
        if len(xs): im = im.crop((max(xs.min() - 20, 0), max(ys.min() - 20, 0), min(xs.max() + 20, a.shape[1]), min(ys.max() + 20, a.shape[0])))
        im.thumbnail((1500, 1200)); im.save(b[:-4] + '.png'); os.remove(b)
    print('그림 변환 끝')
except Exception as e: print('그림 변환 못 함', e)
