# 날 그림(render.py 결과)을 설명서 그림으로: 흰 바탕, 조립 방향 점선과 화살표, 여백 자르기.
# 실행: python -X utf8 compose.py   -> img/step_XX.jpg, img/part_<부품>.png, img/steps_parts.json
import os, json, glob, math, shutil
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(os.environ['LOCALAPPDATA'], 'home-robot', 'raw')
IMG = os.path.join(HERE, 'img'); os.makedirs(IMG, exist_ok=True)

def flat(path):
    im = Image.open(path).convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); return bg

def dashed(d, a, b, col, w=3, on=12, off=8):
    L = math.dist(a, b); n = int(L // (on + off)) + 1
    for i in range(n):
        t0 = i * (on + off) / L; t1 = min((i * (on + off) + on) / L, 1)
        if t0 >= 1: break
        d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=w)

def arrow(d, tip, frm, col, s=16):
    ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
    d.polygon([tip, (tip[0] - s * math.cos(ang - 0.45), tip[1] - s * math.sin(ang - 0.45)), (tip[0] - s * math.cos(ang + 0.45), tip[1] - s * math.sin(ang + 0.45))], fill=col)

def crop(im, pad=30):
    g = im.convert('L').point(lambda v: 255 if v < 250 else 0); bb = g.getbbox()
    return im.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, im.width), min(bb[3] + pad, im.height))) if bb else im

for p in sorted(glob.glob(os.path.join(RAW, 'step_*.png'))):
    im = flat(p); meta = json.load(open(p[:-4] + '.json', encoding='utf-8'))
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); col = (40, 110, 200, 230)
    for a, b in meta['guides']:                         # a = 붙는 자리, b = 띄워 놓은 자리
        if math.dist(a, b) < 25: continue
        dashed(d, b, a, col); arrow(d, a, b, col)
    im.alpha_composite(ov); im = crop(im.convert('RGB'))
    im.save(os.path.join(IMG, os.path.basename(p)[:-4] + '.jpg'), quality=85); print(os.path.basename(p))
for p in glob.glob(os.path.join(RAW, 'part_*.png')):
    crop(flat(p).convert('RGB'), 12).save(os.path.join(IMG, os.path.basename(p)))
shutil.copy(os.path.join(RAW, 'steps_parts.json'), IMG)
