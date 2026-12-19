"""렌더 그림에 번호를 찍고 아래에 한글 이름표를 큰 글씨로 쓴다(휴대폰용). 실행: python -X utf8 render_label.py"""
import os, json
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '..', 'out')); STL = os.path.join(OUT, 'stl')
F = lambda n, s: ImageFont.truetype(os.path.join(r'C:\Windows\Fonts', n), s)
B, T, S, N = F('malgunbd.ttf', 40), F('malgunbd.ttf', 54), F('malgun.ttf', 32), F('malgunbd.ttf', 34)
INFO = {'low': ('팔을 내려 바닥 물건 줍기', '팔 바닥판 높이 195 mm. 손끝이 바닥에 닿음(검사함)', '그림_내림_바닥줍기.png'),
        'high': ('팔을 올려 식탁(75 cm) 물건 잡기', '팔 바닥판 높이 745 mm. 맨 위는 825 mm', '그림_올림_식탁잡기.png'),
        'dock': ('충전대에 스스로 들어가 충전', '앞 가로대 끝 접점 2개가 충전대 스프링 접점에 닿음', '그림_충전대.png')}
outs = []
for key, (title, sub, fn) in INFO.items():
    im = Image.open(os.path.join(OUT, f'_render_{key}.png')).convert('RGB'); W, H = im.size; top = 170
    pts = json.load(open(os.path.join(STL, f'labels_{key}.json'), encoding='utf-8'))
    items = sorted([(n, u * W, top + (1 - v) * H) for n, (u, v) in pts.items() if 0 < u < 1 and 0 < v < 1], key=lambda t: t[2])
    rows = len(items) + 1; bot = 30 + rows * 58
    cv = Image.new('RGB', (W, H + top + bot), 'white'); cv.paste(im, (0, top)); d = ImageDraw.Draw(cv)
    d.text((30, 18), title, font=T, fill=(10, 60, 150)); d.text((32, 100), sub, font=S, fill=(40, 40, 40))
    for i, (n, x, y) in enumerate(items, 1):
        d.ellipse((x - 27, y - 27, x + 27, y + 27), fill=(215, 30, 30), outline='white', width=4)
        t = str(i); d.text((x - d.textlength(t, font=N) / 2, y - 24), t, font=N, fill='white')
        yy = H + top + 16 + (i - 1) * 58
        d.ellipse((30, yy, 80, yy + 50), fill=(215, 30, 30)); d.text((55 - d.textlength(t, font=N) / 2, yy + 1), t, font=N, fill='white')
        d.text((98, yy - 2), n, font=B, fill=(0, 0, 0))
    d.text((30, H + top + 16 + len(items) * 58), '주황 = 출력 부품, 은색 = 알루미늄 프로파일, 흰색 = SO-101', font=S, fill=(60, 60, 60))
    cv.save(os.path.join(OUT, fn)); outs.append(cv)
hh = max(o.height for o in outs[:2]); both = Image.new('RGB', (outs[0].width * 2 + 20, hh), 'white'); both.paste(outs[0], (0, 0)); both.paste(outs[1], (outs[0].width + 20, 0))
both.save(os.path.join(OUT, '그림_두자세.png')); print('saved')
