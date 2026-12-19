"""렌더 그림에 번호를 찍고 아래에 한글 이름표를 큰 글씨로 쓴다(휴대폰용). 실행: python -X utf8 label_v4.py [view ...]"""
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '..', 'out')); STL = os.path.join(OUT, 'stl')
F = lambda n, s: ImageFont.truetype(os.path.join(r'C:\Windows\Fonts', n), s)
B, T, S, N = F('malgunbd.ttf', 38), F('malgunbd.ttf', 54), F('malgun.ttf', 31), F('malgunbd.ttf', 34)
exec(open(os.path.join(HERE, 'views.py'), encoding='utf-8').read())
for key in (sys.argv[1:] or INFO):
    title, sub, fn = INFO[key]; legend = WIRE if key.startswith('wires') else None
    im = Image.open(os.path.join(OUT, f'_r_{key}.png')).convert('RGB'); W, H = im.size; top = 170
    pts = json.load(open(os.path.join(STL, f'labels_{key}.json'), encoding='utf-8'))
    items = sorted([(n, u * W, top + (1 - v) * H) for n, (u, v) in pts.items() if 0 < u < 1 and 0 < v < 1], key=lambda t: t[2])
    rows = len(items) + (len(legend) if legend else 0) + 2; bot = 30 + rows * 56
    cv = Image.new('RGB', (W, H + top + bot), 'white'); cv.paste(im, (0, top)); d = ImageDraw.Draw(cv)
    d.text((30, 18), title, font=T, fill=(10, 60, 150)); d.text((32, 100), sub, font=S, fill=(40, 40, 40))
    for i, (n, x, y) in enumerate(items, 1):
        d.ellipse((x - 25, y - 25, x + 25, y + 25), fill=(215, 30, 30), outline='white', width=4)
        t = str(i); d.text((x - d.textlength(t, font=N) / 2, y - 24), t, font=N, fill='white')
        yy = H + top + 16 + (i - 1) * 56
        d.ellipse((30, yy, 80, yy + 50), fill=(215, 30, 30)); d.text((55 - d.textlength(t, font=N) / 2, yy + 1), t, font=N, fill='white')
        d.text((98, yy - 1), n, font=B, fill=(0, 0, 0))
    yy = H + top + 16 + len(items) * 56
    for col, txt in (legend or []):
        d.rounded_rectangle((30, yy + 14, 80, yy + 36), 8, fill=col); d.text((98, yy - 1), txt, font=B, fill=(0, 0, 0)); yy += 56
    d.text((30, yy + 2), '검정 = 새로 출력하는 부품(검은 PLA)과 바퀴·모터', font=S, fill=(60, 60, 60)); d.text((30, yy + 44), '은색 = 알루미늄, 회색 = 나사·이음쇠, 흰색 = SO-101 팔(출력해 둔 것)', font=S, fill=(60, 60, 60))
    cv.save(os.path.join(OUT, fn)); print('saved', fn)
